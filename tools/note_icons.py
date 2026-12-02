"""
Generates the illustrated fragrance-note, season and occasion icons
(static/img/notes/*.svg). Flat, softly shaded 64×64 illustrations.

    python tools/note_icons.py
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "static" / "img" / "notes"


def lg(id_, c1, c2, x1=0, y1=0, x2=0, y2=1):
    return f'<linearGradient id="{id_}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'


def rg(id_, stops, cx=.35, cy=.3, r=.8):
    s = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<radialGradient id="{id_}" cx="{cx}" cy="{cy}" r="{r}">{s}</radialGradient>'


def pt(cx, cy, r, a):
    return cx + r * math.cos(a), cy + r * math.sin(a)


def petals(cx, cy, n, rx, ry, dist, fill, rot=0, extra=""):
    out = []
    for k in range(n):
        ang = rot + 360 * k / n
        out.append(f'<ellipse cx="{cx}" cy="{cy - dist}" rx="{rx}" ry="{ry}" fill="{fill}" transform="rotate({ang:.1f} {cx} {cy})" {extra}/>')
    return "".join(out)


def leaf(x, y, length, width, angle, fill, vein="#2f5d1f", vein_opacity=.35):
    return (f'<g transform="translate({x} {y}) rotate({angle})">'
            f'<path d="M0 0 C {width} {-length * .3} {width} {-length * .75} 0 {-length} C {-width} {-length * .75} {-width} {-length * .3} 0 0Z" fill="{fill}"/>'
            f'<path d="M0 -2 L0 {-length + 3}" stroke="{vein}" stroke-opacity="{vein_opacity}" stroke-width="1.2" stroke-linecap="round"/></g>')


def slice_fruit(rind, pith, flesh1, flesh2, seg=10):
    cx, cy = 32, 33
    parts = [f'<defs>{rg("f", [(0, flesh1), (1, flesh2)], .5, .5, .6)}{lg("r", rind[0], rind[1], 0, 0, 1, 1)}</defs>',
             f'<circle cx="{cx}" cy="{cy}" r="25" fill="url(#r)"/>',
             f'<circle cx="{cx}" cy="{cy}" r="22" fill="{pith}"/>']
    gap = .09
    for k in range(seg):
        a0 = 2 * math.pi * k / seg + gap
        a1 = 2 * math.pi * (k + 1) / seg - gap
        x0, y0 = pt(cx, cy, 19.5, a0)
        x1, y1 = pt(cx, cy, 19.5, a1)
        ix, iy = pt(cx, cy, 2.5, (a0 + a1) / 2)
        parts.append(f'<path d="M{ix:.2f} {iy:.2f} L{x0:.2f} {y0:.2f} A19.5 19.5 0 0 1 {x1:.2f} {y1:.2f}Z" fill="url(#f)"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="2.6" fill="{pith}"/>')
    parts.append('<path d="M14 22 A22 22 0 0 1 30 11.5" stroke="#fff" stroke-opacity=".55" stroke-width="2.5" fill="none" stroke-linecap="round"/>')
    return "".join(parts)


ICONS = {}

# ------------------------------------------------------------------ citrus
ICONS["lemon"] = (
    "<defs>" + rg("a", [(0, "#FFF6A8"), (.55, "#FFD934"), (1, "#E9A300")]) + lg("l", "#9BCF53", "#3E7D22", 0, 0, 1, 1) + "</defs>"
    '<g transform="rotate(-28 32 35)"><ellipse cx="32" cy="35" rx="22" ry="16" fill="url(#a)"/>'
    '<ellipse cx="54.5" cy="35" rx="4" ry="3.4" fill="#F2BC0C"/><ellipse cx="9.8" cy="35" rx="3.2" ry="2.8" fill="#E9A300"/>'
    '<ellipse cx="25" cy="28.5" rx="10" ry="4.2" fill="#fff" opacity=".5"/>'
    '<g fill="#C98900" opacity=".25"><circle cx="38" cy="40" r=".9"/><circle cx="44" cy="36" r=".9"/><circle cx="30" cy="43" r=".9"/><circle cx="22" cy="39" r=".9"/><circle cx="40" cy="30" r=".9"/></g></g>'
    + leaf(47, 16, 16, 7, 55, "url(#l)")
)
ICONS["orange"] = (
    "<defs>" + rg("a", [(0, "#FFD79A"), (.5, "#FFA325"), (1, "#E26A00")]) + lg("l", "#8CC34F", "#3E7D22", 0, 0, 1, 1) + "</defs>"
    '<circle cx="32" cy="36" r="22" fill="url(#a)"/>'
    '<ellipse cx="24" cy="27" rx="8" ry="5" fill="#fff" opacity=".4" transform="rotate(-30 24 27)"/>'
    '<g fill="#C45A00" opacity=".22"><circle cx="38" cy="42" r=".9"/><circle cx="44" cy="34" r=".9"/><circle cx="30" cy="47" r=".9"/><circle cx="22" cy="40" r=".9"/><circle cx="36" cy="30" r=".9"/><circle cx="46" cy="45" r=".9"/></g>'
    '<path d="M31 15 q1 -4 3 -5" stroke="#6B4A1F" stroke-width="2.4" stroke-linecap="round" fill="none"/>'
    + leaf(34, 14, 15, 6.5, 62, "url(#l)")
)
ICONS["bergamot"] = (
    "<defs>" + rg("a", [(0, "#F4F7A6"), (.55, "#C6D842"), (1, "#7FA324")]) + lg("l", "#7DBB45", "#2F6B1C", 0, 0, 1, 1) + "</defs>"
    '<path d="M32 14 C46 14 54 24 54 36 C54 48 44 56 32 56 C20 56 10 48 10 36 C10 24 18 14 32 14Z" fill="url(#a)"/>'
    '<circle cx="32" cy="15" r="3" fill="#9DB32B"/>'
    '<ellipse cx="23" cy="28" rx="7" ry="4.5" fill="#fff" opacity=".45" transform="rotate(-35 23 28)"/>'
    '<g fill="#5E7D14" opacity=".25"><circle cx="38" cy="42" r=".9"/><circle cx="44" cy="34" r=".9"/><circle cx="28" cy="46" r=".9"/><circle cx="21" cy="40" r=".9"/></g>'
    + leaf(33, 13, 17, 7, -58, "url(#l)")
)
ICONS["grapefruit"] = slice_fruit(("#F3865F", "#D9402E"), "#FFF1E4", "#FFB1B8", "#EE5A72")
ICONS["lime"] = slice_fruit(("#6DBB3C", "#2E7A1E"), "#F3FBE3", "#D8F08A", "#9BCB3A")

# ------------------------------------------------------------------ florals
def rose_svg(dark="#A3163A", mid="#C92A4D", light="#E8546F", centre="#8E1030"):
    parts = ["<defs>" + rg("p", [(0, light), (1, mid)], .5, .5, .65) + lg("l", "#7DBB45", "#2F6B1C", 0, 0, 1, 1) + "</defs>"]
    parts.append(leaf(14, 52, 16, 6.5, -120, "url(#l)") + leaf(50, 52, 16, 6.5, 120, "url(#l)"))
    for i in range(6):
        x, y = pt(32, 33, 13, math.radians(60 * i + 15))
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="{dark}"/>')
    for i in range(5):
        x, y = pt(32, 33, 8.5, math.radians(72 * i + 40))
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="url(#p)"/>')
    for i in range(4):
        x, y = pt(32, 33, 4.5, math.radians(90 * i))
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{light}"/>')
    parts.append(f'<path d="M32 33 m-4 0 a4 4 0 1 1 4 4 a2.5 2.5 0 1 1 -2 -3" stroke="{centre}" stroke-width="1.6" fill="none" stroke-linecap="round"/>')
    parts.append('<path d="M20 22 a14 14 0 0 1 10 -6" stroke="#fff" stroke-opacity=".4" stroke-width="2" fill="none" stroke-linecap="round"/>')
    return "".join(parts)


ICONS["rose"] = rose_svg()
ICONS["jasmine"] = (
    "<defs>" + rg("p", [(0, "#FFFFFF"), (1, "#EDE6DA")], .5, .2, .9) + lg("l", "#7DBB45", "#2F6B1C", 0, 0, 1, 1) + "</defs>"
    + leaf(18, 50, 17, 7, -125, "url(#l)") + leaf(46, 50, 17, 7, 125, "url(#l)")
    + petals(32, 32, 5, 7, 12.5, 11.5, "url(#p)", 0, 'stroke="#DCD2C2" stroke-width=".8"')
    + '<circle cx="32" cy="32" r="5" fill="#F4C542"/><circle cx="30.5" cy="30.5" r="1.6" fill="#FFE58A"/>'
)
def _small_flower(cx, cy, r, fill, centre, stroke="#E6D8C8"):
    return petals(cx, cy, 5, r * .55, r * .8, r * .72, fill, 0, f'stroke="{stroke}" stroke-width=".6"') + f'<circle cx="{cx}" cy="{cy}" r="{r * .32:.1f}" fill="{centre}"/>'


ICONS["blossom"] = (
    "<defs>" + rg("p", [(0, "#FFFFFF"), (1, "#F6E7DD")], .5, .3, .9) + lg("l", "#7DBB45", "#2F6B1C", 0, 0, 1, 1) + "</defs>"
    + leaf(30, 56, 16, 7, -160, "url(#l)") + leaf(40, 54, 14, 6, 150, "url(#l)")
    + _small_flower(22, 26, 13, "url(#p)", "#F2A93B") + _small_flower(42, 24, 11, "url(#p)", "#F2A93B") + _small_flower(34, 42, 12, "url(#p)", "#F2A93B")
)
ICONS["geranium"] = (
    "<defs>" + lg("l", "#7DBB45", "#2F6B1C", 0, 0, 1, 1) + "</defs>"
    + leaf(20, 58, 14, 8, -150, "url(#l)") + leaf(44, 58, 14, 8, 150, "url(#l)")
    + _small_flower(22, 24, 12, "#F06A86", "#B8284A", "#D94F6D") + _small_flower(42, 24, 12, "#E85878", "#B8284A", "#D94F6D")
    + _small_flower(32, 38, 13, "#F27F98", "#B8284A", "#D94F6D") + _small_flower(18, 40, 9, "#EC6C88", "#B8284A", "#D94F6D") + _small_flower(46, 40, 9, "#EC6C88", "#B8284A", "#D94F6D")
)
ICONS["lily"] = (
    "<defs>" + lg("p", "#FFE4EC", "#E96B92", 0, 0, 0, 1) + "</defs>"
    + "".join(f'<path d="M32 34 C {28} 22 {29} 12 32 5 C 35 12 36 22 32 34Z" fill="url(#p)" transform="rotate({a} 32 34)" stroke="#D95C82" stroke-width=".6"/>' for a in (0, 60, 120, 180, 240, 300))
    + "".join(f'<g transform="rotate({a} 32 34)"><path d="M32 34 L32 20" stroke="#7A9E3A" stroke-width="1"/><ellipse cx="32" cy="19.5" rx="1.6" ry="2.6" fill="#8A3B12"/></g>' for a in (20, 80, 140, 200, 260, 320))
    + '<circle cx="32" cy="34" r="3" fill="#C8E07A"/>'
)
ICONS["iris"] = (
    "<defs>" + lg("f", "#9E7BE0", "#5B34A8", 0, 0, 0, 1) + lg("s", "#D3C2F5", "#8C6AD6", 0, 0, 0, 1) + "</defs>"
    '<path d="M32 60 L32 40" stroke="#4E8A36" stroke-width="2.4" stroke-linecap="round"/>'
    + "".join(f'<path d="M32 36 C 22 36 14 44 16 54 C 24 52 30 46 32 36Z" fill="url(#f)" transform="rotate({a} 32 36)"/>' for a in (-30, 90, 210))
    + "".join(f'<path d="M32 36 C 27 28 27 16 32 8 C 37 16 37 28 32 36Z" fill="url(#s)" transform="rotate({a} 32 36)"/>' for a in (0, 120, 240))
    + '<path d="M23 44 l5 -4 M41 44 l-5 -4" stroke="#F2C230" stroke-width="2" stroke-linecap="round"/>'
)
ICONS["lavender"] = (
    "<defs>" + lg("b", "#C5A8F0", "#7C53C9", 0, 0, 0, 1) + "</defs>"
    + "".join(
        f'<path d="M{x} 60 Q {x + dx} 40 {x + dx * 1.6} 14" stroke="#5E8F3E" stroke-width="2" fill="none" stroke-linecap="round"/>'
        + "".join(f'<ellipse cx="{x + dx * (1.6 - k * .1):.1f}" cy="{16 + k * 4.2:.1f}" rx="{2.6 + k * .25:.1f}" ry="3.2" fill="url(#b)" transform="rotate({dx * -4} {x + dx:.1f} {16 + k * 4.2:.1f})"/>' for k in range(6))
        for x, dx in ((24, -4), (32, 0), (40, 4))
    )
)

# ------------------------------------------------------------------ woods
ICONS["oud"] = (
    "<defs>" + lg("w", "#8A5A34", "#2C170B", 0, 0, 1, 1) + "</defs>"
    '<path d="M8 40 L18 26 L34 22 L52 27 L57 38 L48 50 L28 54 L13 50Z" fill="url(#w)"/>'
    '<path d="M14 42 C24 38 38 40 52 34 M18 32 C28 30 40 32 50 30 M20 48 C30 46 40 47 48 44" stroke="#B9864F" stroke-opacity=".55" stroke-width="1.3" fill="none" stroke-linecap="round"/>'
    '<ellipse cx="30" cy="38" rx="6" ry="3" fill="#1A0C05" opacity=".6"/><ellipse cx="44" cy="44" rx="4" ry="2" fill="#1A0C05" opacity=".55"/>'
    '<path d="M18 26 L34 22 L52 27" stroke="#C79A62" stroke-opacity=".5" stroke-width="1.2" fill="none"/>'
    '<path d="M36 19 C32 15 38 12 35 8 M42 20 C39 16 45 13 42 8" stroke="#B7A99B" stroke-opacity=".7" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
)
ICONS["sandalwood"] = (
    "<defs>" + rg("s", [(0, "#F6DDB1"), (1, "#D9A468")], .45, .4, .7) + "</defs>"
    '<circle cx="32" cy="32" r="25" fill="#7A4A2A"/><circle cx="32" cy="32" r="25" fill="none" stroke="#5A3418" stroke-width="2" stroke-dasharray="3 2"/>'
    '<circle cx="32" cy="32" r="21.5" fill="url(#s)"/>'
    + "".join(f'<circle cx="32" cy="32" r="{r}" fill="none" stroke="#B87F46" stroke-opacity=".45" stroke-width="1"/>' for r in (4, 8, 12, 16, 19))
    + '<path d="M32 32 L44 18" stroke="#8A5A30" stroke-width="1.4" stroke-linecap="round"/><circle cx="32" cy="32" r="1.8" fill="#8A5A30"/>'
)
ICONS["wood"] = (
    "<defs>" + lg("b", "#9A643A", "#5C3517", 0, 0, 0, 1) + rg("e", [(0, "#F3D29C"), (1, "#CF9A5C")], .5, .5, .6) + "</defs>"
    '<path d="M10 24 H44 A9 12 0 0 1 44 48 H10 A9 12 0 0 1 10 24Z" fill="url(#b)"/>'
    '<path d="M12 30 H40 M14 36 H38 M12 42 H40" stroke="#3E220D" stroke-opacity=".35" stroke-width="1.4" stroke-linecap="round"/>'
    '<ellipse cx="46" cy="36" rx="9" ry="12" fill="url(#e)"/>'
    + "".join(f'<ellipse cx="46" cy="36" rx="{rx}" ry="{rx * 1.33:.1f}" fill="none" stroke="#B27A40" stroke-opacity=".5" stroke-width=".9"/>' for rx in (2, 4, 6))
    + leaf(24, 24, 12, 5, 20, "#6DAE45")
)
ICONS["cedar"] = (
    "<defs>" + lg("t", "#5FA368", "#20573A", 0, 0, 0, 1) + "</defs>"
    '<rect x="29.5" y="46" width="5" height="12" rx="1.5" fill="#7A4A2A"/>'
    '<path d="M32 6 L46 24 H38 L50 38 H40 L54 50 H10 L24 38 H14 L26 24 H18Z" fill="url(#t)"/>'
    '<path d="M32 6 L26 24 L18 24Z" fill="#fff" opacity=".12"/>'
)
ICONS["vetiver"] = (
    '<path d="M10 44 H54" stroke="#8A6A48" stroke-width="3" stroke-linecap="round"/>'
    '<g stroke="#B0895E" stroke-width="1.5" fill="none" stroke-linecap="round"><path d="M26 45 C24 52 28 55 24 60"/><path d="M32 45 C33 52 30 55 33 60"/><path d="M38 45 C40 50 37 55 41 59"/><path d="M30 46 C28 50 22 52 20 57"/></g>'
    + "".join(f'<path d="M{x} 44 C {x + c} 30 {x + c * 1.8} 18 {x + c * 2.2} {y} C {x + c * .8} 22 {x + c * .3} 32 {x + 2} 44Z" fill="{f}"/>'
              for x, c, y, f in ((22, -4, 8, "#6FA842"), (27, -1, 4, "#4E8F30"), (31, 3, 6, "#7DBB45"), (35, 6, 12, "#5A9A38"), (29, -7, 16, "#8CC255")))
)
ICONS["patchouli"] = (
    "<defs>" + lg("l", "#4C7A3A", "#1F3F1A", 0, 0, 1, 1) + "</defs>"
    + leaf(32, 58, 30, 13, 0, "url(#l)", "#0f2a0c", .4) + leaf(30, 58, 26, 11, -40, "url(#l)", "#0f2a0c", .4) + leaf(34, 58, 26, 11, 40, "url(#l)", "#0f2a0c", .4)
    + '<path d="M32 58 V62" stroke="#3D5A2A" stroke-width="2"/>'
)
ICONS["moss"] = (
    "<defs>" + rg("m", [(0, "#9CCB61"), (1, "#3C6E2A")], .4, .3, .8) + "</defs>"
    '<ellipse cx="32" cy="52" rx="26" ry="5" fill="#5A4634" opacity=".35"/>'
    + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#m)"/>' for x, y, r in ((18, 42, 10), (30, 36, 13), (44, 40, 11), (52, 46, 7), (10, 47, 6), (32, 46, 10)))
    + '<g fill="#D9EFA8" opacity=".6"><circle cx="26" cy="32" r="1"/><circle cx="34" cy="30" r="1"/><circle cx="44" cy="36" r="1"/><circle cx="18" cy="38" r="1"/><circle cx="38" cy="40" r="1"/></g>'
)
ICONS["leaf"] = (
    "<defs>" + lg("a", "#9BD35F", "#3F8A2A", 0, 0, 1, 1) + lg("b", "#7BC04A", "#2C6E1E", 0, 0, 1, 1) + "</defs>"
    + leaf(30, 58, 44, 14, -22, "url(#a)", "#1f4d12", .45) + leaf(34, 58, 36, 12, 30, "url(#b)", "#1f4d12", .45)
)
ICONS["mint"] = (
    "<defs>" + lg("a", "#7FE08A", "#2E9A4A", 0, 0, 1, 1) + "</defs>"
    '<path d="M32 62 V30" stroke="#3B8A3E" stroke-width="2.2" stroke-linecap="round"/>'
    + leaf(32, 34, 24, 11, 0, "url(#a)", "#17602a", .45) + leaf(32, 44, 20, 10, -62, "url(#a)", "#17602a", .45) + leaf(32, 44, 20, 10, 62, "url(#a)", "#17602a", .45)
)
ICONS["herbs"] = (
    '<path d="M20 60 C28 44 34 28 46 6" stroke="#4E7A3A" stroke-width="2" fill="none" stroke-linecap="round"/>'
    + "".join(leaf(20 + t * 26, 60 - t * 54, 9, 3, a, "#6E9E58", "#2e4a20", .3) for t, a in ((.15, -70), (.22, 60), (.32, -70), (.4, 60), (.5, -70), (.58, 60), (.68, -65), (.76, 55), (.86, -60), (.93, 50)))
)

# ------------------------------------------------------------------ spices
ICONS["saffron"] = (
    "<defs>" + lg("p", "#C9A4F2", "#7446B8", 0, 0, 0, 1) + "</defs>"
    '<path d="M32 62 V40" stroke="#4E8A36" stroke-width="2.4" stroke-linecap="round"/>'
    '<path d="M32 44 C20 44 14 30 18 16 C26 20 30 30 32 44Z" fill="url(#p)"/><path d="M32 44 C44 44 50 30 46 16 C38 20 34 30 32 44Z" fill="url(#p)"/>'
    '<path d="M32 44 C26 34 26 22 32 12 C38 22 38 34 32 44Z" fill="#9A6ED8"/>'
    '<g stroke-linecap="round" fill="none" stroke-width="2.2"><path d="M32 38 C30 28 24 22 22 10" stroke="#D8261C"/><path d="M32 38 C32 26 33 18 32 6" stroke="#E8361E"/><path d="M32 38 C34 28 40 22 43 11" stroke="#D8261C"/></g>'
    '<g fill="#FF9A2B"><circle cx="22" cy="10" r="1.8"/><circle cx="32" cy="6" r="1.8"/><circle cx="43" cy="11" r="1.8"/></g>'
)
ICONS["cardamom"] = (
    "<defs>" + lg("c", "#B9DD7E", "#5E8F3A", 0, 0, 1, 1) + "</defs>"
    + "".join(f'<g transform="rotate({a} {x} {y})"><ellipse cx="{x}" cy="{y}" rx="17" ry="10" fill="url(#c)"/>'
              f'<path d="M{x - 14} {y} Q{x} {y - 7} {x + 14} {y} M{x - 14} {y + 1} Q{x} {y + 8} {x + 14} {y + 1}" stroke="#4A7228" stroke-opacity=".45" fill="none"/>'
              f'<path d="M{x + 16} {y} l4 -1" stroke="#7A6A3A" stroke-width="2" stroke-linecap="round"/></g>' for x, y, a in ((28, 26, -25), (34, 42, 15)))
)
ICONS["clove"] = (
    "<defs>" + lg("c", "#A0582C", "#5A2A10", 0, 0, 1, 1) + "</defs>"
    + "".join(f'<g transform="rotate({a} 32 32) translate({dx} 0)"><path d="M29.5 56 L31 26 H33 L34.5 56Z" fill="url(#c)"/>'
              '<circle cx="32" cy="20" r="6" fill="url(#c)"/><circle cx="28" cy="16" r="3" fill="#7A3A18"/><circle cx="36" cy="16" r="3" fill="#7A3A18"/><circle cx="32" cy="13" r="3" fill="#8C4620"/>'
              '</g>' for a, dx in ((-20, -6), (18, 6)))
)
ICONS["cinnamon"] = (
    "<defs>" + lg("c", "#D07A3C", "#7A3812", 0, 0, 0, 1) + "</defs>"
    + "".join(f'<g transform="rotate({a} 32 32) translate(0 {dy})"><rect x="8" y="26" width="46" height="11" rx="5.5" fill="url(#c)"/>'
              '<path d="M12 29 H48 M12 34 H46" stroke="#5A260A" stroke-opacity=".3"/>'
              '<ellipse cx="51" cy="31.5" rx="4" ry="5.5" fill="#E0A06A"/><path d="M51 31.5 m-2 0 a2 2.5 0 1 1 2 2.5" stroke="#8A4318" fill="none" stroke-width="1.1"/></g>' for a, dy in ((-14, -5), (10, 7)))
)
ICONS["pepper"] = (
    "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/><circle cx="{x - r * .35:.1f}" cy="{y - r * .35:.1f}" r="{r * .3:.1f}" fill="#fff" opacity=".35"/>'
            for x, y, r, c in ((22, 30, 7, "#2E2823"), (34, 24, 6.5, "#3A322B"), (44, 34, 7, "#2A2420"), (28, 42, 7, "#35302A"), (40, 46, 6.5, "#2E2823"),
                               (16, 44, 5.5, "#E46F8A"), (50, 22, 5, "#E8809A"), (48, 50, 5, "#DE6580"), (24, 18, 5, "#E8809A")))
)
ICONS["henna"] = (
    "<defs>" + lg("l", "#7DBB45", "#2F6B1C", 0, 0, 1, 1) + lg("d", "#C8653A", "#8A3214", 0, 0, 0, 1) + "</defs>"
    + leaf(20, 38, 22, 8, -40, "url(#l)") + leaf(30, 36, 24, 8, -8, "url(#l)") + leaf(40, 38, 22, 8, 30, "url(#l)")
    + '<ellipse cx="32" cy="48" rx="20" ry="7" fill="#D9C2A3"/><path d="M12 48 C12 58 52 58 52 48" fill="#BFA07C"/><ellipse cx="32" cy="47.5" rx="16" ry="5" fill="url(#d)"/>'
)

# ------------------------------------------------------------------ amber, resins, musk
ICONS["amber"] = (
    '<path d="M12 34 L20 16 L40 10 L54 24 L50 46 L30 56 L14 48Z" fill="#C8661B"/>'
    '<path d="M20 16 L40 10 L34 30Z" fill="#FFC36B"/><path d="M40 10 L54 24 L34 30Z" fill="#F29A2E"/><path d="M12 34 L20 16 L34 30Z" fill="#E9862A"/>'
    '<path d="M54 24 L50 46 L34 30Z" fill="#D4711F"/><path d="M12 34 L34 30 L14 48Z" fill="#B9561A"/><path d="M14 48 L34 30 L30 56Z" fill="#9F4A10"/><path d="M30 56 L34 30 L50 46Z" fill="#B35414"/>'
    '<path d="M22 18 L32 15" stroke="#fff" stroke-opacity=".7" stroke-width="2" stroke-linecap="round"/><circle cx="40" cy="20" r="1.4" fill="#fff" opacity=".8"/>'
)
ICONS["resin"] = (
    "<defs>" + lg("r", "#FFD37A", "#C97612", 0, 0, 0, 1) + "</defs>"
    '<path d="M30 6 C30 6 14 28 14 40 C14 50 21 57 30 57 C39 57 46 50 46 40 C46 28 30 6 30 6Z" fill="url(#r)"/>'
    '<path d="M22 38 C22 32 25 26 28 22" stroke="#fff" stroke-opacity=".6" stroke-width="3" fill="none" stroke-linecap="round"/>'
    '<path d="M50 40 C50 40 44 48 44 52 C44 55 47 57 50 57 C53 57 56 55 56 52 C56 48 50 40 50 40Z" fill="url(#r)"/>'
)
ICONS["incense"] = (
    '<ellipse cx="32" cy="55" rx="16" ry="4.5" fill="#8A6A48"/><path d="M18 55 C18 49 46 49 46 55Z" fill="#A9845C"/>'
    '<path d="M30 52 L44 20" stroke="#5A3A1F" stroke-width="2.4" stroke-linecap="round"/><path d="M38 33 L44 20" stroke="#B58B5E" stroke-width="3" stroke-linecap="round"/>'
    '<circle cx="44.3" cy="19.3" r="2.2" fill="#FF7A2F"/><circle cx="44.3" cy="19.3" r="4" fill="#FF9A4F" opacity=".35"/>'
    '<path d="M44 15 C40 11 48 9 44 5 M44 15 C50 12 46 8 52 4" stroke="#A99BBE" stroke-opacity=".8" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
)
ICONS["musk"] = (
    "<defs>" + rg("m", [(0, "#FFFFFF"), (1, "#C9BEDD")], .4, .35, .8) + "</defs>"
    + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#m)"/>' for x, y, r in ((20, 38, 11), (32, 30, 14), (44, 37, 11), (27, 44, 10), (39, 45, 10)))
    + '<path d="M50 12 l1.6 4 4 1.6 -4 1.6 -1.6 4 -1.6 -4 -4 -1.6 4 -1.6z" fill="#CBA769"/><circle cx="14" cy="20" r="2" fill="#CBA769" opacity=".7"/>'
)
ICONS["sparkle"] = (
    '<path d="M28 10 l4 12 12 4 -12 4 -4 12 -4 -12 -12 -4 12 -4z" fill="#E7C66A"/>'
    '<path d="M46 36 l2.5 7 7 2.5 -7 2.5 -2.5 7 -2.5 -7 -7 -2.5 7 -2.5z" fill="#CFD8E6"/>'
    '<circle cx="16" cy="46" r="5" fill="none" stroke="#9FC3E0" stroke-width="1.6"/><circle cx="50" cy="16" r="3" fill="none" stroke="#9FC3E0" stroke-width="1.4"/><circle cx="22" cy="54" r="2" fill="#9FC3E0"/>'
)
ICONS["powder"] = (
    "<defs>" + rg("p", [(0, "#FFE9F1"), (1, "#E5A9C2")], .4, .35, .8) + "</defs>"
    '<ellipse cx="30" cy="38" rx="22" ry="17" fill="url(#p)"/><ellipse cx="30" cy="38" rx="22" ry="17" fill="none" stroke="#D28AA8" stroke-width="1" stroke-dasharray="1 2"/>'
    '<path d="M26 24 C22 16 30 12 32 20 C34 12 42 16 36 24Z" fill="#CBA769"/>'
    '<g fill="#E9C9D6"><circle cx="52" cy="20" r="2"/><circle cx="56" cy="30" r="1.4"/><circle cx="48" cy="12" r="1.2"/></g>'
)

# ------------------------------------------------------------------ gourmand
ICONS["vanilla"] = (
    '<path d="M12 56 C20 40 30 24 48 8" stroke="#3B2416" stroke-width="5" fill="none" stroke-linecap="round"/>'
    '<path d="M18 58 C26 44 38 30 54 18" stroke="#4E3020" stroke-width="4.5" fill="none" stroke-linecap="round"/>'
    + petals(24, 22, 5, 5.5, 9, 8, "#F4EAB0", 10, 'stroke="#DCCB7A" stroke-width=".6"') + '<circle cx="24" cy="22" r="3.6" fill="#F2C94C"/>'
)
ICONS["tonka"] = (
    "<defs>" + lg("t", "#6A3E22", "#2A150A", 0, 0, 1, 1) + "</defs>"
    + "".join(f'<g transform="rotate({a} {x} {y})"><ellipse cx="{x}" cy="{y}" rx="15" ry="7" fill="url(#t)"/>'
              f'<path d="M{x - 10} {y - 2} q5 3 10 0 q5 -3 10 0 M{x - 9} {y + 2.5} q5 -3 9 0 q5 3 9 0" stroke="#A0704A" stroke-opacity=".55" fill="none" stroke-width="1.1"/></g>' for x, y, a in ((26, 24, -30), (38, 36, 20), (24, 46, 5)))
)
ICONS["honey"] = (
    "<defs>" + lg("h", "#FFD56A", "#E09414", 0, 0, 0, 1) + "</defs>"
    + "".join(f'<path d="M{x} {y - 10} l8.7 5 v10 l-8.7 5 l-8.7 -5 v-10z" fill="url(#h)" stroke="#C27A0A" stroke-width="1.2"/>' for x, y in ((24, 22), (41.4, 22), (32.7, 37)))
    + '<path d="M32.7 47 C32.7 47 28 54 28 57 C28 60 30 62 32.7 62 C35.4 62 37.4 60 37.4 57 C37.4 54 32.7 47 32.7 47Z" fill="url(#h)"/>'
    + '<path d="M19 17 l4 -2" stroke="#fff" stroke-opacity=".7" stroke-width="1.6" stroke-linecap="round"/>'
)

# ------------------------------------------------------------------ fresh & aquatic
ICONS["rain"] = (
    "<defs>" + lg("c", "#F3F7FB", "#B8CADB", 0, 0, 0, 1) + lg("d", "#7CC3EE", "#2F86C2", 0, 0, 0, 1) + "</defs>"
    '<path d="M16 34 C8 34 8 22 16 22 C17 14 28 12 32 18 C36 10 50 12 50 22 C58 22 58 34 50 34Z" fill="url(#c)"/>'
    + "".join(f'<path d="M{x} {y} c0 0 -3.5 5 -3.5 7.5 a3.5 3.5 0 0 0 7 0 c0 -2.5 -3.5 -7.5 -3.5 -7.5z" fill="url(#d)"/>' for x, y in ((20, 40), (32, 44), (44, 40), (26, 52), (38, 54)))
)
ICONS["water"] = (
    "<defs>" + lg("d", "#8FD3F5", "#2A7FB8", 0, 0, 0, 1) + "</defs>"
    '<path d="M32 6 C32 6 14 28 14 40 C14 50 22 57 32 57 C42 57 50 50 50 40 C50 28 32 6 32 6Z" fill="url(#d)"/>'
    '<path d="M23 40 C23 33 27 26 30 22" stroke="#fff" stroke-opacity=".65" stroke-width="3" fill="none" stroke-linecap="round"/>'
    '<path d="M8 58 q6 -4 12 0 t12 0 t12 0 t12 0" stroke="#5BAEDC" stroke-width="2" fill="none" stroke-linecap="round"/>'
)

# ------------------------------------------------------------------ fruit
ICONS["lychee"] = (
    "<defs>" + rg("l", [(0, "#FF9AA8"), (1, "#C23048")], .4, .35, .8) + rg("w", [(0, "#FFFFFF"), (1, "#E6E2D6")], .4, .3, .8) + "</defs>"
    '<circle cx="26" cy="34" r="18" fill="url(#l)"/>'
    + "".join(f'<circle cx="{26 + 12 * math.cos(a):.1f}" cy="{34 + 12 * math.sin(a):.1f}" r="1.4" fill="#8E1C30" opacity=".4"/>' for a in [i * .8 for i in range(8)])
    + "".join(f'<circle cx="{26 + 6 * math.cos(a):.1f}" cy="{34 + 6 * math.sin(a):.1f}" r="1.3" fill="#8E1C30" opacity=".35"/>' for a in [i * 1.3 for i in range(5)])
    + '<ellipse cx="46" cy="44" rx="11" ry="12" fill="url(#w)"/><path d="M40 40 q4 -4 8 -2" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round"/>'
    + leaf(28, 16, 12, 5, 30, "#6DAE45")
)
ICONS["berries"] = (
    "<defs>" + rg("r", [(0, "#FF6F8A"), (1, "#B3173A")], .35, .3, .8) + rg("b", [(0, "#8A6AD0"), (1, "#3B1F7A")], .35, .3, .8) + "</defs>"
    + "".join(f'<circle cx="{x}" cy="{y}" r="4.2" fill="url(#r)"/>' for x, y in ((20, 30), (27, 28), (23, 36), (30, 35), (17, 37), (25, 43), (32, 42)))
    + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#b)"/><circle cx="{x - r * .3:.1f}" cy="{y - r * .3:.1f}" r="1.2" fill="#fff" opacity=".5"/>' for x, y, r in ((44, 36, 7), (50, 46, 6), (40, 48, 6)))
    + leaf(26, 24, 12, 5, -20, "#6DAE45") + leaf(30, 24, 11, 4.5, 40, "#5A9A38")
)

# ------------------------------------------------------------------ earth & leather
ICONS["earth"] = (
    "<defs>" + lg("p", "#E0905A", "#A04E24", 0, 0, 1, 1) + lg("d", "#7CC3EE", "#2F86C2", 0, 0, 0, 1) + "</defs>"
    '<ellipse cx="32" cy="27" rx="11" ry="3.5" fill="#8A3E1A"/><path d="M21 27 C21 24 43 24 43 27 L41 31 H23Z" fill="#C56A36"/>'
    '<path d="M23 31 C10 35 8 52 20 57 C26 60 38 60 44 57 C56 52 54 35 41 31Z" fill="url(#p)"/>'
    '<path d="M14 44 C20 46 44 46 50 44" stroke="#7A3414" stroke-opacity=".4" stroke-width="1.5" fill="none"/>'
    '<path d="M18 38 C20 36 22 35 25 34" stroke="#fff" stroke-opacity=".4" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
    '<path d="M32 4 c0 0 -4 6 -4 9 a4 4 0 0 0 8 0 c0 -3 -4 -9 -4 -9z" fill="url(#d)"/>'
)
def leather_svg(c1, c2, stitch):
    return ("<defs>" + lg("h", c1, c2, 0, 0, 1, 1) + "</defs>"
            '<path d="M10 18 C18 12 24 16 32 12 C40 16 46 12 54 18 C50 28 56 38 52 48 C44 52 40 48 32 54 C24 48 20 52 12 48 C8 38 14 28 10 18Z" fill="url(#h)"/>'
            f'<path d="M15 22 C21 18 26 20 32 17 C38 20 43 18 49 22 C46 30 51 38 48 44 C42 47 38 44 32 49 C26 44 22 47 16 44 C13 38 18 30 15 22Z" fill="none" stroke="{stitch}" stroke-width="1.4" stroke-dasharray="3 2.4"/>'
            '<path d="M20 26 C24 24 28 24 30 22" stroke="#fff" stroke-opacity=".25" stroke-width="2.4" fill="none" stroke-linecap="round"/>')


ICONS["leather"] = leather_svg("#9A5A30", "#4A2612", "#E8C48A")
ICONS["suede"] = leather_svg("#D6A574", "#9A6638", "#FFF3DE")

# ------------------------------------------------------------------ seasons
ICONS["season-spring"] = (
    "<defs>" + rg("p", [(0, "#FFFFFF"), (1, "#F7A8C0")], .5, .4, .8) + "</defs>"
    '<path d="M6 50 C20 44 32 40 58 22" stroke="#6B4A2F" stroke-width="3" fill="none" stroke-linecap="round"/>'
    + _small_flower(22, 36, 15, "url(#p)", "#E2507A", "#EFA0BA") + _small_flower(44, 22, 13, "url(#p)", "#E2507A", "#EFA0BA")
    + leaf(34, 44, 10, 4, 140, "#7DBB45")
)
ICONS["season-summer"] = (
    "<defs>" + rg("s", [(0, "#FFF3A0"), (.6, "#FFC83D"), (1, "#F59A0C")], .4, .4, .7) + "</defs>"
    + "".join(f'<path d="M32 3 L35 12 H29Z" fill="#FFB020" transform="rotate({a} 32 32)"/>' for a in range(0, 360, 30))
    + '<circle cx="32" cy="32" r="15" fill="url(#s)"/><path d="M24 28 a9 9 0 0 1 7 -6" stroke="#fff" stroke-opacity=".6" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
)
ICONS["season-monsoon"] = ICONS["rain"]
ICONS["season-autumn"] = (
    "<defs>" + lg("l", "#FFB347", "#D2451E", 0, 0, 1, 1) + "</defs>"
    '<path d="M32 6 L36 18 L46 12 L44 24 L56 24 L48 34 L54 40 L40 42 L42 52 L32 46 L22 52 L24 42 L10 40 L16 34 L8 24 L20 24 L18 12 L28 18Z" fill="url(#l)"/>'
    '<path d="M32 60 V18 M32 36 L44 26 M32 36 L20 26 M32 44 L42 40 M32 44 L22 40" stroke="#9A3414" stroke-opacity=".5" stroke-width="1.4" fill="none" stroke-linecap="round"/>'
)
ICONS["season-winter"] = (
    '<g stroke="#5AA7D9" stroke-width="3" stroke-linecap="round" fill="none">'
    + "".join(f'<g transform="rotate({a} 32 32)"><path d="M32 6 V58"/><path d="M32 14 l-6 -5 M32 14 l6 -5 M32 22 l-7 -5 M32 22 l7 -5"/></g>' for a in (0, 60, 120))
    + '</g><circle cx="32" cy="32" r="4" fill="#BFE3F7"/>'
)

# ------------------------------------------------------------------ occasions
ICONS["occ-daily"] = (
    "<defs>" + rg("s", [(0, "#FFF3A0"), (1, "#FFB020")], .5, .5, .6) + lg("g", "#F9E1B8", "#F5C98A", 0, 0, 0, 1) + "</defs>"
    '<rect x="4" y="40" width="56" height="18" rx="4" fill="url(#g)"/>'
    '<path d="M14 42 a18 18 0 0 1 36 0Z" fill="url(#s)"/>'
    + "".join(f'<path d="M32 14 V20" stroke="#FFB020" stroke-width="2.6" stroke-linecap="round" transform="rotate({a} 32 42)"/>' for a in (-70, -35, 0, 35, 70))
    + '<path d="M4 46 H60" stroke="#E3A95A" stroke-width="1.6"/>'
)
ICONS["occ-office"] = (
    "<defs>" + lg("b", "#8A5A34", "#4A2A14", 0, 0, 0, 1) + "</defs>"
    '<path d="M24 18 V13 a3 3 0 0 1 3 -3 h10 a3 3 0 0 1 3 3 V18" stroke="#4A2A14" stroke-width="3" fill="none"/>'
    '<rect x="8" y="18" width="48" height="34" rx="5" fill="url(#b)"/><path d="M8 32 H56" stroke="#2E1A0C" stroke-opacity=".45" stroke-width="2"/>'
    '<rect x="28" y="28" width="8" height="8" rx="1.5" fill="#E7C66A"/><path d="M12 22 H30" stroke="#fff" stroke-opacity=".2" stroke-width="2" stroke-linecap="round"/>'
)
ICONS["occ-evening"] = (
    "<defs>" + lg("m", "#FFF0B8", "#E7B948", 0, 0, 1, 1) + "</defs>"
    '<path d="M38 8 A24 24 0 1 0 56 42 A19 19 0 1 1 38 8Z" fill="url(#m)"/>'
    '<path d="M16 12 l1.4 3.6 3.6 1.4 -3.6 1.4 -1.4 3.6 -1.4 -3.6 -3.6 -1.4 3.6 -1.4z" fill="#E7C66A"/><circle cx="52" cy="14" r="1.8" fill="#E7C66A"/><circle cx="10" cy="34" r="1.4" fill="#E7C66A"/>'
)
ICONS["occ-date"] = (
    "<defs>" + lg("h", "#FF7A96", "#C21E4A", 0, 0, 1, 1) + lg("k", "#FFC1CF", "#E96B8C", 0, 0, 1, 1) + "</defs>"
    '<path d="M40 22 C40 16 46 12 51 16 C56 12 62 16 62 22 C62 31 51 37 51 37 C51 37 40 31 40 22Z" fill="url(#k)"/>'
    '<path d="M6 30 C6 21 15 15 23 21 C31 15 40 21 40 30 C40 44 23 53 23 53 C23 53 6 44 6 30Z" fill="url(#h)"/>'
    '<path d="M12 27 C12 24 15 22 18 22" stroke="#fff" stroke-opacity=".6" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
)
ICONS["occ-festive"] = (
    "<defs>" + lg("d", "#E0905A", "#9A4418", 0, 0, 0, 1) + rg("f", [(0, "#FFFBE0"), (.5, "#FFC83D"), (1, "#FF6A1F")], .5, .7, .6) + "</defs>"
    '<path d="M32 10 C32 10 24 22 24 28 C24 33 28 36 32 36 C36 36 40 33 40 28 C40 22 32 10 32 10Z" fill="url(#f)"/>'
    '<path d="M6 38 C10 52 22 56 32 56 C42 56 54 52 58 38 C48 42 16 42 6 38Z" fill="url(#d)"/>'
    '<path d="M6 38 C16 42 48 42 58 38 C50 35 14 35 6 38Z" fill="#C56A36"/><path d="M12 44 C20 48 44 48 52 44" stroke="#E7C66A" stroke-width="1.6" fill="none" stroke-dasharray="2 3"/>'
)
ICONS["occ-wedding"] = (
    '<circle cx="24" cy="38" r="13" fill="none" stroke="#E1B24C" stroke-width="4.5"/><circle cx="40" cy="38" r="13" fill="none" stroke="#CBA769" stroke-width="4.5"/>'
    '<path d="M24 38 m-11 0 a11 11 0 0 1 6 -9.8" stroke="#FFF3CF" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
    '<path d="M40 16 L46 21 L40 27 L34 21Z" fill="#DDF1FF" stroke="#8EC5E8" stroke-width="1"/><path d="M34 21 H46 M40 16 V27" stroke="#8EC5E8" stroke-width=".8"/>'
)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for key, body in ICONS.items():
        (OUT / f"{key}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">{body}</svg>\n')
    print(f"Wrote {len(ICONS)} icons to {OUT}")


if __name__ == "__main__":
    main()
