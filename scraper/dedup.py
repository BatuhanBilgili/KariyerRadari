"""
KariyerRadarı — Tekrar eden ilanları bulma

Aynı ilan birden fazla platformda ya da aynı platformda yeni bir numarayla
yeniden yayınlanabilir. Bunlar veritabanına ikinci kez yazılmaz ve gönderilmez.
"""

from scrapers.common import normalize


class KnownJobs:
    """Kayıtlı ilanları başlık ve şirkete göre arar."""

    def __init__(self, rows: list[dict]):
        self._by_title: dict[tuple[str, str], list[dict]] = {}
        for row in rows:
            self.add(row)

    @staticmethod
    def _key(job: dict) -> tuple[str, str] | None:
        title = " ".join(normalize(job.get("title")).split())
        company = " ".join(normalize(job.get("company")).split())
        # Şirket bilinmiyorsa aynı başlık farklı ilanlar olabilir
        return (title, company) if title and company else None

    def add(self, job: dict) -> None:
        key = self._key(job)
        if key:
            self._by_title.setdefault(key, []).append(job)

    def find_duplicate(self, job: dict) -> dict | None:
        """
        İlanın başka numarayla kayıtlı kopyasını döndürür.

        Aynı platformda konum da aynı olmalı: şirketler aynı pozisyonu farklı
        şehirler için ayrı ayrı yayınlar.
        """
        for known in self._by_title.get(self._key(job), []):
            if known["platform"] != job["platform"]:
                return known
            if known["external_id"] != job["external_id"] and normalize(
                known.get("location")
            ) == normalize(job.get("location")):
                return known
        return None
