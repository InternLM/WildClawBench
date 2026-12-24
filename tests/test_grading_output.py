import json
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

from src.utils.grading import format_scores, run_grading


class GradingOutputTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name)

    def grade(self, stdout, write_error_score=False):
        result = CompletedProcess([], 0, stdout=stdout, stderr="")
        with patch("src.utils.grading.subprocess.run", return_value=result):
            return run_grading("demo", "", self.output, write_error_score=write_error_score)

    def test_non_object_results_are_grading_errors(self):
        for text in ("null", "1", "[]", '"message"'):
            with self.subTest(text=text):
                result = self.grade(text)
                self.assertIn("error", result)
                self.assertFalse((self.output / "score.json").exists())

    def test_non_finite_scores_follow_error_file_policy(self):
        for number in ("NaN", "Infinity", "-Infinity", "1e400"):
            with self.subTest(number=number):
                result = self.grade('log line\n{"part": ' + number + '}', write_error_score=True)
                self.assertIn("error", result)
                self.assertEqual(result["overall_score"], 0.0)
                self.assertEqual(json.loads((self.output / "score.json").read_text()), result)
                format_scores("demo", result)

    def test_valid_scores_after_logging_are_unchanged(self):
        scores = {"overall_score": 0.75, "note": "done"}
        self.assertEqual(self.grade("progress\n" + json.dumps(scores)), scores)
        self.assertEqual(json.loads((self.output / "score.json").read_text()), scores)
