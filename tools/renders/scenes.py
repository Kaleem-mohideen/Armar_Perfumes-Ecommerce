import sys, math, random, argparse
sys.path.insert(0, __import__("os").path.dirname(__file__))
from lib import *
from props import *
from bottles import bottle

GOLD = lambda: m_gold("gold", color=(0.98, 0.76, 0.46), rough=0.14)

def framing(variant, subject=(0, 0, 1.2), dist=13.0, height=2.2, lens=55, fstop=None, desk_shift=-0.2, mob_lens=None, mob_dist=None, mob_shift_y=0.0, focus=None):
    if variant == "mobile":
        d = mob_dist or dist * 1.05
        return camera((subject[0], -d, height), subject, lens=mob_lens or lens, fstop=fstop, shift_y=mob_shift_y, focus=focus)
    return camera((subject[0], -dist, height), subject, lens=lens, fstop=fstop, shift_x=desk_shift, focus=focus)

def hero_oud(variant):
    sweep(srgb("#0d231e"), rough=0.5, width=70, depth=30, height=40, radius=4, y_back=7)
    floor_mat = m_marble("dark_marble", base=(0.01, 0.022, 0.018), vein=(0.16, 0.12, 0.07), scale=0.22, rough=0.18, vein_width=0.012)
    plane("floor", (40, 24), loc=(0, 0, 0.001), mat=floor_mat)
    pm = m_marble("plinth_marble", base=(0.018, 0.045, 0.036), vein=(0.32, 0.25, 0.15), scale=0.3, rough=0.1, vein_width=0.01)
    plinth("cyl", (0.4, 0.6, 0), (1.25, 1.1), pm)
    plinth("cyl", (-1.9, -0.3, 0), (0.95, 0.55), pm)
    plinth("cyl", (2.7, -0.6, 0), (0.8, 0.3), pm)
    bottle("block", "#A86420", cap_kind="tall", cap_mat=GOLD(), label="ROYAL OUD", loc=(0.4, 0.6, 1.1), rot_z=math.radians(-12), scale=1.0)
    bottle("attar", "#B9742A", cap_kind="dauber", cap_mat=GOLD(), label="OUD AL LAYL", loc=(-1.9, -0.3, 0.55), rot_z=math.radians(10), scale=0.82)
    bottle("hex", "#5A2A12", cap_kind="faceted", cap_mat=GOLD(), label="AMBER NOIR", loc=(2.7, -0.6, 0.3), rot_z=math.radians(-20), scale=0.72)
    agarwood(9, center=(-0.2, -1.4, 0), spread=(4.5, 1.2), seed=4, scale=0.8)
    agarwood(4, center=(0.6, 0.1, 1.1), spread=(1.5, 0.6), seed=8, scale=0.45)
    smoke((0.3, 1.9, 1.4), size=(4.5, 2.0, 6.5), density=3.0, seed=1.7, scale=1.8)
    key = area("key", (-6, -5, 10), (0, 0, 1.5), size=(5, 5), energy=900, color=(1, 0.93, 0.85)); key.visible_glossy = False
    area("rimL", (-4.5, 3.5, 7.5), (0, 0.5, 2.0), size=(0.6, 5), energy=1100, color=(1, 0.78, 0.45))
    area("rimR", (5.5, 3.5, 7.5), (0, 0.5, 2.0), size=(0.6, 5), energy=1100, color=(1, 0.78, 0.45))
    area("top", (0, 0, 9), (0, 0, 0), size=(4, 3), energy=350, color=(1, 0.9, 0.75))
    spot("glow", (0.3, 2.5, 9), (0.3, 6.5, 3), energy=5000, size_deg=55, blend=1.0, color=(1, 0.72, 0.4))
    spot("smokelight", (3, 5, 2), (0.3, 1.6, 3.5), energy=1500, size_deg=40, blend=0.9, color=(1, 0.8, 0.55))
    framing(variant, subject=(0.3, 0, 1.7), dist=14, height=2.8, lens=46, fstop=5.6, desk_shift=-0.3, mob_lens=50, mob_dist=12.5, mob_shift_y=-0.14, focus=12.8)

def hero_rose(variant):
    sweep(srgb("#D9AFA8"), rough=0.6, width=60, depth=30, height=20, radius=4, y_back=6)
    silk((22, 12), loc=(0, -1, -0.1), color=srgb("#EBC9C0"), amp=0.4)
    bottle("round", "#EE8FA6", cap_kind="disc", cap_mat=GOLD(), label="TAIFI ROSE", loc=(0.5, 0.3, 0.12), rot_z=math.radians(-14), scale=1.15, density=0.35)
    bottle("attar", "#F0A7B5", cap_kind="dauber", cap_mat=GOLD(), label="MOGRA", loc=(2.5, 1.2, 0.1), rot_z=math.radians(18), scale=0.78, density=0.4)
    rose((-1.3, -0.9, 0.38), size=1.1, color=(0.62, 0.04, 0.1), seed=1, rot=(math.radians(70), 0, math.radians(30)))
    rose((3.3, -0.6, 0.3), size=0.8, color=(0.75, 0.18, 0.25), seed=2, rot=(math.radians(80), 0, math.radians(-40)))
    petals(22, center=(0.8, -1.4, 0), spread=(7, 2.4), color=(0.66, 0.06, 0.12), seed=11, size=0.9, z=0.25)
    area("window", (-8, -3, 7), (0, 0, 1), size=(6, 6), energy=2600, color=(1, 0.9, 0.8))
    area("fill", (6, -8, 4), (0, 0, 1), size=(6, 4), energy=500, color=(1, 0.95, 0.95))
    area("rimR", (5, 3.5, 4), (0.5, 0.3, 1.5), size=(0.6, 5), energy=700, color=(1, 0.85, 0.75))
    area("rimL", (-4, 3.5, 4), (0.5, 0.3, 1.5), size=(0.6, 5), energy=500, color=(1, 0.85, 0.75))
    spot("glow", (0.5, 1.5, 8), (0.5, 6, 3), energy=3000, size_deg=60, blend=1.0, color=(1, 0.85, 0.8))
    framing(variant, subject=(0.6, 0, 1.2), dist=13, height=3.4, lens=50, fstop=4.0, desk_shift=-0.2, mob_lens=50, mob_dist=12.5, mob_shift_y=-0.14, focus=12.6)

def hero_showroom(variant):
    wall_mat = m_noisy("plaster", srgb("#123B32"), rough=0.8, bump=0.15, scale=8, color2=srgb("#0E3029"))
    niche_mat = m_noisy("niche", srgb("#1A4A3F"), rough=0.7, bump=0.1, scale=6, color2=srgb("#143E35"))
    gold = GOLD()
    arch_wall(n=3, spacing=3.4, width=2.2, height=4.6, depth=1.2, wall_mat=wall_mat, niche_mat=niche_mat, trim_mat=gold, y=3.0, wall_w=40, wall_h=14)
    floor = m_marble("floor_marble", base=(0.72, 0.66, 0.58), vein=(0.42, 0.36, 0.3), scale=0.25, rough=0.06, vein_width=0.01)
    plane("floor", (40, 30), loc=(0, -6, 0), mat=floor)
    pm = m_marble("ped", base=(0.85, 0.8, 0.72), vein=(0.5, 0.42, 0.32), scale=0.8, rough=0.1, vein_width=0.012)
    specs = [("attar", "#B9742A", "dauber", "SHAMAMA"), ("block", "#A86420", "tall", "ROYAL OUD"), ("round", "#E88AA0", "disc", "TAIFI ROSE")]
    for i, (k, c, cp, lb) in enumerate(specs):
        x = (i - 1) * 3.4
        plinth("cyl", (x, 2.9, 0), (0.7, 1.2), pm)
        bottle(k, c, cap_kind=cp, cap_mat=gold, label=lb, loc=(x, 2.9, 1.2), rot_z=math.radians(-8 + 8 * i), scale=0.85)
        spot(f"niche{i}", (x, 2.6, 5.4), (x, 3.0, 1.5), energy=900, size_deg=38, blend=0.8, color=(1, 0.78, 0.48), radius=0.05)
        area(f"glow{i}", (x, 3.5, 2.4), (x, 4.0, 2.4), size=(1.6, 3.6), energy=160, color=(1, 0.72, 0.4))
    # counter in the foreground with a tray
    counter_mat = m_marble("counter", base=(0.02, 0.05, 0.04), vein=(0.32, 0.26, 0.16), scale=0.22, rough=0.08, vein_width=0.01)
    box("counter", (5.0, 1.6, 1.3), loc=(-5.8, -2.4, 0.65), bevel=0.02).data.materials.append(counter_mat)
    bottle("hex", "#C9D8A8", cap_kind="faceted", cap_mat=gold, label="MITTI", loc=(-5.0, -2.3, 1.3), rot_z=math.radians(25), scale=0.6)
    bottle("flask", "#8D3B22", cap_kind="ball", cap_mat=gold, label="HINA", loc=(-6.4, -2.1, 1.3), rot_z=math.radians(-15), scale=0.55)
    area("ambient", (0, -10, 8), (0, 2, 2), size=(16, 6), energy=2200, color=(1, 0.92, 0.82))
    area("ceiling", (0, -2, 9), (0, -2, 0), size=(14, 8), energy=900, color=(1, 0.9, 0.78))
    point("pend1", (-3.5, -1, 6.5), energy=120, color=(1, 0.7, 0.4), radius=0.3)
    point("pend2", (3.5, -1, 6.5), energy=120, color=(1, 0.7, 0.4), radius=0.3)
    framing(variant, subject=(0, 2.5, 2.3), dist=13, height=2.6, lens=32, fstop=5.6, desk_shift=-0.2, mob_lens=30, mob_dist=10, mob_shift_y=-0.1, focus=12.5)


# --------------------------------------------------------------------------- themes
THEMES = {
    "oud": dict(bg="#0E2520", floor="dark_marble", accent=(1, 0.76, 0.45), world=(0.004, 0.008, 0.007)),
    "floral": dict(bg="#E6C3BB", floor="blush", accent=(1, 0.86, 0.8), world=(0.05, 0.035, 0.035)),
    "heritage": dict(bg="#C9A07A", floor="travertine", accent=(1, 0.8, 0.55), world=(0.03, 0.02, 0.012)),
    "fresh": dict(bg="#B7C2AF", floor="stone", accent=(0.95, 1, 0.95), world=(0.03, 0.035, 0.03)),
    "gift": dict(bg="#3E1119", floor="velvet", accent=(1, 0.75, 0.55), world=(0.01, 0.003, 0.004)),
}

def theme_set(theme, floor_z=0.0, plinth_box=True):
    th = THEMES[theme]
    sweep(srgb(th["bg"]), rough=0.55, width=40, depth=20, height=16, radius=3, y_back=4.5)
    if th["floor"] == "dark_marble":
        fm = m_marble("fm", base=(0.015, 0.035, 0.028), vein=(0.22, 0.17, 0.1), scale=0.25, rough=0.08, vein_width=0.008)
    elif th["floor"] == "travertine":
        fm = m_noisy("trav", srgb("#E3CFB2"), rough=0.45, bump=0.3, scale=12, color2=srgb("#CDB08C"))
    elif th["floor"] == "stone":
        fm = m_noisy("stone", srgb("#D9DDD4"), rough=0.5, bump=0.2, scale=14, color2=srgb("#C4CABE"))
    elif th["floor"] == "velvet":
        fm = m_noisy("velvet", srgb("#5A1824"), rough=0.9, bump=0.1, scale=120, color2=srgb("#3E0F18"), sheen=1.0)
    else:
        fm = m_marble("blush", base=(0.93, 0.78, 0.74), vein=(0.78, 0.58, 0.55), scale=0.5, rough=0.12, vein_width=0.012)
    if plinth_box:
        plinth("box", (0, 0.6, floor_z), (6.5, 3.6, 0.45), fm)
        return 0.45
    plane("floor", (30, 20), loc=(0, 0, floor_z), mat=fm)
    return floor_z

def studio_lights(theme, key_energy=900):
    acc = THEMES[theme]["accent"]
    k = area("key", (-4.5, -6.5, 6.5), (0, 0, 1.5), size=(4, 4), energy=key_energy, color=(1, 0.96, 0.92))
    area("fill", (5, -6, 3), (0, 0, 1.4), size=(4, 5), energy=key_energy * 0.3)
    area("rimL", (-3.2, 2.2, 3.2), (0, 0.4, 1.6), size=(0.5, 4.5), energy=650, color=acc)
    area("rimR", (3.2, 2.2, 3.2), (0, 0.4, 1.6), size=(0.5, 4.5), energy=650, color=acc)
    area("top", (0, 0.5, 7), (0, 0.5, 0), size=(3, 2), energy=300)
    spot("halo", (0, 0.5, 7), (0, 4.5, 2.6), energy=2200, size_deg=45, blend=1.0, color=acc)

def theme_props(theme, z, seed=1, scale=1.0):
    if theme == "oud":
        agarwood(6, center=(0.2, -0.9, z), spread=(3.2, 1.0), seed=seed, scale=0.6 * scale)
    elif theme == "floral":
        petals(12, center=(0, -0.9, z), spread=(3.8, 1.4), color=(0.72, 0.1, 0.18), seed=seed, size=0.75 * scale, z=z)
    elif theme == "heritage":
        saffron(40, center=(-0.9, -0.9, z), spread=(1.2, 0.7), seed=seed, z=z)
        cardamom(7, center=(1.1, -1.0, z), spread=(1.2, 0.6), seed=seed, z=z)
    elif theme == "fresh":
        pebbles(6, center=(0.2, -0.9, z), spread=(3.5, 1.0), seed=seed, size=0.8 * scale, colors=((0.75, 0.76, 0.72), (0.55, 0.57, 0.52), (0.88, 0.87, 0.83)), z=z)
        leaves(3, center=(-1.2, -0.6, z), spread=(1.2, 0.8), seed=seed, size=0.8 * scale, z=z, color=(0.12, 0.3, 0.12))
    elif theme == "gift":
        petals(6, center=(0, -1.0, z), spread=(3.5, 1.0), color=(0.75, 0.55, 0.25), seed=seed, size=0.6, z=z)

def product_shot(variant, kind, liquid, cap_kind, label, theme, density=0.6, sub="ATTAR & FRAGRANCE"):
    z = theme_set(theme)
    gold = GOLD() if theme != "fresh" else m_gold("silver_gold", color=(0.95, 0.86, 0.7), rough=0.18)
    rz = math.radians(-10) if variant == "main" else math.radians(28)
    bottle(kind, liquid, cap_kind=cap_kind, cap_mat=gold, label=label, sub=sub, loc=(0, 0.4, z), rot_z=rz, density=density)
    theme_props(theme, z, seed=len(label))
    studio_lights(theme)
    if variant == "main":
        camera((0, -10.5, z + 1.7), (0, 0.4, z + 1.2), lens=88, fstop=8, focus=10.9)
    else:
        camera((1.4, -6.4, z + 1.5), (0, 0.4, z + 1.3), lens=85, fstop=2.8, focus=6.6)

def gift_shot(variant):
    z = theme_set("gift")
    gold = GOLD()
    ribbon = m_principled("ribbon", srgb("#C9A15A"), rough=0.25, metal=0.7, sheen=0.5)
    velvet_box = m_noisy("boxv", srgb("#0E4A3A"), rough=0.55, bump=0.04, scale=220, color2=srgb("#0A3329"), sheen=0.9)
    satin = m_noisy("satin", srgb("#EFE2CB"), rough=0.3, bump=0.03, scale=60, sheen=0.8)
    gift_box((2.9, 1.4, 0.45), loc=(-0.4, 0.7, z), box_mat=velvet_box, ribbon_mat=ribbon, lid=False, ribbon=False)
    box("insert", (2.75, 1.25, 0.02), loc=(-0.4, 0.7, z + 0.36)).data.materials.append(satin)
    # lid leaning against the backdrop behind the box
    lid = box("lid", (3.0, 0.14, 1.5), loc=(-0.4, 1.75, z + 0.74), bevel=0.02, rot=(math.radians(-12), 0, 0)); set_mat(lid, velvet_box)
    box("lidband", (3.02, 0.16, 0.14), loc=(-0.4, 1.74, z + 0.74), rot=(math.radians(-12), 0, 0)).data.materials.append(ribbon)
    colors = ["#A86420", "#EE8FA6", "#B9742A", "#5A2A12", "#C9D8A8", "#D7B46A"]
    for i, c in enumerate(colors):
        vial((-1.45 + i * 0.42, 0.7, z + 0.06), c, gold, h=0.95)
    bottle("attar", "#B9742A", cap_kind="dauber", cap_mat=gold, label="COFFRET", loc=(1.9, 0.6, z), rot_z=math.radians(-12), scale=0.72)
    petals(7, center=(0.2, -0.5, z), spread=(3.4, 0.6), color=(0.78, 0.6, 0.3), seed=4, size=0.55, z=z)
    studio_lights("gift", key_energy=1400)
    if variant == "main":
        camera((0, -7.6, z + 2.4), (0, 0.5, z + 0.55), lens=60, fstop=8, focus=8.3)
    else:
        camera((-1.4, -4.8, z + 1.7), (-0.7, 0.7, z + 0.55), lens=75, fstop=2.8, focus=5.3)

def group_shot(theme):
    specs = {
        "oud": [("block", "#A86420", "tall", "ROYAL OUD"), ("attar", "#7A3A15", "dauber", "OUD AL LAYL"), ("hex", "#4E2410", "faceted", "AMBER NOIR")],
        "floral": [("round", "#EE8FA6", "disc", "TAIFI ROSE"), ("attar", "#F3C9A8", "dauber", "MOGRA"), ("flask", "#E9A2B4", "ball", "JANNAT")],
        "heritage": [("attar", "#B9742A", "dauber", "SHAMAMA"), ("flask", "#8D3B22", "ball", "HINA"), ("slim", "#D49A3A", "tall", "KESAR")],
        "fresh": [("hex", "#DCE6C4", "faceted", "MITTI"), ("slim", "#E8EEE2", "tall", "MUSK"), ("round", "#D7E1A6", "disc", "VETIVER")],
    }[theme]
    z = theme_set(theme)
    gold = GOLD()
    pos = [(-1.25, 0.9, 0.85, 10), (0.05, 0.2, 1.0, -8), (1.35, 1.1, 0.8, 20)]
    for (k, c, cp, lb), (x, y, sc, r) in zip(specs, pos):
        bottle(k, c, cap_kind=cp, cap_mat=gold, label=lb, loc=(x, y, z), rot_z=math.radians(r), scale=sc, density=0.55)
    theme_props(theme, z, seed=3)
    if theme == "floral":
        rose((-1.6, -0.6, z + 0.25), size=0.6, color=(0.62, 0.04, 0.1), rot=(math.radians(70), 0, 0.4))
    if theme == "oud":
        smoke((0, 1.8, z + 0.5), size=(3.5, 1.6, 5), density=2.5, seed=0.6)
    studio_lights(theme)
    camera((0, -10.5, z + 2.0), (0, 0.5, z + 1.05), lens=68, fstop=8, focus=10.8)

def family_shot(fam):
    theme = {"woody": "oud", "floral": "floral", "oriental": "gift", "fresh": "fresh", "spicy": "heritage"}[fam]
    z = theme_set(theme)
    gold = GOLD()
    if fam == "woody":
        agarwood(14, center=(-0.2, -0.2, z), spread=(3.2, 1.8), seed=2, scale=0.9)
        log_slice((1.3, 0.9, z), r=0.7, h=0.4); log_slice((1.0, 1.0, z + 0.4), r=0.55, h=0.35, rot=(0, 0, 0.3))
        bottle("attar", "#7A3A15", cap_kind="dauber", cap_mat=gold, label="OUD", loc=(-1.2, 1.0, z), scale=0.75)
    elif fam == "floral":
        rose((-0.6, 0.2, z + 0.3), size=1.0, color=(0.62, 0.04, 0.1), seed=3, rot=(math.radians(55), 0, 0.2))
        rose((0.9, 0.7, z + 0.28), size=0.85, color=(0.85, 0.38, 0.45), seed=4, rot=(math.radians(60), 0, -0.5))
        rose((0.2, -0.8, z + 0.25), size=0.7, color=(0.95, 0.8, 0.72), seed=5, rot=(math.radians(75), 0, 1.2))
        petals(16, center=(0, -0.6, z), spread=(4, 1.6), color=(0.72, 0.1, 0.18), seed=6, size=0.7, z=z)
    elif fam == "oriental":
        amber_chunks(14, center=(0, -0.5, z), spread=(3.0, 1.4), seed=5, size=1.0, z=z)
        bottle("flask", "#8D3B22", cap_kind="ball", cap_mat=gold, label="AMBER", loc=(0.9, 1.0, z), scale=0.8)
        smoke((-0.8, 1.2, z + 0.4), size=(2.5, 1.5, 5), density=2.5, seed=2.2)
    elif fam == "fresh":
        water((8, 5), loc=(0, 0, z + 0.12))
        leaves(6, center=(-0.6, -0.2, z + 0.13), spread=(3, 1.5), seed=4, size=0.9, z=z + 0.13, color=(0.1, 0.32, 0.1))
        pebbles(6, center=(0.8, -0.4, z), spread=(2, 1.2), seed=3, size=0.8, colors=((0.85, 0.85, 0.82), (0.6, 0.62, 0.58)), z=z)
        bottle("hex", "#DCE6C4", cap_kind="faceted", cap_mat=m_gold("g2", color=(0.95, 0.86, 0.7)), label="FRESH", loc=(0.3, 1.2, z + 0.1), scale=0.75)
    elif fam == "spicy":
        for i in range(4):
            cinnamon((-0.8 + i * 0.12, -0.3 + i * 0.22, z + (0.2 if i == 3 else 0)), length=1.8, r=0.1, rot_z=math.radians(15 + i * 5))
        star_anise((1.0, -0.6, z), size=0.45, rot_z=0.3); star_anise((1.6, 0.2, z), size=0.38, rot_z=1.1)
        saffron(60, center=(0.1, -1.0, z), spread=(1.4, 0.6), seed=9, z=z)
        cardamom(9, center=(-1.4, -0.9, z), spread=(1.0, 0.6), seed=4, z=z)
        bottle("attar", "#C06A2A", cap_kind="dauber", cap_mat=gold, label="SAFFRON", loc=(0.3, 1.2, z), scale=0.75)
    studio_lights(theme)
    camera((0, -5.6, z + 2.0), (0, 0.3, z + 0.75), lens=50, fstop=4.0, focus=6.0)

def atelier(variant):
    z = theme_set("oud", plinth_box=False)
    table = m_marble("table", base=(0.86, 0.82, 0.76), vein=(0.45, 0.38, 0.3), scale=0.4, rough=0.1, vein_width=0.01)
    box("table", (9, 5, 0.3), loc=(0, 0.2, 0.15), bevel=0.02).data.materials.append(table)
    z = 0.3
    gold = GOLD()
    for i, c in enumerate(["#A86420", "#EE8FA6", "#C9D8A8", "#8D3B22", "#D49A3A"]):
        vial((-2.0 + i * 0.5, 1.2, z), c, gold, h=1.0)
    bottle("attar", "#B9742A", cap_kind="dauber", cap_mat=gold, label="ATELIER", loc=(1.3, 0.9, z), scale=0.9)
    agarwood(6, center=(1.8, -0.6, z), spread=(1.6, 0.8), seed=3, scale=0.6)
    petals(8, center=(-0.8, -0.5, z), spread=(2, 0.9), color=(0.72, 0.1, 0.18), seed=2, size=0.6, z=z)
    saffron(30, center=(0.3, -0.6, z), spread=(0.8, 0.4), seed=1, z=z)
    rose((-2.3, -0.3, z + 0.25), size=0.6, color=(0.62, 0.04, 0.1), rot=(math.radians(70), 0, 0.6))
    studio_lights("oud", key_energy=1100)
    camera((0, -8, z + 4.5), (0, 0.3, z + 0.5), lens=55, fstop=4, focus=9.2)

def gifting(variant):
    z = theme_set("floral")
    ribbon = m_principled("ribbon", srgb("#C9A15A"), rough=0.25, metal=0.6, sheen=0.5)
    gift_box((1.8, 1.8, 1.1), loc=(-1.0, 0.9, z), box_mat=m_noisy("paper", srgb("#0F2F28"), rough=0.55, bump=0.05, scale=150, sheen=0.3), ribbon_mat=ribbon, rot_z=math.radians(20))
    bottle("round", "#EE8FA6", cap_kind="disc", cap_mat=GOLD(), label="TAIFI ROSE", loc=(1.0, 0.5, z), rot_z=math.radians(-15), density=0.35)
    petals(14, center=(0, -0.9, z), spread=(4, 1.2), color=(0.72, 0.1, 0.18), seed=5, size=0.7, z=z)
    studio_lights("floral")
    camera((0, -10, z + 2.4), (0, 0.5, z + 1.0), lens=55, fstop=8, focus=10.4)

SCENES = {"hero_oud": hero_oud, "hero_rose": hero_rose, "hero_showroom": hero_showroom, "gift": gift_shot, "atelier": atelier, "gifting": gifting}
for _t in ("oud", "floral", "heritage", "fresh"):
    SCENES[f"group_{_t}"] = (lambda t: (lambda v: group_shot(t)))(_t)
for _f in ("woody", "floral", "oriental", "fresh", "spicy"):
    SCENES[f"family_{_f}"] = (lambda f: (lambda v: family_shot(f)))(_f)

PRODUCTS = {
    # sku-slug: kind, liquid, cap, label, theme, density
    "royal-oud": ("block", "#A86420", "tall", "ROYAL OUD", "oud", 0.6),
    "oud-al-layl": ("attar", "#6E3214", "dauber", "OUD AL LAYL", "oud", 0.6),
    "amber-noir": ("hex", "#5A2A12", "faceted", "AMBER NOIR", "oud", 0.6),
    "taifi-rose": ("round", "#EE8FA6", "disc", "TAIFI ROSE", "floral", 0.35),
    "mogra-nights": ("attar", "#F3D2A8", "dauber", "MOGRA NIGHTS", "floral", 0.4),
    "jannat-ul-firdaus": ("flask", "#E9A2B4", "ball", "JANNAT", "floral", 0.4),
    "shamama": ("attar", "#B9742A", "dauber", "SHAMAMA", "heritage", 0.6),
    "mitti": ("hex", "#CDBB8E", "faceted", "MITTI", "heritage", 0.45),
    "hina": ("flask", "#8D3B22", "ball", "HINA", "heritage", 0.55),
    "kesar-chandan": ("slim", "#D49A3A", "tall", "KESAR CHANDAN", "heritage", 0.5),
    "musk-al-tahara": ("round", "#ECEFE6", "disc", "MUSK AL TAHARA", "fresh", 0.3),
    "citrus-vetiver": ("slim", "#D7E1A6", "tall", "CITRUS VETIVER", "fresh", 0.4),
    "saffron-leather": ("block", "#B5652A", "cube", "SAFFRON LEATHER", "fresh", 0.55),
}
for slug, spec in PRODUCTS.items():
    SCENES[f"product_{slug}"] = (lambda sp: (lambda v: product_shot(v, sp[0], sp[1], sp[2], sp[3], sp[4], sp[5])))(spec)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("scene"); ap.add_argument("out"); ap.add_argument("--w", type=int, default=1920); ap.add_argument("--h", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=96); ap.add_argument("--variant", default="desktop"); ap.add_argument("--exposure", type=float, default=0.0)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    reset()
    setup(a.w, a.h, samples=a.samples, out=a.out, exposure=a.exposure, world=(0.004, 0.008, 0.007))
    SCENES[a.scene](a.variant)
    render()
