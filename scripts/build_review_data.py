#!/usr/bin/env python3
"""Build the browser-based review index for every ayah."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

try:
    from scripts.verify_quran_text import (
        comparison_tokens,
        repository_verses,
        tanzil_verses,
    )
except ModuleNotFoundError:  # Direct execution adds scripts/ to sys.path.
    from verify_quran_text import comparison_tokens, repository_verses, tanzil_verses


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_DATA = ROOT / "docs" / "data" / "quran.json"
UTHMANI_DATA = ROOT / "docs" / "data" / "uthmani.json"
NASTALEEQ_DATA = ROOT / "docs" / "data" / "nastaleeq.json"
DEFAULT_OUTPUT = ROOT / "docs" / "review" / "comparison.json"
EXPECTED_AYAH_COUNT = 6236


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def category(repository: str, reference: str) -> str:
    if repository == reference:
        return "exact"
    repository_tokens = comparison_tokens(repository)
    reference_tokens = comparison_tokens(reference)
    if repository_tokens == reference_tokens:
        return "presentation"
    if "".join(repository_tokens) == "".join(reference_tokens):
        return "spacing"
    return "orthographic"


def build_payload(reference_path: Path) -> dict:
    repository = repository_verses(REPOSITORY_DATA)
    reference = tanzil_verses(reference_path)
    uthmani = json.loads(UTHMANI_DATA.read_text(encoding="utf-8"))
    nastaleeq = json.loads(NASTALEEQ_DATA.read_text(encoding="utf-8"))

    expected_keys = set(repository)
    if len(expected_keys) != EXPECTED_AYAH_COUNT:
        raise ValueError(f"Expected 6,236 repository ayahs, found {len(expected_keys)}")
    if set(reference) != expected_keys:
        raise ValueError("Tanzil reference ayah keys do not match the repository")

    edition_keys = {f"{surah}:{ayah}" for surah, ayah in expected_keys}
    if set(uthmani) != edition_keys or set(nastaleeq) != edition_keys:
        raise ValueError("Font-matched edition keys do not cover every ayah")

    counts: Counter[str] = Counter()
    ayahs = []
    for surah, ayah in sorted(expected_keys):
        result = category(repository[(surah, ayah)], reference[(surah, ayah)])
        counts[result] += 1
        ayahs.append([surah, ayah, result, reference[(surah, ayah)]])

    return {
        "schema_version": 2,
        "reference": "Tanzil Quran Text, Uthmani 1.1, sequential tanween enabled",
        "reference_url": "https://tanzil.net/docs/uthmani",
        "license_url": "https://tanzil.net/docs/Text_License",
        "sources": {
            "repository": {
                "path": "../data/quran.json",
                "sha256": digest(REPOSITORY_DATA),
            },
            "uthmani": {
                "path": "../data/uthmani.json",
                "sha256": digest(UTHMANI_DATA),
            },
            "nastaleeq": {
                "path": "../data/nastaleeq.json",
                "sha256": digest(NASTALEEQ_DATA),
            },
            "reference": {
                "sha256": digest(reference_path),
            },
        },
        "counts": {
            "all": len(ayahs),
            "exact": counts["exact"],
            "presentation": counts["presentation"],
            "spacing": counts["spacing"],
            "orthographic": counts["orthographic"],
            "differences": len(ayahs) - counts["exact"],
        },
        "ayahs": ayahs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()

    payload = build_payload(arguments.reference)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        f"Wrote {payload['counts']['all']} ayahs "
        f"({payload['counts']['differences']} differences) to {arguments.output}"
    )


if __name__ == "__main__":
    main()
