#!/usr/bin/env python3
"""Fetch full Quran Arabic (Uthmani) from Quran.com API and save surah:ayah -> text JSON."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_BASE = "https://api.quran.com/api/v4/verses/by_chapter/"
PER_PAGE = 50

# Output path at repo root (same directory as this script)
OUT_PATH = Path(__file__).resolve().parent / "quran.json"


def _fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "quran-ai-app/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_full_quran() -> dict[str, str]:
    mapping: dict[str, str] = {}

    for chapter in range(1, 115):
        page = 1
        while True:
            params = urllib.parse.urlencode(
                {
                    "words": "false",
                    "fields": "text_uthmani",
                    "per_page": PER_PAGE,
                    "page": page,
                }
            )
            url = f"{API_BASE}{chapter}?{params}"

            try:
                data = _fetch_json(url)
            except urllib.error.HTTPError as e:
                raise RuntimeError(f"HTTP error for chapter {chapter} page {page}: {e}") from e

            verses = data.get("verses") or []
            for v in verses:
                key = v.get("verse_key")
                text = v.get("text_uthmani")
                if key and text is not None:
                    mapping[key] = text

            pagination = data.get("pagination") or {}
            next_page = pagination.get("next_page")
            if next_page is None:
                break
            page = int(next_page)

        print(f"Chapter {chapter}/114 ({len(mapping)} verses so far)...", flush=True)

    return mapping


def main() -> int:
    try:
        quran_map = download_full_quran()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    expected = 6236
    if len(quran_map) != expected:
        print(f"Warning: got {len(quran_map)} verses, expected {expected}", file=sys.stderr)

    def verse_sort_key(kv: tuple[str, str]) -> tuple[int, int]:
        key, _ = kv
        s, a = key.split(":", 1)
        return int(s), int(a)

    ordered = dict(sorted(quran_map.items(), key=verse_sort_key))
    OUT_PATH.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(quran_map)} entries to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
