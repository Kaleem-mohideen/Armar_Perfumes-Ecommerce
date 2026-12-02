"""
Indian states / union territories and a PIN-code → state lookup.

The first digits of a PIN identify the postal circle (India Post). Three-digit
prefixes are checked first, then two-digit ones — precise enough to pre-select
the state as soon as a customer types their PIN (they can always change it).
"""
STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana",
    "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
    "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana",
    "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
]
UNION_TERRITORIES = [
    "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
    "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
]
ALL_REGIONS = STATES + UNION_TERRITORIES

STATE_CHOICES = [
    ("", "Select state / UT"),
    ("States", [(s, s) for s in STATES]),
    ("Union Territories", [(u, u) for u in UNION_TERRITORIES]),
]

# prefix → state. Longest matching prefix wins.
PIN_PREFIXES = {
    "11": "Delhi",
    "12": "Haryana", "13": "Haryana",
    "14": "Punjab", "15": "Punjab", "16": "Punjab", "160": "Chandigarh",
    "17": "Himachal Pradesh",
    "18": "Jammu and Kashmir", "19": "Jammu and Kashmir", "194": "Ladakh",
    "20": "Uttar Pradesh", "21": "Uttar Pradesh", "22": "Uttar Pradesh", "23": "Uttar Pradesh", "24": "Uttar Pradesh",
    "25": "Uttar Pradesh", "26": "Uttar Pradesh", "27": "Uttar Pradesh", "28": "Uttar Pradesh",
    "244": "Uttarakhand", "246": "Uttarakhand", "247": "Uttarakhand", "248": "Uttarakhand", "249": "Uttarakhand",
    "262": "Uttarakhand", "263": "Uttarakhand",
    "30": "Rajasthan", "31": "Rajasthan", "32": "Rajasthan", "33": "Rajasthan", "34": "Rajasthan",
    "36": "Gujarat", "37": "Gujarat", "38": "Gujarat", "39": "Gujarat", "396": "Gujarat",
    "3961": "Dadra and Nagar Haveli and Daman and Diu", "3962": "Dadra and Nagar Haveli and Daman and Diu",
    "40": "Maharashtra", "41": "Maharashtra", "42": "Maharashtra", "43": "Maharashtra", "44": "Maharashtra",
    "403": "Goa",
    "45": "Madhya Pradesh", "46": "Madhya Pradesh", "47": "Madhya Pradesh", "48": "Madhya Pradesh",
    "49": "Chhattisgarh",
    "50": "Telangana",
    "51": "Andhra Pradesh", "52": "Andhra Pradesh", "53": "Andhra Pradesh",
    "56": "Karnataka", "57": "Karnataka", "58": "Karnataka", "59": "Karnataka",
    "60": "Tamil Nadu", "61": "Tamil Nadu", "62": "Tamil Nadu", "63": "Tamil Nadu", "64": "Tamil Nadu",
    "605": "Puducherry", "6096": "Puducherry",
    "67": "Kerala", "68": "Kerala", "69": "Kerala", "6825": "Lakshadweep", "6733": "Puducherry",
    "70": "West Bengal", "71": "West Bengal", "72": "West Bengal", "73": "West Bengal", "74": "West Bengal",
    "737": "Sikkim", "744": "Andaman and Nicobar Islands",
    "75": "Odisha", "76": "Odisha", "77": "Odisha",
    "78": "Assam",
    "790": "Arunachal Pradesh", "791": "Arunachal Pradesh", "792": "Arunachal Pradesh",
    "793": "Meghalaya", "794": "Meghalaya", "795": "Manipur", "796": "Mizoram",
    "797": "Nagaland", "798": "Nagaland", "799": "Tripura",
    "80": "Bihar", "81": "Bihar", "82": "Bihar", "83": "Bihar", "84": "Bihar", "85": "Bihar",
    "813": "Jharkhand", "814": "Jharkhand", "815": "Jharkhand", "816": "Jharkhand", "822": "Jharkhand",
    "825": "Jharkhand", "826": "Jharkhand", "827": "Jharkhand", "828": "Jharkhand", "829": "Jharkhand",
    "831": "Jharkhand", "832": "Jharkhand", "833": "Jharkhand", "834": "Jharkhand", "835": "Jharkhand",
}


def state_for_pin(pin):
    pin = "".join(ch for ch in str(pin or "") if ch.isdigit())
    if len(pin) != 6 or pin[0] == "0":
        return ""
    for length in (4, 3, 2):
        state = PIN_PREFIXES.get(pin[:length])
        if state:
            return state
    return ""
