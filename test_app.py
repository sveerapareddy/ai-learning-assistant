"""Exercise the Streamlit UI with a fresh, anonymous database per test.

The model boundary is mocked so this suite stays offline. Run model.py separately
to exercise the actual FLAN-T5 weights.
"""

from html import unescape
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import engine


APP = Path(__file__).with_name("app.py")


def html(app):
    return unescape("\n".join(node.proto.body for node in app.get("html")))


def captions(app):
    return "\n".join(node.value for node in app.caption)


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.app = self.launch()

    def launch(self):
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        self.assertFalse(app.exception)
        self.addCleanup(app.session_state["db"].close)
        return app

    def check(self):
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)

    def click(self, label):
        next(button for button in self.app.button if button.label == label).click().run()
        self.check()

    def view(self, key):
        self.app.button_group(key="view_en").select(key).run()
        self.check()

    def answer(self, count):
        """Use the active shuffled options, never a hard-coded option index."""
        app = self.app
        items = app.session_state["attempt"]["items"]
        self.assertEqual(len(app.radio), 3)
        for i, (widget, item) in enumerate(zip(app.radio, items)):
            index = (item["answer"] + int(i >= count)) % len(item["options"])
            widget.set_value(item["options"][index])
        self.click("Check answers")
        self.assertEqual(len(app.success), count)
        self.assertEqual(len(app.info), 3 - count)
        for item in items:
            self.assertIn(item["feedback"], [m.value for m in app.markdown])

    def test_lesson_language_and_focus_keep_the_selected_topic(self):
        app = self.app
        self.assertIn("Equivalent fractions", html(app))
        self.assertIn("https://openstax.org/books/", captions(app))
        app.selectbox(key="subject_en").select("Science").run()
        app.selectbox(key="topic_Science_en").select("matter").run()
        app.selectbox(key="grade").select(8).run()
        app.selectbox(key="language").select("te").run()
        app.button_group(key="focus").select("example").run()
        self.check()
        card = engine.lesson("matter", 8, "te", 3, "example")
        body = html(app)
        self.assertIn('lang="te"', body)
        self.assertIn(card["topic"], body)
        self.assertLess(body.index(card["example"]), body.index(card["explanation"]))
        self.assertIn(card["source"]["url"], captions(app))
        self.assertEqual(app.button_group(key="view_te").options[1], "సాధన")
        app.button(key="practice").click().run()
        self.check()
        self.assertEqual(app.session_state["attempt"]["identity"], ("matter", 8, "te"))
        self.assertEqual(len(app.radio), 3)

    def test_keyword_search_and_no_evidence_message(self):
        app = self.app
        app.text_input[0].set_value("denominator").run()
        self.check()
        self.assertTrue(any("https://openstax.org/books/" in m.value for m in app.markdown))
        app.text_input[0].set_value("xqznoresults").run()
        self.check()
        self.assertIn("No matching text", app.info[0].value)
        self.assertFalse(any("https://openstax.org/books/" in m.value for m in app.markdown))

    def test_model_failure_is_labeled_and_retry_is_grounded(self):
        app = self.app
        app.text_input[0].set_value("xqznoresults").run()
        initial = engine.lesson("fractions", 6, "en", 1)
        with patch("model.generate", side_effect=RuntimeError("internal-detail")) as generate:
            app.button(key="ai").click().run()
            generate.assert_called_once()
        self.check()
        self.assertIn("unavailable", app.warning[0].value)
        self.assertNotIn("internal-detail", app.warning[0].value)
        self.assertIn(initial["guide"], html(app))
        with patch("model.generate", return_value=1) as generate:
            app.button(key="ai").click().run()
            context, candidates = generate.call_args.args
        self.check()
        self.assertNotIn("xqznoresults", context)
        for passage in initial["citations"]:
            self.assertIn(passage["text"], context)
        self.assertIn(candidates[1], html(app))
        self.assertIn(initial["explanation"], html(app))
        self.assertIn("FLAN-T5", captions(app))
        self.assertFalse(app.warning)
        app.selectbox(key="grade").select(7).run()
        self.check()
        self.assertIn("Prepared prompt", captions(app))

    def test_incomplete_round_feedback_adaptation_and_reruns(self):
        app = self.app
        app.button(key="practice").click().run()
        db = app.session_state["db"]
        self.click("Check answers")
        self.assertIn("each question", app.warning[0].value)
        self.assertEqual(engine.history(db), [])
        self.answer(3)
        app.run()
        self.check()
        self.assertEqual(len(engine.history(db)), 1)
        self.click("New round")
        self.assertEqual(app.session_state["attempt"]["level"], 2)
        self.answer(1)
        self.click("View progress")
        results = app.dataframe[0].value
        self.assertEqual(results["Correct / 3"].tolist(), [3, 1])
        self.assertEqual(results["Next level"].tolist(), [2, 1])
        self.assertEqual(len(app.get("plotly_chart")), 1)
        self.assertEqual(app.get("download_button")[0].label, "Download results")
        self.assertNotIn("attempt_id", results.columns)

    def test_progress_is_private_filterable_and_clearable(self):
        app = self.app
        self.view("quiz")
        self.answer(2)
        app.selectbox(key="topic_Mathematics_en").select("ratios").run()
        self.answer(3)
        self.view("progress")
        self.assertEqual(len(app.dataframe[0].value), 2)
        app.selectbox[-1].select("ratios").run()
        self.check()
        self.assertEqual(app.dataframe[0].value["Topic"].tolist(), ["Ratios"])
        other = self.launch()
        other.button_group(key="view_en").select("progress").run()
        self.assertFalse(other.exception)
        self.assertFalse(other.dataframe)
        self.assertEqual(len(engine.history(app.session_state["db"])), 2)
        self.click("Clear all scores")
        self.assertFalse(app.dataframe)
        self.assertEqual(engine.history(app.session_state["db"]), [])
        self.assertNotIn("attempt", app.session_state)

    def test_translated_topic_labels_and_per_subject_selection(self):
        app = self.app
        app.selectbox(key="topic_Mathematics_en").select("ratios").run()
        app.selectbox(key="language").select("te").run()
        self.assertEqual(app.selectbox(key="subject_te").options, ["గణితం", "సామాన్య శాస్త్రం"])
        self.assertEqual(app.selectbox(key="topic_Mathematics_te").value, "ratios")
        self.assertIn("నిష్పత్తులు", app.selectbox(key="topic_Mathematics_te").options)
        app.selectbox(key="subject_te").select("Science").run()
        app.selectbox(key="topic_Science_te").select("matter").run()
        app.selectbox(key="language").select("en").run()
        self.check()
        self.assertEqual(app.selectbox(key="subject_en").value, "Science")
        self.assertEqual(app.selectbox(key="topic_Science_en").value, "matter")
        app.selectbox(key="subject_en").select("Mathematics").run()
        self.assertEqual(app.selectbox(key="topic_Mathematics_en").value, "ratios")

    def test_rapid_selections_register_once_and_translate(self):
        app = self.app
        self.view("quiz")
        for i in range(3):
            app.radio[i].set_value(app.radio[i].options[0]).run()
            self.assertIn(f"{i+1} of 3 answered", captions(app))
        app.selectbox(key="language").select("te").run()
        self.assertEqual(app.button_group(key="view_te").value, "quiz")
        self.assertEqual([r.value for r in app.radio], [r.options[0] for r in app.radio])
        self.click("జవాబులు చూడండి")
        self.assertEqual(len(engine.history(app.session_state["db"])), 1)

    def test_partial_and_scored_round_survive_language_switch(self):
        app = self.app
        app.selectbox(key="grade").select(7).run()
        self.view("quiz")
        old = app.session_state["attempt"]
        uid, seed = old["id"], old["seed"]
        expected = engine.quiz("fractions", 2, "te", seed)
        first = old["items"][0]
        app.radio[0].set_value(first["options"][first["answer"]]).run()
        app.selectbox(key="language").select("te").run()
        self.check()
        self.assertEqual(app.session_state["attempt"]["id"], uid)
        self.assertEqual(app.session_state["attempt"]["items"], expected)
        self.assertEqual(app.radio[0].value, expected[0]["options"][expected[0]["answer"]])
        for q, radio in zip(expected[1:], app.radio[1:]):
            radio.set_value(q["options"][q["answer"]]).run()
        self.click("జవాబులు చూడండి")
        self.assertEqual(len(app.success), 3)
        app.selectbox(key="language").select("en").run()
        self.check()
        self.assertEqual(len(app.success), 3)
        self.assertEqual(len(engine.history(app.session_state["db"])), 1)
        self.assertEqual(app.session_state["attempt"]["level"], 2)
        self.assertEqual(app.session_state["attempt"]["next_level"], 3)
        self.assertEqual(app.session_state["attempt"]["items"], engine.quiz("fractions", 2, "en", seed))
        self.click("New round")
        self.assertEqual(app.session_state["attempt"]["level"], 3)
        self.assertTrue(all(r.value is None for r in app.radio))

    def test_teacher_language_keeps_timing_and_chosen_level(self):
        app = self.app
        app.selectbox(key="grade").select(8).run()
        self.view("plan")
        app.select_slider[0].set_value(55).run()
        app.selectbox[-1].select(1).run()
        app.selectbox(key="language").select("te").run()
        self.check()
        self.assertEqual(app.select_slider[0].value, 55)
        self.assertEqual(app.selectbox[-1].value, 1)
        app.selectbox(key="grade").select(7).run()
        self.assertEqual(app.selectbox[-1].value, 2)
        self.assertEqual(app.select_slider[0].value, 55)

    def test_teacher_plan_time_objective_exit_ticket_and_telugu(self):
        app = self.app
        self.view("plan")
        self.assertEqual(app.get("download_button")[0].label, "Download plan")
        app.selectbox(key="language").select("te").run()
        app.select_slider[0].set_value(55).run()
        app.selectbox[-1].select(3).run()
        self.check()
        plan = engine.plan("fractions", 6, "te", 3, 55)
        body = html(app)
        self.assertIn(plan["objective"], body)
        for step in plan["steps"]:
            self.assertIn(f'{step["minutes"]} నిమి · {step["title"]}', body)
            self.assertIn(step["detail"], body)
        self.assertIn("సమాధానం", body)
        self.assertIn(plan["source"]["url"], captions(app))
        self.assertEqual(len(app.get("download_button")), 1)


if __name__ == "__main__":
    unittest.main()
