import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.ai_photographer.evaluate import score_benchmark


ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "benchmarks" / "ai_photographer" / "cases.json"
SAMPLE_PATH = ROOT / "benchmarks" / "ai_photographer" / "sample_submission.json"


class PhotographerBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
        self.sample = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))

    def test_sample_submission_scores_full_marks(self):
        report = score_benchmark(self.cases, self.sample)
        self.assertEqual(report["average_score"], 100.0)
        self.assertEqual(report["total_score"], 600.0)

    def test_missing_required_tags_reduce_score(self):
        broken = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
        broken[0]["selected_tags"]["equipment"] = ["full_frame_body"]
        report = score_benchmark(self.cases, broken)
        restaurant = report["results"][0]
        self.assertLess(restaurant["score"], 100.0)
        self.assertIn("24_70_zoom", restaurant["breakdown"]["equipment"]["missed"])

    def test_forbidden_tags_apply_penalty(self):
        broken = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
        broken[0]["selected_tags"]["equipment"].append("studio_strobe")
        report = score_benchmark(self.cases, broken)
        restaurant = report["results"][0]
        self.assertEqual(restaurant["penalty"], 5.0)
        self.assertEqual(restaurant["score"], 95.0)


if __name__ == "__main__":
    unittest.main()
