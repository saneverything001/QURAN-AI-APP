"""FastAPI app for Arabic audio transcription and Quran verse comparison."""

from __future__ import annotations

import json
import os
import tempfile
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from compare import WordMistake, compare_arabic_word_by_word
from speech import transcribe_audio
from tts import arabic_text_to_audio_path

app = FastAPI(title="Quran AI Transcription API")

_ROOT = Path(__file__).resolve().parent
_QURAN_PATH = _ROOT / "quran.json"
_STATIC_DIR = _ROOT / "static"


@lru_cache(maxsize=1)
def _load_quran() -> dict[str, str]:
    if not _QURAN_PATH.is_file():
        raise FileNotFoundError(f"Quran data not found: {_QURAN_PATH}")
    return json.loads(_QURAN_PATH.read_text(encoding="utf-8"))


def _unlink_if_exists(path: str) -> None:
    if os.path.exists(path):
        os.unlink(path)


@app.get("/respond")
async def respond_endpoint(
    surah: int = Query(..., ge=1, le=114),
    ayah: int = Query(..., ge=1),
) -> FileResponse:
    """Return the correct ayah text from ``quran.json`` as synthesized Arabic speech (MP3)."""
    try:
        quran = _load_quran()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    verse_key = f"{surah}:{ayah}"
    reference = quran.get(verse_key)
    if reference is None:
        raise HTTPException(
            status_code=404,
            detail=f"No verse found for surah={surah}, ayah={ayah} (key {verse_key!r})",
        )

    try:
        audio_path = arabic_text_to_audio_path(reference)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Speech synthesis failed: {exc}") from exc

    return FileResponse(
        audio_path,
        media_type="audio/mpeg",
        filename=f"ayah_{surah}_{ayah}.mp3",
        background=BackgroundTask(_unlink_if_exists, audio_path),
    )


@app.post("/transcribe")
async def transcribe_endpoint(
    file: UploadFile = File(...),
    surah: int = Form(..., ge=1, le=114),
    ayah: int = Form(..., ge=1),
) -> dict[str, str | int | list[WordMistake]]:
    suffix = Path(file.filename or "upload.wav").suffix or ".wav"
    temp_path: str | None = None

    try:
        quran = _load_quran()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    verse_key = f"{surah}:{ayah}"
    reference = quran.get(verse_key)
    if reference is None:
        raise HTTPException(
            status_code=404,
            detail=f"No verse found for surah={surah}, ayah={ayah} (key {verse_key!r})",
        )

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            temp_path = tmp.name

        transcription = transcribe_audio(temp_path)
        mistakes: list[WordMistake] = compare_arabic_word_by_word(
            transcription,
            reference,
            normalize_nfkc=True,
            strip_diacritics=True,
        )

        return {
            "surah": surah,
            "ayah": ayah,
            "verse_key": verse_key,
            "reference": reference,
            "transcription": transcription,
            "mistakes": mistakes,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {exc}") from exc
    finally:
        await file.close()
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


if _STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(_STATIC_DIR), html=True), name="static")
