"""
KariyerRadarı — LinkedIn Scraper (JobSpy ile)
"""

import time
import uuid
import logging
from collections import deque
from datetime import datetime, timezone

from scrapers.common import HOURS_OLD, clean_value

logger = logging.getLogger(__name__)


EXPERIENCE_CODES = {
    "internship": "1",
    "entry": "2",
    "associate": "3",
    "mid_senior": "4",
    "director": "5",
    "executive": "6",
}
WORK_TYPE_CODES = {"onsite": "1", "remote": "2", "hybrid": "3"}

# LinkedIn çok istek gelince 429 döndürür. Bekleme her engelde ikiye katlanır (saniye);
# toplamı, iş akışının 30 dakikalık sınırına sığacak kadardır.
FIRST_PAUSE = 10
MAX_PAUSE = 60
MAX_WAIT = 480

# JobSpy'ın desteklemediği arama filtreleri (f_E: deneyim, f_WT: çalışma tipi)
_extra_params: dict[str, str] = {}
_patched = False


def _apply_monkeypatch():
    """
    JobSpy'ın LinkedIn arama parametrelerine f_E ve f_WT filtrelerini ekler.

    JobSpy'ın iç yapısına bağlıdır; bu yüzden sürüm requirements.txt içinde sabittir.
    Sürüm yükseltirken tests/test_scrapers.py çalıştırılmalı.
    """
    global _patched
    if _patched:
        return

    from jobspy.linkedin import LinkedIn

    original = LinkedIn._search_params
    LinkedIn._search_params = lambda self: {**original(self), **_extra_params}
    _patched = True


def _set_filters(experience_levels: list[str] | None, work_types: list[str] | None):
    _extra_params.clear()
    levels = [EXPERIENCE_CODES[e] for e in experience_levels or [] if e in EXPERIENCE_CODES]
    types = [WORK_TYPE_CODES[w] for w in work_types or [] if w in WORK_TYPE_CODES]
    if levels:
        _extra_params["f_E"] = ",".join(levels)
    if types:
        _extra_params["f_WT"] = ",".join(types)


def scrape_linkedin(
    keywords: list[str],
    locations: list[str] | None = None,
    results_wanted: int = 25,
    experience_levels: list[str] | None = None,
    work_types: list[str] | None = None,
    errors: list[str] | None = None,
) -> list[dict]:
    """
    LinkedIn'den iş ilanlarını çeker (python-jobspy kütüphanesi ile).

    Bazı aramalar tamamlanamazsa bulunan ilanlar yine döner, nedenleri errors
    listesine eklenir. Hiç ilan alınamazsa RuntimeError fırlatır.

    Returns:
        list[dict]: job_listings tablosuna uygun formatta ilanlar
    """
    from jobspy import scrape_jobs

    _apply_monkeypatch()
    _set_filters(experience_levels, work_types)

    all_jobs = []
    failures = []

    # Varsayılan olarak boş liste gelirse "Tüm lokasyonlar" (None) yap
    loc_list = locations if locations and len(locations) > 0 else [None]
    searches = deque((keyword, loc, True) for keyword in keywords for loc in loc_list)
    pause = FIRST_PAUSE
    waited = 0

    while searches:
        keyword, loc, can_retry = searches.popleft()
        try:
            logger.info(f"LinkedIn'de aranan: '{keyword}' (Konum: {loc or 'Global'})")

            jobs_df = scrape_jobs(
                site_name=["linkedin"],
                search_term=keyword,
                location=loc,
                results_wanted=results_wanted,
                hours_old=HOURS_OLD,
            )
            # JobSpy engellenince hata fırlatmaz, o ana kadarki sonuçla birlikte burada bildirir
            search_errors = list(jobs_df.attrs.get("errors", {}).values())

            if any("429" in str(e) for e in search_errors):
                if waited + pause <= MAX_WAIT:
                    logger.warning(f"LinkedIn istekleri sınırladı, {pause} saniye bekleniyor.")
                    time.sleep(pause)
                    waited += pause
                    pause = min(pause * 2, MAX_PAUSE)
                    if can_retry:
                        searches.append((keyword, loc, False))
                        search_errors = []
            else:
                pause = FIRST_PAUSE
            failures.extend(search_errors)

            if jobs_df.empty:
                logger.info(f"LinkedIn'de '{keyword}' ({loc or 'Global'}) için sonuç bulunamadı.")
                continue

            for _, row in jobs_df.iterrows():
                job = {
                    "id": str(uuid.uuid4()),
                    "platform": "linkedin",
                    "title": clean_value(row.get("title")),
                    "company": clean_value(row.get("company")),
                    "location": clean_value(row.get("location")),
                    "work_type": _detect_work_type(row),
                    "url": clean_value(row.get("job_url")),
                    "description": clean_value(row.get("description")),
                    "external_id": str(
                        row.get("id", row.get("job_url", str(uuid.uuid4())))
                    ).strip(),
                    "posted_at": _parse_date(row.get("date_posted")),
                    "scraped_at": datetime.now(timezone.utc).isoformat(),
                }

                if job["title"]:
                    all_jobs.append(job)

            logger.info(
                f"LinkedIn'de '{keyword}' (Konum: {loc or 'Global'}) için {len(jobs_df)} ilan bulundu."
            )

        except Exception as e:
            logger.error(f"LinkedIn scraping hatası ('{keyword}', Konum: {loc}): {e}")
            failures.append(str(e))
            continue

    # Benzersiz ilanları filtrele (external_id bazında)
    seen = set()
    unique_jobs = []
    for job in all_jobs:
        if job["external_id"] not in seen:
            seen.add(job["external_id"])
            unique_jobs.append(job)

    if failures and not unique_jobs:
        raise RuntimeError(f"LinkedIn taranamadı: {failures[-1]}")
    if failures:
        logger.warning(f"LinkedIn'de {len(failures)} arama tamamlanamadı: {failures[-1]}")
        if errors is not None:
            errors.extend(failures)

    logger.info(f"LinkedIn toplam: {len(unique_jobs)} benzersiz ilan.")
    return unique_jobs


def fetch_linkedin_descriptions(
    jobs: list[dict], limit: int = 40, delay: float = 1.5, block_pause: float = 60
) -> None:
    """
    Açıklaması olmayan LinkedIn ilanlarının açıklamasını ilan sayfasından doldurur.

    Arama sonuçlarında açıklama yoktur. İlan başına bir istek gerektiği için yalnızca
    gönderilecek yeni ilanlar için çağrılır. LinkedIn engellerse bir kez bekleyip yeniden
    dener, yine engellerse durur.
    """
    pending = [
        j for j in jobs if j.get("platform") == "linkedin" and not j.get("description")
    ][:limit]
    if not pending:
        return

    scraper = _detail_scraper()
    has_paused = False
    for job in pending:
        while True:
            seen_warnings = len(scraper.warnings)
            details = scraper._fetch_details(job["external_id"].removeprefix("li-"))
            job["description"] = clean_value(details.get("description"))
            # JobSpy okunamayan sayfayı hata yerine uyarı olarak bildirir
            new_warnings = scraper.warnings[seen_warnings:]
            if not any(code in w for w in new_warnings for code in ("403", "429")):
                break
            if has_paused:
                logger.warning("LinkedIn istekleri sınırladı, kalan açıklamalar atlanıyor.")
                return
            has_paused = True
            time.sleep(block_pause)
        time.sleep(delay)


def _detail_scraper():
    """İlan sayfalarını okumak için oturumu hazır bir JobSpy LinkedIn nesnesi oluşturur."""
    from jobspy.linkedin import LinkedIn
    from jobspy.linkedin.constant import headers
    from jobspy.model import ScraperInput
    from jobspy.util import RequestsRotating, create_session

    scraper = LinkedIn()
    scraper.scraper_input = ScraperInput(site_name=["linkedin"], fetch_description=True)
    scraper.session = create_session(
        RequestsRotating(None, clear_cookies=True), scraper.scraper_input, headers
    )
    return scraper


def _detect_work_type(row) -> str:
    """İlandan çalışma tipini tespit eder."""
    # JobSpy'ın is_remote alanını kontrol et
    if row.get("is_remote") is True:
        return "remote"

    # Başlık ve açıklamadan tespit
    text = f"{row.get('title', '')} {row.get('description', '')}".lower()
    if "remote" in text:
        return "remote"
    elif "hybrid" in text:
        return "hybrid"
    elif "onsite" in text or "on-site" in text or "office" in text:
        return "onsite"

    return "unknown"


def _parse_date(date_val) -> str | None:
    """Tarih değerini ISO format string'e dönüştürür."""
    if date_val is None:
        return None
    try:
        if hasattr(date_val, "isoformat"):
            return date_val.isoformat()
        val_str = str(date_val)
        if val_str.lower() in ("nan", "nat", "null", "none"):
            return None
        return val_str
    except Exception:
        return None
