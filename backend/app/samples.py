"""Cours de départ, originaux. Créés en BROUILLON : un enseignant les relit avant publication."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.courses.models import Course, Lesson, Question
from app.modules.users.models import User


def q(prompt: str, choices: list[str], answer: int, explanation: str) -> dict[str, Any]:
    return {"prompt": prompt, "choices": choices, "answer": answer, "explanation": explanation}


SAMPLES: list[dict[str, Any]] = [
    {
        "title": "الأعداد الكسرية",
        "description": "مدخل إلى الكسور: المعنى، المقارنة والجمع.",
        "subject": "math",
        "level": "b7",
        "language": "ar",
        "lessons": [
            {
                "title": "ما هو الكسر؟",
                "content": "الكسر يعبّر عن جزء من كلّ.\n\n"
                "في الكسر 3/4: العدد 4 هو المقام، ويبيّن أن الكلّ مقسوم إلى 4 أجزاء متساوية. "
                "والعدد 3 هو البسط، ويبيّن أننا أخذنا 3 أجزاء.\n\n"
                "مثال: قسمنا خبزة إلى 8 قطع متساوية وأكلنا قطعتين، أي 2/8 من الخبزة، وهو 1/4.",
                "questions": [
                    q(
                        "في الكسر 5/7، ما هو المقام؟",
                        ["5", "7", "12"],
                        1,
                        "المقام هو العدد السفلي.",
                    ),
                    q("أي كسر يساوي 1/2؟", ["2/4", "2/3", "1/4"], 0, "نضرب البسط والمقام في 2."),
                ],
            },
            {
                "title": "جمع كسرين لهما نفس المقام",
                "content": "عندما يكون للكسرين نفس المقام، نجمع البسطين ونحتفظ بالمقام.\n\n"
                "مثال: 2/9 + 5/9 = 7/9.",
                "questions": [
                    q("1/5 + 3/5 = ؟", ["4/10", "4/5", "3/25"], 1, "نجمع البسطين فقط."),
                    q("3/8 + 5/8 = ؟", ["1", "8/16", "15/8"], 0, "8/8 تساوي 1."),
                ],
            },
        ],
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
    },
]


def load_samples(db: Session, teacher: User) -> int:
    """Ajoute à cet enseignant les cours qu'il n'a pas encore. Renvoie le nombre créé."""
    existing = set(db.scalars(select(Course.title).where(Course.teacher_id == teacher.id)))
    created = 0
    for sample in SAMPLES:
        if sample["title"] in existing:
            continue
        fields = {key: value for key, value in sample.items() if key != "lessons"}
        course = Course(teacher_id=teacher.id, status="draft", **fields)
        course.lessons = [
            Lesson(
                position=index,
                title=lesson["title"],
                content=lesson["content"],
                questions=[
                    Question(position=i, **item) for i, item in enumerate(lesson["questions"])
                ],
            )
            for index, lesson in enumerate(sample["lessons"], start=1)
        ]
        db.add(course)
        created += 1
    db.commit()
    return created
