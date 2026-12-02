# Product & campaign renders

All photography in the demo store (hero banners, product shots, collection and
scent-family images) is rendered procedurally with **Blender Cycles** from
these scripts: glass bottles with real refraction, liquid, champagne-gold caps,
marble, silk, rose petals, agarwood, smoke and studio lighting.

Replace them with real photography whenever it is available: upload images in
the admin (Products → media, Collections → image, Hero slides).

## Regenerate / add images

```bash
# Blender as a Python module (needs Python 3.11)
python3.11 -m venv .blender && .blender/bin/pip install bpy
export BLENDER_PYTHON=.blender/bin/python

# one image
$BLENDER_PYTHON scenes.py product_royal-oud out/product-royal-oud.jpg --w 720 --h 900 --samples 40 --variant main

# everything, then optimise & copy into the Django project
./render_all.sh
python3 publish.py
python ../../manage.py seed_store --reset   # re-attach images to products
```

* `lib.py`: render setup, materials (glass, liquid, gold, marble, wood, smoke…), lights, camera
* `bottles.py`: parametric bottles (`block`, `slim`, `round`, `flask`, `attar`, `hex`) with engraved labels
* `props.py`: agarwood, roses & petals, silk, water, pebbles, spices, amber, gift boxes, vials, arched niches
* `scenes.py`: hero, product, collection, scent-family and editorial scenes (`PRODUCTS` maps slugs to bottle designs)
* `ingredients.py`: photoreal ingredient shots for the fragrance-note bubbles (one scene per icon key: lemon, rose, oud, saffron…)

```bash
# ingredient photos → static/img/notes/photos/<key>.webp
mkdir -p ing_out && $BLENDER_PYTHON ingredients.py saffron ing_out/saffron.jpg --size 480 --samples 40
python3 publish.py
```
