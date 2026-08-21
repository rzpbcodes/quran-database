#!/usr/bin/env python3
"""Compare repository Quran text verse-by-verse with a Tanzil text export."""

from __future__ import annotations

import argparse
import json
import unicodedata
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPO_TEXT = ROOT / "docs" / "data" / "quran.json"


def repository_verses(path: Path) -> dict[tuple[int, int], str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        (int(ayah[0]), int(ayah[1])): ayah[2]
        for page in data["pages"]
        for ayah in page["ayahs"]
    }


def tanzil_verses(path: Path) -> dict[tuple[int, int], str]:
    result = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        fields = line.split("|", 2)
        if len(fields) == 3 and fields[0].isdigit() and fields[1].isdigit():
            result[(int(fields[0]), int(fields[1]))] = fields[2]
    return result


def comparison_tokens(text: str) -> list[str]:
    """Remove presentation signs while retaining letters and word boundaries.

    Standalone hamza and combining hamza are omitted at this layer because the
    two Medina-Mushaf Unicode encodings represent the same Quranic hamza using
    different character models. Raw equality remains separately reported.
    """
    retained = []
    for character in unicodedata.normalize("NFD", text):
        codepoint = ord(character)
        if (
            character in {"ـ", "ء"}
            or unicodedata.category(character).startswith("M")
            or 0x06D6 <= codepoint <= 0x06ED
        ):
            continue
        if character.isspace() or unicodedata.category(character).startswith("L"):
            retained.append(character)
    return "".join(retained).split()


def compare(repo: dict, reference: dict) -> dict:
    repo_keys, reference_keys = set(repo), set(reference)
    shared = sorted(repo_keys & reference_keys)
    exact = [key for key in shared if repo[key] == reference[key]]
    token_equal = [
        key for key in shared if comparison_tokens(repo[key]) == comparison_tokens(reference[key])
    ]
    differences = []
    for key in shared:
        repo_tokens = comparison_tokens(repo[key])
        reference_tokens = comparison_tokens(reference[key])
        if repo_tokens != reference_tokens:
            differences.append(
                {
                    "verse": f"{key[0]}:{key[1]}",
                    "repository_tokens": repo_tokens,
                    "reference_tokens": reference_tokens,
                    "same_when_spaces_removed": "".join(repo_tokens) == "".join(reference_tokens),
                }
            )
    return {
        "reference": "Tanzil Quran Text, Uthmani 1.1, sequential tanween enabled",
        "repository_verse_count": len(repo),
        "reference_verse_count": len(reference),
        "missing_from_repository": [f"{s}:{a}" for s, a in sorted(reference_keys - repo_keys)],
        "extra_in_repository": [f"{s}:{a}" for s, a in sorted(repo_keys - reference_keys)],
        "exact_unicode_verses": len(exact),
        "presentation_only_differences": len(token_equal) - len(exact),
        "comparison_token_equal_verses": len(token_equal),
        "comparison_token_differences": differences,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--repository", type=Path, default=REPO_TEXT)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = compare(repository_verses(args.repository), tanzil_verses(args.reference))
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    if report["missing_from_repository"] or report["extra_in_repository"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
