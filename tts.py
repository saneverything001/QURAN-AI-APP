"""Text-to-speech helpers using Google Text-to-Speech (gTTS)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from gtts import gTTS


def arabic_text_to_audio_path(
    text: str,
    *,
    slow: bool = False,
    suffix: str = ".mp3",
) -> str:
    """
    Convert Arabic text to speech with gTTS, write an MP3 to a new temp file,
    and return that file path.

    The caller should delete the file when finished (``os.unlink``), or rely
    on OS temp cleanup.

    Args:
        text: Arabic string to synthesize.
        slow: If True, speak more slowly (gTTS ``slow`` flag).
        suffix: File suffix (default ``.mp3`` for gTTS output).

    Returns:
        Absolute path to the written audio file.
    """
    stripped = text.strip()
    if not stripped:
        raise ValueError("text must be non-empty after stripping whitespace")

    fd, raw_path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    path = Path(raw_path)
    try:
        tts = gTTS(text=stripped, lang="ar", slow=slow)
        tts.save(str(path))
    except Exception:
        path.unlink(missing_ok=True)
        raise

    return str(path.resolve())
