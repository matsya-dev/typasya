import random
import re
import unittest
from itertools import pairwise
from unittest.mock import patch

from typasya import __main__ as app


class SprintTests(unittest.TestCase):
    def start_sprint(self, punctuation):
        sprint = app.Sprint()
        sprint.punctuation = punctuation
        app.random.seed(42)
        sprint.restart()
        return sprint

    def test_punctuation_decorates_the_same_words(self):
        with patch.object(app, "random", random.Random()):
            plain = self.start_sprint(False)
            styled = self.start_sprint(True)
        self.assertRegex(plain.prompt, r"^[a-z ]+$")
        self.assertEqual(plain.prompt.split(), re.findall(r"[a-z]+", styled.prompt.lower()))
        groups = re.split(r"(?<=[.!?]) ", styled.prompt.strip())
        self.assertGreater(len(groups), 1)
        for group in groups:
            self.assertTrue(group[0].isupper())
            self.assertIn(group[-1], ".!?")

    def test_sprint_pool_and_repeats_across_batches(self):
        with patch.object(app, "random", random.Random(42)):
            sprint = app.Sprint()
            for _ in range(9):
                sprint.extend_prompt()
        pool = set(app.WORDS)
        words = sprint.prompt.split()
        self.assertTrue({"krishna", "bhakti", "japa", "prasadam", "kirtan"} <= pool)
        self.assertTrue({"apple", "library", "window"} <= pool)
        self.assertEqual(len(words), 1000)
        self.assertTrue(set(words) <= pool)
        self.assertTrue(all(left != right for left, right in pairwise(words)))


if __name__ == "__main__":
    unittest.main()
