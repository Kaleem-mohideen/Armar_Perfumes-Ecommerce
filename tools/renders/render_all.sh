#!/bin/bash
cd "$(dirname "$0")"
PY=${BLENDER_PYTHON:-python3.11}
r() { local name=$1; shift; if [ -f out/$name.jpg ]; then return; fi; local t=$(date +%s); $PY scenes.py "$@" out/$name.jpg > logs/$name.log 2>&1; echo "$name $(( $(date +%s) - t ))s $(ls -la out/$name.jpg 2>/dev/null | awk '{print $5}')" >> progress.txt; }
mkdir -p logs out
r hero-oud hero_oud --w 1920 --h 1080 --samples 56
r hero-rose hero_rose --w 1920 --h 1080 --samples 56
r hero-showroom hero_showroom --w 1920 --h 1080 --samples 56
r hero-oud-mobile hero_oud --w 1080 --h 1440 --samples 48 --variant mobile
r hero-rose-mobile hero_rose --w 1080 --h 1440 --samples 48 --variant mobile
r hero-showroom-mobile hero_showroom --w 1080 --h 1440 --samples 48 --variant mobile
for p in royal-oud oud-al-layl amber-noir taifi-rose mogra-nights jannat-ul-firdaus shamama mitti hina kesar-chandan musk-al-tahara citrus-vetiver saffron-leather; do
  r product-$p product_$p --w 720 --h 900 --samples 40 --variant main
done
r product-discovery-coffret gift --w 720 --h 900 --samples 40 --variant main
for t in oud floral heritage fresh; do r category-$t group_$t --w 800 --h 1000 --samples 40; done
r category-gift gift --w 800 --h 1000 --samples 40 --variant alt
for f in woody floral oriental fresh spicy; do r family-$f family_$f --w 720 --h 900 --samples 40; done
r editorial-atelier atelier --w 1000 --h 1250 --samples 44
r editorial-gifting gifting --w 1400 --h 980 --samples 44
for p in royal-oud oud-al-layl amber-noir taifi-rose mogra-nights jannat-ul-firdaus shamama mitti hina kesar-chandan musk-al-tahara citrus-vetiver saffron-leather; do
  r product-$p-detail product_$p --w 720 --h 900 --samples 36 --variant alt
done
r product-discovery-coffret-detail gift --w 720 --h 900 --samples 36 --variant alt
echo ALLDONE >> progress.txt
