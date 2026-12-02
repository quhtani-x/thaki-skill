"""Minimal ElevenLabs client: one request -> (mp3 bytes, word timings).

Env: ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, optional ELEVENLABS_MODEL
(default eleven_multilingual_v2). v3/v4 models return timestamps only through the
text-to-dialogue endpoint; older models through text-to-speech/<voice>/with-timestamps,
which also accepts previous/next text so prosody continues across scenes.
"""
from __future__ import annotations

import base64
import os
import socket
import time
import zlib

import requests

BASE = "https://api.elevenlabs.io/v1"
DEFAULT_MODEL = "eleven_multilingual_v2"


def prefer_ipv4() -> None:
    """Some networks (NAT64) stall the TLS handshake to api.elevenlabs.io over IPv6.
    THAKI_VID_IPV4=0 turns this off."""
    if os.getenv("THAKI_VID_IPV4", "1") != "0":
        import urllib3.util.connection as conn
        conn.allowed_gai_family = lambda: socket.AF_INET


def settings() -> tuple[str, str, str]:
    key, vid = os.getenv("ELEVENLABS_API_KEY", ""), os.getenv("ELEVENLABS_VOICE_ID", "")
    if not key or not vid:
        raise SystemExit("Set ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID (see README).")
    return key, vid, os.getenv("ELEVENLABS_MODEL", DEFAULT_MODEL)


def words_from_alignment(chars, starts, ends):
    """Character alignment -> [[word, start, end], ...]."""
    out, cur, s0, e0 = [], "", None, None
    for ch, s, e in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                out.append([cur, s0, e0])
            cur, s0 = "", None
            continue
        if s0 is None:
            s0 = s
        cur += ch
        e0 = e
    if cur:
        out.append([cur, s0, e0])
    return out


def synthesize(text: str, previous_text: str | None = None, next_text: str | None = None):
    key, vid, model = settings()
    seed = zlib.crc32(f"{vid}:{model}".encode()) & 0x7FFFFFFF      # stable re-renders
    headers = {"xi-api-key": key, "Content-Type": "application/json"}
    if model.startswith(("eleven_v3", "eleven_v4")):
        url = f"{BASE}/text-to-dialogue/with-timestamps"
        body = {"inputs": [{"text": text, "voice_id": vid}], "model_id": model, "seed": seed,
                "settings": {"stability": 0.5}}
    else:
        url = f"{BASE}/text-to-speech/{vid}/with-timestamps"
        body = {"text": text, "model_id": model, "seed": seed,
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0}}
        if previous_text:
            body["previous_text"] = previous_text
        if next_text:
            body["next_text"] = next_text
    for attempt in range(5):
        try:
            r = requests.post(url, headers=headers, json=body, timeout=180)
        except requests.RequestException:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
            continue
        if r.status_code in (429, 500, 502, 503, 504) and attempt < 4:
            time.sleep(2 ** attempt)
            continue
        if r.status_code >= 300:
            raise SystemExit(f"ElevenLabs refused the request ({r.status_code}): {r.text[:400]}")
        data = r.json()
        al = data.get("alignment") or data.get("normalized_alignment") or {}
        words = words_from_alignment(al.get("characters", []), al.get("character_start_times_seconds", []),
                                     al.get("character_end_times_seconds", []))
        return base64.b64decode(data["audio_base64"]), words, model
    raise RuntimeError("unreachable")
