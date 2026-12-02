"""
Product filtering for the shop — every filter lives in the querystring (GET),
so filtered pages are shareable, bookmarkable and work without JavaScript.

Query budget (see catalog/tests.py → QueryBudgetTests):
* results (also the AJAX swap): count + page + 3 prefetches
* sidebar facets (full page only): 1 grouped query for scent / wearer /
  concentration / season counts *and* the price range, + 1 query for notes
"""
from decimal import Decimal, InvalidOperation

from django.db.models import Count, Exists, F, Max, Min, OuterRef, Q, Subquery
from django.templatetags.static import static
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _

from .models import Note, Product, ProductNote, ProductVariant
from .notes_library import SEASONS

SORT_OPTIONS = [
    ("featured", _("Featured")),
    ("newest", _("New arrivals")),
    ("price_asc", _("Price: low to high")),
    ("price_desc", _("Price: high to low")),
    ("rating", _("Top rated")),
    ("name", _("Name: A–Z")),
]

SORT_ORDERING = {
    "featured": ["-is_featured", "-is_bestseller", "-created_at"],
    "newest": ["-created_at"],
    "price_asc": [F("min_price").asc(nulls_last=True), "name"],
    "price_desc": [F("min_price").desc(nulls_last=True), "name"],
    "rating": [F("avg_rating").desc(nulls_last=True), "-review_count"],
    "name": ["name"],
}

# querystring key: (model field, choices)
MULTI_FILTERS = {
    "scent": ("scent_profile", Product.ScentProfile.choices),
    "gender": ("gender", Product.Gender.choices),
    "concentration": ("concentration", Product.Concentration.choices),
}

FLAG_FILTERS = {
    "in_stock": _("In stock"),
    "on_sale": _("On sale"),
    "bestseller": _("Bestsellers"),
}

PRICE_STEP = 10  # must match step="" on the price range inputs
NOTE_FACET_LIMIT = 14


def search_products(queryset, query):
    """Search name, description, collection and fragrance notes (via EXISTS, no duplicate rows)."""
    query = (query or "").strip()
    if not query:
        return queryset
    condition = Q()
    for term in query.split()[:5]:
        has_note = Exists(ProductNote.objects.filter(product=OuterRef("pk"), note__name__icontains=term))
        condition &= (
            Q(name__icontains=term)
            | Q(short_description__icontains=term)
            | Q(category__name__icontains=term)
            | Q(sku__iexact=term)
            | has_note
        )
    return queryset.filter(condition)


class ProductFilter:
    def __init__(self, params, category=None):
        self.params = params
        self.category = category

    # ------------------------------------------------------------ parsed values
    @cached_property
    def query(self):
        return self.params.get("q", "").strip()[:100]

    @cached_property
    def sort(self):
        value = self.params.get("sort", "featured")
        return value if value in SORT_ORDERING else "featured"

    def _decimal(self, key):
        try:
            value = Decimal(self.params.get(key, ""))
            return value if value >= 0 else None
        except (InvalidOperation, ValueError):
            return None

    @cached_property
    def price_min(self):
        return self._decimal("price_min")

    @cached_property
    def price_max(self):
        return self._decimal("price_max")

    @cached_property
    def selected(self):
        result = {}
        for key, (_field, choices) in MULTI_FILTERS.items():
            valid = {value for value, _label in choices}
            result[key] = [v for v in self.params.getlist(key) if v in valid]
        valid_seasons = {k for k, _l in SEASONS}
        result["season"] = [v for v in self.params.getlist("season") if v in valid_seasons]
        result["note"] = [v for v in self.params.getlist("note") if v][:10]
        for key in FLAG_FILTERS:
            result[key] = self.params.get(key) == "1"
        return result

    @cached_property
    def selected_notes(self):
        """{slug: name} for the selected notes — one small query, only when a note filter is active."""
        if not self.selected["note"]:
            return {}
        return dict(Note.objects.filter(slug__in=self.selected["note"]).values_list("slug", "name"))

    # ------------------------------------------------------------ querysets
    @cached_property
    def scope(self):
        """Active products in the current collection — no annotations (cheap)."""
        qs = Product.objects.active()
        if self.category:
            qs = qs.filter(category=self.category)
        return qs

    @cached_property
    def qs(self):
        """Filtered, sorted listing queryset (evaluated lazily by the paginator)."""
        qs = search_products(self.scope, self.query)
        for key, (field, _choices) in MULTI_FILTERS.items():
            if self.selected[key]:
                qs = qs.filter(**{f"{field}__in": self.selected[key]})
        if self.selected["season"]:
            season_q = Q()
            for season in self.selected["season"]:
                season_q |= Q(seasons__icontains=f'"{season}"')
            qs = qs.filter(season_q)
        if self.selected["note"]:
            # "Oud" also matches "Cambodian Oud" and "Hindi Oud".
            note_q = Q(note__slug__in=self.selected["note"])
            for name in self.selected_notes.values():
                note_q |= Q(note__name__icontains=name)
            qs = qs.filter(Exists(ProductNote.objects.filter(note_q, product=OuterRef("pk"))))
        if self.selected["bestseller"]:
            qs = qs.filter(is_bestseller=True)
        qs = (
            qs.with_listing_data()
            .select_related("category")
            .defer("description", "category__description")
            .listing_prefetches()
        )
        if self.price_min is not None:
            qs = qs.filter(min_price__gte=self.price_min)
        if self.price_max is not None:
            qs = qs.filter(min_price__lte=self.price_max)
        if self.selected["in_stock"]:
            qs = qs.filter(total_stock__gt=0)
        if self.selected["on_sale"]:
            qs = qs.filter(has_sale=True)
        return qs.order_by(*SORT_ORDERING[self.sort])

    # ------------------------------------------------------------ facets (1 grouped query)
    @cached_property
    def _facet_rows(self):
        min_price = ProductVariant.objects.filter(product=OuterRef("pk"), is_active=True).values("product") \
            .annotate(value=Min("price")).values("value")[:1]
        return list(
            self.scope.annotate(min_price=Subquery(min_price))
            .values("scent_profile", "gender", "concentration", "seasons")
            .annotate(n=Count("pk"), lo=Min("min_price"), hi=Max("min_price"))
            .order_by()
        )

    @cached_property
    def price_bounds(self):
        """(min, max) rounded outward to the slider step so the thumbs sit exactly on the ends."""
        lows = [r["lo"] for r in self._facet_rows if r["lo"] is not None]
        highs = [r["hi"] for r in self._facet_rows if r["hi"] is not None]
        low, high = int(min(lows, default=0)), int(max(highs, default=0))
        low = (low // PRICE_STEP) * PRICE_STEP
        high = -(-high // PRICE_STEP) * PRICE_STEP
        return low, max(high, low + PRICE_STEP)

    @cached_property
    def facets(self):
        counts = {key: {} for key in MULTI_FILTERS}
        season_counts = {}
        for row in self._facet_rows:
            for key, (field, _choices) in MULTI_FILTERS.items():
                counts[key][row[field]] = counts[key].get(row[field], 0) + row["n"]
            for season in row["seasons"] or []:
                season_counts[season] = season_counts.get(season, 0) + row["n"]
        facets = {}
        for key, (_field, choices) in MULTI_FILTERS.items():
            facets[key] = [
                {"value": value, "label": label, "count": counts[key].get(value, 0), "checked": value in self.selected[key]}
                for value, label in choices
                if counts[key].get(value, 0) or value in self.selected[key]
            ]
        facets["season"] = [
            {"value": value, "label": label, "count": season_counts.get(value, 0), "checked": value in self.selected["season"],
             "icon": static(f"img/notes/season-{value}.svg")}
            for value, label in SEASONS
            if season_counts.get(value, 0) or value in self.selected["season"]
        ]
        return facets

    @cached_property
    def note_facets(self):
        """Most common notes in this collection (1 query), selected ones always included."""
        notes = list(
            Note.objects.filter(product_notes__product__in=Subquery(self.scope.values("pk")))
            .annotate(count=Count("product_notes__product", distinct=True))
            .select_related("family")
            .order_by("-count", "name")[:NOTE_FACET_LIMIT]
        )
        shown = {n.slug for n in notes}
        missing = [slug for slug in self.selected["note"] if slug not in shown]
        if missing:
            notes += list(Note.objects.filter(slug__in=missing).select_related("family"))
        for note in notes:
            note.checked = note.slug in self.selected["note"]
        return notes

    # ------------------------------------------------------------ UI helpers
    @property
    def price_step(self):
        return PRICE_STEP

    @property
    def sort_options(self):
        return SORT_OPTIONS

    @property
    def flag_options(self):
        return [{"key": k, "label": v, "checked": self.selected[k]} for k, v in FLAG_FILTERS.items()]

    def _url_without(self, key, value=None):
        params = self.params.copy()
        params.pop("page", None)
        if value is None:
            params.pop(key, None)
        else:
            params.setlist(key, [v for v in params.getlist(key) if v != value])
        encoded = params.urlencode()
        return f"?{encoded}" if encoded else "?"

    @cached_property
    def chips(self):
        """Active-filter chips. Deliberately independent of the facet queries."""
        chips = []
        if self.query:
            chips.append({"label": f"“{self.query}”", "url": self._url_without("q")})
        for key, (_field, choices) in MULTI_FILTERS.items():
            labels = dict(choices)
            for value in self.selected[key]:
                chips.append({"label": labels[value], "url": self._url_without(key, value)})
        seasons = dict(SEASONS)
        for value in self.selected["season"]:
            chips.append({"label": seasons[value], "url": self._url_without("season", value)})
        if self.selected["note"]:
            names = self.selected_notes
            for slug in self.selected["note"]:
                if slug in names:
                    chips.append({"label": names[slug], "url": self._url_without("note", slug)})
        if self.price_min is not None:
            chips.append({"label": _("From ₹%(v)s") % {"v": int(self.price_min)}, "url": self._url_without("price_min")})
        if self.price_max is not None:
            chips.append({"label": _("Up to ₹%(v)s") % {"v": int(self.price_max)}, "url": self._url_without("price_max")})
        for key, label in FLAG_FILTERS.items():
            if self.selected[key]:
                chips.append({"label": label, "url": self._url_without(key)})
        return chips

    @property
    def active_count(self):
        return len(self.chips)
