import logging
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import main
from db.supabase_client import upsert_job_listing
from notifiers.email_notifier import format_email_html
from notifiers.telegram_notifier import format_job_messages, send_telegram_message


def make_job(job_id="1", **extra):
    return {
        "id": job_id, "platform": "linkedin", "title": "Software Engineer", "company": "Firma",
        "location": "Istanbul, Türkiye", "work_type": "unknown", "url": "https://x/1",
        "description": None, "external_id": f"li-{job_id}", **extra,
    }


def make_user(**extra):
    return {
        "id": "u", "search_keywords": ["engineer"], "platforms": ["linkedin"], "locations": [],
        "notification_method": "telegram", "telegram_chat_id": "1", "email": "a@example.com", **extra,
    }


class ProcessUserTest(unittest.TestCase):
    def setUp(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)

    def run_user(
        self, jobs, user=None, telegram=True, email=True, sent=None, known=(), indeed=(),
        website="https://site",
    ):
        client = MagicMock()
        client.table().select().eq().in_().execute.return_value.data = []
        scrape = {"side_effect": jobs} if isinstance(jobs, Exception) or callable(jobs) else {"return_value": jobs}
        telegram = {"side_effect": telegram} if isinstance(telegram, list) else {"return_value": telegram}
        with (
            patch.dict("os.environ", {"GEMINI_API_KEY": "", "WEBSITE_URL": website}),
            patch.object(main, "scrape_linkedin", **scrape),
            patch.object(main, "fetch_descriptions"),
            patch.object(main, "scrape_indeed", return_value=list(indeed)),
            patch.object(main, "get_known_jobs", return_value=list(known)),
            patch.object(main, "upsert_job_listing") as upsert,
            patch.object(main, "get_sent_job_ids", return_value=sent or {"telegram": set(), "email": set()}),
            patch.object(main, "send_telegram_message", **telegram) as self.telegram,
            patch.object(main, "send_email_notification", return_value=email) as self.email,
            patch.object(main, "record_sent_notification") as record,
            patch.object(main, "mark_user_notified") as mark,
        ):
            ok = main.process_user(client, user or make_user())
        self.recorded = [(c.args[2], c.args[3]) for c in record.call_args_list]
        self.marked = mark.called
        self.stored = {c.args[1]["external_id"] for c in upsert.call_args_list}
        return ok

    def test_success_is_recorded(self):
        self.assertTrue(self.run_user([make_job()]))
        self.assertEqual(self.recorded, [("1", "telegram")])
        self.assertTrue(self.marked)

    def test_failed_message_is_not_recorded_and_is_retried(self):
        self.assertFalse(self.run_user([make_job()], telegram=False))
        self.assertEqual(self.recorded, [])
        self.assertFalse(self.marked)

    def test_only_jobs_in_delivered_messages_are_recorded(self):
        jobs = [make_job(str(i), title=f"Engineer {i}", ai_summary="x" * 900) for i in range(5)]
        self.assertFalse(self.run_user(jobs, telegram=[True, False]))
        delivered = [i for i, _ in self.recorded]
        self.assertTrue(0 < len(delivered) < 5)
        self.assertEqual(delivered, [str(i) for i in range(len(delivered))])

    def test_channels_are_tracked_separately(self):
        user = make_user(notification_method="both")
        self.assertFalse(self.run_user([make_job()], user, email=False))
        self.assertEqual(self.recorded, [("1", "telegram")])

        self.assertTrue(self.run_user([make_job()], user, sent={"telegram": {"1"}, "email": set()}))
        self.assertEqual(self.recorded, [("1", "email")])
        self.assertNotIn("Software Engineer", self.telegram.call_args.kwargs["message"])

    def test_same_job_on_two_platforms_is_stored_and_sent_once(self):
        user = make_user(platforms=["linkedin", "indeed"])
        copy = make_job("2", platform="indeed", external_id="in-2", title="SOFTWARE  Engineer")
        self.assertTrue(self.run_user([make_job()], user, indeed=[copy]))
        self.assertEqual(self.stored, {"li-1"})
        self.assertEqual(self.recorded, [("1", "telegram")])

    def test_reposted_job_is_not_sent_again(self):
        repost = make_job("new", external_id="li-99")
        self.run_user([repost], known=[make_job("old")], sent={"telegram": {"old"}, "email": set()})
        self.assertEqual((self.stored, self.recorded), (set(), []))

    def test_similar_jobs_are_kept(self):
        jobs = [
            make_job("1"),
            make_job("2", location="Ankara, Türkiye"),
            make_job("3", company=None),
            make_job("4", company=None),
        ]
        self.run_user(jobs)
        self.assertEqual(len(self.recorded), 4)

    def test_rescraped_job_is_updated_in_place(self):
        self.run_user([make_job()], known=[make_job()], sent={"telegram": {"1"}, "email": set()})
        self.assertEqual((self.stored, self.recorded), ({"li-1"}, []))

    def test_unset_website_secret_uses_the_shared_site(self):
        self.run_user([make_job()], website="")
        self.assertIn(
            "https://kariyerradari.netlify.app/cv-builder/?jobId=1",
            self.telegram.call_args.kwargs["message"],
        )

    def test_scrape_failure_is_reported(self):
        self.assertFalse(self.run_user(RuntimeError("429")))
        self.assertIn("taranamadı", self.telegram.call_args.kwargs["message"])

    def test_partial_scrape_is_reported_without_failing(self):
        def scrape(errors, **_):
            errors.append("429")
            return [make_job()]

        self.assertTrue(self.run_user(scrape))
        self.assertIn("tam taranamadı", self.telegram.call_args.kwargs["message"])
        self.assertEqual(self.recorded, [("1", "telegram")])

    def test_turkish_location_matches(self):
        for location in ("İstanbul", "istanbul", "ISTANBUL", "Turkey"):
            self.run_user([make_job()], make_user(locations=[location]))
            self.assertEqual(len(self.recorded), 1, location)
        self.run_user([make_job()], make_user(locations=["İzmir"]))
        self.assertEqual(self.recorded, [])


class IsDueTest(unittest.TestCase):
    def due(self, last, now, time="09:00"):
        user = {"last_notified_at": last, "notification_time": time, "timezone": "Europe/Istanbul"}
        return main.is_due(user, datetime.fromisoformat(now).replace(tzinfo=timezone.utc))

    def test_waits_for_the_chosen_time_and_sends_once(self):
        yesterday = "2026-12-30T06:17:00+00:00"
        self.assertTrue(self.due(None, "2026-12-31T01:00"))
        self.assertFalse(self.due(yesterday, "2026-12-31T05:59"))  # 08:59 TR
        self.assertTrue(self.due(yesterday, "2026-12-31T06:17"))   # 09:17 TR
        self.assertFalse(self.due("2026-12-31T06:17:00+00:00", "2026-12-31T07:17"))

    def test_late_run_after_midnight_still_sends(self):
        self.assertTrue(self.due("2026-12-30T20:40:00+00:00", "2026-12-31T22:00", time="23:30"))


class FormattingTest(unittest.TestCase):
    def test_job_text_is_escaped(self):
        job = make_job(title="C++ <Senior> & R&D")
        [(message, _)] = format_job_messages({"LinkedIn": [job]}, [], [])
        self.assertIn("C++ &lt;Senior&gt; &amp; R&amp;D", message)
        self.assertIn("&lt;Senior&gt;", format_email_html({"LinkedIn": [job]}, [], []))

    def test_jobs_are_ordered_by_fit(self):
        def rated(job_id, fit, **extra):
            rating = {"fit": fit, "reason": f"Sebep {job_id}", "gap": "", "title_only": False, **extra}
            return make_job(job_id, title=f"İş {job_id}", rating=rating)

        jobs = {"LinkedIn": [rated("1", "low"), rated("2", "high", title_only=True)],
                "Indeed": [rated("3", "medium")]}
        [(message, ids)] = format_job_messages(jobs, ["Boğaziçi"], ["LinkedIn"], ["Not <1>"])
        self.assertEqual(ids, ["2", "3", "1"])
        self.assertIn("3 yeni ilan, 1 tanesi sana uygun", message)
        self.assertEqual(message.count("Neden:"), 2)
        self.assertIn("Sebep 1", message)
        self.assertEqual(message.count("yalnızca başlığa bakıldı"), 1)
        self.assertIn("Not &lt;1&gt;", message)
        email = format_email_html(jobs, ["Boğaziçi"], ["LinkedIn"], ["Not <1>"])
        self.assertLess(email.index("İş 2"), email.index("İş 3"))
        self.assertIn("Sebep 1", email)
        self.assertIn("Not &lt;1&gt;", email)

    def test_messages_fit_the_limit_and_keep_every_job(self):
        jobs = [make_job(str(i), ai_summary="x" * 900) for i in range(20)]
        messages = format_job_messages({"LinkedIn": jobs}, ["Indeed"], [])
        self.assertTrue(all(len(text) <= 4096 for text, _ in messages))
        self.assertEqual([i for _, ids in messages for i in ids], [j["id"] for j in jobs])

    def test_rate_limit_is_retried(self):
        limited = MagicMock(status_code=429)
        limited.json.return_value = {"parameters": {"retry_after": 0}}
        with patch("notifiers.telegram_notifier.requests.post",
                   side_effect=[limited, MagicMock(status_code=200)]):
            self.assertTrue(send_telegram_message("1", "x", bot_token="t"))

    def test_upsert_does_not_erase_saved_fields(self):
        client = MagicMock()
        upsert_job_listing(client, make_job())
        self.assertNotIn("description", client.table().upsert.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
