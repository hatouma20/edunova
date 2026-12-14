"""Deuxième matière de plusieurs niveaux : mathématiques et physique."""

from typing import Any

from app.samples.helpers import ltr, mcq, q, written

SCIENCES: list[dict[str, Any]] = [
    {
        "title": "الطرح",
        "description": "الطرح والتحقق منه بالجمع.",
        "subject": "math",
        "level": "b2",
        "language": "ar",
        "lessons": [
            {
                "title": "الطرح ينقص",
                "content": "نطرح عندما نأخذ من مجموعة.\n\n"
                f"مثال: عندي 7 أقلام وأعطيت قلمين، بقي 5: {ltr('7 − 2 = 5')}",
                "questions": [
                    q(f"احسب: {ltr('9 − 4')}", ["5", "6", "13"], 0, "نعدّ 4 إلى الوراء."),
                    q(f"احسب: {ltr('10 − 7')}", ["17", "3", "4"], 1, "7 و3 تساوي 10."),
                ],
            },
            {
                "title": "التحقق بالجمع",
                "content": f"نتحقق من الطرح بالجمع: إذا كان {ltr('12 − 5 = 7')}\n"
                f"فإنّ {ltr('7 + 5 = 12')}",
                "questions": [
                    q(
                        f"للتحقق من {ltr('15 − 6 = 9')} نحسب:",
                        [ltr("9 + 6"), ltr("15 + 6"), ltr("9 − 6")],
                        0,
                        "نجمع الباقي مع ما أخذناه.",
                    ),
                    q(f"احسب: {ltr('20 − 8')}", ["28", "12", "11"], 1, "8 و12 تساوي 20."),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على الطرح",
            "instructions": "تحقّق من كل نتيجة بالجمع.",
            "questions": [
                mcq(f"احسب: {ltr('18 − 9')}", ["9", "10", "27"], 0, "9 و9 تساوي 18."),
                mcq("عند بائع 14 برتقالة باع منها 6. كم بقي؟", ["20", "9", "8"], 2, "نطرح."),
                written(
                    "اكتب مسألة صغيرة حلّها عملية طرح، ثم احسب.",
                    "تُقبل كل مسألة فيها أخذ أو نقص مع عملية صحيحة.",
                ),
            ],
        },
    },
    {
        "title": "الضرب: جدول 2 وجدول 5",
        "description": "الضرب جمع متكرر.",
        "subject": "math",
        "level": "b3",
        "language": "ar",
        "lessons": [
            {
                "title": "الضرب جمع متكرر",
                "content": "ثلاثة أطباق في كل طبق 4 تمرات:\n"
                f"{ltr('4 + 4 + 4 = 12')}\nونكتب: {ltr('3 × 4 = 12')}",
                "questions": [
                    q(
                        f"أيّ ضرب يساوي {ltr('2 + 2 + 2')}؟",
                        [ltr("2 × 2"), ltr("3 × 2"), ltr("2 × 6")],
                        1,
                        "العدد 2 مكرر ثلاث مرات.",
                    ),
                    q(f"احسب: {ltr('4 × 5')}", ["20", "9", "45"], 0, "5 مكررة أربع مرات."),
                ],
            },
            {
                "title": "جدولا 2 و5",
                "content": "جدول 2: 2، 4، 6، 8، 10، 12، 14، 16، 18، 20.\n\n"
                "جدول 5: 5، 10، 15، 20، 25، 30، 35، 40، 45، 50.\n\n"
                "كل أعداد جدول 5 تنتهي بصفر أو خمسة.",
                "questions": [
                    q(f"احسب: {ltr('2 × 7')}", ["12", "14", "16"], 1, "من جدول 2."),
                    q("أيّ عدد من جدول 5؟", ["32", "45", "54"], 1, "ينتهي بخمسة."),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على الضرب",
            "instructions": "استعن بالجدول عند الحاجة.",
            "questions": [
                mcq(f"احسب: {ltr('5 × 6')}", ["11", "30", "35"], 1, "من جدول 5."),
                mcq(f"احسب: {ltr('2 × 9')}", ["18", "11", "16"], 0, "من جدول 2."),
                written(
                    "في 4 علب، في كل علبة 5 أقلام. كم قلما في المجموع؟ اكتب العملية.",
                    f"{ltr('4 × 5 = 20')} قلما.",
                ),
            ],
        },
    },
    {
        "title": "القسمة",
        "description": "التوزيع بالتساوي والقسمة ذات الباقي.",
        "subject": "math",
        "level": "b4",
        "language": "ar",
        "lessons": [
            {
                "title": "التوزيع بالتساوي",
                "content": "نقسم عندما نوزّع بالتساوي.\n\n"
                f"مثال: 12 حلوى على 3 أطفال، لكل طفل 4: {ltr('12 ÷ 3 = 4')}",
                "questions": [
                    q(f"احسب: {ltr('15 ÷ 5')}", ["3", "5", "10"], 0, "5 في 3 تساوي 15."),
                    q(f"احسب: {ltr('24 ÷ 4')}", ["8", "6", "20"], 1, "4 في 6 تساوي 24."),
                ],
            },
            {
                "title": "القسمة ذات الباقي",
                "content": "17 حبة على 5 أطفال: لكل طفل 3 حبات وتبقى حبتان.\n\n"
                f"{ltr('17 = 5 × 3 + 2')}\n\nالباقي دائما أصغر من القاسم.",
                "questions": [
                    q("ما باقي قسمة 20 على 6؟", ["2", "3", "4"], 0, "6 في 3 تساوي 18."),
                    q(
                        "الباقي في القسمة يكون دائما:",
                        ["أكبر من القاسم", "أصغر من القاسم", "مساويا للقاسم"],
                        1,
                        "وإلا أمكن أن نوزّع أكثر.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على القسمة",
            "instructions": "اكتب الباقي إن وُجد.",
            "questions": [
                mcq(f"احسب: {ltr('36 ÷ 6')}", ["5", "6", "7"], 1, "6 في 6 تساوي 36."),
                mcq(
                    "قسمة 29 على 4 تعطي:",
                    ["7 والباقي 1", "6 والباقي 5", "7 والباقي 2"],
                    0,
                    f"{ltr('29 = 4 × 7 + 1')}",
                ),
                written(
                    "وزّع معلّم 40 كراسا على 6 تلاميذ بالتساوي. كم لكل تلميذ وكم يبقى؟",
                    f"{ltr('40 = 6 × 6 + 4')}: لكل تلميذ 6 كراسات ويبقى 4.",
                ),
            ],
        },
    },
    {
        "title": "النسبة المائوية",
        "description": "معنى النسبة المائوية وحسابها.",
        "subject": "math",
        "level": "b6",
        "language": "ar",
        "lessons": [
            {
                "title": "معنى النسبة المائوية",
                "content": f"{ltr('25%')} تعني 25 من كل 100.\n\n{ltr('25% = 25/100 = 1/4')}",
                "questions": [
                    q(f"{ltr('50%')} تساوي:", ["1/2", "1/5", "5"], 0, "50 من 100 هي النصف."),
                    q(f"{ltr('10%')} من 80 هي:", ["10", "8", "70"], 1, "نقسم على 10."),
                ],
            },
            {
                "title": "حساب النسبة",
                "content": f"لحساب {ltr('20%')} من 150 نحسب:\n{ltr('150 × 20 ÷ 100 = 30')}",
                "questions": [
                    q(f"{ltr('20%')} من 50 هي:", ["10", "20", "30"], 0, "خُمس 50."),
                    q(
                        f"تخفيض {ltr('10%')} على 40 دينارا يساوي:",
                        ["10 دنانير", "4 دنانير", "30 دينارا"],
                        1,
                        "عُشر 40.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على النسبة المائوية",
            "instructions": "اكتب العمليات.",
            "questions": [
                mcq(f"{ltr('25%')} من 60 هي:", ["25", "15", "35"], 1, "ربع 60."),
                mcq(f"{ltr('75%')} تساوي:", ["3/4", "7/5", "1/75"], 0, "75 من 100."),
                written(
                    f"ثمن محفظة 30 دينارا وعليه تخفيض {ltr('20%')}. "
                    "احسب قيمة التخفيض والثمن الجديد.",
                    f"التخفيض: {ltr('30 × 20 ÷ 100 = 6')} دنانير. "
                    f"الثمن الجديد: {ltr('30 − 6 = 24')} دينارا.",
                ),
            ],
        },
    },
    {
        "title": "الأعداد النسبية",
        "description": "الأعداد الموجبة والسالبة وجمعها.",
        "subject": "math",
        "level": "b8",
        "language": "ar",
        "lessons": [
            {
                "title": "موجب وسالب",
                "content": f"الأعداد الأكبر من الصفر موجبة، مثل {ltr('+5')}، والأصغر من الصفر "
                f"سالبة، مثل {ltr('−3')}.\n\nالحرارة تحت الصفر تُكتب بعدد سالب.",
                "questions": [
                    q(
                        "أيّ عدد هو الأصغر؟",
                        [ltr("−7"), ltr("−2"), "0"],
                        0,
                        "هو الأبعد تحت الصفر.",
                    ),
                    q(
                        f"مقابل العدد {ltr('+4')} هو:",
                        ["0", ltr("−4"), ltr("+4")],
                        1,
                        "نغيّر العلامة.",
                    ),
                ],
            },
            {
                "title": "جمع الأعداد النسبية",
                "content": "عددان لهما نفس العلامة: نجمع القيمتين المطلقتين ونحتفظ بالعلامة.\n"
                f"{ltr('(−3) + (−5) = −8')}\n\n"
                "عددان مختلفا العلامة: نطرح ونأخذ علامة الأكبر قيمة مطلقة.\n"
                f"{ltr('(−7) + (+4) = −3')}",
                "questions": [
                    q(
                        f"احسب: {ltr('(−2) + (−6)')}",
                        [ltr("−8"), ltr("+8"), ltr("−4")],
                        0,
                        "نفس العلامة: نجمع.",
                    ),
                    q(
                        f"احسب: {ltr('(+9) + (−5)')}",
                        [ltr("−4"), ltr("+4"), ltr("+14")],
                        1,
                        "نطرح ونأخذ علامة 9.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على الأعداد النسبية",
            "instructions": "انتبه إلى العلامة.",
            "questions": [
                mcq(
                    f"احسب: {ltr('(−10) + (+3)')}",
                    [ltr("+7"), ltr("−7"), ltr("−13")],
                    1,
                    "علامة العدد 10.",
                ),
                mcq(
                    f"احسب: {ltr('(−1) + (+1)')}",
                    ["0", ltr("−2"), ltr("+2")],
                    0,
                    "عددان متقابلان.",
                ),
                written(
                    f"كانت الحرارة ليلا {ltr('−2')} ثم ارتفعت 9 درجات. ما الحرارة الجديدة؟ "
                    "اكتب العملية.",
                    f"{ltr('(−2) + (+9) = +7')} درجات.",
                ),
            ],
        },
    },
    {
        "title": "Les équations du premier degré",
        "description": "Résoudre et mettre en équation.",
        "subject": "math",
        "level": "s1",
        "language": "fr",
        "lessons": [
            {
                "title": "Résoudre ax + b = 0",
                "content": "Si a ≠ 0, l'équation ax + b = 0 a une seule solution : x = −b / a.\n\n"
                "On peut ajouter un même nombre aux deux membres, ou les multiplier par un même "
                "nombre non nul.\n\nExemple : 3x − 6 = 0, donc 3x = 6, donc x = 2.",
                "questions": [
                    q(
                        "La solution de 2x + 8 = 0 est :",
                        ["x = 4", "x = −4", "x = −8"],
                        1,
                        "2x = −8.",
                    ),
                    q(
                        "La solution de 5x = 35 est :",
                        ["x = 7", "x = 30", "x = 175"],
                        0,
                        "On divise par 5.",
                    ),
                ],
            },
            {
                "title": "L'inconnue des deux côtés",
                "content": "On regroupe les termes en x d'un côté.\n\n"
                "4x + 1 = x + 10, donc 3x = 9, donc x = 3.\n\nOn vérifie : les deux membres valent "
                "13.",
                "questions": [
                    q(
                        "La solution de 6x − 2 = 4x + 8 est :",
                        ["3", "5", "10"],
                        1,
                        "2x = 10.",
                    ),
                    q(
                        "L'équation x + 1 = x + 2 a :",
                        ["une solution", "aucune solution", "une infinité de solutions"],
                        1,
                        "Elle revient à 1 = 2.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Résoudre des équations",
            "instructions": "Vérifiez chaque solution.",
            "questions": [
                mcq("La solution de 7x − 14 = 0 est :", ["2", "−2", "7"], 0, "x = 14 / 7."),
                mcq("La solution de 3(x + 2) = 15 est :", ["5", "3", "13/3"], 1, "x + 2 = 5."),
                written(
                    "Un père a 40 ans et son fils 10 ans. Dans combien d'années le père aura-t-il "
                    "le double de l'âge du fils ? Mettez en équation.",
                    "40 + x = 2(10 + x), d'où x = 20 : dans 20 ans.",
                ),
            ],
        },
    },
    {
        "title": "Le second degré",
        "description": "Discriminant et factorisation.",
        "subject": "math",
        "level": "s2",
        "language": "fr",
        "lessons": [
            {
                "title": "Le discriminant",
                "content": "Pour ax² + bx + c = 0 avec a ≠ 0, on calcule Δ = b² − 4ac.\n\n"
                "Si Δ > 0 : deux solutions (−b − √Δ) / 2a et (−b + √Δ) / 2a.\n"
                "Si Δ = 0 : une solution −b / 2a.\nSi Δ < 0 : aucune solution réelle.",
                "questions": [
                    q(
                        "Le discriminant de x² − 5x + 6 = 0 vaut :",
                        ["1", "49", "−1"],
                        0,
                        "25 − 24 = 1.",
                    ),
                    q(
                        "Si Δ < 0, l'équation a :",
                        ["deux solutions", "une solution", "aucune solution réelle"],
                        2,
                        "La racine de Δ n'existe pas dans les réels.",
                    ),
                ],
            },
            {
                "title": "Factorisation",
                "content": "Si x₁ et x₂ sont les solutions : ax² + bx + c = a(x − x₁)(x − x₂).\n\n"
                "De plus x₁ + x₂ = −b / a et x₁ × x₂ = c / a.",
                "questions": [
                    q(
                        "Les solutions de x² − 5x + 6 = 0 sont :",
                        ["−2 et −3", "2 et 3", "1 et 6"],
                        1,
                        "Leur somme vaut 5 et leur produit 6.",
                    ),
                    q(
                        "La somme des solutions de x² − 7x + 10 = 0 est :",
                        ["7", "−7", "10"],
                        0,
                        "−b / a = 7.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Équations du second degré",
            "instructions": "Détaillez le calcul du discriminant.",
            "questions": [
                mcq("Le discriminant de x² + 2x + 1 = 0 vaut :", ["0", "4", "8"], 0, "4 − 4."),
                mcq(
                    "x² − 9 se factorise en :",
                    ["(x − 9)(x + 1)", "(x − 3)(x + 3)", "(x − 3)²"],
                    1,
                    "Différence de deux carrés.",
                ),
                written(
                    "Résolvez 2x² − 3x − 2 = 0 puis factorisez.",
                    "Δ = 25 ; solutions 2 et −1/2 ; 2(x − 2)(x + 1/2).",
                ),
            ],
        },
    },
    {
        "title": "L'énergie cinétique",
        "description": "Énergie d'un solide en mouvement et travail des forces.",
        "subject": "physics",
        "level": "s3",
        "language": "fr",
        "lessons": [
            {
                "title": "Définition",
                "content": "Un solide de masse m en translation à la vitesse v possède une énergie "
                "cinétique Ec = ½ m v².\n\nEc s'exprime en joules, avec m en kg et v en m/s.",
                "questions": [
                    q(
                        "L'unité de l'énergie cinétique est :",
                        ["le newton", "le joule", "le watt"],
                        1,
                        "C'est une énergie.",
                    ),
                    q(
                        "Pour m = 2 kg et v = 3 m/s, Ec vaut :",
                        ["9 J", "6 J", "18 J"],
                        0,
                        "½ × 2 × 9 = 9 J.",
                    ),
                ],
            },
            {
                "title": "Théorème de l'énergie cinétique",
                "content": "Dans un référentiel galiléen, la variation de l'énergie cinétique d'un "
                "solide entre A et B est égale à la somme des travaux des forces extérieures :\n"
                "Ec(B) − Ec(A) = ΣW",
                "questions": [
                    q(
                        "Si la vitesse double, l'énergie cinétique est :",
                        ["doublée", "multipliée par 4", "inchangée"],
                        1,
                        "Ec dépend du carré de v.",
                    ),
                    q(
                        "En translation, si la somme des travaux est nulle, la valeur de v :",
                        ["augmente", "reste la même", "devient nulle"],
                        1,
                        "Ec ne varie pas.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Calculs d'énergie cinétique",
            "instructions": "Convertissez les unités avant de calculer.",
            "questions": [
                mcq(
                    "Une voiture de 1000 kg roule à 20 m/s. Son énergie cinétique vaut :",
                    ["200 kJ", "20 kJ", "400 kJ"],
                    0,
                    "½ × 1000 × 400 = 200 000 J.",
                ),
                mcq("72 km/h correspond à :", ["72 m/s", "20 m/s", "7,2 m/s"], 1, "72 / 3,6."),
                written(
                    "Un objet de 0,5 kg tombe sans vitesse initiale d'une hauteur de 5 m "
                    "(g = 10 m/s², frottements négligés). Calculez sa vitesse à l'arrivée.",
                    "½ m v² = m g h, donc v = √(2gh) = √100 = 10 m/s.",
                ),
            ],
        },
    },
    {
        "title": "Le logarithme népérien",
        "description": "Définition, propriétés et dérivée.",
        "subject": "math",
        "level": "s4",
        "language": "fr",
        "lessons": [
            {
                "title": "Définition et propriétés",
                "content": "La fonction ln est définie sur ]0 ; +∞[ ; c'est la réciproque de "
                "l'exponentielle. ln 1 = 0 et ln e = 1.\n\nPour a > 0 et b > 0 :\n"
                "ln(ab) = ln a + ln b\nln(a / b) = ln a − ln b\nln(aⁿ) = n ln a",
                "questions": [
                    q("ln(e²) vaut :", ["2", "e", "1"], 0, "ln(e²) = 2 ln e."),
                    q(
                        "ln 6 est égal à :",
                        ["ln 2 + ln 4", "ln 2 + ln 3", "ln 2 × ln 3"],
                        1,
                        "6 = 2 × 3.",
                    ),
                ],
            },
            {
                "title": "Dérivée et variations",
                "content": "Pour x > 0, la dérivée de ln x est 1 / x : ln est strictement "
                "croissante.\n\nSi u est dérivable et strictement positive, (ln u)' = u' / u.",
                "questions": [
                    q(
                        "La dérivée de ln(2x + 1) est :",
                        ["1 / (2x + 1)", "2 / (2x + 1)", "2x + 1"],
                        1,
                        "u' = 2.",
                    ),
                    q(
                        "Sur ]0 ; +∞[, la fonction ln est :",
                        ["strictement croissante", "strictement décroissante", "constante"],
                        0,
                        "Sa dérivée est positive.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Étude avec le logarithme",
            "instructions": "Précisez le domaine de définition.",
            "questions": [
                mcq("La solution de ln x = 0 est :", ["0", "1", "e"], 1, "ln 1 = 0."),
                mcq("La dérivée de x ln x est :", ["ln x + 1", "1 / x", "ln x"], 0, "Produit."),
                written(
                    "Étudiez les variations de f(x) = x − ln x sur ]0 ; +∞[.",
                    "f'(x) = (x − 1) / x ; f décroît sur ]0 ; 1] puis croît ; minimum f(1) = 1.",
                ),
            ],
        },
    },
]
