"""
TalentRadar — Telegram Notifier
Telegram Bot API ile kullanıcılara iş ilanı bildirimi gönderir.
"""

import os
import time
import logging
from html import escape
from typing import Optional

import requests

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"
MAX_MESSAGE_LENGTH = 4096
MAX_ATTEMPTS = 3


def send_telegram_message(
    chat_id: str,
    message: str,
    bot_token: Optional[str] = None,
    parse_mode: str = "HTML",
) -> bool:
    """
    Telegram üzerinden mesaj gönderir.

    Args:
        chat_id: Kullanıcının Telegram chat ID'si
        message: Gönderilecek mesaj (HTML formatı desteklenir, en fazla 4096 karakter)
        bot_token: Bot token (env'den alınır, verilmezse)
        parse_mode: Mesaj formatı (HTML veya Markdown)

    Returns:
        bool: Başarılı ise True
    """
    token = bot_token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN bulunamadı!")
        return False

    url = f"{TELEGRAM_API}/bot{token}/sendMessage"

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.post(
                url,
                json={
                    "chat_id": chat_id,
                    "text": message,
                    "parse_mode": parse_mode,
                    "disable_web_page_preview": True,
                },
                timeout=30,
            )
        except requests.RequestException as e:
            # Hata metni token içeren URL'yi barındırabilir, loga yazılmaz
            logger.error(f"Telegram gönderim hatası: {type(e).__name__}")
            return False

        if response.status_code == 200:
            return True

        if response.status_code == 429 and attempt < MAX_ATTEMPTS:
            wait = response.json().get("parameters", {}).get("retry_after", 5)
            logger.warning(f"Telegram hız sınırı, {wait} saniye bekleniyor...")
            time.sleep(min(wait, 60))
            continue

        logger.error(f"Telegram API hatası: {response.status_code} — {response.text}")
        return False

    return False


WORK_TYPE_LABELS = {
    "remote": "Remote",
    "hybrid": "Hybrid",
    "onsite": "Onsite",
    "unknown": "Belirtilmemiş",
}


def format_job_messages(
    jobs_by_platform: dict[str, list[dict]],
    no_results_platforms: list[str],
    failed_platforms: list[str],
) -> list[tuple[str, list[str]]]:
    """
    İş ilanlarını Telegram mesajlarına dönüştürür.

    Returns:
        (mesaj, mesajdaki ilanların id'leri) listesi. İlanlar mesajların ortasından
        bölünmez; böylece bir mesaj gitmezse hangi ilanların gitmediği bilinir.
    """
    blocks: list[tuple[str, str | None]] = [
        ("<b>KariyerRadarı — Yeni İş İlanları</b>\n", None)
    ]
    for platform_name, jobs in jobs_by_platform.items():
        blocks.extend((_format_job(platform_name, job), job["id"]) for job in jobs)

    for platform in no_results_platforms:
        blocks.append(
            (f"<b>{escape(platform)}</b> platformunda bugün yeni ilan bulunmamaktadır.", None)
        )
    for platform in failed_platforms:
        blocks.append(
            (f"⚠️ <b>{escape(platform)}</b> bugün tam taranamadı, ilanlar eksik olabilir.", None)
        )

    total = sum(len(jobs) for jobs in jobs_by_platform.values())
    if total:
        blocks.append((f"\nBugün toplam <b>{total}</b> yeni ilan bulundu.", None))

    messages: list[tuple[str, list[str]]] = []
    text, job_ids = "", []
    for block, job_id in blocks:
        if text and len(text) + 1 + len(block) > MAX_MESSAGE_LENGTH:
            messages.append((text, job_ids))
            text, job_ids = "", []
        text = f"{text}\n{block}" if text else block
        if job_id:
            job_ids.append(job_id)
    messages.append((text, job_ids))
    return messages


def _format_job(platform_name: str, job: dict) -> str:
    """Tek bir ilanı biçimlendirir. İlandan gelen metinler HTML için kaçırılır."""
    title = escape((job.get("title") or "Bilinmiyor")[:200])
    company = f" @ {escape(job['company'][:100])}" if job.get("company") else ""
    work_type = WORK_TYPE_LABELS.get(job.get("work_type", "unknown"), "Bilinmiyor")
    lines = [
        f"<b>Platform:</b> {escape(platform_name)}",
        f"<b>Pozisyon:</b> {title}{company}",
        f"<b>Tür:</b> {work_type}",
    ]

    if job.get("location"):
        lines.append(f"<b>Şehir:</b> {escape(job['location'][:100])}")
    if job.get("url"):
        lines.append(f'<a href="{escape(job["url"])}">İlan İçin Tıklayınız</a>')

    if job.get("cv_builder_url"):
        cv_url = escape(job["cv_builder_url"])
        if "localhost" in cv_url:
            lines.append(
                f"<b>CV/Kapak Mektubu:</b> <code>{cv_url}</code>\n"
                "<i>(Linki kopyalayıp tarayıcınızda açın)</i>"
            )
        else:
            lines.append(f'<a href="{cv_url}">Bu İlan İçin CV/Kapak Mektubu Oluştur</a>')

    if job.get("ai_summary"):
        lines.append(f"\n<b>AI Özet:</b> {escape(job['ai_summary'][:1500])}")

    lines.append("\n━━━━━━━━━━━━━━━━\n")
    return "\n".join(lines)
