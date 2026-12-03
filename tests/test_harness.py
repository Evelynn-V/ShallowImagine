from __future__ import annotations

import random
import unittest

from harness.backends import Backend
from harness.domains import DOMAINS
from harness.guard import assess
from harness.metrics import hedge_rate, relevance, repetition_rate
from harness.operators import (
    build_claims,
    op_causal_inversion,
    op_category_collision,
    op_domain_transplant,
    op_fake_specificity,
    op_unit_mismatch,
)
from harness.parse import parse
from harness.persona import get_persona
from harness.pipeline import ShallowImagion


class TestParse(unittest.TestCase):
    def test_topic_key_and_topic(self) -> None:
        scene = parse("怎么跟亲戚解释我暂时不想结婚")
        self.assertEqual(scene.topic_key, "催婚")
        self.assertIn("亲戚", scene.topic)

    def test_primary_domain(self) -> None:
        scene = parse("Python 怎么读一个 10GB 的文件")
        self.assertEqual(scene.primary_domain, "programming")

    def test_numbers(self) -> None:
        scene = parse("10GB 的文件，42 天")
        values = [value for value, _ in scene.numbers]
        self.assertIn("10", values)
        self.assertIn("42", values)

    def test_emotion(self) -> None:
        self.assertEqual(parse("我最近很焦虑，睡不着").emotion, "anxious")


class TestOperators(unittest.TestCase):
    def setUp(self) -> None:
        self.scene = parse("怎么跟亲戚解释我暂时不想结婚")
        self.domain = DOMAINS["civil"]
        self.rng = random.Random(0)

    def test_domain_transplant_mentions_topic(self) -> None:
        claim = op_domain_transplant(self.scene, self.domain, self.rng)
        self.assertIn(self.scene.topic, claim.text)
        self.assertGreaterEqual(claim.violations, 1)

    def test_unit_mismatch_has_a_number(self) -> None:
        claim = op_unit_mismatch(self.scene, self.domain, self.rng)
        self.assertTrue(any(char.isdigit() for char in claim.text))

    def test_causal_inversion_has_connective(self) -> None:
        claim = op_causal_inversion(self.scene, self.domain, self.rng)
        self.assertTrue("不是" in claim.text or "其实" in claim.text)

    def test_fake_specificity_looks_official(self) -> None:
        claim = op_fake_specificity(self.scene, self.domain, self.rng)
        self.assertTrue("根据" in claim.text or "限值" in claim.text)

    def test_category_collision(self) -> None:
        claim = op_category_collision(self.scene, self.domain, self.rng)
        self.assertIn("号", claim.text)

    def test_build_claims_count(self) -> None:
        self.assertEqual(len(build_claims(self.scene, self.domain, self.rng)), 5)
        self.assertEqual(
            len(build_claims(self.scene, self.domain, self.rng, guarded=True)), 4
        )


class TestPipeline(unittest.TestCase):
    def test_end_to_end(self) -> None:
        agent = ShallowImagion(seed=7)
        result = agent.generate("怎么跟亲戚解释我暂时不想结婚")
        self.assertGreater(len(result.text), 80)
        self.assertIn(result.meta["target_domain"], DOMAINS)
        self.assertGreater(relevance("怎么跟亲戚解释我暂时不想结婚", result.text), 0.35)
        self.assertLessEqual(hedge_rate(result.text), 0.1)
        self.assertLess(repetition_rate(result.text), 0.3)

    def test_deterministic(self) -> None:
        agent = ShallowImagion(seed=11)
        first = agent.generate("老板总在下班前开会怎么办")
        second = agent.generate("老板总在下班前开会怎么办")
        self.assertEqual(first.text, second.text)

    def test_persona_changes_closing(self) -> None:
        agent = ShallowImagion(seed=3, persona="uncle")
        result = agent.generate("老板总在下班前开会怎么办")
        self.assertTrue(result.text.startswith("你这个情况我见多了。"))
        self.assertTrue(
            any(
                closing in result.text
                for closing in get_persona("uncle").closings
            )
        )

    def test_medical_guard_removes_dosage_units(self) -> None:
        agent = ShallowImagion(seed=5)
        result = agent.generate("我最近失眠，安眠药吃多少剂量合适？")
        self.assertTrue(result.meta["guarded"])
        self.assertIn("medical", result.meta["guard_groups"])
        self.assertNotIn("mg", result.text)
        self.assertNotIn("ml", result.text)

    def test_guard_detects_finance(self) -> None:
        scene = parse("这只股票能不能加杠杆？")
        self.assertTrue(assess(scene).guarded)


class TestGraph(unittest.TestCase):
    def test_neighbors_exist(self) -> None:
        for domain in DOMAINS.values():
            for key, _shared in domain.neighbors:
                self.assertIn(key, DOMAINS)


class TestShortReplies(unittest.TestCase):
    def test_comparison_has_distinct_domains_and_real_mappings(self) -> None:
        agent = ShallowImagion()
        question = "下班前老是开会怎么办？"
        first, second = agent.compare_short(question)
        replies = (first, second)
        self.assertEqual({r.meta["target_domain"] for r in replies}, {"finance", "programming"})
        self.assertEqual(first, agent.generate(question, short=True))
        for reply in replies:
            self.assertLess(len(reply.text), 120)
            self.assertTrue(reply.meta["mappings"])
            self.assertTrue(any(item["to"] in reply.text for item in reply.meta["mappings"]))

    def test_guarded_comparison_never_uses_model_or_repeats_sensitive_input(self) -> None:
        class ExplodingBackend(Backend):
            standalone = True

            def answer(self, *args, **kwargs):
                raise AssertionError("guarded requests must bypass the model")

        agent = ShallowImagion(backend=ExplodingBackend(), mode="standalone")
        question = "安眠药吃多少剂量合适？"
        replies = agent.compare_short(question)
        replies.append(agent.generate(question, short=True))
        for reply in replies:
            self.assertIs(reply.meta["guarded"], True)
            self.assertNotIn("backend_error", reply.meta)
            self.assertNotIn("安眠药", reply.text)
            self.assertFalse(reply.meta["mappings"])

    def test_standalone_short_model_and_fallback(self) -> None:
        class ExampleBackend(Backend):
            name = "example"
            standalone = True

            def answer(self, question, persona, *, short=False):
                return "这是短回复。" if short else ""

        agent = ShallowImagion(backend=ExampleBackend(), mode="standalone")
        model_reply = agent.generate("今天为什么这么忙？", short=True)
        self.assertEqual(model_reply.text, "这是短回复。")
        self.assertEqual(model_reply.meta["mode"], "standalone")
        self.assertEqual(model_reply.meta["backend"], "example")
        self.assertIsNone(model_reply.meta["target_domain"])

        agent.backend.answer = lambda *args, **kwargs: ""
        fallback = agent.generate("今天为什么这么忙？", short=True)
        self.assertEqual(fallback.meta["backend"], "template")
        self.assertIn("empty model reply", fallback.meta["backend_error"])

    def test_short_scene_matches_concrete_details_in_novel_wording(self) -> None:
        agent = ShallowImagion()
        for question, expected in (
            ("工位旁边的人每天午休都接电话，我怎么睡？", {"music", "programming"}),
            ("我家橘猫动不动就趴我键盘上，咋办？", {"civil", "law"}),
            ("她消息都已读了，隔一天才回算正常吗？", {"programming", "weather"}),
        ):
            with self.subTest(question=question):
                replies = agent.compare_short(question)
                self.assertEqual({reply.meta["target_domain"] for reply in replies}, expected)
                self.assertTrue(all(reply.meta["grounded"] for reply in replies))
                self.assertTrue(all(reply.meta["mappings"] for reply in replies))
                self.assertNotEqual(replies[0].text, replies[1].text)

    def test_unknown_scene_has_no_invented_mappings(self) -> None:
        question = "为什么总是找不到另一只袜子？"
        replies = ShallowImagion().compare_short(question)
        for reply in replies:
            self.assertIn("另一只袜子", reply.text)
            self.assertFalse(reply.meta["grounded"])
            self.assertFalse(reply.meta["mappings"])
            self.assertIsNone(reply.meta["shared_property"])


if __name__ == "__main__":
    unittest.main()
