import contextlib
import io
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import dsa_tracker as t

DAY = date(2026, 1, 10)


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.problems = {}
        t.add(self.problems, 1, "Two Sum", "Arrays", DAY)

    def test_add_schedules_first_review_for_next_day(self):
        self.assertEqual(self.problems["1"]["due"], "2026-01-11")
        self.assertEqual(self.problems["1"]["topic"], "arrays")

    def test_duplicate_is_rejected(self):
        with self.assertRaises(ValueError):
            t.add(self.problems, 1, "Two Sum", "arrays", DAY)

    def test_remembering_lengthens_the_interval(self):
        problem = t.review(self.problems, 1, True, DAY)
        self.assertEqual(problem["due"], "2026-01-13")

    def test_forgetting_resets_the_interval(self):
        t.review(self.problems, 1, True, DAY)
        problem = t.review(self.problems, 1, False, DAY)
        self.assertEqual((problem["level"], problem["due"]), (0, "2026-01-11"))

    def test_level_stops_at_longest_interval(self):
        for _ in range(20):
            problem = t.review(self.problems, 1, True, DAY)
        self.assertEqual(problem["due"], (DAY + timedelta(days=60)).isoformat())

    def test_reviewing_unknown_problem_is_rejected(self):
        with self.assertRaises(ValueError):
            t.review(self.problems, 99, True, DAY)

    def test_due_lists_only_ready_problems_oldest_first(self):
        t.add(self.problems, 20, "Valid Parentheses", "stack", DAY - timedelta(days=2))
        self.assertEqual([n for n, _ in t.due(self.problems, DAY)], ["20"])
        tomorrow = DAY + timedelta(days=1)
        self.assertEqual([n for n, _ in t.due(self.problems, tomorrow)], ["20", "1"])

    def test_streak_survives_until_a_full_day_is_missed(self):
        t.add(self.problems, 20, "Valid Parentheses", "stack", DAY - timedelta(days=1))
        self.assertEqual(t.streak(self.problems, DAY), 2)
        self.assertEqual(t.streak(self.problems, DAY + timedelta(days=1)), 2)
        self.assertEqual(t.streak(self.problems, DAY + timedelta(days=2)), 0)


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "data.json"

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = t.main(["--file", str(self.file), *args], today=DAY)
        return code, out.getvalue(), err.getvalue()

    def test_added_problem_is_saved(self):
        self.assertEqual(self.run_cli("add", "1", "Two Sum")[0], 0)
        self.assertIn("Solved: 1", self.run_cli("stats")[1])

    def test_corrupt_file_reports_an_error(self):
        self.file.write_text("{oops", encoding="utf-8")
        code, _, err = self.run_cli("stats")
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", err)


if __name__ == "__main__":
    unittest.main()
