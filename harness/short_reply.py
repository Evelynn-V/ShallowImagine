"""Short category mistakes with mappings that can be shown alongside the joke."""

from __future__ import annotations

import random

from .domains import DOMAINS
from .guard import assess
from .metrics import score_answer
from .misread import domain_candidates
from .models import Result
from .parse import parse
from .persona import get_persona
from .short_scenes import FALLBACKS, SETUPS


GUARDED_REPLIES = {
    "civil": "土木工程组把这题标成了「月球施工图」。目前卡在地球公章盖不上去这一步。",
    "cooking": "厨房已经把这题交给面团了。面团保持沉默，只有酵母表示还要再想一会儿。",
}


def generate_short_replies(
    text: str, persona: str, seed: int, *, compare: bool = False
) -> list[Result]:
    scene = parse(text)
    guard = assess(scene)
    rng = random.Random(seed)
    voice = get_persona(persona)
    frames = {}
    if guard.guarded:
        candidates = tuple((key, None) for key in GUARDED_REPLIES)
    else:
        source = scene.raw.lower()
        setup = next((setup for setup in SETUPS if setup.matches(source)), None)
        if setup:
            frames = {frame.domain: frame for frame in setup.frames}
            candidates = tuple((frame.domain, frame.shared) for frame in setup.frames)
        else:
            candidates = tuple((key, None) for key, _ in domain_candidates(scene))
    selected = rng.sample(candidates, min(len(candidates), 2 if compare else 1))

    replies = []
    for key, shared in selected:
        domain = DOMAINS[key]
        mappings = ()
        if guard.guarded:
            answer = GUARDED_REPLIES[key]
        elif key in frames:
            answer, mappings = frames[key].text, frames[key].mappings
        else:
            question = " ".join(scene.raw.split()).rstrip("。？?！!")
            if len(question) > 40:
                question = question[:39] + "…"
            premise, punchline = FALLBACKS[key]
            answer = f"「{question}」？{premise}{punchline}"

        answer = voice.opening + answer
        replies.append(
            Result(
                answer,
                {
                    "topic": None if guard.guarded else scene.topic,
                    "target_domain": key,
                    "target_domain_name": domain.name,
                    "shared_property": shared,
                    "mappings": [{"from": source, "to": target} for source, target in mappings],
                    "guarded": guard.guarded,
                    "guard_groups": guard.groups,
                    "backend": "template",
                    "persona": voice.key,
                    "grounded": key in frames,
                    "mode": "harness",
                    "format": "short",
                    "metrics": score_answer(text, answer),
                },
            )
        )
    return replies
