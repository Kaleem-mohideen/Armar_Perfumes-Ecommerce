"""Combo pricing for the bag: find complete combos in the cart and apply the best savings."""
from dataclasses import dataclass, field

from django.core.cache import cache


def clear_offers_cache(*args, **kwargs):
    cache.delete_many(["offers:featured"])


@dataclass
class ComboMatch:
    combo: object
    times: int

    @property
    def savings(self):
        return self.combo.savings * self.times


@dataclass
class ComboResult:
    applied: list = field(default_factory=list)      # [ComboMatch]
    suggestions: list = field(default_factory=list)  # [(combo, missing ComboItems)]

    @property
    def discount(self):
        return sum((m.savings for m in self.applied), 0)

    @property
    def label(self):
        return ", ".join(f"{m.combo.name}{' ×' + str(m.times) if m.times > 1 else ''}" for m in self.applied)


def evaluate(quantities):
    """
    quantities: {variant_id: qty}. Combos are matched greedily, best saving first,
    each bottle counting towards one combo only. Two queries (+ prefetches).
    """
    from .models import Combo

    result = ComboResult()
    if not quantities:
        return result
    combos = list(Combo.objects.live().filter(items__variant_id__in=list(quantities)).distinct().with_items_light())
    remaining = dict(quantities)
    for combo in sorted(combos, key=lambda c: -c.savings):
        items = combo.item_list
        if not items or not combo.savings:
            continue
        times = min(remaining.get(item.variant_id, 0) // item.quantity for item in items)
        if times:
            result.applied.append(ComboMatch(combo, times))
            for item in items:
                remaining[item.variant_id] -= item.quantity * times
    applied_ids = {m.combo.pk for m in result.applied}
    for combo in combos:
        if combo.pk in applied_ids or not combo.is_available:
            continue
        missing = [i for i in combo.item_list if quantities.get(i.variant_id, 0) < i.quantity]
        if missing and len(missing) < len(combo.item_list):
            result.suggestions.append((combo, missing))
    return result
