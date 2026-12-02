"""Shared factories for the test-suite (kept tiny and dependency-free)."""
from decimal import Decimal

from catalog.models import Category, Note, NoteFamily, Product, ProductNote, ProductVariant


def make_note(name, family="Woody", icon="wood", color="#8A5A3B", description=""):
    fam, _ = NoteFamily.objects.get_or_create(name=family, defaults={"color": color, "icon": icon})
    note, _ = Note.objects.get_or_create(name=name, defaults={"family": fam, "description": description})
    return note


def make_product(name="Royal Oud", stock=10, price="1000", category=None, notes=None, **extra):
    """notes = {"top": ["Saffron"], "heart": [("Oud", 5)], "base": [...]} — name or (name, intensity)."""
    category = category or Category.objects.get_or_create(name="Oud Collection")[0]
    product = Product.objects.create(
        name=name, sku=extra.pop("sku", name.upper().replace(" ", "-")), category=category,
        scent_profile=extra.pop("scent_profile", "woody"), **extra,
    )
    variant = ProductVariant.objects.create(
        product=product, label="6 ml", volume_ml=Decimal("6"), price=Decimal(price), stock_quantity=stock,
    )
    layers = {"top": ProductNote.Layer.TOP, "heart": ProductNote.Layer.HEART, "base": ProductNote.Layer.BASE}
    for layer, items in (notes or {}).items():
        for order, item in enumerate(items):
            note_name, intensity = item if isinstance(item, tuple) else (item, 3)
            ProductNote.objects.create(product=product, note=make_note(note_name), layer=layers[layer],
                                       intensity=intensity, display_order=order)
    return product, variant
