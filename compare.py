"""Compare Arabic texts word-by-word and list substitution / omission errors."""

from __future__ import annotations

import difflib
import re
import unicodedata
from typing import Literal, TypedDict

# Arabic signs, harakat, Quranic annotation marks, extended Arabic marks; tatweela (kashida)
_ARABIC_MARKS_AND_TATWEELA = re.compile(
    "[\u0610-\u061a\u0640\u064b-\u065f\u0670\u06d6-\u06ed\u08f0-\u08ff]"
)


class WordMistake(TypedDict):
    """A single difference: transcription vs reference token."""

    wrong: str | None
    correct: str | None
    kind: Literal["substitution", "missing", "extra"]


def normalize_arabic_for_compare(
    text: str,
    *,
    normalize_nfkc: bool = False,
    strip_diacritics: bool = False,
) -> str:
    """
    Optional preprocessing before token comparison.

    - ``normalize_nfkc``: apply Unicode NFKC normalization (compatibility decomposition + composition).
    - ``strip_diacritics``: remove Arabic diacritics / tashkeel, Quranic annotation marks,
      extended Arabic diacritical marks, and tatweela (U+0640 kashida).
    """
    if normalize_nfkc:
        text = unicodedata.normalize("NFKC", text)
    if strip_diacritics:
        text = _ARABIC_MARKS_AND_TATWEELA.sub("", text)
    return text


def tokenize_arabic_words(
    text: str,
    *,
    normalize_nfkc: bool = False,
    strip_diacritics: bool = False,
) -> list[str]:
    """Split on whitespace after optional NFKC / diacritic stripping."""
    text = normalize_arabic_for_compare(
        text,
        normalize_nfkc=normalize_nfkc,
        strip_diacritics=strip_diacritics,
    )
    if not text or not text.strip():
        return []
    return text.split()


def compare_arabic_word_by_word(
    hypothesis: str,
    reference: str,
    *,
    use_sequence_diff: bool = True,
    normalize_nfkc: bool = False,
    strip_diacritics: bool = False,
) -> list[WordMistake]:
    """
    Compare two Arabic strings token-by-token and return mistakes.

    Each entry has ``wrong`` (token from ``hypothesis``), ``correct`` (token
    from ``reference``), and ``kind``:

    - ``kind="missing"``: reference expects a word that hypothesis omitted
      (``wrong`` is ``None``, ``correct`` is the expected token).
    - ``kind="extra"``: hypothesis has a word not aligned to reference
      (``wrong`` is the spoken token, ``correct`` is ``None``).
    - ``kind="substitution"``: both sides have a token at this alignment but
      they differ.

    Tokenization uses ``str.split()`` (words separated by whitespace).

    With ``use_sequence_diff=True`` (default), alignment follows
    ``difflib.SequenceMatcher`` so insertions/deletions do not falsely shift
    all following words. With ``False``, positions are zipped only until the
    shorter sequence ends; remaining tokens are emitted as inserts or deletes.

    ``normalize_nfkc`` and ``strip_diacritics`` are applied to both strings
    before splitting (see ``normalize_arabic_for_compare``).
    """
    hyp = tokenize_arabic_words(
        hypothesis,
        normalize_nfkc=normalize_nfkc,
        strip_diacritics=strip_diacritics,
    )
    ref = tokenize_arabic_words(
        reference,
        normalize_nfkc=normalize_nfkc,
        strip_diacritics=strip_diacritics,
    )

    if not use_sequence_diff:
        return _compare_positional_zip(hyp, ref)

    mistakes: list[WordMistake] = []
    matcher = difflib.SequenceMatcher(a=hyp, b=ref, autojunk=False)

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag == "delete":
            for i in range(i1, i2):
                mistakes.append({"wrong": hyp[i], "correct": None, "kind": "extra"})
        elif tag == "insert":
            for j in range(j1, j2):
                mistakes.append({"wrong": None, "correct": ref[j], "kind": "missing"})
        elif tag == "replace":
            h_seg = hyp[i1:i2]
            r_seg = ref[j1:j2]
            for k in range(max(len(h_seg), len(r_seg))):
                w_h = h_seg[k] if k < len(h_seg) else None
                w_r = r_seg[k] if k < len(r_seg) else None
                if w_h == w_r:
                    continue
                if w_h is None:
                    mistakes.append({"wrong": w_h, "correct": w_r, "kind": "missing"})
                elif w_r is None:
                    mistakes.append({"wrong": w_h, "correct": w_r, "kind": "extra"})
                else:
                    mistakes.append({"wrong": w_h, "correct": w_r, "kind": "substitution"})

    return mistakes


def _compare_positional_zip(hyp: list[str], ref: list[str]) -> list[WordMistake]:
    mistakes: list[WordMistake] = []
    n = min(len(hyp), len(ref))
    for i in range(n):
        if hyp[i] != ref[i]:
            mistakes.append({"wrong": hyp[i], "correct": ref[i], "kind": "substitution"})
    for i in range(n, len(hyp)):
        mistakes.append({"wrong": hyp[i], "correct": None, "kind": "extra"})
    for j in range(n, len(ref)):
        mistakes.append({"wrong": None, "correct": ref[j], "kind": "missing"})
    return mistakes
