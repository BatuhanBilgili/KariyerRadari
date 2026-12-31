"""
KariyerRadarı — Telegram Notifier
Telegram Bot API ile kullanıcılara iş ilanı bildirimi gönderir.
"""

import os
import time
import logging
from html import escape
from typing import Optional

import requests

from notifiers.report import (
    get_rating,
    group_jobs,
    headline,
    job_details,
    job_reason,
    status_lines,
)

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


def format_job_messages(
    jobs_by_platform: dict[str, list[dict]],
    no_results_platforms: list[str],
    failed_platforms: list[str],
    notes: list[str] = (),
) -> list[tuple[str, list[str]]]:
    """
    İş ilanlarını Telegram mesajlarına dönüştürür.

    Returns:
        (mesaj, mesajdaki ilanların id'leri) listesi. İlanlar mesajların ortasından
        bölünmez; böylece bir mesaj gitmezse hangi ilanların gitmediği bilinir.
    """
    blocks: list[tuple[str, str | None]] = [(f"<b>{headline(jobs_by_platform)}</b>", None)]
    for fit, heading, members in group_jobs(jobs_by_platform):
        # Grup başlığı, mesaj sonunda tek başına kalmasın diye ilk ilana eklenir
        prefix = f"\n<b><u>{heading}</u></b>\n"
        for platform_name, job in members:
            text = _format_short(job) if fit == "low" else _format_job(platform_name, job)
            blocks.append((prefix + text, job["id"]))
            prefix = ""

    for line in status_lines(no_results_platforms, failed_platforms, notes):
        blocks.append((f"\n<i>{escape(line)}</i>", None))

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


def _title(job: dict) -> str:
    return escape((job.get("title") or "Bilinmiyor")[:200])


def _format_short(job: dict) -> str:
    title = f'<a href="{escape(job["url"])}">{_title(job)}</a>' if job.get("url") else _title(job)
    company = f", {escape(job['company'][:100])}" if job.get("company") else ""
    reason = get_rating(job).get("reason")
    return f"• {title}{company}" + (f"\n  {escape(reason[:200])}" if reason else "")


def _format_job(platform_name: str, job: dict) -> str:
    """Tek bir ilanı biçimlendirir. İlandan gelen metinler HTML için kaçırılır."""
    lines = [f"<b>{_title(job)}</b>", escape(job_details(platform_name, job))]
    if job.get("ai_summary"):
        lines.append(escape(job["ai_summary"][:900]))
    if reason := job_reason(job):
        lines.append(f"<b>Neden:</b> {escape(reason[:400])}")
    if gap := get_rating(job).get("gap"):
        lines.append(f"<b>CV'nde yok:</b> {escape(gap[:200])}")

    links = []
    if job.get("url"):
        links.append(f'<a href="{escape(job["url"])}">İlanı aç</a>')
    if job.get("cv_builder_url"):
        links.append(f'<a href="{escape(job["cv_builder_url"])}">CV hazırla</a>')
    if links:
        lines.append("  |  ".join(links))
    return "\n".join(lines) + "\n"
