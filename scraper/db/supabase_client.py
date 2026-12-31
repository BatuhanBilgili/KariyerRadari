"""
KariyerRadarı — Supabase Python Client
Arka plan işçisi (scraper) için veritabanı işlemleri.
"""

import os
from datetime import datetime, timedelta, timezone
from supabase import create_client, Client


def get_supabase_client() -> Client:
    """Supabase client oluşturur (service_role key ile)."""
    url = os.environ.get("SUPABASE_URL", "")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

    if not url or not key:
        raise ValueError(
            "SUPABASE_URL ve SUPABASE_SERVICE_ROLE_KEY environment variable'ları gerekli!"
        )

    return create_client(url, key)


def get_all_users(client: Client) -> list[dict]:
    """Tüm kullanıcıları getirir."""
    response = client.table("users").select("*").execute()
    return response.data or []


def upsert_job_listing(client: Client, job: dict) -> dict | None:
    """
    İş ilanını ekler veya günceller (platform + external_id bazında).

    Boş alanlar gönderilmez; yoksa ilan yeniden tarandığında kayıtlı açıklama silinirdi.
    """
    row = {key: value for key, value in job.items() if value is not None}
    response = (
        client.table("job_listings")
        .upsert(row, on_conflict="platform,external_id")
        .execute()
    )
    return response.data[0] if response.data else None


def get_known_jobs(client: Client) -> list[dict]:
    """Tekrar kontrolü için en son görülen ilanları getirir."""
    response = (
        client.table("job_listings")
        .select("id, platform, external_id, title, company, location")
        .order("scraped_at", desc=True)
        .limit(1000)
        .execute()
    )
    return response.data or []


def get_jobs_without_description(client: Client, days: int) -> list[dict]:
    """Son günlerde bulunan, metni alınamamış ilanları getirir."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    response = (
        client.table("job_listings")
        .select("id, platform, external_id, url")
        .is_("description", "null")
        .gte("scraped_at", since)
        .limit(200)
        .execute()
    )
    return response.data or []


def save_description(client: Client, job_id: str, description: str) -> None:
    client.table("job_listings").update({"description": description}).eq("id", job_id).execute()


def get_sent_job_ids(client: Client, user_id: str, job_ids: list[str]) -> dict[str, set[str]]:
    """Verilen ilanlardan kullanıcıya gönderilmiş olanları kanal bazında döndürür."""
    sent: dict[str, set[str]] = {"telegram": set(), "email": set()}
    if job_ids:
        response = (
            client.table("sent_notifications")
            .select("job_id, channel")
            .eq("user_id", user_id)
            .in_("job_id", job_ids)
            .execute()
        )
        for row in response.data or []:
            sent[row["channel"]].add(row["job_id"])
    return sent


def mark_user_notified(client: Client, user_id: str, notified_at: str) -> None:
    """Kullanıcının günlük bildiriminin tamamlandığını kaydeder."""
    client.table("users").update({"last_notified_at": notified_at}).eq("id", user_id).execute()


def record_sent_notification(
    client: Client, user_id: str, job_id: str, channel: str
) -> None:
    """Gönderilen bildirimi kaydeder."""
    client.table("sent_notifications").upsert(
        {"user_id": user_id, "job_id": job_id, "channel": channel},
        on_conflict="user_id,job_id,channel",
    ).execute()


def get_jobs_by_platform_and_keywords(
    client: Client, platform: str, keywords: list[str], work_types: list[str]
) -> list[dict]:
    """Platforma göre ilanları getirir ve keyword/work_type filtresi uygular."""
    query = client.table("job_listings").select("*").eq("platform", platform)

    # Work type filtresi
    if work_types and "unknown" not in work_types:
        # unknown'u da dahil et çünkü bazı ilanların tipi belirlenemeyebilir
        query = query.in_("work_type", work_types + ["unknown"])

    response = query.order("scraped_at", desc=True).limit(100).execute()
    jobs = response.data or []

    if not keywords:
        return jobs

    # Keyword filtresi (case-insensitive, title veya description'da arama)
    filtered = []
    for job in jobs:
        title = (job.get("title") or "").lower()
        desc = (job.get("description") or "").lower()
        for kw in keywords:
            kw_lower = kw.lower()
            if kw_lower in title or kw_lower in desc:
                filtered.append(job)
                break

    return filtered

def cleanup_old_data(client: Client, days_old: int = 30) -> None:
    """Belirtilen günden beri görülmeyen iş ilanlarını ve gönderim kayıtlarını siler."""
    try:
        import logging
        logger = logging.getLogger(__name__)

        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days_old)).isoformat()
        
        # Gönderim kayıtları ilanla birlikte silinir (ON DELETE CASCADE). Ayrıca silinirse
        # hâlâ yayında olan ilanlar 30 günde bir yeniden gönderilirdi.
        jl_res = client.table("job_listings").delete().lt("scraped_at", cutoff_date).execute()
        jl_count = len(jl_res.data) if jl_res.data else 0
        logger.info(f"Temizlik: {jl_count} adet 30 günden eski iş ilanı silindi.")

    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Eski verileri temizlerken hata oluştu: {e}")
