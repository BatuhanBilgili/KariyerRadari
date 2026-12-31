"""
KariyerRadarı — Ana Scraper Orchestrator
GitHub Actions cron ile saat başı çalışır.

Akış:
1. Supabase'den tüm kullanıcıları çek
2. Bildirim saati gelmiş her kullanıcı için:
   a. Seçili platformları tara, filtreleri uygula
   b. Daha önce gönderilmemiş ilanları bul
   c. Açıklamaları çek, (anahtar varsa) hepsini tek Gemini isteğinde CV ile karşılaştır
   d. Telegram/E-posta ile gönder, yalnızca ulaşan ilanları "gönderildi" say
3. Taranamayan platform veya gönderilemeyen bildirim varsa hata koduyla çık;
   böylece GitHub Actions çalışmayı başarısız gösterir
"""

import os
import sys
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# .env dosyasını yükle (lokal geliştirme için)
load_dotenv()

# Logging ayarları
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("KariyerRadarı")

# Import'lar
from db.supabase_client import (
    get_supabase_client,
    get_all_users,
    upsert_job_listing,
    get_known_jobs,
    get_sent_job_ids,
    mark_user_notified,
    record_sent_notification,
    cleanup_old_data,
)
from scrapers.linkedin_scraper import scrape_linkedin, fetch_linkedin_descriptions
from scrapers.indeed_scraper import scrape_indeed
from scrapers.itu_scraper import scrape_itu
from scrapers.bogazici_scraper import scrape_bogazici
from scrapers.common import matches_keywords, normalize
from dedup import KnownJobs
from ai.report import rate_jobs
from notifiers.telegram_notifier import send_telegram_message, format_job_messages
from notifiers.email_notifier import send_email_notification, format_email_html
from notifiers.report import headline


# Platform → scraper fonksiyonu eşleştirmesi
PLATFORM_SCRAPERS = {
    "linkedin": scrape_linkedin,
    "indeed": scrape_indeed,
    "itu": scrape_itu,
    "bogazici": scrape_bogazici,
}

# Platform → görüntüleme adı
PLATFORM_DISPLAY = {
    "linkedin": "LinkedIn",
    "indeed": "Indeed",
    "itu": "İTÜ Arı Teknokent",
    "bogazici": "Boğaziçi Kariyer",
}


def main():
    """Ana çalışma fonksiyonu."""
    logger.info("=" * 60)
    logger.info("KariyerRadarı — Scraper başlatıldı")
    logger.info(f"Zaman: {datetime.now(timezone.utc).isoformat()}")
    logger.info("=" * 60)

    # Supabase bağlantısı
    try:
        client = get_supabase_client()
        logger.info("✅ Supabase bağlantısı başarılı")
    except Exception as e:
        logger.error(f"❌ Supabase bağlantı hatası: {e}")
        sys.exit(1)

    # Kullanıcıları çek
    users = get_all_users(client)
    if not users:
        logger.warning("⚠️ Hiç kullanıcı bulunamadı!")
        return
    logger.info(f"👥 {len(users)} kullanıcı bulundu.")

    if "last_notified_at" not in users[0]:
        logger.error(
            "❌ Veritabanı güncel değil: supabase/migrations/002_secure_users_and_schedule.sql "
            "dosyasını Supabase SQL Editor'de çalıştırın."
        )
        sys.exit(1)

    # Elle başlatılan çalışmalar bildirim saatini beklemez
    force = os.environ.get("FORCE_RUN", "").lower() == "true"
    all_ok = True

    # Her kullanıcı için işlem
    for user in users:
        try:
            if not force and not is_due(user, datetime.now(timezone.utc)):
                logger.info(f"⏭️ Bildirim saati gelmedi, atlanıyor: {user['id']}")
                continue
            all_ok = process_user(client, user) and all_ok
        except Exception as e:
            all_ok = False
            logger.error(
                f"❌ Kullanıcı işleme hatası (ID: {user.get('id', '?')}): {e}"
            )
            continue

    # Temizlik Aşaması: 30 günden eski ilanları hafızadan ve veritabanından sil
    logger.info("🧹 Temizlik aşaması başlatılıyor (30 günden eski ilanlar)...")
    try:
        cleanup_old_data(client, days_old=30)
    except Exception as e:
        logger.error(f"❌ Temizlik hatası: {e}")

    logger.info("=" * 60)
    logger.info("KariyerRadarı — Scraper tamamlandı")
    logger.info("=" * 60)

    if not all_ok:
        logger.error("❌ Bazı platformlar taranamadı veya bildirimler gönderilemedi.")
        sys.exit(1)


def is_due(user: dict, now: datetime) -> bool:
    """
    Kullanıcının son bildirim saatinden beri bildirim gönderilmemişse True döner.

    GitHub Actions gecikebildiği için "saat tam eşleşti mi" yerine "en son geçen
    bildirim saatinden sonra gönderildi mi" diye bakılır.
    """
    last = user.get("last_notified_at")
    if not last:
        return True

    try:
        tz = ZoneInfo(user.get("timezone") or "Europe/Istanbul")
        hour, minute = map(int, (user.get("notification_time") or "09:00").split(":")[:2])
        scheduled = now.astimezone(tz).replace(hour=hour, minute=minute, second=0, microsecond=0)
    except (KeyError, ValueError) as e:
        raise ValueError(f"Geçersiz bildirim saati veya saat dilimi: {e}") from e

    if scheduled > now:
        scheduled -= timedelta(days=1)
    return datetime.fromisoformat(last) < scheduled


def process_user(client, user: dict) -> bool:
    """
    Tek bir kullanıcı için tam scraping ve bildirim akışı.

    Returns:
        bool: Tüm platformlar tarandı ve tüm bildirimler gönderildiyse True
    """
    started_at = datetime.now(timezone.utc).isoformat()
    user_id = user["id"]
    user_keywords = user.get("search_keywords", [])
    user_platforms = user.get("platforms", ["linkedin"])
    user_locations = user.get("locations", [])
    fetch_all_univ = user.get("fetch_all_univ", False)
    user_experience_levels = user.get("experience_levels", [])
    remote_global = user.get("remote_global", False)
    user_work_types = user.get("work_types", ["remote", "hybrid", "onsite"])
    notif_method = user.get("notification_method", "telegram")
    telegram_id = user.get("telegram_chat_id")
    email = user.get("email")

    logger.info(f"\n--- Kullanıcı: {user_id} ---")
    logger.info(f"  Keywords: {user_keywords}")
    logger.info(f"  Locations: {user_locations}")
    logger.info(f"  Platforms: {user_platforms}")
    logger.info(f"  Experience Levels: {user_experience_levels}")
    logger.info(f"  Remote Global: {remote_global}")
    logger.info(f"  Work Types: {user_work_types}")
    logger.info(f"  Fetch All Univ: {fetch_all_univ}")
    logger.info(f"  Notification: {notif_method}")

    if not user_keywords and not fetch_all_univ:
        logger.warning(f"  ⚠️ Kullanıcının arama kelimesi yok, atlanıyor.")
        return True

    channels = []
    if notif_method in ("telegram", "both") and telegram_id:
        channels.append("telegram")
    if notif_method in ("email", "both") and email:
        channels.append("email")
    if not channels:
        logger.warning("  ⚠️ Telegram Chat ID veya e-posta girilmemiş, bildirim gönderilmeyecek.")

    sent: dict[str, set[str]] = {"telegram": set(), "email": set()}

    # Her platform için ilanları çek
    new_jobs_by_platform: dict[str, list[dict]] = {}
    no_results_platforms: list[str] = []
    failed_platforms: list[str] = []
    partial_platforms: list[str] = []
    known_jobs = KnownJobs(get_known_jobs(client))
    stored_keys: set[tuple[str, str]] = set()
    queued_ids: set[str] = set()

    for platform in user_platforms:
        scraper_fn = PLATFORM_SCRAPERS.get(platform)
        if not scraper_fn:
            logger.warning(f"  ⚠️ Bilinmeyen platform: {platform}")
            continue

        platform_display = PLATFORM_DISPLAY.get(platform, platform)

        try:
            # İlanları çek
            if platform == "linkedin":
                linkedin_errors: list[str] = []
                jobs = scrape_linkedin(
                    keywords=user_keywords,
                    locations=user_locations,
                    experience_levels=user_experience_levels,
                    work_types=user_work_types,
                    errors=linkedin_errors,
                )
                if linkedin_errors:
                    partial_platforms.append(platform_display)
            elif platform == "indeed":
                jobs = scrape_indeed(keywords=user_keywords, locations=user_locations)
            elif platform == "itu":
                univ_keywords = [] if fetch_all_univ else user_keywords
                jobs = scrape_itu(keywords=univ_keywords)
            elif platform == "bogazici":
                univ_keywords = [] if fetch_all_univ else user_keywords
                jobs = scrape_bogazici(keywords=univ_keywords)
            else:
                jobs = []

            # Work type filtresi
            if user_work_types:
                jobs = [
                    j
                    for j in jobs
                    if j.get("work_type", "unknown") in user_work_types
                    or j.get("work_type") == "unknown"
                ]

            # Konum filtresi (LinkedIn ve Indeed için "diğer alanlardan ilanlar"ı temizlemek için)
            if platform in ("linkedin", "indeed") and user_locations:
                filtered_jobs = []
                for j in jobs:
                    job_loc = normalize(j.get("location"))
                    match = False
                    for u_loc in user_locations:
                        u_loc_lower = normalize(u_loc).strip()
                        if u_loc_lower in job_loc:
                            match = True
                            break
                        if u_loc_lower == "turkiye" and "turkey" in job_loc:
                            match = True
                            break
                        if u_loc_lower == "turkey" and "turkiye" in job_loc:
                            match = True
                            break
                    # Eğer kullanıcı remote_global seçmişse ve işin tipi remote ise konumdan bağımsız kabul et
                    if remote_global and j.get("work_type") == "remote":
                        match = True
                        
                    if match:
                        filtered_jobs.append(j)
                jobs = filtered_jobs

            # Kesin Kelime (Keyword) Filtresi (Arama kelimeleri dışındaki alakasız ilanları engellemek için)
            if user_keywords:
                strict_filtered = []
                for j in jobs:
                    # İTÜ ve Boğaziçi için 'fetch_all_univ' aktifse kelime filtresini es geç
                    if fetch_all_univ and j.get("platform") in ("itu", "bogazici"):
                        strict_filtered.append(j)
                        continue
                    
                    title_desc = f"{j.get('title') or ''} {j.get('description') or ''}"
                    if matches_keywords(title_desc, user_keywords):
                        strict_filtered.append(j)
                jobs = strict_filtered

            # Veritabanında zaten var olan ilanların ID'lerini jobs listesine eşle
            # Böylece DB'deki gerçek ID'ler üzerinden filtreleme yapabiliriz
            external_ids = [j["external_id"] for j in jobs if "external_id" in j]
            if external_ids:
                # PostgREST in_ filter has a limit, but typically jobs per platform < 100
                existing_res = client.table("job_listings").select("id, external_id").eq("platform", platform).in_("external_id", external_ids).execute()
                existing_map = {row["external_id"]: row["id"] for row in (existing_res.data or [])}

                for job in jobs:
                    if job["external_id"] in existing_map:
                        job["id"] = existing_map[job["external_id"]]

            # İlanları DB'ye kaydet; tekrar eden ilan yeni satır açmaz, kayıtlı olanın
            # id'sini alır. Böylece daha önce gönderildiyse yeniden gönderilmez.
            for job in jobs:
                duplicate = known_jobs.find_duplicate(job)
                if duplicate:
                    job["id"] = duplicate["id"]
                    continue
                upsert_job_listing(client, job)
                known_jobs.add(job)
                stored_keys.add((platform, job["external_id"]))

            # En az bir kanala henüz gönderilmemiş ilanları filtrele
            platform_sent = get_sent_job_ids(client, user_id, [j["id"] for j in jobs])
            for channel, ids in platform_sent.items():
                sent[channel] |= ids
            new_jobs = []
            for job in jobs:
                unsent = any(job["id"] not in sent[c] for c in channels)
                if unsent and job["id"] not in queued_ids:
                    queued_ids.add(job["id"])
                    new_jobs.append(job)

            if new_jobs:
                logger.info(
                    f"  ✅ {platform_display}: {len(new_jobs)} yeni ilan"
                )
                new_jobs_by_platform[platform_display] = new_jobs
            else:
                logger.info(
                    f"  📭 {platform_display}: Yeni ilan bulunamadı"
                )
                no_results_platforms.append(platform_display)

        except Exception as e:
            logger.error(f"  ❌ {platform_display} scraping hatası: {e}")
            failed_platforms.append(platform_display)

    all_new_jobs = [
        job for jobs in new_jobs_by_platform.values() for job in jobs
    ]

    ratings: dict[str, dict] = {}
    notes: list[str] = []
    if all_new_jobs:
        fetch_linkedin_descriptions(all_new_jobs)

        # İlanları CV'ye göre değerlendir (opsiyonel)
        gemini_api_key = user.get("gemini_api_key") or os.environ.get("GEMINI_API_KEY")
        if gemini_api_key:
            try:
                ratings = rate_jobs(all_new_jobs, user.get("old_cv_text"), gemini_api_key)
            except Exception as e:
                logger.error(f"  ❌ Yapay zeka değerlendirmesi yapılamadı: {e}")
                notes.append(
                    "Yapay zeka değerlendirmesi bugün yapılamadı, ilanlar sıralanmadan listelendi."
                )
        else:
            logger.info("  🤖 Gemini API Key bulunamadı, değerlendirme adımı atlanıyor.")
        for job in all_new_jobs:
            if summary := ratings.get(job["id"], {}).get("summary"):
                job["ai_summary"] = summary

        # Sonradan eklenen açıklama ve özetleri kaydet (CV Builder buradan okur)
        for job in all_new_jobs:
            if (job["platform"], job["external_id"]) in stored_keys:
                upsert_job_listing(client, job)

    # Website/Dashboard URL'sini al ve ilanlara ekle
    # GitHub Actions tanımlanmamış secret'ı boş metin olarak verir
    website_url = os.environ.get("WEBSITE_URL") or "https://kariyerradari.netlify.app/"
    for platform_name in new_jobs_by_platform:
        for job in new_jobs_by_platform[platform_name]:
            job['cv_builder_url'] = f"{website_url.rstrip('/')}/cv-builder/?jobId={job['id']}"
            job["rating"] = ratings.get(job["id"])

    # Bildirim gönder; yalnızca ulaşan ilanları "gönderildi" olarak kaydet
    delivered_any = False
    delivered_all = True
    for channel in channels:
        channel_jobs = {
            name: unsent
            for name, jobs in new_jobs_by_platform.items()
            if (unsent := [j for j in jobs if j["id"] not in sent[channel]])
        }
        send = _send_telegram if channel == "telegram" else _send_email
        target = telegram_id if channel == "telegram" else email
        for success, job_ids in send(
            target, channel_jobs, no_results_platforms, failed_platforms + partial_platforms, notes
        ):
            delivered_any = delivered_any or success
            delivered_all = delivered_all and success
            if success:
                for job_id in job_ids:
                    record_sent_notification(client, user_id, job_id, channel)

    # Hiçbir bildirim ulaşmadıysa işaretleme; bir sonraki çalışmada yeniden denenir
    if delivered_any or not channels:
        mark_user_notified(client, user_id, started_at)

    return delivered_all and not failed_platforms


def _send_telegram(
    chat_id: str,
    jobs_by_platform: dict[str, list[dict]],
    no_results_platforms: list[str],
    failed_platforms: list[str],
    notes: list[str],
):
    """Mesajları sırayla gönderir; her biri için (başarılı mı, ilan id'leri) üretir."""
    messages = format_job_messages(
        jobs_by_platform, no_results_platforms, failed_platforms, notes
    )
    for i, (message, job_ids) in enumerate(messages, 1):
        success = send_telegram_message(chat_id=chat_id, message=message)
        if success:
            logger.info(f"  📱 Telegram mesajı gönderildi ({i}/{len(messages)})")
        else:
            logger.error(f"  ❌ Telegram mesajı gönderilemedi ({i}/{len(messages)})")
        yield success, job_ids


def _send_email(
    to_email: str,
    jobs_by_platform: dict[str, list[dict]],
    no_results_platforms: list[str],
    failed_platforms: list[str],
    notes: list[str],
):
    """Tek e-posta gönderir; (başarılı mı, ilan id'leri) üretir."""
    job_ids = [job["id"] for jobs in jobs_by_platform.values() for job in jobs]
    success = send_email_notification(
        to_email=to_email,
        subject=f"KariyerRadarı: {headline(jobs_by_platform)}",
        html_body=format_email_html(
            jobs_by_platform, no_results_platforms, failed_platforms, notes
        ),
    )
    if success:
        logger.info("  📧 E-posta bildirimi gönderildi")
    else:
        logger.error("  ❌ E-posta bildirimi gönderilemedi")
    yield success, job_ids


if __name__ == "__main__":
    main()
