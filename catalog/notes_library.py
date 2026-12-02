"""
Default olfactive library: note families (accords) and notes with their
illustrated icons (static/img/notes/<icon>.svg), colours and customer-friendly
descriptions. Used by the data migration and `seed_store`; everything is
editable afterwards in the admin (Catalogue → Notes / Note families).

Pure Python on purpose — safe to import from migrations.
"""

# key: (name, colour, icon, description, order)
FAMILIES = {
    "citrus": ("Citrus", "#E9B824", "lemon", "Zesty, sparkling and bright — like peeling fresh fruit.", 1),
    "floral": ("Floral", "#D8708C", "rose", "Petals and blossoms — romantic, soft or heady.", 2),
    "woody": ("Woody", "#8A5A3B", "wood", "Dry, warm woods — calm, grounded and elegant.", 3),
    "spicy": ("Spicy", "#C4542E", "cinnamon", "Warm spices that glow on the skin.", 4),
    "amber": ("Amber & Resins", "#D08A2E", "amber", "Golden resins and incense — rich, cosy, opulent.", 5),
    "musky": ("Musky", "#A99BBE", "musk", "Soft, clean skin-like warmth.", 6),
    "gourmand": ("Sweet & Gourmand", "#B0784A", "vanilla", "Edible sweetness — vanilla, honey, tonka.", 7),
    "green": ("Green", "#5E9A4B", "leaf", "Crushed leaves and stems — fresh and natural.", 8),
    "aquatic": ("Fresh & Aquatic", "#4C9DC2", "water", "Rain, air and water — airy and clean.", 9),
    "fruity": ("Fruity", "#C9465E", "berries", "Juicy fruit — playful and vibrant.", 10),
    "earthy": ("Earthy", "#9C7552", "earth", "Petrichor, clay and roots — nostalgic and grounding.", 11),
    "leather": ("Leather", "#6B4226", "leather", "Smooth suede to smoky leather — bold and refined.", 12),
    "powdery": ("Powdery", "#D6AFC6", "powder", "Soft, velvety and cosmetic — like iris or face powder.", 13),
    "aromatic": ("Aromatic & Herbal", "#6F8F7A", "herbs", "Herbs and lavender — crisp, clean and calming.", 14),
}

# name: (family, icon, description)
NOTES = {
    # citrus
    "Lemon": ("citrus", "lemon", "Sharp, juicy and sunny."),
    "Bergamot": ("citrus", "bergamot", "Bright citrus with a soft, tea-like bitterness."),
    "Orange": ("citrus", "orange", "Sweet, juicy and cheerful."),
    "Mandarin": ("citrus", "orange", "Sweet, tender citrus peel."),
    "Grapefruit": ("citrus", "grapefruit", "Tangy, pink and refreshing."),
    "Lime": ("citrus", "lime", "Zingy green citrus."),
    "Citrus": ("citrus", "lemon", "A sparkling burst of fresh citrus peel."),
    # floral
    "Rose": ("floral", "rose", "Velvety, romantic petals."),
    "Taif Rose": ("floral", "rose", "The prized Arabian rose — honeyed, dewy and deep."),
    "Jasmine": ("floral", "jasmine", "Heady white flowers, sensual and warm."),
    "Jasmine Sambac": ("floral", "jasmine", "Creamy, intoxicating night-blooming jasmine."),
    "Mogra": ("floral", "jasmine", "India's beloved jasmine — fresh, sweet and heady."),
    "Lily": ("floral", "lily", "Fresh, green and luminous."),
    "Iris": ("powdery", "iris", "Soft, powdery and cool, like fine suede."),
    "Geranium": ("floral", "geranium", "Rosy and minty at the same time."),
    "Neroli": ("floral", "blossom", "Orange blossom — fresh, honeyed and clean."),
    "Orange Blossom": ("floral", "blossom", "White petals with a honeyed glow."),
    "White Florals": ("floral", "blossom", "A clean bouquet of white petals."),
    "Tuberose": ("floral", "blossom", "Creamy, lush and heady."),
    "Lavender": ("aromatic", "lavender", "Herbal, clean and calming."),
    "Henna": ("earthy", "henna", "Green, hay-like and slightly leathery."),
    # woody
    "Oud": ("woody", "oud", "Resinous agarwood — smoky, deep and precious."),
    "Cambodian Oud": ("woody", "oud", "Sweet, fruity and smooth oud."),
    "Hindi Oud": ("woody", "oud", "Animalic, smoky and bold oud."),
    "Sandalwood": ("woody", "sandalwood", "Creamy, milky and soothing wood."),
    "Mysore Sandalwood": ("woody", "sandalwood", "The legendary creamy sandalwood of Mysore."),
    "Cedar": ("woody", "cedar", "Dry, pencil-shaving wood."),
    "Vetiver": ("woody", "vetiver", "Earthy, smoky grass roots."),
    "Patchouli": ("woody", "patchouli", "Dark, earthy and slightly sweet."),
    "Cashmere Woods": ("woody", "sandalwood", "Soft, fuzzy and warm woods."),
    "Oakmoss": ("green", "moss", "Damp forest floor — green and mossy."),
    # spicy
    "Saffron": ("spicy", "saffron", "Luxurious, leathery and honeyed spice."),
    "Cardamom": ("spicy", "cardamom", "Cool, aromatic and slightly sweet."),
    "Clove": ("spicy", "clove", "Warm, sweet and medicinal spice."),
    "Cinnamon": ("spicy", "cinnamon", "Sweet and warming bark."),
    "Black Pepper": ("spicy", "pepper", "Dry, crackling spice."),
    "Pink Pepper": ("spicy", "pepper", "Rosy, sparkling spice."),
    "Spices": ("spicy", "cinnamon", "A warm blend of oriental spices."),
    "Herbs": ("aromatic", "herbs", "Fresh, green herbs."),
    "Mint": ("aromatic", "mint", "Cool and invigorating."),
    # amber & resins
    "Amber": ("amber", "amber", "Warm, golden and enveloping."),
    "Labdanum": ("amber", "resin", "Dark, leathery amber resin."),
    "Incense": ("amber", "incense", "Smoky, spiritual and mysterious."),
    "Benzoin": ("amber", "resin", "Vanilla-like balsamic resin."),
    # musk
    "Musk": ("musky", "musk", "Warm, skin-like softness."),
    "White Musk": ("musky", "musk", "Clean, fluffy, freshly washed linen."),
    "Aldehydes": ("musky", "sparkle", "Fizzy, soapy sparkle."),
    # gourmand
    "Vanilla": ("gourmand", "vanilla", "Creamy, sweet and comforting."),
    "Tonka": ("gourmand", "tonka", "Almond, hay and caramel sweetness."),
    "Honey": ("gourmand", "honey", "Golden, waxy sweetness."),
    # green & fresh
    "Green Leaves": ("green", "leaf", "Freshly crushed leaves."),
    "Green Notes": ("green", "leaf", "Crisp and natural greenery."),
    "Rain Accord": ("aquatic", "rain", "Petrichor — the smell of first rain."),
    "Water": ("aquatic", "water", "Cool, clean and airy."),
    # fruity
    "Lychee": ("fruity", "lychee", "Juicy, rosy and exotic."),
    "Berries": ("fruity", "berries", "Sweet, tart forest fruit."),
    # earthy
    "Baked Earth": ("earthy", "earth", "Sun-baked clay — mineral and nostalgic."),
    # leather
    "Leather": ("leather", "leather", "Smooth, smoky leather."),
    "Suede": ("leather", "suede", "Soft, velvety leather."),
}

# All icons shipped in static/img/notes/ (admin icon picker choices)
NOTE_ICONS = [
    ("lemon", "Lemon"), ("orange", "Orange"), ("bergamot", "Bergamot"), ("grapefruit", "Grapefruit"), ("lime", "Lime"),
    ("rose", "Rose"), ("jasmine", "Jasmine"), ("lily", "Lily"), ("iris", "Iris"), ("geranium", "Geranium"),
    ("blossom", "White blossom"), ("lavender", "Lavender"), ("oud", "Oud / agarwood"), ("sandalwood", "Sandalwood"),
    ("cedar", "Cedar"), ("vetiver", "Vetiver / grass"), ("patchouli", "Patchouli"), ("moss", "Moss"), ("wood", "Wood log"),
    ("saffron", "Saffron"), ("cardamom", "Cardamom"), ("clove", "Clove"), ("cinnamon", "Cinnamon"), ("pepper", "Pepper"),
    ("henna", "Henna"), ("herbs", "Herbs"), ("mint", "Mint"), ("amber", "Amber"), ("resin", "Resin"), ("incense", "Incense"),
    ("musk", "Musk"), ("sparkle", "Sparkle / aldehydes"), ("vanilla", "Vanilla"), ("tonka", "Tonka bean"), ("honey", "Honey"),
    ("leaf", "Leaves"), ("rain", "Rain"), ("water", "Water"), ("lychee", "Lychee"), ("berries", "Berries"), ("earth", "Clay & earth"),
    ("leather", "Leather"), ("suede", "Suede"), ("powder", "Powder"),
]

# Icons that also ship with a real ingredient photograph (static/img/notes/photos/<key>.webp)
NOTE_PHOTOS = {key for key, _label in NOTE_ICONS}

SEASONS = [
    ("spring", "Spring"), ("summer", "Summer"), ("monsoon", "Monsoon"), ("autumn", "Autumn"), ("winter", "Winter"),
]
OCCASIONS = [
    ("daily", "Everyday"), ("office", "Office"), ("evening", "Evening"), ("date", "Date night"),
    ("festive", "Festive"), ("wedding", "Weddings"),
]

# Keyword → key, used to convert the old free-text season/occasion fields.
SEASON_KEYWORDS = {"spring": "spring", "summer": "summer", "monsoon": "monsoon", "rain": "monsoon", "autumn": "autumn",
                   "fall": "autumn", "winter": "winter"}
OCCASION_KEYWORDS = {"daily": "daily", "everyday": "daily", "office": "office", "work": "office", "evening": "evening",
                     "night": "evening", "date": "date", "festive": "festive", "eid": "festive", "diwali": "festive",
                     "gifting": "festive", "wedding": "wedding"}


def keys_from_text(text, mapping, all_keys=None):
    text = (text or "").lower()
    if all_keys and "all season" in text:
        return list(all_keys)
    found = []
    for word, key in mapping.items():
        if word in text and key not in found:
            found.append(key)
    return found


def note_defaults(name, fallback_family="woody"):
    """Family, icon and description for a note name (case-insensitive)."""
    for known, (family, icon, description) in NOTES.items():
        if known.lower() == name.lower():
            return family, icon, description
    lowered = name.lower()
    for known, (family, icon, description) in NOTES.items():
        if known.lower() in lowered or lowered in known.lower():
            return family, icon, ""
    return fallback_family, FAMILIES[fallback_family][2], ""
