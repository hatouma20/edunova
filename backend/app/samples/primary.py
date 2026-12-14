"""Cycle primaire : de la 1re à la 6e année de base."""

from typing import Any

from app.samples.helpers import ltr, mcq, q, written

PRIMARY: list[dict[str, Any]] = [
    {
        "title": "الأعداد من 1 إلى 10",
        "description": "العدّ ومقارنة الأعداد والجمع البسيط.",
        "subject": "math",
        "level": "b1",
        "language": "ar",
        "lessons": [
            {
                "title": "العدّ إلى 10",
                "content": "نعدّ الأشياء واحدا بعد الآخر: 1، 2، 3، 4، 5، 6، 7، 8، 9، 10.\n\n"
                "آخر عدد ننطقه هو عدد الأشياء.",
                "questions": [
                    q("أيّ عدد يأتي بعد 6؟", ["5", "7", "8"], 1, "بعد 6 يأتي 7."),
                    q("أيّ عدد هو الأكبر؟", ["9", "4", "2"], 0, "9 أكبر من 4 ومن 2."),
                ],
            },
            {
                "title": "الجمع",
                "content": "نجمع عندما نضمّ مجموعتين.\n\n"
                f"مثال: تفاحتان و3 تفاحات تصبح 5 تفاحات: {ltr('2 + 3 = 5')}",
                "questions": [
                    q(f"احسب: {ltr('4 + 1')}", ["3", "5", "6"], 1, "بعد 4 نعدّ واحدا: 5."),
                    q(f"احسب: {ltr('3 + 3')}", ["6", "9", "33"], 0, "ثلاثة وثلاثة تساوي ستة."),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على العدّ والجمع",
            "instructions": "استعن بأشياء تعدّها إن احتجت.",
            "questions": [
                mcq(f"احسب: {ltr('5 + 2')}", ["6", "7", "8"], 1, "بعد 5 نعدّ اثنين: 7."),
                mcq("أيّ عدد يأتي قبل 10؟", ["9", "8", "11"], 0, "قبل 10 نجد 9."),
                written(
                    "اكتب عملية جمع نتيجتها 8.",
                    f"تُقبل كل عملية صحيحة، مثل {ltr('5 + 3')} أو {ltr('4 + 4')}.",
                ),
            ],
        },
    },
    {
        "title": "اللام الشمسية واللام القمرية",
        "description": "متى ننطق لام «ال» ومتى لا ننطقها.",
        "subject": "arabic",
        "level": "b2",
        "language": "ar",
        "lessons": [
            {
                "title": "اللام القمرية",
                "content": "في بعض الكلمات ننطق لام «ال» ساكنة، وهي اللام القمرية.\n\n"
                "أمثلة: القَمَر، الْباب، الْكِتاب.",
                "questions": [
                    q("في أيّ كلمة ننطق اللام؟", ["القمر", "الشمس", "النور"], 0, "لامها قمرية."),
                    q(
                        "أيّ كلمة لامها قمرية؟",
                        ["السماء", "الباب", "التفاحة"],
                        1,
                        "نسمع اللام في «الباب».",
                    ),
                ],
            },
            {
                "title": "اللام الشمسية",
                "content": "في كلمات أخرى لا ننطق اللام، ونشدّد الحرف الذي بعدها، "
                "وهي اللام الشمسية.\n\nأمثلة: الشَّمس، النَّجم، السَّمكة.",
                "questions": [
                    q("أيّ كلمة لامها شمسية؟", ["الكتاب", "القلم", "الشجرة"], 2, "الشين مشدّدة."),
                    q(
                        "ماذا يحدث للحرف الذي بعد اللام الشمسية؟",
                        ["يُشدَّد", "يُحذف", "يصبح ساكنا"],
                        0,
                        "ننطقه مشدّدا.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على اللام الشمسية والقمرية",
            "instructions": "اقرأ كل كلمة بصوت مرتفع قبل أن تجيب.",
            "questions": [
                mcq("أيّ كلمة لامها قمرية؟", ["النمر", "الورقة", "السمك"], 1, "لام «الورقة»."),
                mcq("أيّ كلمة لامها شمسية؟", ["الفيل", "الجمل", "الديك"], 2, "الدال مشدّدة."),
                written(
                    "اكتب كلمتين بلام قمرية وكلمتين بلام شمسية.",
                    "تُقبل كل كلمات صحيحة، مثل: القمر، الباب / الشمس، النور.",
                ),
            ],
        },
    },
    {
        "title": "Se présenter",
        "description": "Saluer, dire son prénom, son âge et sa ville.",
        "subject": "french",
        "level": "b3",
        "language": "fr",
        "lessons": [
            {
                "title": "Saluer et se présenter",
                "content": "Pour saluer : Bonjour ! Salut !\nPour partir : Au revoir !\n\n"
                "Pour se présenter : Je m'appelle Amira. J'ai huit ans. J'habite à Sousse.",
                "questions": [
                    q(
                        "Le matin, pour saluer, je dis :",
                        ["Au revoir", "Bonjour", "Merci"],
                        1,
                        "Bonjour sert à saluer.",
                    ),
                    q(
                        "Complète : Je ___ Youssef.",
                        ["m'appelle", "t'appelles", "s'appelle"],
                        0,
                        "Avec je : je m'appelle.",
                    ),
                ],
            },
            {
                "title": "Un, une, le, la",
                "content": "Devant un nom masculin : un, le. Un cartable, le cartable.\n"
                "Devant un nom féminin : une, la. Une table, la table.",
                "questions": [
                    q("___ table", ["Un", "Une", "Le"], 1, "Table est un nom féminin."),
                    q("___ cahier", ["La", "Une", "Le"], 2, "Cahier est un nom masculin."),
                ],
            },
        ],
        "homework": {
            "title": "Je me présente",
            "instructions": "Réponds avec des phrases simples.",
            "questions": [
                mcq("___ trousse", ["Un", "Une", "Le"], 1, "Trousse est un nom féminin."),
                mcq("J'___ neuf ans.", ["ai", "es", "est"], 0, "Avoir avec je : j'ai."),
                written(
                    "Présente-toi en trois phrases : ton prénom, ton âge et ta ville.",
                    "Trois phrases avec majuscule et point : Je m'appelle… J'ai … ans. J'habite à…",
                ),
            ],
        },
    },
    {
        "title": "دورة الماء في الطبيعة",
        "description": "كيف ينتقل الماء بين الأرض والسماء.",
        "subject": "science_awakening",
        "level": "b4",
        "language": "ar",
        "lessons": [
            {
                "title": "التبخر والتكاثف والهطول",
                "content": "تسخّن الشمس ماء البحار والأودية فيتبخر ويصعد إلى الأعلى.\n\n"
                "في الأعلى يبرد بخار الماء فيتكاثف إلى قطرات صغيرة تكوّن السحب.\n\n"
                "عندما تكبر القطرات تنزل أمطارا أو ثلوجا، ثم يعود الماء إلى الأودية والبحار.",
                "questions": [
                    q(
                        "تحوّل الماء إلى بخار هو:",
                        ["التكاثف", "التبخر", "التجمد"],
                        1,
                        "بفعل الحرارة.",
                    ),
                    q("مِمَّ تتكوّن السحب؟", ["قطرات ماء صغيرة", "دخان", "رمل"], 0, "بعد التكاثف."),
                ],
            }
        ],
        "homework": {
            "title": "مراحل دورة الماء",
            "instructions": "راجع الدرس ثم أجب.",
            "questions": [
                mcq(
                    "متى يتكاثف بخار الماء؟",
                    ["عندما يبرد", "عندما يسخن", "عندما يتجمّد"],
                    0,
                    "البرودة تحوّل البخار إلى قطرات.",
                ),
                mcq(
                    "أين يعود ماء المطر في النهاية؟",
                    ["إلى الشمس", "إلى الأودية والبحار", "يختفي نهائيا"],
                    1,
                    "فتبدأ الدورة من جديد.",
                ),
                written(
                    "اشرح بأسلوبك مراحل دورة الماء.",
                    "التبخر، ثم التكاثف وتكوّن السحب، ثم الهطول، ثم العودة إلى الأودية والبحار.",
                ),
            ],
        },
    },
    {
        "title": "المحيط والمساحة",
        "description": "حساب محيط ومساحة المستطيل والمربع.",
        "subject": "math",
        "level": "b5",
        "language": "ar",
        "lessons": [
            {
                "title": "محيط المستطيل والمربع",
                "content": "المحيط هو طول الخط الذي يحيط بالشكل.\n\n"
                "محيط المستطيل = (الطول + العرض) × 2\nمحيط المربع = الضلع × 4\n\n"
                f"مثال: مستطيل طوله 5 صم وعرضه 3 صم، محيطه {ltr('(5 + 3) × 2 = 16')} صم.",
                "questions": [
                    q("محيط مربع ضلعه 6 صم هو:", ["12 صم", "24 صم", "36 صم"], 1, "الضلع × 4."),
                    q(
                        "محيط مستطيل طوله 4 م وعرضه 2 م هو:",
                        ["12 م", "8 م", "6 م"],
                        0,
                        "(الطول + العرض) × 2.",
                    ),
                ],
            },
            {
                "title": "المساحة",
                "content": "المساحة هي قياس السطح داخل الشكل.\n\n"
                "مساحة المستطيل = الطول × العرض\nمساحة المربع = الضلع × الضلع\n\n"
                "مثال: مستطيل طوله 5 صم وعرضه 3 صم، مساحته 15 صم².",
                "questions": [
                    q(
                        "مساحة مربع ضلعه 4 صم هي:",
                        ["16 صم²", "8 صم²", "12 صم²"],
                        0,
                        "الضلع × الضلع.",
                    ),
                    q(
                        "مساحة مستطيل طوله 7 م وعرضه 3 م هي:",
                        ["20 م²", "21 م²", "10 م²"],
                        1,
                        "الطول × العرض.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "تمارين على المحيط والمساحة",
            "instructions": "انتبه إلى وحدة القيس.",
            "questions": [
                mcq("محيط مربع ضلعه 10 صم هو:", ["40 صم", "100 صم", "20 صم"], 0, "الضلع × 4."),
                mcq(
                    "مساحة مستطيل طوله 8 م وعرضه 5 م هي:",
                    ["26 م²", "13 م²", "40 م²"],
                    2,
                    "الطول × العرض.",
                ),
                written(
                    "حديقة مستطيلة طولها 12 م وعرضها 5 م. احسب محيطها ومساحتها مع كتابة العمليات.",
                    f"المحيط: {ltr('(12 + 5) × 2 = 34')} م. المساحة: {ltr('12 × 5 = 60')} م².",
                ),
            ],
        },
    },
    {
        "title": "Le présent de l'indicatif",
        "description": "Conjuguer les verbes du premier groupe, être et avoir.",
        "subject": "french",
        "level": "b6",
        "language": "fr",
        "lessons": [
            {
                "title": "Les verbes en -er",
                "content": "Au présent, on ôte -er et on ajoute : -e, -es, -e, -ons, -ez, -ent."
                "\n\n"
                "Chanter : je chante, tu chantes, il chante, nous chantons, vous chantez, "
                "ils chantent.",
                "questions": [
                    q("Nous ___ (jouer)", ["jouons", "jouez", "jouent"], 0, "Avec nous : -ons."),
                    q("Tu ___ (parler)", ["parle", "parles", "parlent"], 1, "Avec tu : -es."),
                ],
            },
            {
                "title": "Être et avoir",
                "content": "Être : je suis, tu es, il est, nous sommes, vous êtes, ils sont.\n\n"
                "Avoir : j'ai, tu as, il a, nous avons, vous avez, ils ont.",
                "questions": [
                    q("Vous ___ prêts.", ["êtes", "avez", "sont"], 0, "Être avec vous : êtes."),
                    q("Ils ___ un livre.", ["sont", "ont", "a"], 1, "Avoir avec ils : ont."),
                ],
            },
        ],
        "homework": {
            "title": "Conjuguer au présent",
            "instructions": "Regarde bien le sujet de chaque phrase.",
            "questions": [
                mcq(
                    "Elle ___ une chanson. (chanter)",
                    ["chantes", "chante", "chantent"],
                    1,
                    "Avec elle : -e.",
                ),
                mcq("Nous ___ contents.", ["sommes", "avons", "êtes"], 0, "Être avec nous."),
                written(
                    "Écris trois phrases au présent sur ta journée, avec des verbes en -er.",
                    "Trois phrases, sujet et terminaison accordés.",
                ),
            ],
        },
    },
]
