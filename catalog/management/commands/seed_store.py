"""
Populate the store with demo categories, attars, variants and reviews.

    python manage.py seed_store            # add demo data (idempotent)
    python manage.py seed_store --reset    # wipe catalogue first
"""
import random
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Category, Note, NoteFamily, Product, ProductMedia, ProductNote, ProductVariant
from catalog.notes_library import FAMILIES, NOTES, OCCASION_KEYWORDS, SEASON_KEYWORDS, SEASONS, keys_from_text, note_defaults
from core.models import HeroSlide
from offers.models import Combo, ComboItem
from reviews.models import Review

DEMO_MEDIA = Path(__file__).resolve().parents[2] / "demo_media"
HERO_DIR = Path(settings.BASE_DIR) / "static" / "img" / "hero"

CATEGORIES = [
    ("Oud Collection", "Rare agarwood, aged to perfection", "Deep, resinous ouds distilled in the traditional way."),
    ("Floral Attars", "Petals captured in oil", "Rose, jasmine and mogra distilled over sandalwood."),
    ("Heritage Attars", "Recipes passed down generations", "Classic Kannauj attars like Shamama, Mitti and Hina."),
    ("Fresh & Modern", "Light, bright and effortless", "Contemporary concentrated oils for every day."),
    ("Gift Sets", "Curated to be unwrapped", "Discovery boxes and luxurious gifting editions."),
]

# name, category, concentration, scent, gender, occasion, season, top, heart, base, longevity, projection,
# featured, bestseller, short description, price (6ml)
PRODUCTS = [
    ("Royal Oud", "Oud Collection", "attar", "woody", "unisex", "Evening, Festive", "Autumn, Winter",
     ["Saffron", "Bergamot"], ["Cambodian Oud", "Taif Rose"], ["Amber", "Sandalwood", "Musk"],
     "very_long", "strong", True, True,
     "A regal oud softened by Taif rose and warmed with saffron and amber.", 1890),
    ("Oud Al Layl", "Oud Collection", "attar", "woody", "men", "Evening, Date night", "Winter",
     ["Black Pepper", "Cardamom"], ["Hindi Oud", "Leather"], ["Vetiver", "Patchouli"],
     "very_long", "enormous", False, True,
     "Midnight oud with a smoky leather heart for unforgettable evenings.", 2290),
    ("Taifi Rose", "Floral Attars", "attar", "floral", "women", "Daily, Festive", "Spring, Summer",
     ["Pink Pepper", "Lychee"], ["Taif Rose", "Geranium"], ["White Musk", "Sandalwood"],
     "long", "moderate", True, True,
     "Dew-kissed Taif roses hand-picked at dawn, distilled over sandalwood.", 1490),
    ("Mogra Nights", "Floral Attars", "attar", "floral", "women", "Evening, Wedding", "Summer",
     ["Green Leaves"], ["Mogra", "Jasmine Sambac"], ["Musk", "Benzoin"],
     "long", "strong", True, False,
     "Intoxicating jasmine sambac blossoms woven into a creamy musk.", 1290),
    ("Shamama", "Heritage Attars", "attar", "oriental", "unisex", "Festive, Evening", "Winter",
     ["Cardamom", "Clove"], ["Saffron", "Herbs", "Spices"], ["Vetiver", "Oakmoss", "Amber"],
     "very_long", "strong", True, False,
     "A legendary Kannauj blend of over forty herbs, resins and spices.", 1690),
    ("Mitti", "Heritage Attars", "attar", "fresh", "unisex", "Daily, Office", "Monsoon, Summer",
     ["Rain Accord"], ["Baked Earth"], ["Vetiver", "Sandalwood"],
     "moderate", "intimate", False, True,
     "The scent of first rain on sun-baked earth — pure nostalgia in a bottle.", 990),
    ("Hina", "Heritage Attars", "attar", "spicy", "unisex", "Evening, Festive", "Winter",
     ["Cinnamon", "Clove"], ["Henna", "Herbs"], ["Amber", "Musk"],
     "long", "strong", False, False,
     "Warm, herbaceous henna simmered with spices — a heritage classic.", 1390),
    ("Kesar Chandan", "Heritage Attars", "attar", "spicy", "men", "Daily, Festive", "All seasons",
     ["Saffron"], ["Mysore Sandalwood"], ["Musk", "Amber"],
     "long", "moderate", True, True,
     "Golden saffron threads melting into creamy Mysore sandalwood.", 1590),
    ("Amber Noir", "Oud Collection", "concentrated_oil", "oriental", "men", "Evening, Date night", "Autumn, Winter",
     ["Bergamot", "Pink Pepper"], ["Labdanum", "Incense"], ["Amber", "Vanilla", "Tonka"],
     "very_long", "strong", False, False,
     "Smouldering amber and incense with a whisper of vanilla.", 1790),
    ("Musk Al Tahara", "Fresh & Modern", "concentrated_oil", "fresh", "unisex", "Daily, Office", "All seasons",
     ["Aldehydes"], ["White Florals"], ["White Musk", "Cashmere Woods"],
     "moderate", "intimate", False, True,
     "Clean, skin-like white musk — the scent of freshly washed linen.", 890),
    ("Citrus Vetiver", "Fresh & Modern", "concentrated_oil", "fresh", "men", "Daily, Office", "Summer",
     ["Bergamot", "Lemon", "Grapefruit"], ["Neroli", "Mint"], ["Vetiver", "Cedar"],
     "moderate", "moderate", False, False,
     "Sparkling Sicilian citrus over cool, grassy vetiver.", 1090),
    ("Saffron Leather", "Fresh & Modern", "concentrated_oil", "spicy", "men", "Evening, Office", "Autumn",
     ["Saffron", "Black Pepper"], ["Suede", "Iris"], ["Leather", "Oud"],
     "long", "strong", True, False,
     "Supple suede dusted with saffron and a quiet trail of oud.", 1490),
    ("Jannat ul Firdaus", "Floral Attars", "attar", "floral", "unisex", "Daily, Festive", "Spring",
     ["Green Notes", "Citrus"], ["Lily", "Rose", "Jasmine"], ["Sandalwood", "Musk"],
     "long", "moderate", False, True,
     "The 'garden of paradise' — a sweet, soft floral loved for generations.", 1190),
    ("Discovery Coffret", "Gift Sets", "attar", "oriental", "unisex", "Festive, Gifting", "All seasons",
     ["Saffron", "Rose"], ["Oud", "Jasmine"], ["Amber", "Musk"],
     "long", "moderate", True, True,
     "Six signature attars in 2ml vials, presented in a gold-foiled keepsake box.", 1990),
]

REVIEWS = [
    (5, "Absolutely stunning", "Opens bright and settles into the most beautiful warm skin scent. Lasted all day."),
    (5, "My new signature", "I receive compliments every single time I wear this. Worth every rupee."),
    (4, "Beautiful and long-lasting", "A little goes a long way. Projection is perfect for the office."),
    (5, "Pure luxury", "The bottle, the packaging and the scent — everything feels premium."),
    (4, "Elegant", "Very refined and not overpowering. I'd love a bigger size!"),
]

CUSTOMERS = [
    ("aisha@example.com", "Aisha", "Khan"),
    ("rohan@example.com", "Rohan", "Mehta"),
    ("fatima@example.com", "Fatima", "Siddiqui"),
    ("arjun@example.com", "Arjun", "Nair"),
]


class Command(BaseCommand):
    help = "Seed the store with demo catalogue data."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing catalogue data first.")
        parser.add_argument("--no-images", action="store_true", help="Skip attaching demo photography.")

    # ------------------------------------------------------------------ notes library
    def ensure_library(self):
        self.families = {}
        for key, (name, color, icon, description, order) in FAMILIES.items():
            self.families[key], _ = NoteFamily.objects.get_or_create(
                slug=key, defaults=dict(name=name, color=color, icon=icon, description=description, display_order=order))
        for name in NOTES:
            self.note(name, "woody")

    def note(self, name, fallback_family):
        note = Note.objects.filter(name__iexact=name).select_related("family").first()
        if note:
            return note
        family, icon, description = note_defaults(name, fallback_family)
        return Note.objects.create(name=name, family=self.families[family], icon=icon, description=description)

    # ------------------------------------------------------------------ combos
    COMBOS = [
        ("The Oud Duo", "Two ouds — one for the day, one for the night.", "percent", 15, [("royal-oud", "6 ml"), ("oud-al-layl", "6 ml")]),
        ("Rose & Oud Ritual", "The legendary Arabian pairing: Taif rose layered over oud.", "percent", 12, [("taifi-rose", "6 ml"), ("royal-oud", "3 ml")]),
        ("Heritage Trio", "Three Kannauj classics to discover in 3 ml.", "fixed_price", 1999, [("shamama", "3 ml"), ("mitti", "3 ml"), ("kesar-chandan", "3 ml")]),
        ("Everyday Fresh Pair", "Clean musk and sparkling vetiver for work and weekends.", "amount_off", 300, [("musk-al-tahara", "6 ml"), ("citrus-vetiver", "6 ml")]),
    ]

    def create_combos(self):
        created = 0
        for order, (name, tagline, kind, value, items) in enumerate(self.COMBOS):
            variants = [ProductVariant.objects.filter(product__slug=slug, label=label).first() for slug, label in items]
            if not all(variants):
                continue
            combo, was_created = Combo.objects.update_or_create(
                name=name, defaults=dict(tagline=tagline, discount_type=kind, discount_value=Decimal(value), display_order=order))
            for position, variant in enumerate(variants):
                ComboItem.objects.update_or_create(combo=combo, variant=variant, defaults={"display_order": position})
            created += was_created
        return Combo.objects.count()

    # ------------------------------------------------------------------ images
    @staticmethod
    def _file(path):
        return File(open(path, "rb"), name=path.name)

    def attach_images(self, categories):
        added = 0
        for category in categories.values():
            path = DEMO_MEDIA / "categories" / f"{category.slug}.jpg"
            if path.exists() and not category.image:
                with open(path, "rb") as fh:
                    category.image.save(path.name, File(fh), save=True)
                added += 1
        for product in Product.objects.all():
            if product.media.exists():
                continue
            for order, suffix in enumerate(["", "-detail"]):
                path = DEMO_MEDIA / "products" / f"{product.slug}{suffix}.jpg"
                if not path.exists():
                    continue
                with open(path, "rb") as fh:
                    ProductMedia.objects.create(
                        product=product, image=File(fh, name=path.name), is_primary=order == 0, display_order=order,
                        alt_text=f"{product.name} — {'detail' if order else 'bottle'}",
                    )
                added += 1
        return added

    def create_hero_slides(self, categories):
        if HeroSlide.objects.exists():
            return 0
        specs = [
            dict(key="hero-oud", eyebrow="The Oud Collection", title="Rare oud,", highlight="slowly distilled.",
                 subtitle="Aged agarwood, saffron and amber — deep, resinous attars crafted to linger from dusk till dawn.",
                 link_type=HeroSlide.LinkType.CATEGORY, category=categories.get("Oud Collection"),
                 secondary_label="Find your scent", text_theme="light",
                 alt="Oud attar bottles on emerald marble plinths with agarwood and smoke"),
            dict(key="hero-rose", eyebrow="Floral Attars", title="Taif rose,", highlight="in full bloom.",
                 subtitle="Dew-kissed petals distilled over sandalwood — romantic, luminous and utterly alcohol-free.",
                 link_type=HeroSlide.LinkType.CATEGORY, category=categories.get("Floral Attars"),
                 secondary_label="Find your scent", text_theme="dark",
                 alt="Rose attar bottle on blush silk with red roses and scattered petals"),
            dict(key="hero-showroom", eyebrow="The Atelier", title="Step inside", highlight="our fragrance salon.",
                 subtitle="Heritage attars and modern oils, presented like jewels. Explore every signature in one place.",
                 link_type=HeroSlide.LinkType.SHOP, category=None, secondary_label="Find your scent", text_theme="light",
                 alt="Perfume boutique with bottles displayed in gold-trimmed emerald arches"),
        ]
        created = 0
        for order, spec in enumerate(specs):
            desktop, mobile = HERO_DIR / f"{spec['key']}.jpg", HERO_DIR / f"{spec['key']}-mobile.jpg"
            if not desktop.exists():
                continue
            slide = HeroSlide(
                eyebrow=spec["eyebrow"], title=spec["title"], highlight=spec["highlight"], subtitle=spec["subtitle"],
                link_type=spec["link_type"], category=spec["category"], button_label="Shop now",
                secondary_label=spec["secondary_label"], text_theme=spec["text_theme"], image_alt=spec["alt"],
                display_order=order,
            )
            with open(desktop, "rb") as fh:
                slide.image.save(desktop.name, File(fh), save=False)
            if mobile.exists():
                with open(mobile, "rb") as fh:
                    slide.mobile_image.save(mobile.name, File(fh), save=False)
            slide.save()
            created += 1
        return created

    @transaction.atomic
    def handle(self, *args, **options):
        random.seed(7)
        if options["reset"]:
            Combo.objects.all().delete()
            ProductNote.objects.all().delete()
            for media in ProductMedia.objects.all():
                media.image.delete(save=False)
            HeroSlide.objects.all().delete()
            Review.objects.all().delete()
            ProductMedia.objects.all().delete()
            ProductVariant.objects.all().delete()
            Product.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write("Catalogue cleared.")

        self.ensure_library()
        categories = {}
        for order, (name, tagline, description) in enumerate(CATEGORIES):
            categories[name], _ = Category.objects.update_or_create(
                name=name, defaults={"tagline": tagline, "description": description, "display_order": order},
            )

        User = get_user_model()
        customers = []
        for email, first, last in CUSTOMERS:
            user, created = User.objects.get_or_create(email=email, defaults={"first_name": first, "last_name": last, "email_verified": True})
            if created:
                user.set_unusable_password()
                user.save()
            customers.append(user)

        for index, row in enumerate(PRODUCTS):
            (name, category, concentration, scent, gender, occasion, season, top, heart, base,
             longevity, projection, featured, bestseller, short, price) = row
            product, _ = Product.objects.update_or_create(
                sku=f"AF-{index + 1:03d}",
                defaults=dict(
                    name=name, category=categories[category], concentration=concentration,
                    scent_profile=scent, gender=gender,
                    seasons=keys_from_text(season, SEASON_KEYWORDS, [k for k, _l in SEASONS]),
                    occasions=keys_from_text(occasion, OCCASION_KEYWORDS),
                    longevity=longevity, projection=projection, is_featured=featured, is_bestseller=bestseller,
                    short_description=short,
                    description=(
                        f"{short}\n\nHand-blended in small batches and aged for weeks before bottling, "
                        f"{name} is completely alcohol-free. Apply a single swipe to the pulse points — "
                        "the warmth of your skin slowly unfolds each layer of the composition."
                    ),
                ),
            )
            fallback = {"woody": "woody", "floral": "floral", "oriental": "amber", "fresh": "aquatic", "spicy": "spicy"}[scent]
            for layer, names in ((ProductNote.Layer.TOP, top), (ProductNote.Layer.HEART, heart), (ProductNote.Layer.BASE, base)):
                for order, note_name in enumerate(names):
                    ProductNote.objects.update_or_create(
                        product=product, note=self.note(note_name, fallback), layer=layer,
                        defaults={"display_order": order, "intensity": max(2, 5 - order)},
                    )
            price = Decimal(price)
            if category == "Gift Sets":
                sizes = [("6 × 2 ml", Decimal("12"), price)]
            else:
                sizes = [
                    ("3 ml", Decimal("3"), (price * Decimal("0.55")).quantize(Decimal("1"))),
                    ("6 ml", Decimal("6"), price),
                    ("12 ml", Decimal("12"), (price * Decimal("1.75")).quantize(Decimal("1"))),
                ]
            for position, (label, volume, amount) in enumerate(sizes):
                on_sale = index % 4 == 1 and position == 1
                stock = 0 if (index == 10 and position == 2) else (3 if index % 5 == 2 else random.randint(8, 40))
                ProductVariant.objects.update_or_create(
                    product=product, label=label,
                    defaults=dict(
                        volume_ml=volume, price=amount, stock_quantity=stock,
                        compare_at_price=(amount * Decimal("1.25")).quantize(Decimal("1")) if on_sale else None,
                    ),
                )
            for user in random.sample(customers, k=random.randint(1, 4)):
                rating, title, body = random.choice(REVIEWS)
                Review.objects.update_or_create(
                    product=product, user=user,
                    defaults=dict(rating=rating, title=title, body=body, is_verified_purchase=random.random() > 0.3),
                )

        # Age the catalogue so only the latest few products show as "New".
        from datetime import timedelta

        from django.utils import timezone

        for index, product in enumerate(Product.objects.filter(sku__startswith="AF-").order_by("sku")):
            age = timedelta(days=120 + index) if index < len(PRODUCTS) - 4 else timedelta(days=index - 8)
            Product.objects.filter(pk=product.pk).update(created_at=timezone.now() - age)

        combos = self.create_combos()
        self.stdout.write(f"{combos} combo offers ready.")

        if not options["no_images"]:
            images = self.attach_images(categories)
            slides = self.create_hero_slides(categories)
            self.stdout.write(f"Attached {images} demo photographs and created {slides} hero slides.")

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Category.objects.count()} categories, {Product.objects.count()} products, "
            f"{ProductVariant.objects.count()} variants and {Review.objects.count()} reviews."
        ))
