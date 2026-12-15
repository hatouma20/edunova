"""Mesure de la qualité de l'assistant sur de vraies leçons, à relancer après tout changement de
modèle, de consigne ou de format : python -m app.modules.ai.evaluation [nombre] [graine].

Chaque question brute du modèle passe par le même juge que le serveur ; on compte combien sont
gardées et pourquoi les autres sont écartées. Le modèle doit tourner (AI_URL).
"""

import json
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path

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


def generate(count: int, seed: int, settings: Settings) -> list[dict[str, str]]:
    runs = []
    for language, level, title, content in lessons(count, seed):
        system = orchestrator.SYSTEM.format(language=orchestrator.LANGUAGES[language], level=level)
        text = f"Lesson title: {title}\n\nLesson:\n{content[: orchestrator.MAX_LESSON_CHARS]}"
        started = time.monotonic()
        try:
            raw = orchestrator.complete(settings.ai_url, settings.ai_timeout_seconds, system, text)
        except Exception as error:  # noqa: BLE001 - on mesure, on ne s'arrête pas à un échec
            raw = f"ERREUR {type(error).__name__}"
        seconds = f"{time.monotonic() - started:.0f}"
        runs.append(
            {
                "language": language,
                "level": level,
                "title": title,
                "content": content,
                "raw": raw,
                "seconds": seconds,
            }
        )
    return runs


def main() -> int:
    """EVAL_DUMP=fichier garde les sorties brutes ; EVAL_REPLAY=fichier les rejuge sans modèle ;
    EVAL_SHOW=1 affiche les questions écartées."""
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    replay = os.environ.get("EVAL_REPLAY")
    if replay:
        runs = json.loads(Path(replay).read_text(encoding="utf-8"))
    else:
        settings = Settings()
        if not settings.ai_url:
            print("AI_URL n'est pas défini : aucun modèle à mesurer.", file=sys.stderr)
            return 1
        runs = generate(count, seed, settings)
        if dump := os.environ.get("EVAL_DUMP"):
            Path(dump).write_text(json.dumps(runs, ensure_ascii=False), encoding="utf-8")
    reasons: Counter[str] = Counter()
    asked = kept = failures = seconds = 0
    for run in runs:
        try:
            items = json.loads(run["raw"])["questions"]
        except (ValueError, KeyError, TypeError):
            failures += 1
            print(f"[{run['language']} {run['level']}] {run['title'][:40]} : échec")
            continue
        seconds += int(run.get("seconds", 0))
        lesson_words = orchestrator.words(f"{run['title']}\n{run['content']}")
        verdicts = [orchestrator.judge(item, lesson_words) for item in items]
        asked += len(verdicts)
        kept += sum(verdict is None for verdict in verdicts)
        reasons.update(verdict for verdict in verdicts if verdict)
        good = sum(verdict is None for verdict in verdicts)
        print(f"[{run['language']} {run['level']}] {run['title'][:40]} : {good}/{len(verdicts)}")
        if os.environ.get("EVAL_SHOW"):
            for item, verdict in zip(items, verdicts, strict=True):
                if verdict:
                    print(f"    ÉCARTÉE ({verdict}) : {json.dumps(item, ensure_ascii=False)}")
    mean = seconds / max(len(runs) - failures, 1)
    print(f"\n{kept}/{asked} questions gardées, {failures} échec(s), {mean:.0f} s par génération")
    for reason, number in reasons.most_common():
        print(f"  écartées : {reason} × {number}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
