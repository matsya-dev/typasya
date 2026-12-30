import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from typasya import __main__ as app


class HighScoreTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "scores.sqlite3"

    def test_quotes_keep_the_best_completed_speed_across_sessions(self):
        for punctuation, key_interval, expected in ((True, 0.1, 144), (False, 0.5, 30)):
            quote = app.Sprint(quotes=[("Reference", "Hello!")], scores=app.HighScores(self.path))
            quote.punctuation = punctuation
            quote.restart(keep_quote=True)
            for index, char in enumerate(quote.prompt):
                quote.type(char, index * key_interval)
            self.assertTrue(quote.finished)
            self.assertEqual(quote.best_wpm, expected)

        restarted = app.Sprint(quotes=[("Reference", "Hello!")], scores=app.HighScores(self.path))
        for index, char in enumerate(restarted.prompt):
            restarted.type(char, float(index))
        self.assertLess(restarted.results()[0], restarted.best_wpm)
        self.assertEqual(restarted.best_wpm, 144)

    def test_sprint_records_distinguish_duration_and_punctuation(self):
        expected = {}
        for index, duration in enumerate(app.DURATIONS):
            for punctuation in (False, True):
                sprint = app.Sprint(duration=duration, scores=app.HighScores(self.path))
                sprint.punctuation = punctuation
                sprint.restart()
                correct_count = duration * (2 * index + 1 + int(punctuation))
                for char in sprint.prompt[:correct_count]:
                    sprint.type(char, 0.0)
                sprint.expire(duration - 1)
                self.assertIsNone(sprint.best_wpm)
                sprint.expire(duration)
                expected[(duration, punctuation)] = round(sprint.results()[0])
                self.assertEqual(sprint.best_wpm, expected[(duration, punctuation)])

        reopened = app.HighScores(self.path)
        for (duration, punctuation), best in expected.items():
            self.assertEqual(reopened.record(f"sprint-{duration}", punctuation, 0), best)

    def test_unfinished_attempts_create_no_score_file(self):
        quote = app.Sprint(quotes=[("Reference", "Hello!")], scores=app.HighScores(self.path))
        quote.type("H", 1.0)
        quote.restart(keep_quote=True)
        self.assertFalse(self.path.exists())

    def test_score_storage_failure_preserves_results(self):
        self.path.write_text("Not a directory")
        quote = app.Sprint(quotes=[("Reference", "A!")], scores=app.HighScores(self.path / "scores.sqlite3"))
        quote.type("A", 0.0)
        quote.type("!", 1.0)
        self.assertTrue(quote.finished)
        self.assertIsNone(quote.best_wpm)
        self.assertEqual(quote.results(), (24, 100))

    @unittest.skipIf(app.os.name == "nt", "macOS uses a different scores directory")
    def test_macos_keeps_existing_scores_after_lowercase_rename(self):
        home = self.path.parent
        directory = home / "Library" / "Application Support"
        with patch.object(app.sys, "platform", "darwin"), patch.object(Path, "home", return_value=home):
            self.assertEqual(app.score_path(), directory / "typasya" / "scores.sqlite3")
            legacy = directory / "typasya".capitalize() / "scores.sqlite3"
            self.assertEqual(app.HighScores(legacy).record("quote", True, 108), 108)
            self.assertEqual(app.HighScores(app.score_path()).record("quote", True, 90), 108)


if __name__ == "__main__":
    unittest.main()
