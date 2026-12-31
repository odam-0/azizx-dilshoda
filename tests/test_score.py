import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "eval"))
import score


def row(answer, finish="stop", cat="til", tok=50, sec=1.0):
    return {"id": 1, "cat": cat, "q": "?", "a": answer, "finish": finish, "tok": tok, "sec": sec}


GOOD = "Toshkent O'zbekistonning poytaxti va eng katta shahri hisoblanadi."


class Score(unittest.TestCase):
    def test_loop(self):
        self.assertTrue(score.is_loop("men yaxshiroq, " * 40, "length"))
        self.assertFalse(score.is_loop(GOOD, "stop"))
        self.assertTrue(score.is_loop("", "stop"))  # bo'sh javob ham yaroqsiz

    def test_cut_answer_is_judged_harder(self):
        text = "bir ikki uch to'rt " * 2 + "bir"  # 9 so'zdan 4 tasi har xil
        self.assertFalse(score.is_loop(text, "stop"))
        self.assertTrue(score.is_loop(text, "length"))

    def test_counts_the_real_number_of_questions(self):
        s = score.score([row(GOOD)] * 3 + [row("ha " * 30, "length", "fan")])
        self.assertEqual((s["total"], s["loop"], s["cut"], s["speed"]), (4, 1, 1, 50))
        self.assertEqual(s["by_cat"], {"til": 0, "fan": 1})

    def test_uzbek_cyrillic_letters(self):
        for letter in "ўқғҳёЎҚҒҲЁ":
            self.assertEqual(score.score([row(f"{GOOD} {letter}")])["cyrillic"], 1, letter)
        self.assertEqual(score.score([row(GOOD)])["cyrillic"], 0)

    def test_table_puts_the_best_model_first(self):
        bad = score.score([row("ha " * 30, "length")] * 2)
        good = score.score([row(GOOD)] * 2)
        lines = score.table({"bad": bad, "good": good}).splitlines()
        self.assertEqual(lines[2], "| good | 50 tok/s | 0 / 2 | 0 | 0 |")
        self.assertTrue(lines[3].startswith("| bad |"))


if __name__ == "__main__":
    unittest.main()
