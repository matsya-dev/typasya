import unittest
from itertools import count
from unittest.mock import Mock, patch

from typasya import __main__ as app


class QuoteRetryTests(unittest.TestCase):
    def test_ctrl_r_retries_during_typing_and_after_results(self):
        original = ("First reference", "First quote!")
        following = ("Next reference", "Another quote.")
        plain = "first quote"
        screen = Mock()
        screen.get_wch.side_effect = ["\x10", "x", "\x12", *plain, "\x12", "\t", KeyboardInterrupt]
        states = []

        def record(_screen, sprint, _now, *_styles):
            states.append({
                "source": sprint.source, "prompt": sprint.prompt, "typed": "".join(sprint.typed),
                "punctuation": sprint.punctuation, "started": sprint.started,
                "finished": sprint.finished, "attempts": sprint.attempts, "hits": sprint.hits,
            })

        with (
            patch.object(app, "load_quotes", return_value=[original, following]),
            patch.object(app, "HighScores"),
            patch.object(app.random, "sample", return_value=[following, original]),
            patch.object(app, "draw", side_effect=record),
            patch.object(app.time, "monotonic", side_effect=count()),
            patch.object(app.curses, "has_colors", return_value=False),
            patch.object(app.curses, "tigetstr", return_value=None),
            patch.object(app.curses, "curs_set"),
        ):
            with self.assertRaises(KeyboardInterrupt):
                app.play(screen, None, None)

        self.assertEqual(states[2]["typed"], "x")
        self.assertEqual(states[2]["attempts"], 1)
        self.assertIsNotNone(states[2]["started"])
        expected_retry = {
            "source": original[0], "prompt": plain, "typed": "", "punctuation": False,
            "started": None, "finished": False, "attempts": 0, "hits": 0,
        }
        self.assertEqual(states[3], expected_retry)
        self.assertGreater(states[4]["started"], states[2]["started"])
        self.assertTrue(states[-3]["finished"])
        self.assertEqual(states[-3]["attempts"], len(plain))
        self.assertEqual(states[-3]["hits"], len(plain))
        self.assertEqual(states[-2], expected_retry)
        self.assertEqual(states[-1]["source"], following[0])

    def test_retry_and_tab_hints_fit_on_one_line(self):
        for size in ((8, 30), (24, 80)):
            screen = Mock()
            screen.getmaxyx.return_value = size
            sprint = app.Sprint(quotes=[("Reference", "Quote.")])
            app.draw(screen, sprint, 0, 0, 0, 0, 0, 0)
            labels = [call.args[2][:call.args[3]] for call in screen.addnstr.call_args_list]
            self.assertTrue(any("Tab next" in label and "Ctrl+R retry" in label for label in labels))
            self.assertTrue(any("Ctrl+C quit" in label for label in labels))


if __name__ == "__main__":
    unittest.main()
