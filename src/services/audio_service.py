"""Read-aloud gTTS audio service with SHA-256 disk caching for offline playback."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src.config import AUDIO_CACHE_DIR, ensure_runtime_dirs
from src.db import register_cached_resource


def audio_cache_key(text: str, lang: str = "en") -> str:
    payload = f"{lang}:{text.strip()}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def get_cached_audio_path(text: str, lang: str = "en", cache_dir: Path | None = None) -> Path:
    root = Path(cache_dir or AUDIO_CACHE_DIR)
    key = audio_cache_key(text, lang)
    return root / f"{key}.mp3"


def get_or_create_audio(
    text: str,
    lang: str = "en",
    *,
    offline: bool = False,
    cache_dir: Path | None = None,
    db_path: Path | None = None,
) -> Path | None:
    """Return cached MP3 if present; generate via gTTS only when online. Never crashes offline."""
    ensure_runtime_dirs()
    root = Path(cache_dir or AUDIO_CACHE_DIR)
    root.mkdir(parents=True, exist_ok=True)
    target = get_cached_audio_path(text, lang, cache_dir=root)
    if target.exists() and target.stat().st_size > 0:
        return target

    if offline or not text.strip():
        return None

    try:
        from gtts import gTTS

        tts_lang = "ta" if lang == "ta" else "en"
        tts = gTTS(text=text.strip(), lang=tts_lang, slow=False)
        tts.save(str(target))
        if target.exists() and target.stat().st_size > 0:
            register_cached_resource(
                audio_cache_key(text, lang),
                "audio",
                tts_lang,
                str(target),
                db_path=db_path,
            )
            return target
    except Exception:
        # Gracefully return None when offline or gTTS endpoint unreachable
        if target.exists():
            try:
                target.unlink()
            except OSError:
                pass
        return None
    return None
