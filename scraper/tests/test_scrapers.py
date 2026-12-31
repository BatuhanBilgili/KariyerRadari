import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import pandas as pd

from scrapers import bogazici_scraper, linkedin_scraper
from scrapers.common import clean_value, matches_keywords, normalize
from scrapers.locations import PROVINCES, locations_to_search, matches_location, results_for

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


class LocationTest(unittest.TestCase):
    def test_turkey_covers_its_provinces(self):
        self.assertEqual(
            locations_to_search(["İstanbul", "Türkiye", "İzmir", "Germany"]), ["Türkiye", "Germany"]
        )
        self.assertEqual(locations_to_search(["Turkey", "turkiye"]), ["Türkiye"])

    def test_chosen_provinces_are_searched_separately(self):
        self.assertEqual(locations_to_search(["Aydın", "İzmir", "aydin"]), ["Aydin, Türkiye", "Izmir, Türkiye"])
        self.assertEqual(locations_to_search([]), [None])
        self.assertGreater(results_for("Türkiye"), results_for("Aydin, Türkiye"))

    def test_plate_codes(self):
        self.assertEqual(len(PROVINCES), 81)
        for name, plate in (("aydin", 9), ("mersin", 33), ("istanbul", 34), ("izmir", 35),
                            ("tekirdag", 59), ("batman", 72), ("duzce", 81)):
            self.assertEqual(PROVINCES[plate - 1], name)

    def test_matching(self):
        mine = ["Aydın", "İzmir"]
        for place in ("Nazilli, T09, Türkiye", "Didim, Aydın, Türkiye", "Izmir, Turkey", "Konak, T35, Türkiye"):
            self.assertTrue(matches_location(place, mine), place)
        for place in ("Milas, Muğla, Türkiye", "İstanbul, T34, Türkiye", "Türkiye", None):
            self.assertFalse(matches_location(place, mine), place)
        for place in ("Greater Istanbul", "Bodrum, T48, Türkiye", "Ankara, Turkey"):
            self.assertTrue(matches_location(place, ["Türkiye"]), place)
        self.assertFalse(matches_location("Berlin, Germany", ["Türkiye"]))
        self.assertFalse(matches_location("Vancouver, Canada", ["Van"]))
        self.assertTrue(matches_location("İçel, T33, Türkiye", ["Mersin"]))
        self.assertTrue(matches_location("Bornova, T35, Türkiye", ["İzmir, Türkiye"]))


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
        with (
            patch("jobspy.scrape_jobs", return_value=blocked),
            patch.object(linkedin_scraper.time, "sleep"),
        ):
            with self.assertRaisesRegex(RuntimeError, "429"):
                linkedin_scraper.scrape_linkedin(["x"])

    def run_searches(self, keywords, results):
        """results: arama başına (ilan id'leri, engellendi mi)"""
        frames = []
        for ids, blocked in results:
            frame = pd.DataFrame([{"id": i, "title": "T", "company": "F"} for i in ids])
            frame.attrs = {"errors": {"linkedin": "response status code 429"} if blocked else {}}
            frames.append(frame)
        errors = []
        with (
            patch("jobspy.scrape_jobs", side_effect=frames),
            patch.object(linkedin_scraper.time, "sleep") as self.sleep,
        ):
            jobs = linkedin_scraper.scrape_linkedin(keywords, errors=errors)
        return [j["external_id"] for j in jobs], errors

    def test_blocked_search_is_retried_after_a_pause(self):
        ids, errors = self.run_searches(["a", "b"], [([], True), (["1"], False), (["2"], False)])
        self.assertEqual((ids, errors), (["1", "2"], []))
        self.assertEqual(self.sleep.call_count, 1)

    def test_partial_results_are_kept_and_reported(self):
        ids, errors = self.run_searches(["a"], [(["1"], True), (["1", "2"], True)])
        self.assertEqual(ids, ["1", "2"])
        self.assertEqual(len(errors), 1)

    def test_total_wait_is_limited(self):
        self.run_searches([str(i) for i in range(64)], [(["1"], True)] * 128)
        waited = sum(c.args[0] for c in self.sleep.call_args_list)
        self.assertLessEqual(waited, linkedin_scraper.MAX_WAIT)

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
            linkedin_scraper.fetch_linkedin_descriptions(jobs, delay=0, block_pause=0)
        self.assertEqual([j["description"] for j in jobs], ["Metin", None, None])
        self.assertEqual(scraper._fetch_details.call_count, 3)

    def test_descriptions_continue_after_one_pause(self):
        jobs = [
            {"platform": "linkedin", "external_id": f"li-{i}", "description": None} for i in range(3)
        ]
        scraper = MagicMock(warnings=[])
        calls = []

        def fetch(job_id):
            calls.append(job_id)
            if calls == ["0"]:
                scraper.warnings.append("job 0: response status code 429 (blocked: use a proxy)")
                return {}
            return {"description": f"Metin {job_id}"}

        scraper._fetch_details.side_effect = fetch
        with patch.object(linkedin_scraper, "_detail_scraper", return_value=scraper):
            linkedin_scraper.fetch_linkedin_descriptions(jobs, delay=0, block_pause=0)
        self.assertEqual([j["description"] for j in jobs], ["Metin 0", "Metin 1", "Metin 2"])


if __name__ == "__main__":
    unittest.main()
