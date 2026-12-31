"""
KariyerRadarı — Boğaziçi Üniversitesi Kariyer Merkezi Scraper
"""

import re
import uuid
import logging
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from scrapers.common import matches_keywords

logger = logging.getLogger(__name__)

SCRAPE_URL = "https://kariyermerkezi.bogazici.edu.tr/ilanlar"
MAX_PAGES = 5
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}
MONTHS = {
    "oca": 1, "şub": 2, "mar": 3, "nis": 4, "may": 5, "haz": 6,
    "tem": 7, "ağu": 8, "eyl": 9, "eki": 10, "kas": 11, "ara": 12,
}


def scrape_bogazici(keywords: list[str] | None = None) -> list[dict]:
    """
    Boğaziçi Üniversitesi Kariyer Merkezi'nden dün ve bugün yayınlanan ilanları çeker.

    Not: Resmi API olmadığından HTML scraping yapılır. Site yapısı değişirse
    "ilan yok" gibi görünmemesi için hata fırlatılır.
    """
    oldest = datetime.now(ZoneInfo("Europe/Istanbul")).date() - timedelta(days=1)
    jobs: dict[str, dict] = {}

    for page in range(1, MAX_PAGES + 1):
        try:
            response = requests.get(
                SCRAPE_URL, params={"sayfa": page}, headers=HEADERS, timeout=30
            )
            response.raise_for_status()
        except requests.RequestException as e:
            raise RuntimeError(f"Boğaziçi Kariyer sayfasına erişilemedi: {e}") from e
        response.encoding = "utf-8"

        page_jobs = parse_listing(response.text)
        if not page_jobs:
            if page == 1:
                raise RuntimeError(
                    "Boğaziçi sayfasında ilan kartı bulunamadı, site yapısı değişmiş olabilir."
                )
            break

        recent = [
            j for j in page_jobs
            if j["posted_at"] is None or date.fromisoformat(j["posted_at"]) >= oldest
        ]
        jobs.update((j["external_id"], j) for j in recent)

        # İlanlar yeniden eskiye sıralı: sayfada eski ilan varsa devamı da eskidir
        if len(recent) < len(page_jobs):
            break

    logger.info(f"Boğaziçi Kariyer: {len(jobs)} yeni ilan bulundu.")

    if keywords:
        return [j for j in jobs.values() if matches_keywords(j["title"], keywords)]
    return list(jobs.values())


def parse_listing(html: str) -> list[dict]:
    """İlan listesi sayfasındaki kartları job_listings formatına çevirir."""
    jobs = []
    for card in BeautifulSoup(html, "html.parser").select("a.jb-card[href]"):
        title_el = card.select_one(".jb-title")
        if not title_el:
            continue
        title = title_el.get_text(" ", strip=True)
        company_el = card.select_one(".jb-company")
        meta_el = card.select_one(".jb-meta")
        posted = _parse_date(meta_el.get_text(" ", strip=True) if meta_el else "")
        jobs.append(
            {
                "id": str(uuid.uuid4()),
                "platform": "bogazici",
                "title": title,
                "company": (company_el.get_text(" ", strip=True) or None) if company_el else None,
                "location": "Boğaziçi Kariyer Merkezi",
                "work_type": _detect_work_type(title),
                "url": urljoin(SCRAPE_URL, card["href"]),
                "description": None,
                "external_id": "bogazici_" + card["href"].rstrip("/").rsplit("/", 1)[-1],
                "posted_at": posted.isoformat() if posted else None,
                "scraped_at": datetime.now(timezone.utc).isoformat(),
            }
        )
    return jobs


def _parse_date(text: str) -> date | None:
    """Metindeki "30 Ara 2026" biçimindeki tarihi bulur."""
    match = re.search(r"(\d{1,2})\s+([^\W\d]+)\s+(\d{4})", text)
    month = MONTHS.get(match[2][:3].lower()) if match else None
    return date(int(match[3]), month, int(match[1])) if month else None


def _detect_work_type(title: str) -> str:
    title_lower = title.lower()
    if "remote" in title_lower or "uzaktan" in title_lower:
        return "remote"
    elif "hybrid" in title_lower or "hibrit" in title_lower:
        return "hybrid"
    elif "onsite" in title_lower or "ofis" in title_lower:
        return "onsite"
    return "unknown"
