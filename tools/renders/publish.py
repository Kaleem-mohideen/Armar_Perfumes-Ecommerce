"""Optimise rendered images and copy them into the Django project."""
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
PROJ = HERE.parent.parent
CAT = {"oud": "oud-collection", "floral": "floral-attars", "heritage": "heritage-attars", "fresh": "fresh-modern", "gift": "gift-sets"}

def save(src, dst, size=None, quality=80, crop=None):
    """crop = (left, top, right, bottom) as fractions of the image."""
    if not src.exists():
        print("missing", src.name); return
    im = Image.open(src).convert("RGB")
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
    print(f"{dst.relative_to(PROJ)}  {dst.stat().st_size // 1024} KB")

for name in ["oud", "rose", "showroom"]:
    save(OUT / f"hero-{name}.jpg", PROJ / f"static/img/hero/hero-{name}.jpg", quality=78)
    save(OUT / f"hero-{name}-mobile.jpg", PROJ / f"static/img/hero/hero-{name}-mobile.jpg", quality=76)
for f in OUT.glob("product-*.jpg"):
    slug = f.stem.replace("product-", "")
    save(f, PROJ / f"catalog/demo_media/products/{slug}.jpg", quality=80)
for key, slug in CAT.items():
    save(OUT / f"category-{key}.jpg", PROJ / f"catalog/demo_media/categories/{slug}.jpg", quality=80)
for fam in ["woody", "floral", "oriental", "fresh", "spicy"]:
    save(OUT / f"family-{fam}.jpg", PROJ / f"static/img/families/{fam}.jpg", quality=78)
save(OUT / "editorial-atelier.jpg", PROJ / "static/img/editorial/atelier.jpg", quality=80, crop=(0, 0.08, 1, 0.84))
save(OUT / "editorial-gifting.jpg", PROJ / "static/img/editorial/gifting.jpg", quality=82, crop=(0.2, 0.12, 0.82, 0.86))
save(OUT / "product-discovery-coffret.jpg", PROJ / "static/img/editorial/discovery.jpg", quality=80)


# Ingredient photographs for fragrance notes → static/img/notes/photos/<key>.webp
ING = OUT.parent / "ing_out" if (OUT.parent / "ing_out").exists() else OUT
for src in sorted(ING.glob("*.jpg")):
    if src.stem.startswith(("hero", "product", "category", "family", "editorial")):
        continue
    dst = PROJ / "static" / "img" / "notes" / "photos" / f"{src.stem}.webp"
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    w, h = im.size
    side = int(min(w, h) * 0.86)                      # tighten the framing for the round bubbles
    left, top = (w - side) // 2, int((h - side) * 0.55)
    im.crop((left, top, left + side, top + side)).resize((192, 192), Image.LANCZOS).save(dst, "WEBP", quality=80, method=6)
