"""
Scent Finder — a tiny scoring engine that turns quiz answers into
product recommendations.
"""
from django.db.models import Case, ExpressionWrapper, F, IntegerField, Q, Value, When
from django.utils.translation import gettext_lazy as _

from .models import Product

MOMENT_TO_FAMILY = {
    "garden": ["floral"],
    "fireside": ["woody", "oriental"],
    "seabreeze": ["fresh"],
    "bazaar": ["spicy", "oriental"],
    "velvet": ["oriental", "woody"],
}

OCCASION_KEYWORDS = {
    "daily": ["daily", "everyday", "office", "day"],
    "evening": ["evening", "night", "date"],
    "festive": ["festive", "wedding", "celebration", "eid", "diwali"],
    "office": ["office", "work", "daily"],
}

INTENSITY_TO_PROJECTION = {
    "soft": ["intimate", "moderate"],
    "balanced": ["moderate", "strong"],
    "bold": ["strong", "enormous"],
}

QUIZ = [
    {
        "key": "wearer",
        "question": _("Who will be wearing it?"),
        "options": [
            {"value": "men", "label": _("For him"), "hint": _("Bold, assured signatures")},
            {"value": "women", "label": _("For her"), "hint": _("Luminous, graceful trails")},
            {"value": "unisex", "label": _("For anyone"), "hint": _("Fragrance has no gender")},
        ],
    },
    {
        "key": "moment",
        "question": _("Which moment speaks to you?"),
        "options": [
            {"value": "garden", "label": _("A garden in full bloom"), "hint": _("Petals, dew, morning light")},
            {"value": "fireside", "label": _("Evening by the fireside"), "hint": _("Smoke, wood, warmth")},
            {"value": "seabreeze", "label": _("Sea breeze at dawn"), "hint": _("Citrus, air, first rain")},
            {"value": "bazaar", "label": _("A spice bazaar at dusk"), "hint": _("Saffron, cardamom, clove")},
            {"value": "velvet", "label": _("Velvet nights, amber light"), "hint": _("Musk, resin, amber")},
        ],
    },
    {
        "key": "occasion",
        "question": _("When will you wear it most?"),
        "options": [
            {"value": "daily", "label": _("Every day"), "hint": _("An easy signature")},
            {"value": "office", "label": _("At work"), "hint": _("Polished, never loud")},
            {"value": "evening", "label": _("Evenings out"), "hint": _("Dinners and date nights")},
            {"value": "festive", "label": _("Celebrations"), "hint": _("Weddings, Eid, Diwali")},
        ],
    },
    {
        "key": "intensity",
        "question": _("How should it announce you?"),
        "options": [
            {"value": "soft", "label": _("A whisper"), "hint": _("Close to the skin")},
            {"value": "balanced", "label": _("A conversation"), "hint": _("Noticed at arm's length")},
            {"value": "bold", "label": _("An entrance"), "hint": _("A trail that lingers")},
        ],
    },
]


# Quiz answer → structured occasion keys (Product.occasions)
OCCASION_MATCHES = {
    "daily": ["daily", "office"],
    "office": ["office", "daily"],
    "evening": ["evening", "date"],
    "festive": ["festive", "wedding"],
}


def score_expression(answers):
    """The whole scoring model as one SQL expression — ranking happens in the database."""
    families = MOMENT_TO_FAMILY.get(answers.get("moment"), [])
    wearer = answers.get("wearer")

    family_score = Case(
        *([When(scent_profile=families[0], then=Value(6))] if families else []),
        *([When(scent_profile__in=families[1:], then=Value(4))] if len(families) > 1 else []),
        default=Value(0), output_field=IntegerField(),
    )
    other_gender_penalty = -4 if wearer in ("men", "women") else 0
    gender_score = Case(
        When(gender=wearer or "-", then=Value(3)),
        When(gender=Product.Gender.UNISEX, then=Value(2)),
        default=Value(other_gender_penalty), output_field=IntegerField(),
    )
    occasion_q = Q()
    for key in OCCASION_MATCHES.get(answers.get("occasion"), []):
        occasion_q |= Q(occasions__icontains=f'"{key}"')
    occasion_score = Case(When(occasion_q, then=Value(2)), default=Value(0), output_field=IntegerField()) if occasion_q else Value(0)
    projection_score = Case(
        When(projection__in=INTENSITY_TO_PROJECTION.get(answers.get("intensity"), []), then=Value(2)),
        default=Value(0), output_field=IntegerField(),
    )
    bestseller_score = Case(When(is_bestseller=True, then=Value(1)), default=Value(0), output_field=IntegerField())
    stock_penalty = Case(When(total_stock__lte=0, then=Value(-5)), default=Value(0), output_field=IntegerField())
    return ExpressionWrapper(
        family_score + gender_score + occasion_score + projection_score + bestseller_score + stock_penalty,
        output_field=IntegerField(),
    )


def recommend(answers, limit=4):
    """Top matches in a single ranked query (plus the standard card prefetches)."""
    products = list(
        Product.objects.for_listing()
        .annotate(match_score=score_expression(answers))
        .order_by("-match_score", F("avg_rating").desc(nulls_last=True), "name")[:limit]
    )
    families = MOMENT_TO_FAMILY.get(answers.get("moment"), [])
    family = families[0] if families else (products[0].scent_profile if products else "")
    return family, products
