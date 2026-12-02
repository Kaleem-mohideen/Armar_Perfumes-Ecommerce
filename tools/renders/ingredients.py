"""Photoreal ingredient 'macro' shots for the fragrance-note bubbles (square, soft studio light)."""
import sys, math, random, argparse
sys.path.insert(0, __import__("os").path.dirname(__file__))
import bpy, bmesh
from mathutils import Vector
from lib import *
from props import *

R = random.Random(3)

# ------------------------------------------------------------------ materials
def m_skin(name, color, color2, rough=0.32, sss=0.3, bump=0.9, scale=160, radius=(0.9, 0.5, 0.2)):
    m = m_noisy(name, color, rough=rough, bump=bump, scale=scale, color2=color2)
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Subsurface Weight"].default_value = sss
    p.inputs["Subsurface Radius"].default_value = radius
    p.inputs["Subsurface Scale"].default_value = 0.08
    p.inputs["Coat Weight"].default_value = 0.25
    return m

def m_slice(name, rind, pith, flesh, flesh2, segments=10, radius=1.0):
    """Citrus cross-section: rind, pith, juicy segments with membranes (object space, radius ~1)."""
    m, nt, p = bpy.data.materials.new(name), None, None
    m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    norm = nt.nodes.new("ShaderNodeVectorMath"); norm.operation = "SCALE"; norm.inputs["Scale"].default_value = 1.0 / radius
    L.new(tc.outputs["Object"], norm.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(norm.outputs[0], sep.inputs[0])
    atan = nt.nodes.new("ShaderNodeMath"); atan.operation = "ARCTAN2"; L.new(sep.outputs["Y"], atan.inputs[0]); L.new(sep.outputs["X"], atan.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = segments / 2; L.new(atan.outputs[0], mul.inputs[0])
    sin = nt.nodes.new("ShaderNodeMath"); sin.operation = "SINE"; L.new(mul.outputs[0], sin.inputs[0])
    ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L.new(sin.outputs[0], ab.inputs[0])
    memb = nt.nodes.new("ShaderNodeMath"); memb.operation = "LESS_THAN"; memb.inputs[1].default_value = 0.09; L.new(ab.outputs[0], memb.inputs[0])
    vec = nt.nodes.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], vec.inputs[0]); L.new(sep.outputs["Y"], vec.inputs[1])
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(vec.outputs[0], ln.inputs[0])
    rr = nt.nodes.new("ShaderNodeValToRGB")
    els = rr.color_ramp.elements
    els[0].position = 0.0; els[0].color = (*pith, 1)
    els[1].position = 0.08; els[1].color = (*flesh, 1)
    e = els.new(0.8); e.color = (*flesh2, 1)
    e = els.new(0.86); e.color = (*pith, 1)
    e = els.new(0.93); e.color = (*rind, 1)
    rr.color_ramp.interpolation = "LINEAR"
    L.new(ln.outputs["Value"], rr.inputs["Fac"])
    # juice noise
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 22; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 0.25
    L.new(rr.outputs["Color"], mix.inputs["A"]); L.new(nz.outputs["Color"], mix.inputs["B"])
    mix2 = nt.nodes.new("ShaderNodeMix"); mix2.data_type = "RGBA"; mix2.inputs["B"].default_value = (*pith, 1)
    # membranes only inside the flesh
    inside = nt.nodes.new("ShaderNodeMath"); inside.operation = "LESS_THAN"; inside.inputs[1].default_value = 0.84; L.new(ln.outputs["Value"], inside.inputs[0])
    both = nt.nodes.new("ShaderNodeMath"); both.operation = "MULTIPLY"; L.new(memb.outputs[0], both.inputs[0]); L.new(inside.outputs[0], both.inputs[1])
    L.new(both.outputs[0], mix2.inputs["Factor"]); L.new(mix.outputs["Result"], mix2.inputs["A"])
    L.new(mix2.outputs["Result"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.18
    p.inputs["Subsurface Weight"].default_value = 0.6
    p.inputs["Subsurface Radius"].default_value = (1, 0.6, 0.3)
    p.inputs["Subsurface Scale"].default_value = 0.05
    p.inputs["Coat Weight"].default_value = 0.6
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    L.new(nz.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m

def m_lychee():
    m = bpy.data.materials.new("lychee"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 14
    vor.feature = "SMOOTH_F1" if hasattr(vor, "feature") else vor.feature
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (0.35, 0.02, 0.04, 1); ramp.color_ramp.elements[1].color = (0.85, 0.15, 0.18, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.9; b.invert = True
    nt.links.new(vor.outputs["Distance"], b.inputs["Height"]); nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = 0.5
    return m

# ------------------------------------------------------------------ shapes
def citrus(loc, r, mat, squash=(1, 1, 0.95), nub=True, leaf_color=None, rot=0):
    s = sphere("fruit", r, loc=(loc[0], loc[1], loc[2] + r * squash[2]), scale=squash)
    s.rotation_euler = (0.2, 0, rot); set_mat(s, mat)
    if nub:
        n = sphere("nub", r * 0.12, loc=(loc[0] + r * 0.05, loc[1], loc[2] + r * squash[2] * 2 - r * 0.04), scale=(1, 1, 0.6)); set_mat(n, m_principled("nub", (0.25, 0.3, 0.08), rough=0.6))
    if leaf_color:
        lf = petal_mesh("leaf", L=r * 1.2, W=r * 0.5, cup=0.05 * r, bend=0.1 * r)
        lf.location = (loc[0] + r * 0.05, loc[1], loc[2] + r * squash[2] * 2 - r * 0.05); lf.rotation_euler = (0.5, 0, rot + 0.8)
        set_mat(lf, m_petal("leafm", leaf_color, dark=tuple(c * 0.6 for c in leaf_color)))
    return s

def citrus_slice(loc, r, mat_fn, thickness=0.18, rot=(0, 0, 0)):
    c = cylinder("slice", r, thickness, loc=loc, verts=96, bevel=0.02, rot=rot)
    mat = mat_fn(r)
    set_mat(c, mat)
    return c

def flower(loc, n, petal_len, petal_w, color, centre_color, cup=0.15, tilt=0.35, scale=1.0, dark=None, seed=0, rot=(0, 0, 0)):
    rnd = random.Random(seed)
    root = link(bpy.data.objects.new("flower", None))
    mat = m_petal("fl", color, dark=dark or tuple(min(1, c * 0.85) for c in color))
    for k in range(n):
        pm = petal_mesh(f"p{k}", L=petal_len * scale, W=petal_w * scale, cup=cup * scale, bend=-0.05 * scale, nu=10, nv=8)
        pm.rotation_euler = (math.pi / 2 - tilt - rnd.uniform(-0.08, 0.08), 0, 2 * math.pi * k / n + rnd.uniform(-0.1, 0.1))
        pm.rotation_mode = "ZXY"
        pm.rotation_euler = (math.pi / 2 - (math.pi / 2 - tilt), 0, 2 * math.pi * k / n)
        pm.parent = root; set_mat(pm, mat)
    c = sphere("ctr", 0.08 * scale, loc=(0, 0, 0.02 * scale)); c.parent = root
    set_mat(c, m_noisy("ctr", centre_color, rough=0.6, bump=0.8, scale=200))
    root.location = loc; root.rotation_euler = rot
    return root

def pile(fn, n, center, spread, seed=1):
    rnd = random.Random(seed)
    for i in range(n):
        fn(i, center[0] + rnd.gauss(0, spread * 0.45), center[1] + rnd.gauss(0, spread * 0.45), rnd)

def wood_block(loc, size, mat, rot=0):
    b = box("block", size, loc=(loc[0], loc[1], loc[2] + size[2] / 2), bevel=0.02, rot=(0, 0, rot)); set_mat(b, mat)
    return b

def curve_strand(points, radius, mat, name="strand"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for bp, co in zip(sp.bezier_points, points):
        bp.co = co; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = link(bpy.data.objects.new(name, cu)); o.data.materials.append(mat)
    return o

# ------------------------------------------------------------------ scenes
def studio(bg="#E6DCCB"):
    sweep(srgb(bg), rough=0.7, width=20, depth=10, height=10, radius=2.5, y_back=2.5)
    area("key", (-2.6, -2.2, 3.6), (0, 0, 0.3), size=(1.3, 1.3), energy=340, color=(1, 0.95, 0.88))
    area("fill", (3.5, -3, 2.2), (0, 0, 0.3), size=(3, 3), energy=70)
    area("rim", (1.2, 2.6, 2.8), (0, 0, 0.3), size=(1.5, 0.8), energy=240, color=(1, 0.88, 0.72))

def shoot(target=(0, 0, 0.3), dist=4.2, elev=0.62, lens=92):
    cam_loc = (0, -dist * math.cos(elev), target[2] + dist * math.sin(elev))
    camera(cam_loc, target, lens=lens, fstop=4.0, focus=dist)

LEAF = (0.12, 0.32, 0.08)

def s_lemon():
    citrus((0.25, 0.25, 0), 0.62, m_skin("lemon", (0.98, 0.78, 0.08), (0.85, 0.6, 0.02)), squash=(1.25, 0.95, 0.9), leaf_color=LEAF, rot=0.4)
    citrus_slice((-0.55, -0.45, 0.0), 0.5, lambda r: m_slice("ls", (0.95, 0.75, 0.05), (0.98, 0.95, 0.8), (0.98, 0.86, 0.35), (0.95, 0.78, 0.2), radius=r), rot=(0.15, 0, 0))

def s_orange():
    citrus((0.2, 0.3, 0), 0.66, m_skin("orange", (0.98, 0.45, 0.04), (0.85, 0.3, 0.02)), leaf_color=LEAF)
    citrus_slice((-0.6, -0.45, 0.0), 0.48, lambda r: m_slice("os", (0.95, 0.42, 0.04), (0.98, 0.92, 0.75), (0.98, 0.55, 0.12), (0.95, 0.45, 0.06), radius=r), rot=(0.15, 0, 0))

def s_bergamot():
    citrus((0.15, 0.2, 0), 0.66, m_skin("berg", (0.62, 0.72, 0.12), (0.85, 0.82, 0.2)), leaf_color=LEAF)
    citrus_slice((-0.62, -0.45, 0.0), 0.46, lambda r: m_slice("bs", (0.55, 0.68, 0.12), (0.96, 0.96, 0.8), (0.88, 0.86, 0.4), (0.8, 0.8, 0.3), radius=r), rot=(0.15, 0, 0))

def s_grapefruit():
    citrus((0.45, 0.55, 0), 0.62, m_skin("gf", (0.95, 0.55, 0.25), (0.9, 0.35, 0.2)))
    citrus_slice((-0.2, -0.25, 0.0), 0.72, lambda r: m_slice("gs", (0.92, 0.4, 0.2), (1, 0.9, 0.8), (0.95, 0.35, 0.38), (0.85, 0.2, 0.25), 12, radius=r), rot=(0.25, 0, 0))

def s_lime():
    citrus((0.45, 0.5, 0), 0.5, m_skin("lime", (0.25, 0.55, 0.08), (0.15, 0.4, 0.04)), squash=(1.1, 1, 0.95))
    citrus_slice((-0.25, -0.3, 0.0), 0.58, lambda r: m_slice("lms", (0.2, 0.5, 0.06), (0.9, 0.96, 0.75), (0.6, 0.85, 0.25), (0.45, 0.75, 0.15), radius=r), rot=(0.25, 0, 0))

def s_rose():
    rose((0, 0, 0.32), size=1.05, color=(0.62, 0.04, 0.1), seed=1, rot=(math.radians(35), 0, 0.3))
    leaves(3, center=(0.2, 0.3, 0), spread=(1.4, 0.6), seed=2, size=0.7, z=0.0, color=LEAF)
    petals(5, center=(0.2, -0.6, 0), spread=(1.6, 0.5), color=(0.65, 0.05, 0.12), seed=3, size=0.5, z=0)

def s_jasmine():
    for i, (x, y, s) in enumerate(((-0.35, -0.1, 1.0), (0.45, 0.15, 0.9), (0.05, 0.55, 0.8))):
        flower((x, y, 0.08), 5, 0.45, 0.26, (0.97, 0.96, 0.93), (0.9, 0.85, 0.4), cup=0.06, tilt=0.15, scale=s, seed=i)
    leaves(3, center=(0, 0.2, 0), spread=(1.6, 0.8), seed=4, size=0.6, z=0, color=LEAF)

def s_blossom():
    for i, (x, y, s) in enumerate(((-0.3, -0.15, 0.8), (0.4, 0.1, 0.75), (0.0, 0.45, 0.7), (0.55, -0.45, 0.55))):
        flower((x, y, 0.08), 5, 0.36, 0.3, (0.98, 0.97, 0.95), (0.95, 0.7, 0.2), cup=0.1, tilt=0.3, scale=s, seed=i + 3)
    leaves(4, center=(0, 0.1, 0), spread=(1.6, 0.9), seed=5, size=0.55, z=0, color=(0.1, 0.28, 0.06))

def s_lily():
    flower((0, 0, 0.1), 6, 0.85, 0.3, (0.96, 0.62, 0.72), (0.6, 0.75, 0.3), cup=0.1, tilt=0.25, seed=7, dark=(0.85, 0.35, 0.5))
    mat = m_principled("stamen", (0.35, 0.6, 0.2), rough=0.5); tip = m_noisy("anther", (0.45, 0.18, 0.05), rough=0.8, bump=0.6, scale=80)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        curve_strand([(0, 0, 0.12), (0.18 * math.cos(a), 0.18 * math.sin(a), 0.42), (0.32 * math.cos(a), 0.32 * math.sin(a), 0.55)], 0.012, mat)
        t = sphere("anth", 0.05, loc=(0.32 * math.cos(a), 0.32 * math.sin(a), 0.56), scale=(1.8, 0.7, 0.7)); set_mat(t, tip)

def s_iris():
    flower((0, 0, 0.15), 3, 0.9, 0.45, (0.4, 0.22, 0.72), (0.95, 0.8, 0.2), cup=0.2, tilt=-0.1, seed=9, dark=(0.25, 0.1, 0.5))
    flower((0, 0, 0.2), 3, 0.65, 0.35, (0.6, 0.45, 0.88), (0.95, 0.8, 0.2), cup=0.3, tilt=1.1, seed=10, rot=(0, 0, 1.05))

def s_geranium():
    for i in range(9):
        a = i * 2.4; r = 0.18 + 0.12 * (i % 3)
        flower((r * math.cos(a), r * math.sin(a), 0.25 + 0.05 * (i % 2)), 5, 0.24, 0.2, (0.92, 0.3, 0.45), (0.6, 0.1, 0.2), cup=0.05, tilt=0.2, scale=1.0, seed=i + 20, rot=(R.uniform(-0.3, 0.3), R.uniform(-0.3, 0.3), 0))
    leaves(4, center=(0, 0, 0), spread=(1.7, 1.2), seed=6, size=0.8, z=0, color=(0.15, 0.38, 0.1))

def s_lavender():
    bud = m_noisy("bud", (0.3, 0.14, 0.62), rough=0.7, bump=0.8, scale=120, color2=(0.16, 0.06, 0.38))
    stem = m_principled("stem", (0.35, 0.5, 0.3), rough=0.6)
    for j, dx in enumerate((-0.35, -0.05, 0.25, 0.5)):
        x0, y0 = dx, -0.4 + j * 0.15
        curve_strand([(x0 - 0.6, y0 - 0.5, 0.03), (x0, y0, 0.05), (x0 + 0.5, y0 + 0.45, 0.06)], 0.018, stem)
        for k in range(34):
            t = k / 33
            bx, by = x0 + 0.05 + t * 0.5, y0 + 0.05 + t * 0.45
            b = sphere("b", 0.055 - 0.02 * t, loc=(bx + R.uniform(-0.05, 0.05), by + R.uniform(-0.05, 0.05), 0.09 + R.uniform(0, 0.07)), scale=(1, 1, 1.5))
            set_mat(b, bud)

def s_oud():
    agarwood(12, center=(0, 0, 0), spread=(1.8, 1.2), seed=5, scale=1.1)
    smoke((0.3, 0.6, 0.2), size=(1.2, 1.0, 2.5), density=2.0, seed=1.3, scale=2.5)

def s_sandalwood():
    log_slice((-0.25, 0.15, 0), r=0.62, h=0.32); log_slice((0.45, 0.35, 0.32), r=0.45, h=0.28, rot=(0, 0, 0.4))
    m = m_fibrous_wood("sandchips", base=(0.42, 0.25, 0.11), streak=(0.62, 0.42, 0.2), resin=(0.3, 0.16, 0.06))
    agarwood(5, center=(0.2, -0.6, 0), spread=(1.4, 0.4), seed=8, scale=0.7, mat=m)

def s_cedar():
    m = m_fibrous_wood("cedar", base=(0.42, 0.15, 0.07), streak=(0.65, 0.3, 0.14), resin=(0.3, 0.1, 0.05))
    wood_block((0, 0.1, 0), (1.4, 0.5, 0.35), m, rot=0.3); wood_block((-0.1, -0.45, 0), (1.0, 0.4, 0.25), m, rot=-0.2)
    needle = m_principled("needle", (0.08, 0.28, 0.1), rough=0.5)
    for k in range(40):
        a = k * 0.5; t = k / 40
        curve_strand([(0.3 + t * 0.9, -0.1 + t * 0.3, 0.4), (0.3 + t * 0.9 + 0.12 * math.cos(a), -0.1 + t * 0.3 + 0.12 * math.sin(a), 0.48)], 0.008, needle)
    curve_strand([(0.25, -0.15, 0.38), (1.25, 0.25, 0.42)], 0.02, m_principled("twig", (0.3, 0.2, 0.1), rough=0.7))

def s_vetiver():
    m = m_noisy("root", (0.55, 0.4, 0.22), rough=0.8, bump=0.4, scale=60, color2=(0.35, 0.24, 0.12))
    for k in range(70):
        y = R.uniform(-0.15, 0.15); z = R.uniform(0.02, 0.25)
        pts = [(-1.0 + R.uniform(-0.1, 0.1), y + R.uniform(-0.2, 0.2), z), (-0.3, y * 1.5 + R.uniform(-0.1, 0.1), z + 0.05), (0.4, y * 2 + R.uniform(-0.15, 0.15), z), (1.0 + R.uniform(-0.2, 0.2), y * 3 + R.uniform(-0.3, 0.3), 0.02)]
        curve_strand(pts, 0.012, m)
    cylinder("tie", 0.2, 0.1, loc=(-0.35, 0, 0.12), rot=(0, math.pi / 2, 0)).data.materials.append(m_principled("jute", (0.6, 0.45, 0.25), rough=0.9))

def s_patchouli():
    leaves(7, center=(0, 0, 0), spread=(1.2, 1.0), seed=11, size=1.1, z=0, color=(0.08, 0.22, 0.06))

def s_moss():
    mm = m_noisy("moss", (0.28, 0.45, 0.1), rough=0.9, bump=1.0, scale=300, color2=(0.12, 0.25, 0.05))
    for i in range(14):
        a = i * 2.1; r = 0.15 + 0.06 * i
        s = sphere("m", R.uniform(0.22, 0.35), loc=(r * math.cos(a) * 0.8, r * math.sin(a) * 0.6, 0.08), scale=(1, 1, 0.55))
        displace(s, 0.06, noise_scale=0.08); set_mat(s, mm)
    pebbles(3, center=(0.6, -0.5, 0), spread=(0.5, 0.3), seed=3, size=0.7, colors=((0.55, 0.53, 0.5),))

def s_wood():
    bark = m_noisy("bark", (0.3, 0.18, 0.1), rough=0.85, bump=1.0, scale=25, color2=(0.15, 0.09, 0.05))
    lg = cylinder("log", 0.42, 1.6, loc=(-0.8, 0.1, 0.42), verts=64, rot=(0, math.pi / 2, 0.2)); lg.location = (-0.05, 0.1, 0.42); set_mat(lg, bark)
    end = cylinder("end", 0.4, 0.02, loc=(0.78, 0.27, 0.42), verts=64, rot=(0, math.pi / 2, 0.2))
    end.location = (0.74, 0.26, 0.42); set_mat(end, m_wood("rings", light=(0.78, 0.58, 0.35), dark=(0.5, 0.32, 0.16), scale=6))
    log_slice((-0.2, -0.65, 0), r=0.32, h=0.14)

def s_saffron():
    bowl = lathe("bowl", [(0, 0), (0.45, 0.0), (0.65, 0.15), (0.72, 0.32), (0.68, 0.33), (0.6, 0.18), (0.4, 0.06), (0, 0.06)], segments=96)
    set_mat(bowl, m_gold("brass", color=(0.9, 0.65, 0.35), rough=0.25))
    saffron(140, center=(0, 0, 0), spread=(0.8, 0.8), seed=4, z=0.1)
    saffron(40, center=(0.7, -0.55, 0), spread=(0.7, 0.4), seed=5, z=0.0)
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.name.startswith("saffron") and o.type == "CURVE":
            o.data.bevel_depth = 0.012

def s_cardamom():
    cardamom(0, center=(0, 0, 0), spread=(0, 0), seed=1)
    mat = m_noisy("card", (0.45, 0.55, 0.25), rough=0.6, bump=0.9, scale=40, color2=(0.3, 0.4, 0.15))
    for i in range(11):
        o = sphere("pod", 0.16, loc=(R.gauss(0, 0.35), R.gauss(0, 0.3), 0.1 + (0.12 if i > 7 else 0)), scale=(1.8, 1, 1))
        o.rotation_euler = (0, R.uniform(-0.2, 0.2), R.uniform(0, math.pi)); set_mat(o, mat)
        tip = sphere("tip", 0.03, loc=o.location + Vector((0.28 * math.cos(o.rotation_euler.z), 0.28 * math.sin(o.rotation_euler.z), 0))); set_mat(tip, m_principled("tipm", (0.3, 0.25, 0.1)))

def s_clove():
    mat = m_noisy("clove", (0.2, 0.07, 0.03), rough=0.6, bump=1.2, scale=90, color2=(0.1, 0.035, 0.015))
    for i in range(26):
        x, y = R.gauss(0, 0.32), R.gauss(0, 0.26); a = R.uniform(0, math.pi * 2)
        root = link(bpy.data.objects.new("cl", None))
        stem = lathe("st", [(0, 0), (0.02, 0), (0.045, 0.32), (0.06, 0.38), (0, 0.4)], segments=24); stem.parent = root; set_mat(stem, mat)
        for k in range(4):
            sep = sphere("sep", 0.045, loc=(0.055 * math.cos(k * math.pi / 2 + .4), 0.055 * math.sin(k * math.pi / 2 + .4), 0.4), scale=(1, 1, 1.4)); sep.parent = root; set_mat(sep, mat)
        head = sphere("h", 0.062, loc=(0, 0, 0.46)); head.parent = root; set_mat(head, mat)
        root.location = (x, y, 0.05 + (0.06 if i > 16 else 0)); root.rotation_euler = (math.pi / 2 + R.uniform(-0.2, 0.2), 0, a)

def s_cinnamon():
    for i in range(5):
        cinnamon((-0.6 + i * 0.05, -0.35 + i * 0.17, (0.2 if i in (3, 4) else 0)), length=1.6, r=0.1, rot_z=math.radians(12 + i * 4))
    star_anise((0.7, -0.45, 0), size=0.38, rot_z=0.4)

def s_pepper():
    black = m_noisy("pep", (0.06, 0.05, 0.04), rough=0.55, bump=1.2, scale=70, color2=(0.02, 0.02, 0.02))
    pink = m_noisy("pink", (0.75, 0.25, 0.3), rough=0.5, bump=0.8, scale=70, color2=(0.55, 0.12, 0.18))
    for i in range(190):
        r = 0.06; x, y = R.gauss(0, 0.34), R.gauss(0, 0.28)
        z = max(0, 0.32 - (x * x + y * y) * 1.4) + r + R.uniform(0, 0.03)
        s = sphere("pc", r, loc=(x, y, z)); displace(s, 0.012, noise_scale=0.03); set_mat(s, pink if i % 5 == 0 else black)

def s_henna():
    bowl = lathe("bowl", [(0, 0), (0.5, 0.0), (0.7, 0.2), (0.75, 0.35), (0.7, 0.36), (0.62, 0.2), (0.45, 0.06), (0, 0.06)], segments=96)
    set_mat(bowl, m_noisy("clay", (0.62, 0.32, 0.18), rough=0.8, bump=0.2, scale=30))
    mound = sphere("powder", 0.6, loc=(0, 0, 0.12), scale=(1, 1, 0.35)); set_mat(mound, m_noisy("henna", (0.35, 0.42, 0.14), rough=0.95, bump=0.6, scale=250, color2=(0.28, 0.34, 0.1)))
    leaves(5, center=(0.3, -0.55, 0), spread=(1.6, 0.5), seed=9, size=0.5, z=0, color=(0.15, 0.38, 0.1))

def s_herbs():
    stem = m_principled("stem", (0.25, 0.3, 0.15), rough=0.7)
    needle = m_petal("needle", (0.2, 0.38, 0.18))
    for j, (x0, y0, a) in enumerate(((-0.8, -0.3, 0.35), (-0.7, 0.1, 0.1), (-0.6, -0.6, 0.6))):
        L_ = 1.6
        curve_strand([(x0, y0, 0.04), (x0 + L_ * 0.5 * math.cos(a), y0 + L_ * 0.5 * math.sin(a), 0.08), (x0 + L_ * math.cos(a), y0 + L_ * math.sin(a), 0.05)], 0.014, stem)
        for k in range(30):
            t = k / 30; px, py = x0 + L_ * t * math.cos(a), y0 + L_ * t * math.sin(a)
            for side in (-1, 1):
                lf = petal_mesh("n", L=0.22 * (1 - t * 0.4), W=0.05, cup=0.01, bend=0.02, nu=6, nv=3)
                lf.location = (px, py, 0.07); lf.rotation_euler = (0.3, 0, a - math.pi / 2 + side * 1.0 + 0.3)
                set_mat(lf, needle)

def s_mint():
    mat = m_petal("mint", (0.2, 0.55, 0.15), dark=(0.1, 0.35, 0.08))
    stem = m_principled("mstem", (0.25, 0.4, 0.15), rough=0.5)
    curve_strand([(0, -0.9, 0.03), (0, -0.2, 0.08), (0.05, 0.5, 0.15)], 0.025, stem)
    for k, (y, s) in enumerate(((-0.55, 1.0), (-0.15, 0.9), (0.2, 0.8), (0.45, 0.6))):
        for side in (-1, 1):
            lf = petal_mesh("ml", L=0.7 * s, W=0.42 * s, cup=0.08, bend=0.05, nu=12, nv=8)
            lf.location = (0, y, 0.1 + k * 0.02); lf.rotation_euler = (0.2, 0, side * 1.25 + (0.3 if side > 0 else -0.3))
            bpy.context.view_layer.objects.active = lf
            set_mat(lf, mat)
    # top tuft
    for a in range(4):
        lf = petal_mesh("mt", L=0.35, W=0.22, cup=0.1, bend=0.05); lf.location = (0.05, 0.52, 0.16); lf.rotation_euler = (0.5, 0, a * 1.57); set_mat(lf, mat)

def s_amber():
    amber_chunks(9, center=(0, 0, 0), spread=(1.4, 1.0), seed=5, size=1.6, z=0)

def s_resin():
    mat = m_glass("frank", tint=(1.0, 0.92, 0.7), rough=0.35, ior=1.54, absorb=(0.95, 0.8, 0.45), density=1.2)
    for i in range(14):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=R.uniform(0.12, 0.22), location=(R.gauss(0, 0.45), R.gauss(0, 0.35), 0.12))
        o = bpy.context.object; o.scale = (1, R.uniform(0.7, 1), R.uniform(0.7, 1.3)); displace(o, 0.05, noise_scale=0.1); set_mat(o, mat); smooth(o)

def s_incense():
    holder = box("holder", (1.7, 0.32, 0.09), loc=(0, 0, 0.045), bevel=0.02, rot=(0, 0, 0.25)); set_mat(holder, m_wood("h", light=(0.45, 0.28, 0.14), dark=(0.25, 0.14, 0.06)))
    import mathutils
    base = mathutils.Vector((-0.55, -0.14, 0.09))
    direction = mathutils.Vector((math.cos(0.25) * math.cos(math.radians(38)), math.sin(0.25) * math.cos(math.radians(38)), math.sin(math.radians(38))))
    tip = base + direction * 1.35
    curve_strand([tuple(base), tuple(base + direction * 0.7), tuple(tip)], 0.022, m_noisy("inc", (0.35, 0.2, 0.1), rough=0.9, bump=0.5, scale=80))
    curve_strand([tuple(base - direction * 0.05), tuple(base + direction * 0.25)], 0.014, m_wood("core", light=(0.6, 0.4, 0.2), dark=(0.4, 0.25, 0.1)))
    ember = sphere("ember", 0.03, loc=tuple(tip)); set_mat(ember, m_emission("ember", (1, 0.35, 0.05), 40))
    point("glow", tuple(tip + mathutils.Vector((0, -0.05, 0.02))), energy=3, color=(1, 0.5, 0.2), radius=0.02)
    wisp = bpy.data.materials.new("wisp"); wisp.use_nodes = True
    wp = wisp.node_tree.nodes["Principled BSDF"]
    wp.inputs["Base Color"].default_value = (0.98, 0.98, 1, 1); wp.inputs["Alpha"].default_value = 0.35
    wp.inputs["Emission Color"].default_value = (1, 1, 1, 1); wp.inputs["Emission Strength"].default_value = 0.4
    for k in range(3):
        pts = [(tip.x + 0.12 * math.sin(t * 2.2 + k * 2) * t, tip.y + 0.05 * k, tip.z + 0.02 + t * 0.55) for t in [i / 6 for i in range(7)]]
        curve_strand(pts, 0.012 + 0.006 * k, wisp, f"wisp{k}")
    area("smokerim", (1.5, 2.5, 1.5), (tip.x, tip.y, tip.z + 0.6), size=(0.6, 2), energy=200, color=(1, 0.95, 0.9))

def s_musk():
    mat = m_noisy("cotton", (0.97, 0.96, 0.95), rough=0.9, bump=0.8, scale=160, sheen=1.0)
    p = mat.node_tree.nodes["Principled BSDF"]; p.inputs["Subsurface Weight"].default_value = 0.5; p.inputs["Subsurface Radius"].default_value = (0.5, 0.5, 0.5)
    for i, (x, y, r) in enumerate(((-0.35, 0, 0.42), (0.35, 0.15, 0.38), (0.0, -0.5, 0.3), (0.55, -0.45, 0.22))):
        s = sphere("cot", r, loc=(x, y, r * 0.8), scale=(1, 1, 0.85)); subsurf(s, 1); displace(s, 0.1, noise_scale=0.1); set_mat(s, mat)

def s_sparkle():
    glass = m_glass("bub", tint=(0.95, 0.98, 1), ior=1.33)
    for i in range(26):
        r = R.uniform(0.04, 0.2)
        s = sphere("bub", r, loc=(R.gauss(0, 0.5), R.gauss(0, 0.35), r + R.uniform(0, 0.8))); set_mat(s, glass)
    point("sp", (0.3, -0.5, 1.2), energy=60, color=(1, 0.85, 0.55), radius=0.05)

def s_vanilla():
    pod = m_noisy("pod", (0.12, 0.07, 0.04), rough=0.35, bump=0.6, scale=50, color2=(0.05, 0.03, 0.02))
    for i in range(4):
        y = -0.35 + i * 0.22
        o = curve_strand([(-1.0, y, 0.05), (-0.3, y + 0.1, 0.06), (0.4, y + 0.05 - i * 0.05, 0.06), (1.0, y - 0.1, 0.04)], 0.055, pod, "pod")
        o.scale = (1, 1, 0.6)
    flower((0.55, -0.5, 0.12), 5, 0.35, 0.18, (0.95, 0.9, 0.65), (0.95, 0.75, 0.2), cup=0.1, tilt=0.5, seed=14)

def s_tonka():
    mat = m_noisy("tonka", (0.15, 0.08, 0.04), rough=0.6, bump=1.5, scale=35, color2=(0.06, 0.03, 0.02))
    for i in range(16):
        o = sphere("bean", 0.12, loc=(R.gauss(0, 0.38), R.gauss(0, 0.3), 0.08 + (0.1 if i > 10 else 0)), scale=(2.2, 0.85, 0.75))
        o.rotation_euler = (0, R.uniform(-0.2, 0.2), R.uniform(0, math.pi)); displace(o, 0.03, noise_scale=0.04); set_mat(o, mat)

def s_honey():
    wax = m_noisy("wax", (0.85, 0.55, 0.12), rough=0.35, bump=0.2, scale=60)
    honey = m_glass("honey", tint=(1, 0.75, 0.3), rough=0.05, ior=1.5, absorb=(0.95, 0.6, 0.1), density=0.55)
    for q in range(-2, 3):
        for r_ in range(-2, 3):
            x = 0.32 * (q + r_ * 0.5); y = 0.277 * r_
            if x * x + y * y > 0.75:
                continue
            cell = cylinder("cell", 0.18, 0.35, loc=(x, y, 0), verts=6); set_mat(cell, wax)
            fill = cylinder("fill", 0.15, 0.34, loc=(x, y, 0.02), verts=6); set_mat(fill, honey)
    drip = sphere("drop", 0.12, loc=(0.55, -0.65, 0.1), scale=(1, 1, 0.6)); set_mat(drip, honey)

def s_leaf():
    mat = m_petal("bigleaf", (0.18, 0.48, 0.12), dark=(0.08, 0.28, 0.05))
    for i, (x, y, a, L_) in enumerate(((-0.25, -0.35, 0.5, 1.7), (0.3, -0.4, -0.4, 1.5), (0.0, -0.5, 0.05, 1.9))):
        lf = petal_mesh(f"lf{i}", L=L_, W=0.85, cup=0.12, bend=0.12, nu=16, nv=10)
        lf.location = (x, y, 0.02 + i * 0.03); lf.rotation_euler = (0.05, 0, a); set_mat(lf, mat)
        curve_strand([(x, y, 0.05 + i * 0.03), (x - L_ * 0.5 * math.sin(a), y + L_ * 0.5 * math.cos(a), 0.1 + i * 0.03), (x - L_ * 0.95 * math.sin(a), y + L_ * 0.95 * math.cos(a), 0.12 + i * 0.03)], 0.012, m_principled("vein", (0.35, 0.55, 0.2), rough=0.5))

def s_rain():
    lf = petal_mesh("bigleaf", L=2.2, W=1.3, cup=0.15, bend=0.1, nu=16, nv=10); lf.location = (0, -1.0, 0.02); lf.rotation_euler = (0, 0, 0.2)
    set_mat(lf, m_petal("lf", (0.12, 0.4, 0.1), dark=(0.06, 0.22, 0.05)))
    water_m = m_glass("drop", tint=(0.98, 1, 1), ior=1.33)
    for i in range(14):
        r = R.uniform(0.04, 0.13)
        d = sphere("d", r, loc=(R.gauss(0, 0.35), R.gauss(0, 0.4), 0.18 + r * 0.45), scale=(1, 1, 0.55)); set_mat(d, water_m)

def s_water():
    plane("pool", (8, 8), loc=(0, 0, 0.005), mat=m_principled("pool", srgb("#8FD0E8"), rough=0.25, coat=0.8))
    d = sphere("drop", 0.34, loc=(0, -0.1, 0.2), scale=(1, 1, 0.62)); set_mat(d, m_glass("dr", tint=(0.92, 0.98, 1), ior=1.33))
    for i, (x, y, r) in enumerate(((0.55, -0.4, 0.07), (-0.5, -0.3, 0.05), (0.3, 0.4, 0.06))):
        s_ = sphere(f"sd{i}", r, loc=(x, y, 0.005 + r * 0.5), scale=(1, 1, 0.6)); set_mat(s_, m_glass("sdm", tint=(0.95, 1, 1), ior=1.33))

def s_lychee():
    skin = m_lychee()
    for x, y in ((-0.35, 0.3), (0.35, 0.4)):
        s = sphere("ly", 0.42, loc=(x, y, 0.42), scale=(1, 1, 1.05)); set_mat(s, skin)
    flesh = m_principled("flesh", (0.95, 0.94, 0.9), rough=0.15, sss=0.9, coat=0.6)
    flesh.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1, 1, 0.9)
    f = sphere("fl", 0.36, loc=(0.05, -0.45, 0.36), scale=(1, 1, 1.1)); set_mat(f, flesh)

def s_berries():
    rasp = m_principled("rasp", (0.7, 0.04, 0.12), rough=0.3, sss=0.5, coat=0.5)
    blue = m_noisy("blue", (0.12, 0.12, 0.3), rough=0.5, bump=0.1, scale=40, color2=(0.25, 0.25, 0.45))
    for bx, by in ((-0.35, 0.05), (0.2, -0.3), (0.1, 0.35)):
        for k in range(60):
            phi = math.acos(1 - 2 * (k + 0.5) / 60); th = math.pi * (1 + 5 ** 0.5) * k
            x, y, z = math.sin(phi) * math.cos(th), math.sin(phi) * math.sin(th), math.cos(phi)
            if z < -0.5:
                continue
            d = sphere("dr", 0.07, loc=(bx + 0.22 * x, by + 0.22 * y, 0.25 + 0.28 * z)); set_mat(d, rasp)
    for x, y in ((0.6, 0.2), (0.65, -0.25), (-0.5, -0.5)):
        s = sphere("bb", 0.16, loc=(x, y, 0.16)); set_mat(s, blue)

def s_earth():
    prof = [(0, 0), (0.3, 0), (0.55, 0.15), (0.68, 0.45), (0.62, 0.78), (0.38, 0.95), (0.34, 1.05), (0.4, 1.12), (0.36, 1.15), (0.3, 1.08), (0, 1.08)]
    pot = lathe("pot", [(r * 0.62, z * 0.62) for r, z in prof], segments=96)
    pot.location = (-0.15, 0.25, 0)
    set_mat(pot, m_noisy("terracotta", (0.68, 0.32, 0.16), rough=0.75, bump=0.25, scale=25, color2=(0.55, 0.24, 0.12)))
    soil = sphere("soil", 0.5, loc=(0.6, -0.55, 0.05), scale=(1, 0.8, 0.3)); displace(soil, 0.06, noise_scale=0.05)
    set_mat(soil, m_noisy("soil", (0.35, 0.2, 0.1), rough=0.95, bump=1.0, scale=150, color2=(0.2, 0.12, 0.06)))
    leaves(2, center=(0.55, 0.1, 0), spread=(0.6, 0.4), seed=3, size=0.5, z=0, color=(0.15, 0.38, 0.1))

def leather_piece(color, color2, rough, stitch):
    o = plane("hide", (1.8, 1.3), loc=(0, 0, 0.12), subdiv=20, rot=(0.15, 0, 0.3))
    sm = o.modifiers.new("sol", "SOLIDIFY"); sm.thickness = 0.04
    tex = bpy.data.textures.new("fold", "CLOUDS"); tex.noise_scale = 1.2
    d = o.modifiers.new("d", "DISPLACE"); d.texture = tex; d.strength = 0.25
    subsurf(o, 2); smooth(o)
    set_mat(o, m_noisy("leather", color, rough=rough, bump=0.7, scale=90, color2=color2, sheen=0.3 if rough > 0.6 else 0))
    curve_strand([(-0.75, -0.45, 0.22), (0, -0.6, 0.25), (0.75, -0.4, 0.2)], 0.01, m_principled("thread", stitch, rough=0.6))

def s_leather():
    leather_piece((0.28, 0.12, 0.05), (0.15, 0.06, 0.02), 0.4, (0.85, 0.7, 0.45))

def s_suede():
    leather_piece((0.62, 0.42, 0.25), (0.5, 0.32, 0.18), 0.95, (0.95, 0.9, 0.8))

def s_powder():
    pw = m_noisy("powder", (0.95, 0.78, 0.8), rough=0.95, bump=0.2, scale=300, color2=(0.9, 0.7, 0.74))
    mound = sphere("mound", 0.7, loc=(0.2, 0, 0.0), scale=(1, 0.8, 0.35)); displace(mound, 0.04, noise_scale=0.1); set_mat(mound, pw)
    puff = sphere("puff", 0.45, loc=(-0.45, -0.3, 0.18), scale=(1, 1, 0.4)); subsurf(puff, 1)
    set_mat(puff, m_noisy("puff", (0.98, 0.9, 0.92), rough=1.0, bump=0.6, scale=400, sheen=1.0))
    rib = box("rib", (0.1, 0.5, 0.06), loc=(-0.45, -0.3, 0.36)); set_mat(rib, m_principled("satin", (0.85, 0.65, 0.3), rough=0.3, metal=0.5))

SCENES = {k[2:]: v for k, v in globals().items() if k.startswith("s_") and callable(v)}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("key"); ap.add_argument("out"); ap.add_argument("--size", type=int, default=480); ap.add_argument("--samples", type=int, default=32)
    a = ap.parse_args(sys.argv[1:])
    reset()
    setup(a.size, a.size, samples=a.samples, out=a.out, look="AgX - Punchy", exposure=-0.25, world=(0.5, 0.47, 0.43), world_strength=0.25)
    studio()
    SCENES[a.key]()
    shoot()
    render()
