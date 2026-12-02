import bpy, math
from lib import *

def _parent(objs, name, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    root = link(bpy.data.objects.new(name, None))
    for o in objs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    root.scale = (scale, scale, scale)
    return root

def _clip_profile(profile, inset, base, fill):
    """Inner liquid profile: inset radially, from `base` up to `fill` height."""
    pts = [(0.0, base)]
    prev = None
    for r, z in profile:
        ri = max(r - inset, 0.0)
        if z <= base:
            prev = (ri, z); continue
        if prev and prev[1] < base < z:
            t = (base - prev[1]) / (z - prev[1]); pts.append((prev[0] + (ri - prev[0]) * t, base))
        if z >= fill:
            if prev and prev[1] < fill:
                t = (fill - prev[1]) / (z - prev[1]); pts.append((prev[0] + (ri - prev[0]) * t, fill))
            break
        if ri > 0:
            pts.append((ri, z))
        prev = (ri, z)
    pts.append((0.0, fill))
    return pts

def solidify(o, t):
    m = o.modifiers.new("solid", "SOLIDIFY"); m.thickness = t; m.offset = -1; m.use_even_offset = True
    return o

# ---- liquid & glass materials are created per bottle
def materials(liquid_hex, glass_tint=(0.98, 0.99, 1.0), liquid_density=0.7):
    c = srgb(liquid_hex)
    glass = m_glass("glass", tint=glass_tint, rough=0.0, ior=1.5)
    liquid = m_glass("liquid", tint=tuple(min(1, x * 1.6 + 0.25) for x in c), ior=1.36, absorb=c, density=liquid_density)
    return glass, liquid

CAPS = {}

def cap(kind, z, mat, scale=1.0, seg=96):
    s = scale
    if kind == "tall":
        o = cylinder("cap", 0.30 * s, 0.78 * s, loc=(0, 0, z), bevel=0.03)
    elif kind == "cube":
        o = box("cap", (0.62 * s, 0.62 * s, 0.62 * s), loc=(0, 0, z + 0.31 * s), bevel=0.04)
    elif kind == "disc":
        o = cylinder("cap", 0.46 * s, 0.36 * s, loc=(0, 0, z), bevel=0.05)
    elif kind == "ball":
        o = sphere("cap", 0.32 * s, loc=(0, 0, z + 0.3 * s))
    elif kind == "dauber":
        prof = [(0, 0), (0.16, 0), (0.17, 0.05), (0.15, 0.2), (0.12, 0.4), (0.09, 0.62), (0.06, 0.8), (0.035, 0.95), (0.02, 1.02), (0, 1.06)]
        o = lathe("cap", [(r * s * 1.5, z + h * s * 1.05) for r, h in prof], segments=seg)
        # little sphere on top
        b = sphere("finial", 0.05 * s, loc=(0, 0, z + 1.1 * s))
        set_mat(b, mat)
        set_mat(o, mat)
        return [o, b]
    elif kind == "faceted":
        prof = [(0, 0), (0.3, 0), (0.36, 0.12), (0.36, 0.36), (0.26, 0.56), (0, 0.62)]
        o = lathe("cap", [(r * s, z + h * s) for r, h in prof], segments=8)
        for p in o.data.polygons:
            p.use_smooth = False
    else:
        raise ValueError(kind)
    set_mat(o, mat)
    return [o]

def label_plate(width, height, loc, plate_mat, ink_mat, text_body, sub=None, depth=0.012):
    parts = []
    plate = box("plate", (width, depth, height), loc=loc, bevel=0.006, segments=2)
    set_mat(plate, plate_mat); parts.append(plate)
    y = loc[1] - depth / 2 - 0.0015
    size = min(height * 0.34, width * 1.45 / max(len(text_body), 1))  # always fit inside the plate
    t = text(text_body, size, (loc[0], y, loc[2] + (height * 0.12 if sub else 0)), ink_mat, extrude=0.0015, spacing=1.15)
    parts.append(t)
    if sub:
        t2 = text(sub, min(height * 0.15, width * 1.3 / max(len(sub), 1)), (loc[0], y, loc[2] - height * 0.25), ink_mat, extrude=0.0012, spacing=1.3)
        parts.append(t2)
    return parts

def bottle(kind, liquid_hex, cap_kind="tall", cap_mat=None, label=None, sub="ATTAR & FRAGRANCE",
           loc=(0, 0, 0), rot_z=0.0, scale=1.0, fill=0.78, plate_mat=None, ink_mat=None, name="bottle",
           glass_tint=(0.98, 0.99, 1.0), density=0.7):
    glass, liquid = materials(liquid_hex, glass_tint, density)
    cap_mat = cap_mat or m_gold()
    plate_mat = plate_mat or m_gold("plate_gold", rough=0.22)
    ink_mat = ink_mat or m_principled("ink", (0.015, 0.02, 0.018), rough=0.35)
    parts = []
    t = 0.06  # glass wall
    if kind in ("block", "slim"):
        w, d, h = (1.34, 0.72, 1.55) if kind == "block" else (0.95, 0.62, 1.9)
        body = box("body", (w, d, h), loc=(0, 0, h / 2), bevel=0.14 if kind == "block" else 0.1, segments=6)
        solidify(body, t); set_mat(body, glass); parts.append(body)
        base = box("base", (w - 2 * t - 0.01, d - 2 * t - 0.01, 0.2), loc=(0, 0, t + 0.1), bevel=0.05)
        set_mat(base, glass); parts.append(base)
        liq_h = (h - 2 * t - 0.2) * fill
        liq = box("liquid", (w - 2 * t + 0.004, d - 2 * t + 0.004, liq_h), loc=(0, 0, t + 0.2 + liq_h / 2), bevel=0.08, segments=4)
        set_mat(liq, liquid); parts.append(liq)
        neck_z = h
        neck = cylinder("neck", 0.17, 0.12, loc=(0, 0, neck_z)); set_mat(neck, glass); parts.append(neck)
        collar = cylinder("collar", 0.22, 0.08, loc=(0, 0, neck_z + 0.02), bevel=0.01); set_mat(collar, cap_mat); parts.append(collar)
        parts += cap(cap_kind, neck_z + 0.1, cap_mat, scale=1.0 if kind == "block" else 0.85)
        if label:
            parts += label_plate(w * 0.56, h * 0.24, (0, -d / 2 - 0.004, h * 0.46), plate_mat, ink_mat, label, sub)
    elif kind in ("round", "flask", "attar", "hex"):
        if kind == "round":
            prof = [(0, 0), (0.62, 0), (0.7, 0.06), (0.72, 0.2), (0.72, 1.45), (0.66, 1.58), (0.3, 1.64), (0.17, 1.66), (0.17, 1.76), (0, 1.76)]
            seg = 128
        elif kind == "flask":
            prof = [(0, 0)] + [(0.82 * math.sin(a), 0.82 - 0.82 * math.cos(a)) for a in [math.pi * i / 24 for i in range(1, 20)]] + [(0.2, 1.56), (0.15, 1.64), (0.15, 1.76), (0, 1.76)]
            seg = 128
        elif kind == "attar":
            prof = [(0, 0), (0.5, 0), (0.62, 0.12), (0.74, 0.42), (0.78, 0.7), (0.72, 1.0), (0.55, 1.22), (0.3, 1.38), (0.16, 1.46), (0.15, 1.62), (0, 1.62)]
            seg = 8
        else:  # hex
            prof = [(0, 0), (0.66, 0), (0.7, 0.05), (0.7, 1.5), (0.6, 1.62), (0.18, 1.66), (0.16, 1.78), (0, 1.78)]
            seg = 6
        body = lathe("body", prof, segments=seg)
        if seg <= 8:
            for p in body.data.polygons:
                p.use_smooth = False
            autosmooth(body, 25)
        solidify(body, t if kind != "attar" else 0.07); set_mat(body, glass); parts.append(body)
        top = max(z for r, z in prof)
        base_t = (t if kind != "attar" else 0.07) + 0.004
        liq_prof = _clip_profile(prof, (t if kind != "attar" else 0.07) - 0.004, base_t, base_t + (top * 0.72 - base_t) * fill)
        liq = lathe("liquid", liq_prof, segments=seg if seg > 8 else seg)
        if seg <= 8:
            for p in liq.data.polygons:
                p.use_smooth = False
        set_mat(liq, liquid); parts.append(liq)
        neck_r = [r for r, z in prof if r > 0][-1]
        collar = cylinder("collar", neck_r + 0.05, 0.1, loc=(0, 0, top - 0.1), bevel=0.01, verts=seg if seg > 8 else 64)
        set_mat(collar, cap_mat); parts.append(collar)
        parts += cap(cap_kind, top, cap_mat, scale={"attar": 0.95, "flask": 0.9}.get(kind, 1.0))
        if label:
            front = -([r for r, z in prof if 0.5 < z < 1.0] or [0.7])[0]
            if kind == "hex":
                front = -0.7 * math.cos(math.pi / 6)
            elif kind == "attar":
                front = -0.78 * math.cos(math.pi / 8)
            elif kind == "flask":
                front = -0.82
            lw, lh = (0.72, 0.3) if kind != "flask" else (0.6, 0.26)
            lz = 0.72 if kind != "flask" else 0.8
            parts += label_plate(lw, lh, (0, front - 0.012, lz), plate_mat, ink_mat, label, sub)
    else:
        raise ValueError(kind)
    return _parent(parts, name, loc, rot_z, scale)
