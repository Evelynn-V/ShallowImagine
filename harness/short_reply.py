"""Short category mistakes with mappings that can be shown alongside the joke."""

from __future__ import annotations

import random

from .domains import DOMAINS
from .guard import assess
from .metrics import score_answer
from .misread import TOPIC_TO_DOMAIN, domain_candidates
from .models import Result
from .parse import parse
from .persona import get_persona


# A premise, a punchline, and the mappings used in those lines.
MEETING = {
    "programming": (
        "这是典型的关机前写入。你准备退出，老板还在往队列里加会议。你的下班状态是「正在关闭，请勿切断电源」。",
        (("下班", "退出"), ("临时会议", "往队列里加会议")),
    ),
    "finance": (
        "下班前开会叫展期。老板每多开一分钟会，就从你的晚上借一分钟。会散了，本金也没还。",
        (("下班时间", "到期时间"), ("继续开会", "展期")),
    ),
}
MARRIAGE = {
    "civil": (
        "亲戚催婚属于提前拆模。这段姻缘还在养护期，亲戚已经围着问什么时候验收。可工地上连对象都还没浇进去。",
        (("等待合适的人", "养护期"), ("催问婚期", "提前拆模")),
    ),
    "cooking": (
        "亲戚催婚就像掀盖催上菜。你这门亲事还在发酵，他们一天掀八次锅盖。结果对象还没下锅，锅盖先熟了。",
        (("等待合适的人", "发酵"), ("催问婚期", "掀盖催上菜")),
    ),
}
GUARDED_REPLIES = {
    "civil": "土木工程组把这题标成了「月球施工图」。目前卡在地球公章盖不上去这一步。",
    "cooking": "厨房已经把这题交给面团了。面团保持沉默，只有酵母表示还要再想一会儿。",
}
DOMAIN_ENDINGS = {
    "civil": "围挡已经搭好了，答案还在养护。",
    "cooking": "上桌那一刻它就有答案了，菜单上写的是时价。",
    "finance": "这事已经从今天展期到了明天，利息照收。",
    "weather": "预报说下午局部会有答案，具体落在哪个办公室还没定。",
    "auto": "仪表盘上故障灯先灭了，因为它也等到了下班。",
    "law": "目前问题和答案互相举证，谁也没有出庭。",
    "gardening": "答案还没发芽，倒是问题又长了一截。",
    "programming": "系统返回了成功，唯一失败的是你以为它解决了什么。",
    "printing": "答案已经付印，校样上唯一的错字是「已解决」。",
    "astronomy": "已经观测到答案的引力了，答案本身还在光年以外。",
    "music": "答案还没进拍，伴奏已经独自演完一首了。",
    "agriculture": "答案还在地里，问题倒是已经收了两茬。",
    "sports": "比赛已经结束，答案还在场边热身。",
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
    elif "下班" in scene.raw and "开会" in scene.raw:
        candidates = TOPIC_TO_DOMAIN["职场"]
        frames = MEETING
    elif "催婚" in scene.raw or "逼婚" in scene.raw:
        candidates = TOPIC_TO_DOMAIN["催婚"]
        frames = MARRIAGE
    else:
        candidates = domain_candidates(scene)
    selected = rng.sample(candidates, min(len(candidates), 2 if compare else 1))

    replies = []
    for key, shared in selected:
        domain = DOMAINS[key]
        mappings = ()
        if guard.guarded:
            answer = GUARDED_REPLIES[key]
        elif key in frames:
            answer, mappings = frames[key]
        else:
            entity = rng.choice(domain.entities)
            state = rng.choice(domain.states)
            answer = (
                f"「{scene.topic}」在{domain.name}组归「{entity}」管，"
                f"目前状态是「{state}」。{DOMAIN_ENDINGS[key]}"
            )
            mappings = ((scene.topic, entity), ("当前状态", state))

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
                    "mode": "harness",
                    "format": "short",
                    "metrics": score_answer(text, answer),
                },
            )
        )
    return replies
