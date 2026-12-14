"""Référentiel scolaire tunisien. À faire vérifier contre les programmes officiels."""


def item(code: str, ar: str, fr: str, en: str) -> dict[str, str]:
    return {"code": code, "ar": ar, "fr": fr, "en": en}


_YEARS_AR = ["الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة", "السادسة"]
_YEARS_AR += ["السابعة", "الثامنة", "التاسعة"]


def _ordinal(n: int) -> tuple[str, str]:
    fr = "1ère" if n == 1 else f"{n}ème"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(n, "th")
    en = f"{n}{suffix}"
    return fr, en


def _basic(n: int) -> dict[str, str]:
    fr, en = _ordinal(n)
    ar = f"السنة {_YEARS_AR[n - 1]} أساسي"
    return item(f"b{n}", ar, f"{fr} année de base", f"{en} year of basic education")


def _secondary(n: int) -> dict[str, str]:
    fr, en = _ordinal(n)
    ar = f"السنة {_YEARS_AR[n - 1]} ثانوي"
    if n == 4:
        return item("s4", "الرابعة ثانوي (الباكالوريا)", "Baccalauréat", "Baccalaureate year")
    return item(f"s{n}", ar, f"{fr} année secondaire", f"{en} year of secondary education")


LEVELS = [_basic(n) for n in range(1, 10)] + [_secondary(n) for n in range(1, 5)]

SUBJECTS = [
    item("arabic", "العربية", "Arabe", "Arabic"),
    item("french", "الفرنسية", "Français", "French"),
    item("english", "الإنقليزية", "Anglais", "English"),
    item("math", "الرياضيات", "Mathématiques", "Mathematics"),
    item("science_awakening", "الإيقاظ العلمي", "Éveil scientifique", "Elementary science"),
    item(
        "life_sciences", "علوم الحياة والأرض", "Sciences de la vie et de la terre", "Life sciences"
    ),
    item("physics", "العلوم الفيزيائية", "Sciences physiques", "Physics and chemistry"),
    item("computer_science", "الإعلامية", "Informatique", "Computer science"),
    item("technology", "التربية التكنولوجية", "Technologie", "Technology"),
    item("history_geography", "التاريخ والجغرافيا", "Histoire-géographie", "History and geography"),
    item("islamic_education", "التربية الإسلامية", "Éducation islamique", "Islamic education"),
    item("civic_education", "التربية المدنية", "Éducation civique", "Civic education"),
    item("philosophy", "الفلسفة", "Philosophie", "Philosophy"),
    item("economics", "الاقتصاد", "Économie", "Economics"),
    item("management", "التصرف", "Gestion", "Management"),
    item("german", "الألمانية", "Allemand", "German"),
    item("italian", "الإيطالية", "Italien", "Italian"),
    item("spanish", "الإسبانية", "Espagnol", "Spanish"),
]

# Matières de chaque niveau, du collège au baccalauréat (tronc commun, sans les filières).
_COMMON = ["arabic", "french", "english", "math", "physics"]
_HUMANITIES = ["history_geography", "islamic_education"]
_COLLEGE = _COMMON + ["life_sciences", "computer_science", "technology"]
_COLLEGE += _HUMANITIES + ["civic_education"]
_SECOND = _COLLEGE + ["economics"]
_UPPER = _COMMON + ["philosophy", "life_sciences", "computer_science", "technology"]
_UPPER += ["economics", "management"] + _HUMANITIES
PROGRAM = {
    **{level: _COLLEGE for level in ("b7", "b8", "b9", "s1")},
    "s2": _SECOND,
    "s3": _UPPER,
    "s4": _UPPER,
}

GOVERNORATES = [
    item("tunis", "تونس", "Tunis", "Tunis"),
    item("ariana", "أريانة", "Ariana", "Ariana"),
    item("ben_arous", "بن عروس", "Ben Arous", "Ben Arous"),
    item("manouba", "منوبة", "La Manouba", "Manouba"),
    item("nabeul", "نابل", "Nabeul", "Nabeul"),
    item("zaghouan", "زغوان", "Zaghouan", "Zaghouan"),
    item("bizerte", "بنزرت", "Bizerte", "Bizerte"),
    item("beja", "باجة", "Béja", "Beja"),
    item("jendouba", "جندوبة", "Jendouba", "Jendouba"),
    item("kef", "الكاف", "Le Kef", "Kef"),
    item("siliana", "سليانة", "Siliana", "Siliana"),
    item("sousse", "سوسة", "Sousse", "Sousse"),
    item("monastir", "المنستير", "Monastir", "Monastir"),
    item("mahdia", "المهدية", "Mahdia", "Mahdia"),
    item("sfax", "صفاقس", "Sfax", "Sfax"),
    item("kairouan", "القيروان", "Kairouan", "Kairouan"),
    item("kasserine", "القصرين", "Kasserine", "Kasserine"),
    item("sidi_bouzid", "سيدي بوزيد", "Sidi Bouzid", "Sidi Bouzid"),
    item("gabes", "قابس", "Gabès", "Gabes"),
    item("medenine", "مدنين", "Médenine", "Medenine"),
    item("tataouine", "تطاوين", "Tataouine", "Tataouine"),
    item("gafsa", "قفصة", "Gafsa", "Gafsa"),
    item("tozeur", "توزر", "Tozeur", "Tozeur"),
    item("kebili", "قبلي", "Kébili", "Kebili"),
]

CATALOG = {"levels": LEVELS, "subjects": SUBJECTS, "governorates": GOVERNORATES}
CODES = {group: {entry["code"] for entry in entries} for group, entries in CATALOG.items()}
