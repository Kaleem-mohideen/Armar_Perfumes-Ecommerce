"""Tiny procedural product-photography toolkit for Blender (Cycles)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

FONT_SERIF = "/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf"

# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def setup(w, h, samples=128, out="/tmp/out.jpg", look="AgX - Medium High Contrast", exposure=0.0, world=(0.02, 0.02, 0.02), world_strength=1.0):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 16
    s.cycles.transmission_bounces = 16
    s.cycles.glossy_bounces = 8
    s.cycles.transparent_max_bounces = 16
    s.cycles.volume_bounces = 1
    s.cycles.volume_step_rate = 3.0
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 0.5
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.filepath = out
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 86
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    wd = bpy.data.worlds.new("World")
    s.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*world, 1)
    bg.inputs[1].default_value = world_strength
    return s

def render():
    bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------ materials
def _mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes["Principled BSDF"]

def srgb(hexstr):
    hexstr = hexstr.lstrip("#")
    c = [int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

def m_principled(name, color, rough=0.5, metal=0.0, spec=0.5, coat=0.0, sheen=0.0, sss=0.0, sss_radius=(1, 0.4, 0.2)):
    m, nt, p = _mat(name)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Specular IOR Level"].default_value = spec
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Subsurface Weight"].default_value = sss
    p.inputs["Subsurface Radius"].default_value = sss_radius
    return m

def m_glass(name="glass", tint=(1, 1, 1), rough=0.0, ior=1.5, absorb=None, density=0.0):
    m, nt, p = _mat(name)
    p.inputs["Base Color"].default_value = (*tint, 1)
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["Roughness"].default_value = rough
    p.inputs["IOR"].default_value = ior
    if absorb:
        va = nt.nodes.new("ShaderNodeVolumeAbsorption")
        va.inputs["Color"].default_value = (*absorb, 1)
        va.inputs["Density"].default_value = density
        nt.links.new(va.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m

def m_gold(name="gold", color=(0.98, 0.74, 0.42), rough=0.16, brushed=0.0):
    m, nt, p = _mat(name)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = 1.0
    p.inputs["Roughness"].default_value = rough
    if brushed:
        p.inputs["Anisotropic"].default_value = brushed
    return m

def m_marble(name="marble", base=(0.9, 0.88, 0.84), vein=(0.35, 0.3, 0.25), scale=1.2, rough=0.12, vein_width=0.03):
    m, nt, p = _mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 2.0 * scale; noise.inputs["Detail"].default_value = 12; noise.inputs["Distortion"].default_value = 1.5
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.inputs["Scale"].default_value = 1.3 * scale; wave.inputs["Distortion"].default_value = 9; wave.inputs["Detail"].default_value = 10; wave.inputs["Detail Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Color"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*vein, 1)
    ramp.color_ramp.elements[1].position = vein_width; ramp.color_ramp.elements[1].color = (*base, 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 6 * scale; n2.inputs["Detail"].default_value = 6
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 0.12
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["A"]); nt.links.new(n2.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = 0.3
    return m

def m_wood(name="wood", light=(0.32, 0.17, 0.08), dark=(0.05, 0.025, 0.012), scale=3.0):
    m, nt, p = _mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.inputs["Scale"].default_value = scale; wave.inputs["Distortion"].default_value = 6; wave.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*dark, 1); ramp.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = 0.55
    return m

def m_noisy(name, color, rough=0.85, bump=0.25, scale=40.0, color2=None, sheen=0.0):
    """Matte surfaces: sand, plaster, paper, velvet."""
    m, nt, p = _mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = scale; noise.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    if color2:
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*color2, 1); ramp.color_ramp.elements[1].color = (*color, 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    else:
        p.inputs["Base Color"].default_value = (*color, 1)
    b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump
    nt.links.new(noise.outputs["Fac"], b.inputs["Height"]); nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Sheen Weight"].default_value = sheen
    return m

def m_volume_smoke(name="smoke", density=0.6, color=(0.9, 0.85, 0.8), scale=2.2, seed=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*color, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping"); mapping.inputs["Scale"].default_value = (1, 1, 0.35); mapping.inputs["Location"].default_value = (seed, seed, 0)
    nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.noise_dimensions = "3D"; noise.inputs["Scale"].default_value = scale; noise.inputs["Detail"].default_value = 8; noise.inputs["Distortion"].default_value = 4.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    # soft spherical falloff so the volume box edges never show
    center = nt.nodes.new("ShaderNodeMapping"); center.inputs["Location"].default_value = (-1, -1, -1.15); center.inputs["Scale"].default_value = (2, 2, 2.3)
    nt.links.new(tc.outputs["Generated"], center.inputs["Vector"])
    grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "SPHERICAL"
    nt.links.new(center.outputs["Vector"], grad.inputs["Vector"])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.6
    nt.links.new(grad.outputs["Fac"], pw.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    nt.links.new(ramp.outputs["Color"], mul.inputs[0]); nt.links.new(pw.outputs[0], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.inputs[1].default_value = density
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    nt.links.new(mul2.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    return m

def m_emission(name, color, strength=5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m

# ------------------------------------------------------------------ mesh helpers
def link(obj):
    bpy.context.collection.objects.link(obj)
    return obj

def set_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj

def smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def lathe(name, profile, segments=96, loc=(0, 0, 0)):
    """Revolve [(r, z), ...] (bottom -> top) around Z. r=0 points close the caps."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segments), r * math.sin(2 * math.pi * i / segments), z)) for i in range(segments)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for i in range(segments):
                bm.faces.new((a[0], b[i], b[(i + 1) % segments]))
        elif len(b) == 1:
            for i in range(segments):
                bm.faces.new((a[i], a[(i + 1) % segments], b[0]))
        else:
            for i in range(segments):
                bm.faces.new((a[i], a[(i + 1) % segments], b[(i + 1) % segments], b[i]))
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me); bm.free()
    obj = link(bpy.data.objects.new(name, me))
    obj.location = loc
    smooth(obj)
    # make normals consistent (outwards)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)
    return obj

def box(name, size, loc=(0, 0, 0), bevel=0.0, segments=4, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel; mod.segments = segments; mod.limit_method = "NONE"
        smooth(o)
        o.data.shade_auto_smooth if hasattr(o.data, "shade_auto_smooth") else None
    return o

def cylinder(name, r, h, loc=(0, 0, 0), verts=96, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=(loc[0], loc[1], loc[2] + h / 2), rotation=rot)
    o = bpy.context.object; o.name = name
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel; mod.segments = 4; mod.limit_method = "ANGLE"
    smooth(o)
    autosmooth(o)
    return o

def autosmooth(o, angle=40):
    try:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    except Exception:
        pass

def sphere(name, r, loc=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=64, ring_count=32)
    o = bpy.context.object; o.name = name; o.scale = scale
    smooth(o)
    return o

def subsurf(o, levels=2):
    m = o.modifiers.new("sub", "SUBSURF"); m.levels = levels; m.render_levels = levels
    return o

def displace(o, strength=0.1, scale=1.0, tex_type="CLOUDS", noise_scale=0.5):
    tex = bpy.data.textures.new("disp_" + o.name, type=tex_type)
    if hasattr(tex, "noise_scale"):
        tex.noise_scale = noise_scale
    m = o.modifiers.new("disp", "DISPLACE"); m.texture = tex; m.strength = strength; m.texture_coords = "GLOBAL"
    return o

# ------------------------------------------------------------------ lights & camera
def area(name, loc, target=(0, 0, 1), size=(2, 2), energy=300, color=(1, 1, 1), shape="RECTANGLE"):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy; d.color = color; d.shape = shape
    d.size = size[0]; d.size_y = size[1]
    o = link(bpy.data.objects.new(name, d))
    o.location = loc
    look_at(o, target)
    return o

def spot(name, loc, target, energy=800, size_deg=30, blend=0.6, color=(1, 1, 1), radius=0.1):
    d = bpy.data.lights.new(name, "SPOT")
    d.energy = energy; d.spot_size = math.radians(size_deg); d.spot_blend = blend; d.color = color; d.shadow_soft_size = radius
    o = link(bpy.data.objects.new(name, d)); o.location = loc
    look_at(o, target)
    return o

def point(name, loc, energy=50, color=(1, 1, 1), radius=0.1):
    d = bpy.data.lights.new(name, "POINT"); d.energy = energy; d.color = color; d.shadow_soft_size = radius
    o = link(bpy.data.objects.new(name, d)); o.location = loc
    return o

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

def camera(loc, target, lens=85, fstop=None, focus=None, shift_x=0.0, shift_y=0.0):
    d = bpy.data.cameras.new("cam"); d.lens = lens
    d.shift_x = shift_x; d.shift_y = shift_y
    o = link(bpy.data.objects.new("cam", d)); o.location = loc
    look_at(o, target)
    if fstop:
        d.dof.use_dof = True; d.dof.aperture_fstop = fstop
        d.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = o
    return o

# ------------------------------------------------------------------ studio pieces
def sweep(color, rough=0.45, width=40, depth=20, height=14, radius=3.0, y_back=4.0, mat=None):
    """Seamless paper/acrylic backdrop curving from floor to wall."""
    bm = bmesh.new()
    pts = []
    # floor from front to start of curve
    for i in range(6):
        pts.append((y_back - radius - depth + depth * i / 5, 0.0))
    for i in range(1, 13):
        a = math.pi / 2 * i / 12
        pts.append((y_back - radius + math.sin(a) * radius, radius - math.cos(a) * radius))
    for i in range(1, 5):
        pts.append((y_back, radius + (height - radius) * i / 4))
    cols = 2
    verts = []
    for y, z in pts:
        verts.append([bm.verts.new((x, y, z)) for x in (-width / 2, width / 2)])
    for a, b in zip(verts, verts[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    me = bpy.data.meshes.new("sweep"); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new("sweep", me)); smooth(o)
    set_mat(o, mat or m_principled("sweep", color, rough=rough, spec=0.4))
    return o

def plane(name, size, loc=(0, 0, 0), mat=None, subdiv=0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    if subdiv:
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=subdiv); bpy.ops.object.mode_set(mode="OBJECT")
    if mat:
        set_mat(o, mat)
    return o

def text(body, size, loc, mat, rot=(math.pi / 2, 0, 0), extrude=0.004, font=FONT_SERIF, spacing=1.0, align="CENTER"):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    try:
        o.data.font = bpy.data.fonts.load(font, check_existing=True)
    except Exception:
        pass
    o.data.size = size; o.data.extrude = extrude
    o.data.align_x = align; o.data.align_y = "CENTER"
    o.data.space_character = spacing
    set_mat(o, mat)
    return o

def m_fibrous_wood(name="agarwood", base=(0.05, 0.025, 0.012), streak=(0.2, 0.1, 0.045), resin=(0.008, 0.005, 0.004)):
    """Agarwood / sandalwood: long fibres with dark resin patches."""
    m, nt, p = _mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.5, 14, 14)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    fib = nt.nodes.new("ShaderNodeTexNoise"); fib.inputs["Scale"].default_value = 6; fib.inputs["Detail"].default_value = 12; fib.inputs["Distortion"].default_value = 0.6
    nt.links.new(mp.outputs["Vector"], fib.inputs["Vector"])
    r1 = nt.nodes.new("ShaderNodeValToRGB"); r1.color_ramp.elements[0].position = 0.35; r1.color_ramp.elements[0].color = (*base, 1); r1.color_ramp.elements[1].position = 0.7; r1.color_ramp.elements[1].color = (*streak, 1)
    nt.links.new(fib.outputs["Fac"], r1.inputs["Fac"])
    blob = nt.nodes.new("ShaderNodeTexNoise"); blob.inputs["Scale"].default_value = 4; blob.inputs["Detail"].default_value = 4
    nt.links.new(tc.outputs["Object"], blob.inputs["Vector"])
    r2 = nt.nodes.new("ShaderNodeValToRGB"); r2.color_ramp.elements[0].position = 0.45; r2.color_ramp.elements[1].position = 0.6
    nt.links.new(blob.outputs["Fac"], r2.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs["B"].default_value = (*resin, 1)
    nt.links.new(r2.outputs["Color"], mix.inputs["Factor"]); nt.links.new(r1.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.5
    nt.links.new(fib.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = 0.62
    p.inputs["Coat Weight"].default_value = 0.15
    return m
