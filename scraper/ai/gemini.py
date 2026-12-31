"""
KariyerRadarı — Gemini API istemcisi
"""

import requests

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

# Model değişirse frontend/src/lib/gemini.ts içindeki de güncellenmeli
DEFAULT_MODEL = "gemini-3.5-flash-lite"


def generate_text(
    prompt: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.5,
    max_output_tokens: int = 1024,
) -> str:
    """
    Gemini'den metin üretir. Üretilemezse RuntimeError fırlatır.

    max_output_tokens modelin düşünme payını da içerir; düşük tutulursa metin yarım kalır.
    """
    response = requests.post(
        f"{API_BASE}/{model}:generateContent",
        headers={"x-goog-api-key": api_key.strip()},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_output_tokens,
            },
        },
        timeout=60,
    )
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
