#!/usr/bin/env python3
"""Download the pinned Tanzil Uthmani 1.1 comparison reference."""

from __future__ import annotations

import argparse
import hashlib
import urllib.request
from pathlib import Path


URL = (
    "https://tanzil.net/pub/download/index.php?"
    "quranType=uthmani&outType=txt-2&marks=true&sajdah=true&stanween=true&agree=true"
)
SHA256 = "7fbe110d829095d6774613c3a44943feeb33c3f6087069ef111a0ac8ea949f1c"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    request = urllib.request.Request(URL, headers={"User-Agent": "quran-database-verifier/1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        content = response.read()
    digest = hashlib.sha256(content).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"Unexpected Tanzil reference SHA-256: {digest}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(content)
    print(f"Downloaded {args.output} ({digest})")


if __name__ == "__main__":
    main()
