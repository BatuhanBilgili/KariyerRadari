"""
KariyerRadarı — Raporun Telegram ve e-postada ortak olan düzeni

İlanlar platforma göre değil, kullanıcıya uygunluğuna göre gruplanır.
"""

WORK_TYPE_LABELS = {"remote": "Uzaktan", "hybrid": "Hibrit", "onsite": "Ofis"}

# "low" grubu mesajı uzatmasın diye yalnızca başlık ve nedenle listelenir
GROUPS = (
    ("high", "Önce bunlara bak"),
    ("medium", "Göz atabilirsin"),
    (None, "Yeni ilanlar"),
    ("low", "Sana pek uymuyor"),
)


def get_rating(job: dict) -> dict:
    return job.get("rating") or {}


def group_jobs(jobs_by_platform: dict[str, list[dict]]) -> list[tuple[str | None, str, list]]:
    """(uygunluk, başlık, [(platform adı, ilan)]) listesi döndürür; boş gruplar atlanır."""
    pairs = [(name, job) for name, jobs in jobs_by_platform.items() for job in jobs]
    groups = []
    for fit, heading in GROUPS:
        members = [(name, job) for name, job in pairs if get_rating(job).get("fit") == fit]
        if members:
            groups.append((fit, heading, members))
    return groups


def headline(jobs_by_platform: dict[str, list[dict]]) -> str:
    jobs = [job for jobs in jobs_by_platform.values() for job in jobs]
    if not jobs:
        return "Bugün yeni ilan yok"
    good = sum(get_rating(job).get("fit") == "high" for job in jobs)
    return f"{len(jobs)} yeni ilan" + (f", {good} tanesi sana uygun" if good else "")


def job_details(platform_name: str, job: dict) -> str:
    """Şirket, şehir ve platformu tek satırda birleştirir; bilinmeyenler yazılmaz."""
    parts = [
        (job.get("company") or "")[:100],
        (job.get("location") or "")[:100],
        WORK_TYPE_LABELS.get(job.get("work_type"), ""),
        platform_name,
    ]
    return " · ".join(dict.fromkeys(p for p in parts if p))


def job_reason(job: dict) -> str:
    rating = get_rating(job)
    if not rating.get("reason"):
        return ""
    note = " (İlanın açıklaması alınamadı, yalnızca başlığa bakıldı.)" if rating["title_only"] else ""
    return rating["reason"] + note


def status_lines(
    no_results_platforms: list[str], failed_platforms: list[str], notes: list[str]
) -> list[str]:
    lines = []
    if failed_platforms:
        lines.append(f"{', '.join(failed_platforms)} bugün tam taranamadı, ilanlar eksik olabilir.")
    lines.extend(notes)
    quiet = [p for p in no_results_platforms if p not in failed_platforms]
    if quiet:
        lines.append(f"Yeni ilan çıkmayanlar: {', '.join(quiet)}.")
    return lines
