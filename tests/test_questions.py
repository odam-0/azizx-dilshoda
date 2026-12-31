import collections
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "eval"))
import ask


class Questions(unittest.TestCase):
    """The results in README are for exactly this set, so it must not change by accident."""

    def setUp(self):
        self.qs = ask.questions()

    def test_ten_topics_with_fifteen_questions(self):
        count = collections.Counter(q["cat"] for q in self.qs)
        self.assertEqual(len(count), 10)
        self.assertEqual(set(count.values()), {15}, count)

    def test_no_question_twice(self):
        self.assertEqual(len({q["q"].lower() for q in self.qs}), 150)

    def test_one_kind_of_apostrophe(self):
        for q in self.qs:
            self.assertIsNone(re.search("[ʻʼ‘’`´]", q["q"]), q)


if __name__ == "__main__":
    unittest.main()
