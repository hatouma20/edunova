"""Référentiel scolaire tunisien. À faire vérifier contre les programmes officiels."""

import os
from collections.abc import Callable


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

# Filières du secondaire (le sport est laissé de côté). Matières de chaque filière rédigées de
# mémoire par l'assistant : à faire relire contre les programmes officiels.
TRACKS = [
    item("letters", "الآداب", "Lettres", "Letters"),
    item("sciences", "العلوم", "Sciences", "Sciences"),
    item("services", "الاقتصاد والخدمات", "Économie et services", "Economics and services"),
    item("it_tech", "تكنولوجيات الإعلامية", "Technologies de l'informatique", "IT technology"),
    item("mathematics", "الرياضيات", "Mathématiques", "Mathematics"),
    item("experimental", "العلوم التجريبية", "Sciences expérimentales", "Experimental sciences"),
    item("economy", "الاقتصاد والتصرف", "Économie et gestion", "Economics and management"),
    item("technical", "العلوم التقنية", "Sciences techniques", "Technical sciences"),
    item("computing", "علوم الإعلامية", "Sciences informatiques", "Computer science"),
]
_UPPER_TRACKS = ["letters", "mathematics", "experimental", "economy", "technical", "computing"]
LEVEL_TRACKS = {
    "s2": ["letters", "sciences", "services", "it_tech"],
    "s3": _UPPER_TRACKS,
    "s4": _UPPER_TRACKS,
}
_BASE = ["arabic", "french", "english"]
_END = ["computer_science", "history_geography", "islamic_education"]
TRACK_PROGRAM = {
    "letters": _BASE + ["philosophy", "history_geography", "islamic_education", "computer_science"],
    "sciences": _BASE + ["math", "physics", "life_sciences", "technology"] + _END,
    "services": _BASE + ["math", "economics", "management"] + _END,
    "it_tech": _BASE + ["math", "physics", "technology"] + _END,
    "mathematics": _BASE + ["math", "physics", "life_sciences", "philosophy"] + _END,
    "experimental": _BASE + ["math", "physics", "life_sciences", "philosophy"] + _END,
    "economy": _BASE + ["math", "economics", "management", "philosophy"] + _END,
    "technical": _BASE + ["math", "physics", "technology", "philosophy"] + _END,
    "computing": _BASE + ["math", "physics", "philosophy"] + _END,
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


def _chosen(name: str) -> set[str] | None:
    """Codes listés dans la variable d'environnement ; rien (ou `all`) : tout le référentiel."""
    raw = os.environ.get(name, "").replace(" ", "")
    return None if raw in ("", "all") else set(raw.split(","))


def _keeps(chosen: set[str]) -> Callable[[str], bool]:
    """Codes retenus : `b7,b8` ne garde que ceux-là ; `-b1,-b2` garde tout sauf ceux-là."""
    included = {code for code in chosen if not code.startswith("-")}
    excluded = {code[1:] for code in chosen if code.startswith("-")}
    return lambda code: (not included or code in included) and code not in excluded


def narrow(levels: set[str] | None, subjects: set[str] | None) -> None:
    """Limite la plateforme à certains niveaux et matières (le code complet reste en place)."""
    global LEVELS, SUBJECTS, TRACKS, PROGRAM, LEVEL_TRACKS, TRACK_PROGRAM
    if levels is not None:
        keep_level = _keeps(levels)
        LEVELS = [entry for entry in LEVELS if keep_level(entry["code"])]
        PROGRAM = {code: items for code, items in PROGRAM.items() if keep_level(code)}
        LEVEL_TRACKS = {code: items for code, items in LEVEL_TRACKS.items() if keep_level(code)}
        used = {track for items in LEVEL_TRACKS.values() for track in items}
        TRACKS = [entry for entry in TRACKS if entry["code"] in used]
        TRACK_PROGRAM = {code: items for code, items in TRACK_PROGRAM.items() if code in used}
    if subjects is not None:
        keep_subject = _keeps(subjects)
        SUBJECTS = [entry for entry in SUBJECTS if keep_subject(entry["code"])]
        PROGRAM = {code: [s for s in items if keep_subject(s)] for code, items in PROGRAM.items()}
        TRACK_PROGRAM = {
            code: [s for s in items if keep_subject(s)] for code, items in TRACK_PROGRAM.items()
        }


narrow(_chosen("CATALOG_LEVELS"), _chosen("CATALOG_SUBJECTS"))

CATALOG = {
    "levels": LEVELS,
    "subjects": SUBJECTS,
    "tracks": TRACKS,
    "governorates": GOVERNORATES,
}
CODES = {group: {entry["code"] for entry in entries} for group, entries in CATALOG.items()}
