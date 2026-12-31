"""
KariyerRadarı — Email Notifier (Resend API)
Kullanıcılara e-posta ile iş ilanı bildirimi gönderir.
"""

import os
import logging
from html import escape

from notifiers.report import (
    get_rating,
    group_jobs,
    headline,
    job_details,
    job_reason,
    status_lines,
)

logger = logging.getLogger(__name__)


def send_email_notification(
    to_email: str,
    subject: str,
    html_body: str,
) -> bool:
    """
    Resend API ile e-posta gönderir.

    Args:
        to_email: Alıcı e-posta adresi
        subject: E-posta konusu
        html_body: HTML formatında e-posta içeriği

    Returns:
        bool: Başarılı ise True
    """
    api_key = os.environ.get("RESEND_API_KEY", "")
    # GitHub Actions tanımlanmamış secret'ı boş metin olarak verir
    from_email = os.environ.get("RESEND_FROM_EMAIL") or "onboarding@resend.dev"

    if not api_key:
        logger.warning("RESEND_API_KEY bulunamadı, e-posta gönderilemiyor.")
        return False

    try:
        import resend

        resend.api_key = api_key

        response = resend.Emails.send(
            {
                "from": f"KariyerRadarı <{from_email}>",
                "to": [to_email],
                "subject": subject,
                "html": html_body,
            }
        )

        logger.info(f"E-posta gönderildi (ID: {response.get('id', 'N/A')})")
        return True

    except Exception as e:
        logger.error(f"E-posta gönderim hatası: {e}")
        return False


INK, MUTED, RULE, BRAND = "#161616", "#5c5c5c", "#dcdcdc", "#0f4a36"


def format_email_html(
    jobs_by_platform: dict[str, list[dict]],
    no_results_platforms: list[str],
    failed_platforms: list[str],
    notes: list[str] = (),
) -> str:
    """İlanları HTML e-posta formatına dönüştürür. İlandan gelen metinler kaçırılır."""
    parts = [
        f'''<div style="font-family:Helvetica,Arial,sans-serif;max-width:600px;margin:0 auto;
                    background:#ffffff;color:{INK};font-size:15px;line-height:1.5;">
          <div style="background:{BRAND};padding:20px 24px;">
            <p style="margin:0;font-size:14px;color:#ffffff;">KariyerRadarı</p>
            <h1 style="margin:4px 0 0;font-size:24px;line-height:1.2;color:#ffffff;">{headline(jobs_by_platform)}</h1>
          </div>
          <div style="padding:8px 24px 24px;">'''
    ]

    for fit, heading, members in group_jobs(jobs_by_platform):
        parts.append(f'<h2 style="margin:24px 0 4px;font-size:18px;color:{INK};">{heading}</h2>')
        for platform_name, job in members:
            parts.append(_format_short(job) if fit == "low" else _format_job(platform_name, job))

    for line in status_lines(no_results_platforms, failed_platforms, notes):
        parts.append(f'<p style="margin:16px 0 0;font-size:14px;color:{MUTED};">{escape(line)}</p>')

    parts.append("</div></div>")
    return "\n".join(parts)


def _link(url: str, label: str, style: str) -> str:
    return f'<a href="{escape(url)}" style="{style}">{label}</a>'


def _format_short(job: dict) -> str:
    title = escape(job.get("title") or "Bilinmiyor")
    if job.get("url"):
        title = _link(job["url"], title, f"color:{INK};")
    company = f", {escape(job['company'])}" if job.get("company") else ""
    reason = get_rating(job).get("reason")
    detail = f"<br>{escape(reason)}" if reason else ""
    return f'<p style="margin:8px 0;font-size:14px;color:{MUTED};">{title}{company}{detail}</p>'


def _format_job(platform_name: str, job: dict) -> str:
    rows = [
        f'<h3 style="margin:0;font-size:17px;line-height:1.3;color:{INK};">{escape(job.get("title") or "Bilinmiyor")}</h3>',
        f'<p style="margin:2px 0 0;font-size:14px;color:{MUTED};">{escape(job_details(platform_name, job))}</p>',
    ]
    if job.get("ai_summary"):
        rows.append(f'<p style="margin:8px 0 0;">{escape(job["ai_summary"])}</p>')
    if reason := job_reason(job):
        rows.append(f'<p style="margin:8px 0 0;"><b>Neden:</b> {escape(reason)}</p>')
    if gap := get_rating(job).get("gap"):
        rows.append(f"<p style=\"margin:4px 0 0;\"><b>CV'nde yok:</b> {escape(gap)}</p>")

    button = "display:inline-block;margin:0 8px 0 0;padding:9px 14px;font-size:14px;font-weight:bold;text-decoration:none;"
    links = ""
    if job.get("url"):
        links += _link(job["url"], "İlanı aç", f"{button}background:{BRAND};color:#ffffff;border:1px solid {BRAND};")
    if job.get("cv_builder_url"):
        links += _link(job["cv_builder_url"], "CV hazırla", f"{button}color:{BRAND};border:1px solid {BRAND};")
    if links:
        rows.append(f'<p style="margin:12px 0 0;">{links}</p>')
    return f'<div style="padding:16px 0;border-bottom:1px solid {RULE};">{"".join(rows)}</div>'
