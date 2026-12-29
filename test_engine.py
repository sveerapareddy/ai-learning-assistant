"""Offline checks. Run 'python model.py' separately to test real model assets."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from fractions import Fraction
import hashlib
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import engine
import model
from practice import GENERATORS


class EvidenceTests(unittest.TestCase):
    def test_coverage_and_retrieval(self):
        self.assertEqual(len(engine.catalog()), 6)
        for language in engine.LANGS:
            for entry in engine.catalog(language):
                found = engine.search(entry["topic"], language)
                self.assertEqual(found[0]["topic_id"], entry["id"])
                self.assertTrue(0 < found[0]["score"] <= 1)
                for level in engine.LEVELS:
                    for focus, expected in engine.FOCUS.items():
                        card = engine.lesson(entry["id"], level + 5, language, level, focus)
                        self.assertEqual(card["order"][0], expected)
                        self.assertEqual(card["mode"], "reviewed")
                        topic = engine._book()[entry["id"]]
                        band = topic["levels"][level - 1]
                        self.assertEqual(card["source"], band.get("source", topic["source"]))
                        self.assertEqual(len(card["citations"]), 2)
                        self.assertCountEqual(card["order"], engine.LABELS.keys())
                        for hit in card["citations"]:
                            self.assertEqual(hit["url"], card["source"]["url"])
                            self.assertEqual(hit["text"], card[hit["kind"]])
                            self.assertEqual((hit["topic_id"], hit["level"]), (entry["id"], level))
        self.assertEqual(engine.search("no-overlap-zzzzzzzz"), [])
        self.assertEqual(engine.search("లవం హారం", "te")[0]["topic_id"], "fractions")
        self.assertEqual(engine.search("chlorophyll")[0]["topic_id"], "photosynthesis")

    def test_invalid_content_is_rejected(self):
        topic = deepcopy(engine._book()["fractions"])
        for field, invalid in (("source", dict(topic["source"], url="http://example.com/")),
                               ("topic", {"en": "Only one language"}), ("levels", [])):
            with self.assertRaises(ValueError):
                engine._validate([dict(topic, **{field: invalid})])
        topic["levels"][0]["source"] = dict(topic["source"], url="https://example.com/")
        with self.assertRaises(ValueError):
            engine._validate([topic])
        del topic["levels"][0]["source"]
        topic["levels"][0]["questions"][0]["answer"] = -1
        with self.assertRaises(ValueError):
            engine._validate([topic])

    def test_invalid_controls(self):
        for args in [("unknown", 6, "en", 1), ("ratios", 9, "en", 1),
                     ("ratios", 6, "fr", 2), ("ratios", 6, "te", 0),
                     ("ratios", 6, "en", 2, "<script>")]:
            with self.assertRaises(ValueError):
                engine.lesson(*args)
        with self.assertRaises(ValueError):
            engine.search("x" * 501)

    def test_timed_plan_matches_lesson(self):
        for lang in engine.LANGS:
            for minutes in (10, 25, 30, 43, 60, 120):
                plan = engine.plan("ratios", 7, lang, 2, minutes)
                lesson = engine.lesson("ratios", 7, lang, 2)
                self.assertEqual(len(plan["steps"]), 5)
                self.assertEqual(sum(step["minutes"] for step in plan["steps"]), minutes)
                self.assertTrue(all(s["minutes"] > 0 for s in plan["steps"]))
                self.assertEqual(plan["objective"], lesson["objective"])
                self.assertIn(lesson["example"], [s["detail"] for s in plan["steps"]])
                question = engine._book()["ratios"]["levels"][1]["questions"][-1]
                self.assertIn(question["feedback"][lang], plan["steps"][-1]["detail"])


class PracticeTests(unittest.TestCase):
    def test_reviewed_answer_keys(self):
        # Detect accidental authoring changes even if both translations drift together.
        expected = {
            "fractions": ["2/5", "3/6", "8", "12", "2/3", "Double both numbers", "2/3",
                          "1/12", "No, they are 3 m and 4 m"],
            "ratios": ["4:7", "2:5", "2:3", "3:2", "4", "4:1", "6", "25", "18 and 24"],
            "percentages": ["35/100", "50%", "18%", "20", "30%", "0.07", "₹400", "25%", "99"],
            "photosynthesis": ["Sunlight", "Carbon dioxide", "Oxygen", "Chlorophyll",
                               "In chloroplasts", "Stomata", "Carbon dioxide entering the leaf",
                               "Carbon dioxide may be scarce", "Only light intensity"],
            "matter": ["A stone", "Air", "Its shape", "Air", "75 mL", "Solid and liquid",
                       "Evaporation", "Water vapour in the air", "Total mass"],
            "food_chains": ["Grass", "Leaf → caterpillar", "Snail", "Deer", "Secondary consumer",
                            "Decomposer", "How many grasshoppers are available",
                            "Some energy leaves as heat or goes to decomposers",
                            "Several connected feeding paths"],
        }
        for topic_id, answers in expected.items():
            selected = [q["options"][q["answer"]]["en"]
                        for s in engine._book()[topic_id]["levels"] for q in s["questions"]]
            self.assertEqual(selected, answers)

    def test_quiz_is_reproducible_and_bilingual(self):
        for key, item in engine._book().items():
            for section in item["levels"]:
                level = section["level"]
                authored = {q["question"]["en"]: q for q in section["questions"]}
                for seed in range(20):
                    en = engine.quiz(key, level, "en", seed)
                    te = engine.quiz(key, level, "te", seed)
                    self.assertEqual(en, engine.quiz(key, level, "en", seed))
                    self.assertEqual(len(en), 3)
                    self.assertEqual(sum(q["generated"] for q in en), int(key in GENERATORS))
                    for a, b in zip(en, te):
                        self.assertEqual(a["answer"], b["answer"])
                        self.assertEqual(len(set(a["options"])), 3)
                        self.assertEqual(len(set(b["options"])), 3)
                        if a["generated"]:
                            self.assertEqual(a["options"], b["options"])
                            continue
                        original = authored[a["question"]]
                        self.assertEqual(original["question"]["te"], b["question"])
                        for question, lang in ((a, "en"), (b, "te")):
                            expected = original["options"][original["answer"]][lang]
                            self.assertEqual(question["options"][question["answer"]], expected)
                            self.assertEqual(question["feedback"], original["feedback"][lang])

    @staticmethod
    def solve(key, level, question):
        """Independently reconstruct each worked answer from the visible numbers."""
        nums = [int(number) for number in re.findall(r"\d+", question)]
        if key == "fractions":
            if level == 1:
                return Fraction(*nums)
            if level == 2:
                return Fraction(*nums[:2]) * nums[2]
            return Fraction(*nums[:2]) - Fraction(*nums[2:4])
        if key == "ratios":
            a, b, *tail = nums
            if level == 1:
                return f"{a}:{b}"
            if level == 2:
                return Fraction(b * tail[0], a)
            return Fraction(a * b, b + tail[0])
        a, b = nums
        if level == 1:
            return f"{a}%"
        return Fraction(a * b, 100) if level == 2 else Fraction(a * (100 - b), 100)

    def test_exact_arithmetic_for_900_generated_problems(self):
        for key in GENERATORS:
            for level in engine.LEVELS:
                prompts = set()
                for seed in range(100):
                    (item,) = [q for q in engine.quiz(key, level, "en", seed) if q["generated"]]
                    prompts.add(item["question"])
                    expected = self.solve(key, level, item["question"])
                    choices = item["options"]
                    if not isinstance(expected, str):
                        choices = [Fraction(s) for s in choices]
                    self.assertEqual(choices.count(expected), 1)
                    self.assertEqual(choices[item["answer"]], expected)
                self.assertGreaterEqual(len(prompts), 8)


class ProgressTests(unittest.TestCase):
    def test_promotion_hold_review_and_bounds(self):
        with closing(engine.connect()) as db:
            for grade in engine.GRADES:
                self.assertEqual(engine.level_for(db, "fractions", grade), grade - 5)
            for i, (score, expected) in enumerate(((0, 1), (3, 2), (2, 2), (3, 3), (3, 3), (1, 2))):
                current = engine.level_for(db, "fractions", 6)
                target = engine.record(db, "fractions", 6, current, score, 3, str(i))
                self.assertEqual(target, expected)
            self.assertEqual(engine.level_for(db, "fractions", 8), 3)
            self.assertEqual(engine.level_for(db, "ratios", 6), 1)

    def test_replay_does_not_duplicate_a_round(self):
        with closing(engine.connect()) as db:
            for _ in range(2):
                engine.record(db, "ratios", 6, 1, 2, 3, "round1")
            self.assertEqual(len(engine.history(db)), 1)
            with self.assertRaises(ValueError):
                engine.record(db, "ratios", 6, 1, 3, 3, "round1")
            for score in (-1, 4, 1.5, True):
                with self.assertRaises(ValueError):
                    engine.record(db, "ratios", 6, 1, score, 3, "invalid")
            self.assertEqual(engine.history(db)[0]["correct"], 2)

    def test_separate_sessions_reruns_and_reset(self):
        with closing(engine.connect()) as a, closing(engine.connect()) as b:
            with ThreadPoolExecutor(max_workers=1) as worker:
                worker.submit(engine.record, a, "ratios", 7, 2, 3, 3, "ok").result()
            self.assertEqual(engine.level_for(a, "ratios", 7), 3)
            self.assertEqual(engine.history(b), [])
            engine.reset(a)
            self.assertEqual(engine.history(a), [])


class GenerationTests(unittest.TestCase):
    def test_constrained_decoding_rejects_unknown_tokens(self):
        scores = {0: 999, 1: 0, 2: 1, 3: 10, 4: 2, 5: 7}
        paths = [[2, 1], [3, 4, 1], [3, 5, 1]]
        self.assertEqual(model._decode(paths, lambda prefix: scores), 2)
        with self.assertRaises(ValueError):
            model._decode([[1], [1]], lambda prefix: scores)

    def test_context_is_retrieved_and_output_is_bounded(self):
        with patch("model.generate", return_value=11) as generate:
            card = engine.lesson("fractions", 7, "en", 2, "example", True)
            prompt, choices = generate.call_args.args
            for passage in card["citations"]:
                self.assertIn(passage["text"], prompt)
            self.assertEqual(card["guide"], choices[11])
            self.assertEqual(card["mode"], "model")
            telugu = engine.lesson("fractions", 7, "te", 2, "example", True)
            self.assertRegex(telugu["guide"], "[ఀ-౿]")
            self.assertEqual(telugu["mode"], "model")
        for bad in (-1, 999, "unverified text"):
            with patch("model.generate", return_value=bad), self.assertLogs("engine", "WARNING"):
                self.assertEqual(engine.lesson("ratios", 8, "en", 3, use_ai=True)["mode"], "fallback")

    def test_fallback_keeps_all_facts_offline(self):
        reference = engine.lesson("fractions", 6, "te", 1)
        with patch("model.generate", side_effect=TimeoutError), self.assertLogs("engine", "WARNING"):
            card = engine.lesson("fractions", 6, "te", 1, use_ai=True)
        self.assertEqual(card, dict(reference, mode="fallback"))

    def test_model_files_must_match_the_pinned_hash(self):
        data = b"model fixture"
        entry = ("fake.model", (hashlib.sha256(data).hexdigest(), len(data)))
        with TemporaryDirectory() as temp, patch.dict(model.FILES, [entry]):
            folder = Path(temp)
            response = BytesIO(b"bad")
            response.url = "https://huggingface.co/"
            with patch("model.urlopen", return_value=response), self.assertRaises(ValueError):
                model._file(entry[0], folder)
            self.assertFalse(list(folder.iterdir()))
            (folder / entry[0]).write_bytes(data)
            with patch("model.urlopen", side_effect=AssertionError):
                self.assertEqual(model._file(entry[0], folder).read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
