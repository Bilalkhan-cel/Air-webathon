"""Specialities (with Urdu names and symptom words for the voice agent) and areas of Rawalpindi/Islamabad."""

SPECIALTIES = {
    "general": {"en": "General physician", "ur": "جنرل فزیشن", "icon": "stetho",
                "words": ["general", "جنرل", "عام ڈاکٹر", "فزیشن", "physician", "بخار", "bukhar", "fever", "کھانسی", "khansi",
                          "cough", "نزلہ", "zukam", "flu", "پیٹ", "pait", "stomach", "کمزوری", "شوگر", "sugar"]},
    "child": {"en": "Child specialist", "ur": "بچوں کا ڈاکٹر", "icon": "baby", "names": 99,
              "words": ["child", "children", "bacha", "bachay", "bachon", "baby", "بچہ", "بچے", "بچوں", "بچی", "نومولود",
                        "pediatric", "paeds"]},
    "heart": {"en": "Cardiologist", "ur": "دل کا ڈاکٹر", "icon": "heart",
              "words": ["heart", "dil", "دل", "cardio", "سینے", "seenay", "chest", "بلڈ پریشر", "bp", "blood pressure",
                        "دھڑکن"]},
    "skin": {"en": "Dermatologist", "ur": "جلد کا ڈاکٹر", "icon": "skin",
             "words": ["skin", "jild", "جلد", "خارش", "kharish", "دانے", "danay", "acne", "derma", "بال", "hair", "الرجی",
                       "allergy"]},
    "gynae": {"en": "Gynaecologist", "ur": "گائناکالوجسٹ", "icon": "female",
              "words": ["gynae", "gyne", "گائنی", "lady doctor", "لیڈی ڈاکٹر", "حمل", "hamal", "pregnancy", "pregnant",
                        "خواتین", "عورت"]},
    "dental": {"en": "Dentist", "ur": "دانتوں کا ڈاکٹر", "icon": "tooth",
               "words": ["dentist", "dental", "daant", "دانت", "داڑھ", "darh", "tooth", "teeth", "مسوڑھے"]},
    "ent": {"en": "ENT specialist", "ur": "ناک کان گلا", "icon": "ear",
            "words": ["ent", "کان", "kaan", "گلا", "gala", "ناک", "naak", "ear", "throat", "nose", "ٹانسل", "tonsil"]},
    "eye": {"en": "Eye specialist", "ur": "آنکھوں کا ڈاکٹر", "icon": "eye",
            "words": ["eye", "eyes", "ankh", "آنکھ", "آنکھوں", "نظر", "nazar", "عینک", "ainak"]},
    "bones": {"en": "Orthopaedic", "ur": "ہڈیوں کا ڈاکٹر", "icon": "bone",
              "words": ["bone", "bones", "haddi", "ہڈی", "ہڈیوں", "جوڑ", "joint", "کمر", "kamar", "back pain", "گھٹنے",
                        "knee", "ortho"]},
}

# area -> (city, lat, lng)
AREAS = {
    "G-9 Markaz": ("Islamabad", 33.6938, 73.0300),
    "F-10 Markaz": ("Islamabad", 33.6950, 73.0130),
    "F-7 Jinnah Super": ("Islamabad", 33.7215, 73.0520),
    "I-8 Markaz": ("Islamabad", 33.6680, 73.0750),
    "Blue Area": ("Islamabad", 33.7100, 73.0600),
    "Bahria Town Phase 4": ("Rawalpindi", 33.5280, 73.0950),
    "DHA Phase 2": ("Islamabad", 33.5280, 73.1530),
    "Satellite Town": ("Rawalpindi", 33.6390, 73.0710),
    "Saddar": ("Rawalpindi", 33.5960, 73.0500),
    "Chaklala Scheme 3": ("Rawalpindi", 33.5900, 73.0830),
    "PWD Housing": ("Rawalpindi", 33.5700, 73.1400),
    "Gulraiz": ("Rawalpindi", 33.6050, 73.1000),
}

AREA_UR = {
    "G-9 Markaz": "جی نائن مرکز", "F-10 Markaz": "ایف ٹین مرکز", "F-7 Jinnah Super": "ایف سیون جناح سپر",
    "I-8 Markaz": "آئی ایٹ مرکز", "Blue Area": "بلیو ایریا", "Bahria Town Phase 4": "بحریہ ٹاؤن فیز فور",
    "DHA Phase 2": "ڈی ایچ اے فیز ٹو", "Satellite Town": "سیٹلائٹ ٹاؤن", "Saddar": "صدر",
    "Chaklala Scheme 3": "چکلالہ سکیم تھری", "PWD Housing": "پی ڈبلیو ڈی", "Gulraiz": "گلریز",
}

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKDAYS_UR = {"Mon": "پیر", "Tue": "منگل", "Wed": "بدھ", "Thu": "جمعرات", "Fri": "جمعہ", "Sat": "ہفتہ", "Sun": "اتوار"}

PLANS = {
    "trial": {"name": "Free trial", "price": 0, "tokens": 300, "features": ["Online & voice booking", "Live queue", "Patient history"]},
    "basic": {"name": "Basic", "price": 2500, "tokens": 1000,
              "features": ["Everything in trial", "Online fee collection", "Earnings reports"]},
    "pro": {"name": "Pro", "price": 4500, "tokens": None,
            "features": ["Everything in Basic", "Unlimited tokens", "No-show insights", "Priority listing"]},
}


def spec_name(key, lang="en"):
    s = SPECIALTIES.get(key)
    return (s["ur"] if lang == "ur" else s["en"]) if s else key
