"""
KariyerRadarı — Gemini API istemcisi
"""

import logging
import time

import requests

logger = logging.getLogger(__name__)

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

# Model değişirse frontend/src/lib/gemini.ts içindeki de güncellenmeli
DEFAULT_MODEL = "gemini-3.5-flash-lite"

# Yoğunluk veya dakikalık sınır genelde kısa sürer; denemeler arası bekleme (saniye)
RETRY_STATUSES = (429, 500, 503)
RETRY_WAITS = (10, 30, 60)


def generate_text(
    prompt: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.5,
    max_output_tokens: int = 1024,
    json_schema: dict | None = None,
) -> str:
    """
    Gemini'den metin üretir. Üretilemezse RuntimeError fırlatır.

    json_schema verilirse yanıt o yapıda JSON metni olur.

    max_output_tokens modelin düşünme payını da içerir; düşük tutulursa metin yarım kalır.
    """
    config = {"temperature": temperature, "maxOutputTokens": max_output_tokens}
    if json_schema:
        config |= {"responseMimeType": "application/json", "responseSchema": json_schema}

    for wait in (*RETRY_WAITS, None):
        response = requests.post(
            f"{API_BASE}/{model}:generateContent",
            headers={"x-goog-api-key": api_key.strip()},
            json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": config},
            timeout=90,
        )
        if response.status_code not in RETRY_STATUSES or wait is None:
            break
        logger.warning(f"Gemini yoğun ({response.status_code}), {wait} saniye bekleniyor...")
        time.sleep(wait)

    if not response.ok:
        try:
            message = response.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            message = response.text[:300]
        raise RuntimeError(f"{response.status_code} {message}")

    candidate = (response.json().get("candidates") or [{}])[0]
    parts = candidate.get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    if not text or candidate.get("finishReason") == "MAX_TOKENS":
        raise RuntimeError(f"Yanıt boş veya yarım kaldı ({candidate.get('finishReason')})")
    return text
