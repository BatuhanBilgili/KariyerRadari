"""
KariyerRadarı — Indeed Scraper (JobSpy ile)
"""

import uuid
import logging
from datetime import datetime, timezone

from scrapers.common import HOURS_OLD, clean_value

logger = logging.getLogger(__name__)


def scrape_indeed(
    keywords: list[str],
    locations: list[str] | None = None,
    results_wanted: int = 25,
    country: str = "Turkey",
) -> list[dict]:
    """
    Indeed'den iş ilanlarını çeker (python-jobspy kütüphanesi ile).
    """
    from jobspy import scrape_jobs

    all_jobs = []
    errors = []

    # Varsayılan olarak boş liste gelirse "Tüm lokasyonlar" (None) yap
    loc_list = locations if locations and len(locations) > 0 else [None]

    for keyword in keywords:
        for loc in loc_list:
            try:
                logger.info(f"Indeed'de aranan: '{keyword}' (Konum: {loc or 'Global'})")

                jobs_df = scrape_jobs(
                    site_name=["indeed"],
                    search_term=keyword,
                    location=loc,
                    results_wanted=results_wanted,
                    hours_old=HOURS_OLD,
                    country_indeed=country,
                )
                errors.extend(jobs_df.attrs.get("errors", {}).values())

                if jobs_df.empty:
                    logger.info(f"Indeed'de '{keyword}' ({loc or 'Global'}) için sonuç bulunamadı.")
                    continue

                for _, row in jobs_df.iterrows():
                    job = {
                        "id": str(uuid.uuid4()),
                        "platform": "indeed",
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
                    f"Indeed'de '{keyword}' (Konum: {loc or 'Global'}) için {len(jobs_df)} ilan bulundu."
                )

            except Exception as e:
                logger.error(f"Indeed scraping hatası ('{keyword}', Konum: {loc}): {e}")
                errors.append(str(e))
                continue

    seen = set()
    unique_jobs = []
    for job in all_jobs:
        if job["external_id"] not in seen:
            seen.add(job["external_id"])
            unique_jobs.append(job)

    if errors and not unique_jobs:
        raise RuntimeError(f"Indeed taranamadı: {errors[-1]}")

    logger.info(f"Indeed toplam: {len(unique_jobs)} benzersiz ilan.")
    return unique_jobs


def _detect_work_type(row) -> str:
    if row.get("is_remote") is True:
        return "remote"
    text = f"{row.get('title', '')} {row.get('description', '')}".lower()
    if "remote" in text:
        return "remote"
    elif "hybrid" in text:
        return "hybrid"
    elif "onsite" in text or "on-site" in text or "office" in text:
        return "onsite"
    return "unknown"


def _parse_date(date_val) -> str | None:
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
