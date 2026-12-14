"""Deuxième matière de plusieurs niveaux : les langues."""

from typing import Any

from app.samples.helpers import mcq, q, written

LANGUAGES: list[dict[str, Any]] = [
    {
        "title": "الحركات والسكون",
        "description": "الفتحة والضمة والكسرة والسكون.",
        "subject": "arabic",
        "level": "b1",
        "language": "ar",
        "lessons": [
            {
                "title": "الحركات الثلاث",
                "content": "الفتحة خط صغير فوق الحرف: بَ\n\nالضمة واو صغيرة فوق الحرف: بُ\n\n"
                "الكسرة خط صغير تحت الحرف: بِ",
                "questions": [
                    q("ما الحركة في «بَ»؟", ["الفتحة", "الضمة", "الكسرة"], 0, "خط فوق الحرف."),
                    q(
                        "أين نكتب الكسرة؟",
                        ["فوق الحرف", "تحت الحرف", "بعد الحرف"],
                        1,
                        "الكسرة تحت الحرف.",
                    ),
                ],
            },
            {
                "title": "السكون",
                "content": "السكون دائرة صغيرة فوق الحرف، ومعناه أن الحرف بلا حركة: مِنْ",
                "questions": [
                    q(
                        "ما شكل السكون؟",
                        ["دائرة صغيرة", "خط مستقيم", "نقطتان"],
                        0,
                        "دائرة فوق الحرف.",
                    ),
                    q(
                        "أيّ كلمة تنتهي بحرف ساكن؟",
                        ["بَابُ", "مِنْ", "كَتَبَ"],
                        1,
                        "على النون سكون.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على الحركات",
            "instructions": "انطق كل حرف قبل أن تجيب.",
            "questions": [
                mcq("ما الحركة في «دُ»؟", ["الفتحة", "الضمة", "الكسرة"], 1, "واو صغيرة."),
                mcq("أيّ حرف عليه فتحة؟", ["سِ", "سُ", "سَ"], 2, "خط فوق السين."),
                written("اكتب الحرف «م» بالحركات الثلاث.", "مَ، مُ، مِ."),
            ],
        },
    },
    {
        "title": "Le passé composé",
        "description": "Raconter une action passée avec avoir ou être.",
        "subject": "french",
        "level": "b5",
        "language": "fr",
        "lessons": [
            {
                "title": "Avec l'auxiliaire avoir",
                "content": "Passé composé = auxiliaire au présent + participe passé.\n\n"
                "Les verbes en -er ont un participe en -é : j'ai chanté, tu as joué, il a mangé.",
                "questions": [
                    q(
                        "Hier, j'___ au ballon. (jouer)",
                        ["ai joué", "joue", "vais jouer"],
                        0,
                        "Avoir + participe passé.",
                    ),
                    q(
                        "Le participe passé de « chanter » est :",
                        ["chantant", "chanté", "chante"],
                        1,
                        "Verbe en -er : -é.",
                    ),
                ],
            },
            {
                "title": "Avec l'auxiliaire être",
                "content": "Des verbes comme aller, venir, arriver et partir prennent être.\n\n"
                "Le participe s'accorde avec le sujet : il est allé, elle est allée, ils sont "
                "allés.",
                "questions": [
                    q(
                        "Elle ___ à l'école.",
                        ["est allé", "est allée", "a allée"],
                        1,
                        "Accord au féminin.",
                    ),
                    q(
                        "Ils ___ tard.",
                        ["sont arrivés", "sont arrivé", "ont arrivés"],
                        0,
                        "Accord au pluriel.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Raconter hier",
            "instructions": "Choisis le bon auxiliaire.",
            "questions": [
                mcq(
                    "Nous ___ la leçon.",
                    ["avons écouté", "sommes écouté", "avons écouter"],
                    0,
                    "Écouter prend avoir.",
                ),
                mcq(
                    "Amira ___ de l'école.",
                    ["a parti", "est parti", "est partie"],
                    2,
                    "Être, avec accord.",
                ),
                written(
                    "Raconte en trois phrases au passé composé ce que tu as fait hier.",
                    "Trois phrases : auxiliaire et participe corrects, accord avec être.",
                ),
            ],
        },
    },
    {
        "title": "L'imparfait",
        "description": "Décrire et raconter des habitudes passées.",
        "subject": "french",
        "level": "b7",
        "language": "fr",
        "lessons": [
            {
                "title": "Former l'imparfait",
                "content": "On prend le radical de « nous » au présent et on ajoute : -ais, -ais, "
                "-ait, -ions, -iez, -aient.\n\nNous chantons → je chantais.",
                "questions": [
                    q(
                        "Autrefois, nous ___ au village. (habiter)",
                        ["habitions", "habitons", "habiterons"],
                        0,
                        "Terminaison -ions.",
                    ),
                    q(
                        "Tu ___ tôt. (finir)",
                        ["finais", "finissais", "finirais"],
                        1,
                        "Radical : finiss-.",
                    ),
                ],
            },
            {
                "title": "Quand l'employer",
                "content": "L'imparfait décrit une situation ou une habitude passée ; le passé "
                "composé raconte une action précise.\n\nJe lisais quand le téléphone a sonné.",
                "questions": [
                    q(
                        "Quelle phrase exprime une habitude passée ?",
                        [
                            "Hier, j'ai vu un film.",
                            "Chaque été, nous allions à la mer.",
                            "Demain, je partirai.",
                        ],
                        1,
                        "« Chaque été » marque l'habitude.",
                    ),
                    q(
                        "À l'imparfait, le verbe être avec « je » donne :",
                        ["j'étais", "je serais", "j'ai été"],
                        0,
                        "Radical : ét-.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Souvenirs à l'imparfait",
            "instructions": "Attention aux terminaisons.",
            "questions": [
                mcq(
                    "Ils ___ souvent au ballon. (jouer)",
                    ["jouaient", "jouait", "joueront"],
                    0,
                    "Avec ils : -aient.",
                ),
                mcq(
                    "Pendant que je ___, il est entré. (lire)",
                    ["lis", "lisais", "ai lu"],
                    1,
                    "Action en cours dans le passé.",
                ),
                written(
                    "Décris en quatre phrases à l'imparfait tes vacances quand tu avais six ans.",
                    "Quatre phrases avec des terminaisons de l'imparfait correctes.",
                ),
            ],
        },
    },
    {
        "title": "Past simple",
        "description": "Talking about finished actions in the past.",
        "subject": "english",
        "level": "b9",
        "language": "en",
        "lessons": [
            {
                "title": "Regular verbs",
                "content": "We use the past simple for finished actions in the past.\n\n"
                "Regular verbs add -ed: work → worked, play → played, study → studied.",
                "questions": [
                    q(
                        "Yesterday she ___ her room. (clean)",
                        ["cleaned", "cleans", "cleaning"],
                        0,
                        "Regular verb: -ed.",
                    ),
                    q(
                        "The past of « study » is:",
                        ["studyed", "studied", "studed"],
                        1,
                        "y becomes i before -ed.",
                    ),
                ],
            },
            {
                "title": "Irregular verbs, questions and negatives",
                "content": "Some verbs change: go → went, see → saw, have → had, make → made.\n\n"
                "Questions and negatives use did + base form: Did you go? I didn't see.",
                "questions": [
                    q(
                        "We ___ to Sousse last week.",
                        ["goed", "went", "gone"],
                        1,
                        "Go is irregular.",
                    ),
                    q(
                        "Choose the correct question:",
                        ["Did you see him?", "Did you saw him?", "Do you saw him?"],
                        0,
                        "Did + base form.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Last weekend",
            "instructions": "Check whether each verb is regular.",
            "questions": [
                mcq("He ___ a letter last night.", ["writed", "wrote", "write"], 1, "Irregular."),
                mcq(
                    "They didn't ___ the match.",
                    ["watch", "watched", "watching"],
                    0,
                    "Base form after didn't.",
                ),
                written(
                    "Write four sentences about last weekend, with two irregular verbs or more.",
                    "Four past simple sentences, at least two irregular verbs, correct forms.",
                ),
            ],
        },
    },
]
