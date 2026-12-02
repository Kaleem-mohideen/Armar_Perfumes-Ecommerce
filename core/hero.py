"""Homepage hero slides: admin-managed, with built-in defaults so the
homepage always opens with a full-width banner."""
from django.core.cache import cache
from django.templatetags.static import static
from django.urls import reverse
from django.utils.translation import gettext as _

from catalog.models import Category

from .models import HeroSlide


def _slide_dict(slide):
    return {
        "eyebrow": slide.eyebrow,
        "title": slide.title,
        "highlight": slide.highlight,
        "subtitle": slide.subtitle,
        "image": slide.image_url,
        "mobile_image": slide.mobile_image_url or slide.image_url,
        "alt": slide.image_alt or slide.title,
        "button_label": slide.button_label or _("Shop now"),
        "url": slide.get_url(),
        "secondary_label": slide.secondary_label,
        "secondary_url": reverse("catalog:scent_finder"),
        "theme": slide.text_theme,
        "align": slide.align,
    }


def _category_url(slug, fallback):
    category = Category.objects.active().filter(slug=slug).first()
    return category.get_absolute_url() if category else fallback


def default_slides():
    shop = reverse("catalog:product_list")
    finder = reverse("catalog:scent_finder")
    return [
        {
            "eyebrow": _("The Oud Collection"),
            "title": _("Rare oud,"),
            "highlight": _("slowly distilled."),
            "subtitle": _("Aged agarwood, saffron and amber — deep, resinous attars crafted to linger from dusk till dawn."),
            "image": static("img/hero/hero-oud.jpg"),
            "mobile_image": static("img/hero/hero-oud-mobile.jpg"),
            "alt": _("Oud attar bottles on emerald marble plinths with agarwood and smoke"),
            "button_label": _("Shop now"),
            "url": _category_url("oud-collection", f"{shop}?scent=woody"),
            "secondary_label": _("Find your scent"),
            "secondary_url": finder,
            "theme": "light",
            "align": "left",
        },
        {
            "eyebrow": _("Floral Attars"),
            "title": _("Taif rose,"),
            "highlight": _("in full bloom."),
            "subtitle": _("Dew-kissed petals distilled over sandalwood — romantic, luminous and utterly alcohol-free."),
            "image": static("img/hero/hero-rose.jpg"),
            "mobile_image": static("img/hero/hero-rose-mobile.jpg"),
            "alt": _("Rose attar bottle on blush silk with red roses and scattered petals"),
            "button_label": _("Shop now"),
            "url": _category_url("floral-attars", f"{shop}?scent=floral"),
            "secondary_label": _("View bestsellers"),
            "secondary_url": f"{shop}?bestseller=1",
            "theme": "dark",
            "align": "left",
        },
        {
            "eyebrow": _("The Atelier"),
            "title": _("Step inside"),
            "highlight": _("our fragrance salon."),
            "subtitle": _("Heritage attars and modern oils, presented like jewels. Explore every signature in one place."),
            "image": static("img/hero/hero-showroom.jpg"),
            "mobile_image": static("img/hero/hero-showroom-mobile.jpg"),
            "alt": _("Perfume boutique with bottles displayed in gold-trimmed emerald arches"),
            "button_label": _("Shop now"),
            "url": shop,
            "secondary_label": _("Find your scent"),
            "secondary_url": finder,
            "theme": "light",
            "align": "left",
        },
    ]


CACHE_KEY = "home:hero-slides"


def hero_slides():
    """Cached list of slide dicts; cleared automatically when slides or collections change."""
    def build():
        slides = [_slide_dict(s) for s in HeroSlide.objects.active()]
        return slides or default_slides()

    return cache.get_or_set(CACHE_KEY, build, 600)


def clear_hero_cache(*args, **kwargs):
    cache.delete_many([CACHE_KEY, "home:collections"])
