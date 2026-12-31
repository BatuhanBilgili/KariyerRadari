import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import pandas as pd

from scrapers import bogazici_scraper, linkedin_scraper
from scrapers.common import clean_value, matches_keywords, normalize

MONTH_NAMES = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def card(job_id, title, days_ago):
    d = datetime.now(ZoneInfo("Europe/Istanbul")).date() - timedelta(days=days_ago)
    return (
        f'<a class="jb-card" href="/ilan/{job_id}"><h3 class="jb-title">{title}</h3>'
        f'<div class="jb-company">Firma</div><div class="jb-meta">'
        f"<span>{d.day} {MONTH_NAMES[d.month - 1]} {d.year}</span><span>Staj</span></div></a>"
    )


class CommonTest(unittest.TestCase):
    def test_turkish_letters_match_ascii(self):
        self.assertEqual(normalize("İSTANBUL"), "istanbul")
        self.assertEqual(normalize("Iğdır"), normalize("igdir"))
        self.assertTrue(matches_keywords("YAZILIM Mühendisi", ["yazilim muhendisi"]))
        self.assertFalse(matches_keywords("Muhasebeci", ["yazılım"]))

    def test_clean_value(self):
        for empty in (None, float("nan"), pd.NaT, "None", " "):
            self.assertIsNone(clean_value(empty))
        self.assertEqual(clean_value(" Firma "), "Firma")


class BogaziciTest(unittest.TestCase):
    def scrape(self, *pages, **kwargs):
        responses = [MagicMock(text=page) for page in pages]
        with patch.object(bogazici_scraper.requests, "get", side_effect=responses):
            return bogazici_scraper.scrape_bogazici(**kwargs)

    def test_returns_recent_jobs_and_stops_at_old_ones(self):
        jobs = self.scrape(card(1, "Yeni", 0) + card(2, "Dün", 1) + card(3, "Eski", 5))
        self.assertEqual([j["title"] for j in jobs], ["Yeni", "Dün"])
        self.assertEqual(jobs[0]["external_id"], "bogazici_1")
        self.assertEqual(jobs[0]["url"], "https://kariyermerkezi.bogazici.edu.tr/ilan/1")

    def test_reads_next_page_while_jobs_are_recent(self):
        jobs = self.scrape(card(1, "A", 0), card(2, "B", 0) + card(3, "C", 9))
        self.assertEqual(len(jobs), 2)

    def test_keyword_filter(self):
        jobs = self.scrape(card(1, "İş Analisti", 0) + card(2, "Aşçı", 9), keywords=["iş analisti"])
        self.assertEqual(len(jobs), 1)

    def test_changed_page_structure_is_an_error(self):
        with self.assertRaises(RuntimeError):
            self.scrape("<html><body>yeni tasarım</body></html>")


class LinkedInTest(unittest.TestCase):
    def test_filters_reach_the_search_request(self):
        from jobspy.linkedin import LinkedIn
        from jobspy.model import ScraperInput

        linkedin_scraper._apply_monkeypatch()
        scraper = LinkedIn()
        scraper.scraper_input = ScraperInput(site_name=["linkedin"], search_term="x")

        linkedin_scraper._set_filters(["entry", "associate"], ["remote"])
        params = scraper._search_params()
        self.assertEqual((params["f_E"], params["f_WT"]), ("2,3", "2"))

        linkedin_scraper._set_filters([], [])
        self.assertNotIn("f_E", scraper._search_params())

    def test_blocked_search_is_an_error(self):
        blocked = pd.DataFrame()
        blocked.attrs = {"errors": {"linkedin": "response status code 429"}}
        with patch("jobspy.scrape_jobs", return_value=blocked):
            with self.assertRaisesRegex(RuntimeError, "429"):
                linkedin_scraper.scrape_linkedin(["x"])

    def test_descriptions_stop_when_blocked(self):
        jobs = [
            {"platform": "linkedin", "external_id": f"li-{i}", "description": None} for i in range(3)
        ]
        blocked = "job 1: response status code 429 (blocked: use a proxy)"
        scraper = MagicMock(warnings=[])

        def fetch(job_id):
            if job_id == "0":
                return {"description": "Metin"}
            scraper.warnings.append(blocked)
            return {}

        scraper._fetch_details.side_effect = fetch
        with patch.object(linkedin_scraper, "_detail_scraper", return_value=scraper):
            linkedin_scraper.fetch_linkedin_descriptions(jobs, delay=0)
        self.assertEqual([j["description"] for j in jobs], ["Metin", None, None])
        self.assertEqual(scraper._fetch_details.call_count, 2)


if __name__ == "__main__":
    unittest.main()
