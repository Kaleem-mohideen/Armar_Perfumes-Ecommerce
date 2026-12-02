import bpy, bmesh, math, random
from mathutils import Vector
from lib import *

def _mesh_from(name, verts, faces):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = link(bpy.data.objects.new(name, me)); smooth(o)
    return o

# ---------------------------------------------------------------- wood
def agarwood(n=8, center=(0, 0, 0), spread=(2.5, 1.5), seed=1, scale=1.0, mat=None):
    rnd = random.Random(seed)
    mat = mat or m_fibrous_wood("agarwood")
    objs = []
    for i in range(n):
        l = rnd.uniform(0.35, 0.8) * scale
        o = box(f"chip{i}", (l, l * rnd.uniform(0.22, 0.4), l * rnd.uniform(0.15, 0.28)),
                loc=(center[0] + rnd.uniform(-spread[0], spread[0]) / 2, center[1] + rnd.uniform(-spread[1], spread[1]) / 2, center[2] + 0.06 * scale),
                rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(0, math.pi)))
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=8); bpy.ops.object.mode_set(mode="OBJECT")
        displace(o, strength=0.12 * scale, noise_scale=0.22 * scale)
        subsurf(o, 1); smooth(o)
        set_mat(o, mat); objs.append(o)
    return objs

def log_slice(loc, r=0.6, h=0.35, rot=(0, 0, 0)):
    o = cylinder("log", r, h, loc=loc, verts=64, bevel=0.02, rot=rot)
    set_mat(o, m_fibrous_wood("sandal", base=(0.32, 0.17, 0.07), streak=(0.5, 0.3, 0.14), resin=(0.2, 0.1, 0.04)))
    return o

# ---------------------------------------------------------------- flowers
def petal_mesh(name, L=0.6, W=0.45, cup=0.18, bend=0.12, nu=10, nv=8):
    verts, faces = [], []
    for i in range(nu + 1):
        u = i / nu
        w = W * (math.sin(math.pi * min(1, u * 0.95 + 0.05)) ** 0.7) * (0.35 + 0.65 * u ** 0.5)
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            x = v * w / 2
            y = u * L
            z = cup * (v ** 2) * (w / W) + bend * u ** 2
            verts.append((x, y, z))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            faces.append((a, a + 1, a + nv + 2, a + nv + 1))
    o = _mesh_from(name, verts, faces)
    m = o.modifiers.new("solid", "SOLIDIFY"); m.thickness = 0.006
    subsurf(o, 1)
    return o

def m_petal(name, color, dark=None):
    m, nt, p = bpy.data.materials.new(name), None, None
    m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*(dark or tuple(c * 0.45 for c in color)), 1)
    ramp.color_ramp.elements[1].position = 0.5; ramp.color_ramp.elements[1].color = (*color, 1)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Subsurface Weight"].default_value = 0.55
    p.inputs["Subsurface Radius"].default_value = (0.6, 0.15, 0.1)
    p.inputs["Subsurface Scale"].default_value = 0.05
    p.inputs["Roughness"].default_value = 0.42
    p.inputs["Sheen Weight"].default_value = 0.4
    return m

def petals(n, center, spread, color, seed=3, size=1.0, z=0.0, mat=None):
    rnd = random.Random(seed)
    mat = mat or m_petal("petal", color)
    objs = []
    for i in range(n):
        o = petal_mesh(f"petal{i}", L=rnd.uniform(0.45, 0.7) * size, W=rnd.uniform(0.38, 0.55) * size, cup=rnd.uniform(0.05, 0.2) * size, bend=rnd.uniform(0.02, 0.15) * size)
        o.location = (center[0] + rnd.uniform(-spread[0], spread[0]) / 2, center[1] + rnd.uniform(-spread[1], spread[1]) / 2, z + 0.004 + rnd.uniform(0, 0.02))
        flip = rnd.random() < 0.35
        o.rotation_euler = (math.pi if flip else 0) + rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), rnd.uniform(0, 2 * math.pi)
        if flip:
            o.location.z += 0.12 * size
        set_mat(o, mat); objs.append(o)
    return objs

def rose(loc, size=1.0, color=(0.55, 0.03, 0.08), seed=5, rot=(0, 0, 0)):
    rnd = random.Random(seed)
    mat = m_petal("rose", color)
    root = link(bpy.data.objects.new("rose", None))
    n = 26
    for i in range(n):
        t = i / (n - 1)
        L = (0.18 + 0.42 * t) * size
        o = petal_mesh(f"rp{i}", L=L, W=L * 1.05, cup=0.3 * L, bend=-0.1 * L * t, nu=8, nv=8)
        ang = i * math.radians(137.5)
        tilt = math.radians(8 + 68 * t ** 1.2)
        o.rotation_euler = (math.pi / 2 - tilt, 0, ang)
        o.location = (math.cos(ang + math.pi / 2) * 0.02 * t * size * 0, 0, 0.02 * size * (1 - t))
        o.parent = root
        set_mat(o, mat)
    root.location = loc; root.rotation_euler = rot
    return root

def leaves(n, center, spread, seed=9, size=1.0, z=0.0, color=(0.05, 0.16, 0.06)):
    rnd = random.Random(seed)
    mat = m_petal("leaf", color, dark=(color[0] * 0.6, color[1] * 0.7, color[2] * 0.6))
    objs = []
    for i in range(n):
        o = petal_mesh(f"leaf{i}", L=rnd.uniform(0.9, 1.3) * size, W=rnd.uniform(0.35, 0.45) * size, cup=0.05 * size, bend=0.05 * size, nu=12, nv=6)
        o.location = (center[0] + rnd.uniform(-spread[0], spread[0]) / 2, center[1] + rnd.uniform(-spread[1], spread[1]) / 2, z + 0.01)
        o.rotation_euler = (rnd.uniform(-0.1, 0.1), 0, rnd.uniform(0, 2 * math.pi))
        set_mat(o, mat); objs.append(o)
    return objs

# ---------------------------------------------------------------- atmosphere
def smoke(loc, size=(2, 2, 5), density=0.5, seed=0.0, color=(0.92, 0.88, 0.82), scale=2.4):
    o = box("smoke", size, loc=(loc[0], loc[1], loc[2] + size[2] / 2))
    set_mat(o, m_volume_smoke("smoke", density=density, color=color, seed=seed, scale=scale))
    return o

def silk(size, loc, color, folds=3.0, amp=0.35, seed=0.0, rot=(0, 0, 0)):
    """Draped silk: a few large soft folds plus a gentle ripple."""
    o = plane("silk", size, loc=loc, subdiv=0, rot=rot)
    sub = o.modifiers.new("sub", "SUBSURF"); sub.subdivision_type = "SIMPLE"; sub.levels = 6; sub.render_levels = 7
    tex = bpy.data.textures.new("silk_folds", "CLOUDS"); tex.noise_scale = 2.8; tex.noise_depth = 1
    d = o.modifiers.new("disp", "DISPLACE"); d.texture = tex; d.strength = amp; d.texture_coords = "GLOBAL"
    tex2 = bpy.data.textures.new("silk_ripple", "CLOUDS"); tex2.noise_scale = 0.9; tex2.noise_depth = 0
    d2 = o.modifiers.new("disp2", "DISPLACE"); d2.texture = tex2; d2.strength = amp * 0.25; d2.texture_coords = "GLOBAL"
    sm = o.modifiers.new("smooth", "SMOOTH"); sm.factor = 1.0; sm.iterations = 6
    smooth(o)
    m = m_principled("silk", color, rough=0.28, sheen=1.0, spec=0.7)
    p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Anisotropic"].default_value = 0.7; p.inputs["Sheen Tint"].default_value = (1, 0.92, 0.88, 1); p.inputs["Sheen Roughness"].default_value = 0.35
    set_mat(o, m)
    return o

def water(size, loc, color=(0.8, 0.9, 0.88)):
    o = plane("water", size, loc=loc)
    sub = o.modifiers.new("sub", "SUBSURF"); sub.subdivision_type = "SIMPLE"; sub.levels = 6; sub.render_levels = 7
    tex = bpy.data.textures.new("ripple", "CLOUDS"); tex.noise_scale = 0.6
    d = o.modifiers.new("disp", "DISPLACE"); d.texture = tex; d.strength = 0.04
    set_mat(o, m_glass("water", tint=color, ior=1.33))
    return o

# ---------------------------------------------------------------- stone & architecture
def plinth(kind, loc, size, mat):
    if kind == "cyl":
        o = cylinder("plinth", size[0], size[1], loc=loc, verts=128, bevel=0.015)
    else:
        o = box("plinth", size, loc=(loc[0], loc[1], loc[2] + size[2] / 2), bevel=0.015, segments=3)
    set_mat(o, mat)
    return o

def pebbles(n, center, spread, seed=2, size=1.0, colors=((0.6, 0.58, 0.55),), rough=0.6, z=0.0):
    rnd = random.Random(seed)
    objs = []
    mats = [m_principled(f"peb{k}", c, rough=rough, coat=0.2) for k, c in enumerate(colors)]
    for i in range(n):
        r = rnd.uniform(0.12, 0.3) * size
        o = sphere(f"peb{i}", r, loc=(center[0] + rnd.uniform(-spread[0], spread[0]) / 2, center[1] + rnd.uniform(-spread[1], spread[1]) / 2, z + r * 0.45),
                   scale=(rnd.uniform(1, 1.5), rnd.uniform(0.8, 1.2), rnd.uniform(0.45, 0.65)))
        o.rotation_euler.z = rnd.uniform(0, math.pi)
        set_mat(o, rnd.choice(mats)); objs.append(o)
    return objs

def arch_wall(n=3, spacing=3.2, width=2.0, height=4.2, depth=1.0, wall_mat=None, niche_mat=None, trim_mat=None, y=3.0, wall_w=30, wall_h=12):
    """A wall with n arched niches (centred on x=0), niche floors at z=0."""
    wall = box("wall", (wall_w, 0.6, wall_h), loc=(0, y + 0.3, wall_h / 2 - 1.2))
    cutters = []
    for i in range(n):
        x = (i - (n - 1) / 2) * spacing
        c1 = box(f"cut{i}", (width, depth * 2, height - width / 2), loc=(x, y, (height - width / 2) / 2))
        c2 = cylinder(f"cutr{i}", width / 2, depth * 2, loc=(x, y - depth, height - width / 2), verts=96, rot=(math.pi / 2, 0, 0))
        c2.location = (x, y - 0.0, height - width / 2)
        for c in (c1, c2):
            mod = wall.modifiers.new("bool", "BOOLEAN"); mod.object = c; mod.operation = "DIFFERENCE"; mod.solver = "EXACT"
            c.hide_render = True; c.display_type = "WIRE"
            cutters.append(c)
        # niche back panel & floor
        back = box(f"niche{i}", (width + 0.2, 0.1, height + 0.2), loc=(x, y + depth * 0.35, height / 2 - 0.1))
        set_mat(back, niche_mat or wall_mat)
        # gold trim arch (torus half) along the opening
        bpy.ops.mesh.primitive_torus_add(major_radius=width / 2 + 0.03, minor_radius=0.035, location=(x, y - 0.3, height - width / 2), rotation=(math.pi / 2, 0, 0), major_segments=96, minor_segments=16)
        tr = bpy.context.object
        bm = bmesh.new(); bm.from_mesh(tr.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.01], context="VERTS")  # keep the upper half (local y = world z)
        bm.to_mesh(tr.data); bm.free()
        set_mat(tr, trim_mat)
        for side in (-1, 1):
            post = cylinder(f"post{i}{side}", 0.035, height - width / 2, loc=(x + side * (width / 2 + 0.03), y - 0.3, 0), verts=16)
            set_mat(post, trim_mat)
    set_mat(wall, wall_mat)
    return wall

# ---------------------------------------------------------------- packaging
def gift_box(size, loc, box_mat, ribbon_mat, rot_z=0.0, lid=True, ribbon=True):
    w, d, h = size
    parts = []
    b = box("giftbox", (w, d, h), loc=(0, 0, h / 2), bevel=0.015, segments=2); set_mat(b, box_mat); parts.append(b)
    if lid:
        l = box("lid", (w + 0.04, d + 0.04, h * 0.28), loc=(0, 0, h - h * 0.14 + 0.01), bevel=0.015, segments=2); set_mat(l, box_mat); parts.append(l)
    if ribbon:
        r1 = box("rib1", (w + 0.06, 0.14, h + 0.05), loc=(0, 0, h / 2 + 0.015)); set_mat(r1, ribbon_mat); parts.append(r1)
        r2 = box("rib2", (0.14, d + 0.06, h + 0.05), loc=(0, 0, h / 2 + 0.015)); set_mat(r2, ribbon_mat); parts.append(r2)
        for s in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.045, location=(s * 0.2, 0, h + 0.1), rotation=(math.pi / 2, 0.35 * s, 0))
            t = bpy.context.object; t.scale = (1, 0.45, 1); set_mat(t, ribbon_mat); parts.append(t)
    root = link(bpy.data.objects.new("gift", None))
    for p in parts:
        p.parent = root
    root.location = loc; root.rotation_euler.z = rot_z
    return root

def vial(loc, liquid_hex, cap_mat, h=0.9, r=0.13, rot=(0, 0, 0)):
    glass = m_glass("vglass", ior=1.5)
    c = srgb(liquid_hex)
    liquid = m_glass("vliq", tint=tuple(min(1, x * 1.6 + 0.25) for x in c), ior=1.36, absorb=c, density=3.0)
    parts = []
    body = lathe("vial", [(0, 0), (r * 0.9, 0), (r, 0.03), (r, h), (0, h)], segments=48)
    mod = body.modifiers.new("s", "SOLIDIFY"); mod.thickness = 0.015; mod.offset = -1
    set_mat(body, glass); parts.append(body)
    liq = lathe("vl", [(0, 0.03), (r - 0.012, 0.03), (r - 0.012, h * 0.7), (0, h * 0.7)], segments=48); set_mat(liq, liquid); parts.append(liq)
    cp = cylinder("vcap", r + 0.012, h * 0.28, loc=(0, 0, h), bevel=0.01, verts=48); set_mat(cp, cap_mat); parts.append(cp)
    root = link(bpy.data.objects.new("vialroot", None))
    for p in parts:
        p.parent = root
    root.location = loc; root.rotation_euler = rot
    return root

# ---------------------------------------------------------------- spices & resins
def amber_chunks(n, center, spread, seed=4, size=1.0, z=0.0):
    rnd = random.Random(seed)
    mat = m_glass("amber", tint=(1.0, 0.55, 0.15), rough=0.25, ior=1.54, absorb=(0.9, 0.35, 0.05), density=2.5)
    p = mat.node_tree.nodes["Principled BSDF"]
    objs = []
    for i in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rnd.uniform(0.12, 0.26) * size,
                                              location=(center[0] + rnd.uniform(-spread[0], spread[0]) / 2, center[1] + rnd.uniform(-spread[1], spread[1]) / 2, z + 0.1 * size))
        o = bpy.context.object
        o.scale = (rnd.uniform(0.8, 1.3), rnd.uniform(0.8, 1.2), rnd.uniform(0.6, 0.9))
        displace(o, strength=0.08 * size, noise_scale=0.2 * size)
        set_mat(o, mat); objs.append(o)
    return objs

def cinnamon(loc, length=1.6, r=0.1, rot_z=0.0):
    o = cylinder("cinnamon", r, length, loc=(0, 0, 0), verts=32, rot=(0, math.pi / 2, 0))
    o.location = (loc[0], loc[1], loc[2] + r); o.rotation_euler = (0, math.pi / 2, rot_z)
    set_mat(o, m_noisy("bark", (0.28, 0.1, 0.035), rough=0.75, bump=1.0, scale=90, color2=(0.09, 0.03, 0.012)))
    return o

def star_anise(loc, size=0.4, rot_z=0.0):
    mat = m_noisy("anise", (0.2, 0.07, 0.03), rough=0.6, bump=0.5, scale=30, color2=(0.08, 0.03, 0.01))
    root = link(bpy.data.objects.new("anise", None))
    for k in range(8):
        a = 2 * math.pi * k / 8
        s = sphere(f"pod{k}", 1.0, loc=(0, 0, 0), scale=(size * 0.5, size * 0.15, size * 0.12))
        s.location = (math.cos(a) * size * 0.45, math.sin(a) * size * 0.45, size * 0.1)
        s.rotation_euler.z = a
        s.parent = root; set_mat(s, mat)
    root.location = loc; root.rotation_euler.z = rot_z
    return root

def saffron(n, center, spread, seed=7, z=0.0):
    rnd = random.Random(seed)
    mat = m_principled("saffron", (0.7, 0.05, 0.02), rough=0.5, sss=0.3)
    for i in range(n):
        curve = bpy.data.curves.new(f"sf{i}", "CURVE"); curve.dimensions = "3D"; curve.bevel_depth = 0.008; curve.bevel_resolution = 2
        sp = curve.splines.new("BEZIER"); sp.bezier_points.add(2)
        x0, y0 = center[0] + rnd.uniform(-spread[0], spread[0]) / 2, center[1] + rnd.uniform(-spread[1], spread[1]) / 2
        a = rnd.uniform(0, 2 * math.pi)
        for k, bp in enumerate(sp.bezier_points):
            bp.co = (x0 + math.cos(a) * 0.12 * k + rnd.uniform(-0.03, 0.03), y0 + math.sin(a) * 0.12 * k + rnd.uniform(-0.03, 0.03), z + 0.01 + rnd.uniform(0, 0.02))
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        o = link(bpy.data.objects.new(f"saffron{i}", curve)); o.data.materials.append(mat)

def cardamom(n, center, spread, seed=8, z=0.0):
    rnd = random.Random(seed)
    mat = m_noisy("cardamom", (0.35, 0.42, 0.18), rough=0.6, bump=0.4, scale=25, color2=(0.22, 0.28, 0.1))
    for i in range(n):
        o = sphere(f"card{i}", 0.1, loc=(center[0] + rnd.uniform(-spread[0], spread[0]) / 2, center[1] + rnd.uniform(-spread[1], spread[1]) / 2, z + 0.08), scale=(1.7, 1, 1))
        o.rotation_euler.z = rnd.uniform(0, math.pi); set_mat(o, mat)
