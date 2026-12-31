"""
KariyerRadarı — Scraper'ların ortak yardımcıları
"""

import unicodedata

# GitHub Actions görevleri birkaç saat gecikebildiği için 24 saatten biraz geniş tutulur.
# Aynı ilan ikinci kez gönderilmez (sent_notifications).
HOURS_OLD = 30

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}


def normalize(text) -> str:
    """
    Karşılaştırma için metni sadeleştirir: "İstanbul", "ISTANBUL" ve "istanbul" aynı olur.

    str.lower() tek başına yetmez: "İ".lower() iki karakter döndürür.
    """
    decomposed = unicodedata.normalize("NFKD", str(text or "").replace("ı", "i"))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def matches_keywords(text, keywords: list[str]) -> bool:
    """Metin, kelimelerden en az birini içeriyor mu?"""
    normalized = normalize(text)
    return any(normalize(kw).strip() in normalized for kw in keywords)


def clean_value(value) -> str | None:
    """JobSpy'dan gelen boş değerleri (None, NaN) "None" metni yerine None yapar."""
    if value is None or value != value:  # NaN kendisine eşit değildir
        return None
    text = str(value).strip()
    return None if text.lower() in ("", "none", "nan", "nat") else text
