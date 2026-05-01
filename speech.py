"""Transcribe Arabic audio using OpenAI Whisper."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional

import whisper


def transcribe_arabic_audio(
    audio_path: str | Path,
    model_name: str = "small",
    fp16: Optional[bool] = None,
) -> str:
    """Return Arabic transcription text from an audio file path."""
    file_path = Path(audio_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    model = whisper.load_model(model_name)
    options = {"language": "ar", "task": "transcribe"}
    if fp16 is not None:
        options["fp16"] = fp16

    result = model.transcribe(str(file_path), **options)
    return result.get("text", "").strip()


def transcribe_audio(
    audio_path: str | Path,
    model_name: str = "small",
    fp16: Optional[bool] = None,
) -> str:
    """Compatibility wrapper for API usage."""
    return transcribe_arabic_audio(audio_path=audio_path, model_name=model_name, fp16=fp16)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Transcribe Arabic audio with Whisper")
    parser.add_argument("audio_path", nargs="?", help="Path to the audio file")
    parser.add_argument(
        "--model",
        default="small",
        help="Whisper model (tiny/base/small/medium/large)",
    )
    parser.add_argument(
        "--fp16",
        action="store_true",
        help="Enable fp16 for transcription",
    )
    return parser


if __name__ == "__main__":
    parser = _build_parser()
    args = parser.parse_args()

    if not args.audio_path:
        print("No audio path provided.")
        print("Usage: python speech.py <audio_file_path> [--model small] [--fp16]")
        raise SystemExit(1)

    text = transcribe_arabic_audio(
        audio_path=args.audio_path,
        model_name=args.model,
        fp16=True if args.fp16 else None,
    )
    print("\n===== TRANSCRIPTION RESULT =====")
    print(text)
    print("================================")
    print("🏁 Script finished")