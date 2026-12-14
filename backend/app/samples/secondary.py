"""Secondaire : de la 1re année au baccalauréat."""

from typing import Any

from app.samples.helpers import mcq, q, written

SECONDARY: list[dict[str, Any]] = [
    {
        "title": "Present simple and present continuous",
        "description": "Habits and facts, or actions happening now.",
        "subject": "english",
        "level": "s1",
        "language": "en",
        "lessons": [
            {
                "title": "Present simple",
                "content": "We use the present simple for habits and facts. With he, she or it, "
                "add -s or -es to the verb.\n\nI walk to school every day. She plays tennis on "
                "Sundays. Water boils at 100 °C.",
                "questions": [
                    q(
                        "He ___ to school every day.",
                        ["walk", "walks", "walking"],
                        1,
                        "He takes -s.",
                    ),
                    q(
                        "They ___ football on Saturdays.",
                        ["play", "plays", "playing"],
                        0,
                        "No -s with they.",
                    ),
                ],
            },
            {
                "title": "Present continuous",
                "content": "We use it for actions happening now: am / is / are + verb-ing.\n\n"
                "I am reading. She is cooking. They are playing.\n\n"
                "Time expressions: now, at the moment, look!",
                "questions": [
                    q(
                        "Look! The baby ___.",
                        ["sleeps", "is sleeping", "sleep"],
                        1,
                        "Happening now.",
                    ),
                    q(
                        "We ___ our homework at the moment.",
                        ["are doing", "do", "does"],
                        0,
                        "At the moment calls for the continuous.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Habits and actions",
            "instructions": "Choose the correct form, then write your own sentences.",
            "questions": [
                mcq(
                    "My father usually ___ coffee in the morning.",
                    ["drinks", "is drinking", "drink"],
                    0,
                    "A habit: present simple.",
                ),
                mcq(
                    "Listen! Someone ___ at the door.",
                    ["knocks", "is knocking", "knock"],
                    1,
                    "Happening now: present continuous.",
                ),
                written(
                    "Write two sentences about your habits and two about what is happening now.",
                    "Two present simple and two present continuous sentences, correct forms.",
                ),
            ],
        },
    },
    {
        "title": "Algorithmique : variables et affectation",
        "description": "Ranger des valeurs en mémoire et les échanger.",
        "subject": "computer_science",
        "level": "s2",
        "language": "fr",
        "lessons": [
            {
                "title": "La variable et l'affectation",
                "content": "Une variable est une case mémoire qui porte un nom et contient une "
                "valeur.\n\nL'affectation, notée ←, range une valeur dans la variable :\n"
                "x ← 5\ny ← x + 2   (y vaut 7)\n\nUne nouvelle affectation remplace l'ancienne "
                "valeur.",
                "questions": [
                    q("Après x ← 4 puis x ← x + 1, x vaut :", ["4", "5", "1"], 1, "4 + 1 = 5."),
                    q(
                        "Après a ← 10, puis b ← a, puis a ← 3, b vaut :",
                        ["10", "3", "13"],
                        0,
                        "b garde la valeur reçue.",
                    ),
                ],
            },
            {
                "title": "Échanger deux valeurs",
                "content": "Pour échanger le contenu de a et b, on utilise une variable "
                "temporaire :\n\nt ← a\na ← b\nb ← t\n\nSans t, la valeur de a serait perdue.",
                "questions": [
                    q(
                        "À quoi sert la variable temporaire ?",
                        [
                            "À additionner a et b",
                            "À conserver une valeur avant qu'elle soit écrasée",
                            "À afficher le résultat",
                        ],
                        1,
                        "Elle évite de perdre la valeur de a.",
                    ),
                    q(
                        "Avec a = 2 et b = 9, après a ← b puis b ← a, on obtient :",
                        ["a = 9 et b = 2", "a = 9 et b = 9", "a = 2 et b = 2"],
                        1,
                        "La valeur 2 est perdue.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Variables et affectation",
            "instructions": "Suivez la valeur de chaque variable ligne par ligne.",
            "questions": [
                mcq("Après n ← 3 puis n ← n * n, n vaut :", ["6", "9", "3"], 1, "3 × 3 = 9."),
                mcq(
                    "Quel symbole désigne l'affectation dans nos algorithmes ?",
                    ["←", "=", "≠"],
                    0,
                    "La flèche indique où va la valeur.",
                ),
                written(
                    "Écrivez un algorithme qui lit deux nombres et affiche leur somme et leur "
                    "produit.",
                    "Lecture de a et b ; s ← a + b ; p ← a * b ; affichage de s et p.",
                ),
            ],
        },
    },
    {
        "title": "La dérivation",
        "description": "Dérivées usuelles et variations d'une fonction.",
        "subject": "math",
        "level": "s3",
        "language": "fr",
        "lessons": [
            {
                "title": "Dérivées usuelles",
                "content": "La dérivée d'une constante est 0.\n(ax + b)' = a\n(x²)' = 2x\n"
                "(x³)' = 3x²\n\nLa dérivée d'une somme est la somme des dérivées. Si "
                "f(x) = x² − 4x + 1, alors f'(x) = 2x − 4.",
                "questions": [
                    q(
                        "La dérivée de f(x) = 5x − 3 est :",
                        ["5", "−3", "5x"],
                        0,
                        "(ax + b)' = a.",
                    ),
                    q(
                        "La dérivée de f(x) = x³ + x² est :",
                        ["3x + 2", "3x² + 2x", "x² + x"],
                        1,
                        "On dérive terme à terme.",
                    ),
                ],
            },
            {
                "title": "Dérivée et variations",
                "content": "Sur un intervalle : si f'(x) > 0, f est croissante ; si f'(x) < 0, f "
                "est décroissante.\n\nf'(a) est le coefficient directeur de la tangente au point "
                "d'abscisse a.\n\nExemple : pour f(x) = x² − 4x + 1, f'(x) = 2x − 4 s'annule en "
                "2. f décroît puis croît : elle admet un minimum f(2) = −3.",
                "questions": [
                    q(
                        "Si f'(x) < 0 sur un intervalle, f y est :",
                        ["croissante", "décroissante", "constante"],
                        1,
                        "Le signe de f' donne le sens de variation.",
                    ),
                    q(
                        "La tangente à la courbe de x² au point d'abscisse 3 a pour coefficient "
                        "directeur :",
                        ["9", "3", "6"],
                        2,
                        "f'(3) = 2 × 3 = 6.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Étude d'une fonction",
            "instructions": "Justifiez chaque étape.",
            "questions": [
                mcq(
                    "La dérivée de f(x) = x² + 6x est :",
                    ["2x + 6", "2x", "x + 6"],
                    0,
                    "(x²)' = 2x et (6x)' = 6.",
                ),
                mcq(
                    "La fonction f(x) = x² − 2x admet un minimum en :",
                    ["x = 0", "x = 1", "x = 2"],
                    1,
                    "f'(x) = 2x − 2 s'annule en 1.",
                ),
                written(
                    "Étudiez les variations de f(x) = x² − 6x + 5 : dérivée, signe, tableau et "
                    "extremum.",
                    "f'(x) = 2x − 6, nulle en 3 ; f décroissante sur ]−∞ ; 3], croissante sur "
                    "[3 ; +∞[ ; minimum f(3) = −4.",
                ),
            ],
        },
    },
    {
        "title": "Le dipôle RC",
        "description": "Charge et décharge d'un condensateur.",
        "subject": "physics",
        "level": "s4",
        "language": "fr",
        "lessons": [
            {
                "title": "La charge du condensateur",
                "content": "Un dipôle RC associe un résistor de résistance R et un condensateur de "
                "capacité C.\n\nSous une tension constante E, le condensateur se charge : "
                "uC(t) = E (1 − e^(−t/τ)), avec τ = RC la constante de temps, en secondes.\n\n"
                "À t = τ, uC vaut environ 0,63 E. Au bout d'environ 5τ, la charge est "
                "pratiquement terminée.",
                "questions": [
                    q(
                        "La constante de temps d'un dipôle RC est :",
                        ["τ = R / C", "τ = R × C", "τ = C / R"],
                        1,
                        "τ = RC.",
                    ),
                    q(
                        "Pour R = 1 kΩ et C = 100 µF, τ vaut :",
                        ["0,1 s", "10 s", "100 s"],
                        0,
                        "1000 × 0,0001 = 0,1 s.",
                    ),
                ],
            },
            {
                "title": "La décharge",
                "content": "Le condensateur chargé, relié au seul résistor, se décharge : "
                "uC(t) = E e^(−t/τ).\n\nÀ t = τ, il reste environ 0,37 E. Plus R ou C est grand, "
                "plus la décharge est lente.",
                "questions": [
                    q(
                        "Au cours de la décharge, à t = τ, uC vaut environ :",
                        ["0,63 E", "0,37 E", "E"],
                        1,
                        "E × e^(−1) ≈ 0,37 E.",
                    ),
                    q(
                        "Si l'on double C sans changer R, la décharge est :",
                        ["deux fois plus lente", "deux fois plus rapide", "inchangée"],
                        0,
                        "τ double.",
                    ),
                ],
            },
        ],
        "homework": {
            "title": "Charge d'un condensateur",
            "instructions": "Donnez les unités de chaque résultat.",
            "questions": [
                mcq(
                    "L'unité de la constante de temps τ = RC est :",
                    ["le farad", "la seconde", "l'ohm"],
                    1,
                    "τ est une durée.",
                ),
                mcq(
                    "Au début de la charge d'un condensateur déchargé, uC vaut :",
                    ["0", "E", "0,63 E"],
                    0,
                    "uC(0) = E (1 − 1) = 0.",
                ),
                written(
                    "On charge un condensateur de 47 µF à travers un résistor de 10 kΩ sous "
                    "E = 6 V. Calculez τ, puis uC à t = τ.",
                    "τ = 10 000 × 47 × 10⁻⁶ = 0,47 s ; uC(τ) ≈ 0,63 × 6 ≈ 3,8 V.",
                ),
            ],
        },
    },
]
