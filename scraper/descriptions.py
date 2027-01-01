"""
KariyerRadarı — İlan metinleri

Arama sonuçlarında çoğu ilanın metni yoktur; ilanın kendi sayfasından alınır.
"""

import logging
import random
import time

import requests
from bs4 import BeautifulSoup

from db.supabase_client import get_jobs_without_description, save_description
from scrapers.common import BROWSER_HEADERS
from scrapers.linkedin_scraper import fetch_linkedin_descriptions

logger = logging.getLogger(__name__)

# İlan sayfasında metnin bulunduğu yer
PAGE_SELECTORS = {"itu": ".job-detail", "bogazici": ".jd-text"}

# Eksik metinler tarama yapılmayan çalışmalarda azar azar tamamlanır
RETRY_DAYS = 7
RETRY_LIMIT = 10


def fetch_descriptions(jobs: list[dict], block_pause: float = 60) -> None:
    """Metni olmayan ilanların metnini ilan sayfasından doldurur; alınamayan boş kalır."""
    for job in jobs:
        selector = PAGE_SELECTORS.get(job["platform"])
        if selector and job.get("url") and not job.get("description"):
            job["description"] = _read_page(job["url"], selector)
            time.sleep(1)
    fetch_linkedin_descriptions(jobs, block_pause=block_pause)


def retry_missing_descriptions(client) -> None:
    """Daha önce alınamayan metinleri yeniden dener (LinkedIn engeli genelde geçicidir)."""
    missing = get_jobs_without_description(client, RETRY_DAYS)
    # Rastgele seçilir: yayından kalkmış ilanlar diğerlerinin sırasını kapatmasın
    jobs = random.sample(missing, min(len(missing), RETRY_LIMIT))
    if not jobs:
        return
    fetch_descriptions(jobs, block_pause=5)
    found = [job for job in jobs if job.get("description")]
    for job in found:
        save_description(client, job["id"], job["description"])
    logger.info(f"📝 Eksik ilan metni: {len(missing)}, şimdi tamamlanan: {len(found)}")


def _read_page(url: str, selector: str) -> str | None:
    try:
        response = requests.get(url, headers=BROWSER_HEADERS, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        logger.warning(f"İlan sayfası açılamadı ({url}): {e}")
        return None
    response.encoding = "utf-8"
    element = BeautifulSoup(response.text, "html.parser").select_one(selector)
    return element.get_text("\n", strip=True).replace("\r", "") or None if element else None
