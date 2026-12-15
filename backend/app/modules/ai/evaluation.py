"""Mesure de la qualité de l'assistant sur de vraies leçons, à relancer après tout changement de
modèle, de consigne ou de format : python -m app.modules.ai.evaluation [nombre] [graine].

Chaque question brute du modèle passe par le même juge que le serveur ; on compte combien sont
gardées et pourquoi les autres sont écartées. Le modèle doit tourner (AI_URL).
"""

import json
import random
import sys
import time
from collections import Counter

from app.core.config import Settings
from app.modules.ai import orchestrator
from app.samples import SAMPLES


def lessons(count: int, seed: int) -> list[tuple[str, str, str, str]]:
    """Leçons d'essai, réparties entre les trois langues : (langue, niveau, titre, texte)."""
    pool: dict[str, list[tuple[str, str, str, str]]] = {"ar": [], "fr": [], "en": []}
    for course in SAMPLES:
        for lesson in course["lessons"]:
            if 120 <= len(lesson["content"]) <= 3000 and course["language"] in pool:
                pool[course["language"]].append(
                    (course["language"], course["level"], lesson["title"], lesson["content"])
                )
    pool = {language: texts for language, texts in pool.items() if texts}
    rng = random.Random(seed)  # noqa: S311 - tirage d'échantillons, rien de secret
    picked: list[tuple[str, str, str, str]] = []
    while len(picked) < count:
        for language in pool:
            if len(picked) < count:
                picked.append(rng.choice(pool[language]))
    return picked


def main() -> int:
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    settings = Settings()
    if not settings.ai_url:
        print("AI_URL n'est pas défini : aucun modèle à mesurer.", file=sys.stderr)
        return 1
    reasons: Counter[str] = Counter()
    asked = kept = failures = 0
    started = time.monotonic()
    for language, level, title, content in lessons(count, seed):
        system = orchestrator.SYSTEM.format(language=orchestrator.LANGUAGES[language], level=level)
        text = f"Lesson title: {title}\n\nLesson:\n{content[: orchestrator.MAX_LESSON_CHARS]}"
        try:
            raw = orchestrator.complete(settings.ai_url, settings.ai_timeout_seconds, system, text)
            items = json.loads(raw)["questions"]
        except Exception as error:  # noqa: BLE001 - on mesure, on ne s'arrête pas à un échec
            failures += 1
            print(f"[{language} {level}] {title[:40]} : échec ({type(error).__name__})")
            continue
        lesson_words = orchestrator.words(f"{title}\n{content}")
        verdicts = [orchestrator.judge(item, lesson_words) for item in items]
        asked += len(verdicts)
        kept += sum(verdict is None for verdict in verdicts)
        reasons.update(verdict for verdict in verdicts if verdict)
        good = sum(verdict is None for verdict in verdicts)
        print(f"[{language} {level}] {title[:40]} : {good}/{len(verdicts)}")
    minutes = (time.monotonic() - started) / 60
    print(
        f"\n{kept}/{asked} questions gardées, {failures} génération(s) en échec, {minutes:.1f} min"
    )
    for reason, number in reasons.most_common():
        print(f"  écartées : {reason} × {number}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
