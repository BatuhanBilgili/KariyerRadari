import json
import unittest
from unittest.mock import MagicMock, patch

from ai import gemini, report


def job(job_id, description="Açıklama"):
    return {"id": str(job_id), "title": f"İş {job_id}", "description": description}


def row(no, fit="high", **extra):
    return {"no": no, "fit": fit, "summary": "Özet", "reason": "Neden", "gap": "Eksik", **extra}


class ReportTest(unittest.TestCase):
    def rate(self, jobs, rows, cv="CV"):
        reply = rows if callable(rows) else lambda *a, **k: json.dumps(rows)
        with patch.object(report, "generate_text", side_effect=reply) as self.generate:
            return report.rate_jobs(jobs, cv, "anahtar")

    def test_all_jobs_share_one_request(self):
        jobs = [job(i) for i in range(20)]
        ratings = self.rate(jobs, [row(i + 1) for i in range(20)])
        self.assertEqual((len(ratings), self.generate.call_count), (20, 1))

    def test_requests_are_limited(self):
        self.rate([job(i) for i in range(200)], [])
        self.assertEqual(self.generate.call_count, report.MAX_REQUESTS)

    def test_nothing_is_guessed_without_a_description(self):
        rating = self.rate([job(1, None)], [row(1)])["1"]
        self.assertEqual((rating["summary"], rating["gap"], rating["title_only"]), ("", "", True))

    def test_without_cv_only_summaries_are_made(self):
        ratings = self.rate([job(1), job(2, None)], [row(1), row(2)], cv="")
        self.assertEqual(list(ratings), ["1"])
        self.assertEqual((ratings["1"]["fit"], ratings["1"]["reason"]), (None, ""))

    def test_invalid_rows_are_ignored(self):
        ratings = self.rate([job(1)], [row(0), row(5), row(1, fit="süper")])
        self.assertEqual(ratings, {})

    def test_unreadable_answer_is_an_error(self):
        with self.assertRaises(RuntimeError):
            self.rate([job(1)], lambda *a, **k: "bozuk")

    def test_busy_api_is_retried(self):
        busy = MagicMock(ok=False, status_code=503)
        done = MagicMock(ok=True, status_code=200)
        done.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "[]"}]}, "finishReason": "STOP"}]
        }
        with (
            patch.object(gemini.requests, "post", side_effect=[busy, done]),
            patch.object(gemini.time, "sleep") as sleep,
        ):
            self.assertEqual(gemini.generate_text("x", "k"), "[]")
        sleep.assert_called_once()


if __name__ == "__main__":
    unittest.main()
