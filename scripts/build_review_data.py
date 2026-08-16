#!/usr/bin/env python3
"""Build the local, read-only Quran difference-review dataset."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from scripts.verify_quran_text import comparison_tokens, repository_verses, tanzil_verses
except ModuleNotFoundError:  # Direct execution adds scripts/ rather than the repository root.
    from verify_quran_text import comparison_tokens, repository_verses, tanzil_verses


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "verification" / "review" / "differences.json"
    )
    args = parser.parse_args()

    repository = repository_verses(ROOT / "docs" / "data" / "quran.json")
    reference = tanzil_verses(args.reference)
    uthmani = json.loads((ROOT / "docs" / "data" / "uthmani.json").read_text(encoding="utf-8"))
    nastaleeq = json.loads((ROOT / "docs" / "data" / "nastaleeq.json").read_text(encoding="utf-8"))
    differences = []
    for verse in sorted(repository):
        if repository[verse] == reference[verse]:
            continue
        key = f"{verse[0]}:{verse[1]}"
        repo_tokens = comparison_tokens(repository[verse])
        ref_tokens = comparison_tokens(reference[verse])
        if repo_tokens == ref_tokens:
            category = "presentation"
        elif "".join(repo_tokens) == "".join(ref_tokens):
            category = "spacing"
        else:
            category = "orthographic"
        differences.append(
            {
                "verse": key,
                "surah": verse[0],
                "ayah": verse[1],
                "category": category,
                "repository": repository[verse],
                "reference": reference[verse],
                "uthmani": uthmani[key],
                "nastaleeq": nastaleeq[key],
                "repository_tokens": repo_tokens,
                "reference_tokens": ref_tokens,
            }
        )
    payload = {
        "schema_version": 1,
        "reference": "Tanzil Quran Text, Uthmani 1.1, sequential tanween enabled",
        "reference_url": "https://tanzil.net/docs/uthmani",
        "counts": {
            "all": len(differences),
            "presentation": sum(item["category"] == "presentation" for item in differences),
            "spacing": sum(item["category"] == "spacing" for item in differences),
            "orthographic": sum(item["category"] == "orthographic" for item in differences),
        },
        "differences": differences,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(differences)} differences to {args.output}")


if __name__ == "__main__":
    main()
