import unittest
from unittest.mock import MagicMock, patch

import descriptions


def missing(i, platform="itu"):
    return {"id": str(i), "platform": platform, "external_id": f"x{i}", "url": f"https://ornek/{i}"}


@patch.object(descriptions.time, "sleep")
@patch.object(descriptions, "fetch_linkedin_descriptions")
class DescriptionTest(unittest.TestCase):
    def test_text_is_read_from_the_job_page(self, linkedin, _sleep):
        html = '<nav>Menü</nav><div class="job-detail"><h4>İlan Açıklama</h4><p>Python bilen</p></div>'
        jobs = [missing(1), {**missing(2), "description": "Var"}, missing(3, "linkedin")]
        with patch.object(descriptions.requests, "get", return_value=MagicMock(text=html)) as get:
            descriptions.fetch_descriptions(jobs)
        self.assertEqual(jobs[0]["description"], "İlan Açıklama\nPython bilen")
        self.assertEqual(jobs[1]["description"], "Var")
        get.assert_called_once()
        linkedin.assert_called_once()

    def test_removed_or_unreachable_page_stays_empty(self, _linkedin, _sleep):
        jobs = [missing(1)]
        for reply in ({"return_value": MagicMock(text="<p>Ana sayfa</p>")},
                      {"side_effect": descriptions.requests.ConnectionError("kapalı")}):
            with patch.object(descriptions.requests, "get", **reply):
                descriptions.fetch_descriptions(jobs)
            self.assertIsNone(jobs[0]["description"])

    def test_retry_is_limited_and_saves_only_found_text(self, linkedin, _sleep):
        rows = [missing(i, "linkedin") for i in range(30)]

        def fill_first(jobs, block_pause):
            jobs[0]["description"] = "Metin"

        linkedin.side_effect = fill_first
        with (
            patch.object(descriptions, "get_jobs_without_description", return_value=rows),
            patch.object(descriptions, "save_description") as save,
        ):
            descriptions.retry_missing_descriptions(MagicMock())
        self.assertEqual(len(linkedin.call_args.args[0]), descriptions.RETRY_LIMIT)
        save.assert_called_once()
