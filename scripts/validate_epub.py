#!/usr/bin/env python3
"""Validate Quran EPUB structure, links, counts, font, and exact verse text."""

from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import sys
import zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET

try:
    from scripts.build_epub import EDITIONS, QURAN_DATA, RUKU_DATA
except ModuleNotFoundError:  # Direct execution adds scripts/ rather than repo root.
    from build_epub import EDITIONS, QURAN_DATA, RUKU_DATA


XHTML = "{http://www.w3.org/1999/xhtml}"
EPUB = "{http://www.idpf.org/2007/ops}"


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    slug = path.stem.removeprefix("quran-")
    edition = EDITIONS.get(slug)
    if not edition:
        return [f"Cannot infer edition from {path.name}"]
    quran = json.loads(QURAN_DATA.read_text(encoding="utf-8"))
    expected_script = json.loads(edition.script_path.read_text(encoding="utf-8"))
    expected_rukus = json.loads(RUKU_DATA.read_text(encoding="utf-8"))["ruku_count"]

    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as error:
        return [f"Invalid ZIP container: {error}"]
    with archive:
        infos = archive.infolist()
        names = {info.filename for info in infos}
        if not infos or infos[0].filename != "mimetype":
            errors.append("mimetype must be the first ZIP entry")
        elif infos[0].compress_type != zipfile.ZIP_STORED:
            errors.append("mimetype must be uncompressed")
        elif archive.read("mimetype") != b"application/epub+zip":
            errors.append("Incorrect mimetype content")

        required = {
            "META-INF/container.xml",
            "EPUB/package.opf",
            "EPUB/navigation.xhtml",
            "EPUB/styles/quran.css",
            "EPUB/fonts/quran.ttf",
        }
        errors.extend(f"Missing {name}" for name in sorted(required - names))
        if errors:
            return errors

        font_digest = hashlib.sha256(archive.read("EPUB/fonts/quran.ttf")).hexdigest()
        if font_digest != edition.font_sha256:
            errors.append("Embedded font checksum does not match the edition")

        documents: dict[str, ET.Element] = {}
        ids: dict[str, set[str]] = {}
        for name in sorted(item for item in names if item.endswith((".xhtml", ".opf", ".xml", ".svg"))):
            try:
                root = ET.fromstring(archive.read(name))
                documents[name] = root
                ids[name] = {node.attrib["id"] for node in root.iter() if "id" in node.attrib}
            except ET.ParseError as error:
                errors.append(f"Invalid XML in {name}: {error}")

        verse_text: dict[str, str] = {}
        page_ids: set[str] = set()
        juz_ids: set[str] = set()
        ruku_ids: set[str] = set()
        ruku_end_count = 0
        added_bismillah_count = 0
        for surah in quran["surahs"]:
            name = f'EPUB/text/surah-{surah["id"]:03d}.xhtml'
            root = documents.get(name)
            if root is None:
                errors.append(f"Missing Surah document {name}")
                continue
            if root.attrib.get("dir") != "rtl" or root.attrib.get("lang") != "ar":
                errors.append(f"{name} is not declared Arabic RTL")
            for node in root.iter(f"{XHTML}span"):
                node_id = node.attrib.get("id", "")
                classes = node.attrib.get("class", "").split()
                if "ayah" in classes:
                    pieces = node_id.split("-")
                    if len(pieces) == 3:
                        verse_text[f"{pieces[1]}:{pieces[2]}"] = "".join(node.itertext())
                if node_id.startswith("page-"):
                    page_ids.add(node_id)
                if node_id.startswith("juz-"):
                    juz_ids.add(node_id)
                if node_id.startswith("ruku-"):
                    ruku_ids.add(node_id)
                if "ruku-end" in classes:
                    ruku_end_count += 1
            added_bismillah_count += sum(
                1
                for node in root.iter(f"{XHTML}p")
                if "bismillah" in node.attrib.get("class", "").split()
            )

        if verse_text != expected_script:
            missing = set(expected_script) - set(verse_text)
            changed = {key for key in expected_script.keys() & verse_text.keys() if expected_script[key] != verse_text[key]}
            errors.append(f"Verse text mismatch: {len(missing)} missing, {len(changed)} changed")
        if page_ids != {f"page-{number}" for number in range(1, 605)}:
            errors.append(f"Expected 604 page anchors, found {len(page_ids)}")
        if juz_ids != {f"juz-{number}" for number in range(1, 31)}:
            errors.append(f"Expected 30 Juz anchors, found {len(juz_ids)}")
        if ruku_ids != {f"ruku-{number}" for number in range(1, 559)}:
            errors.append(f"Expected 558 Ruku anchors, found {len(ruku_ids)}")
        if ruku_end_count != expected_rukus:
            errors.append(f"Expected {expected_rukus} Ruku ending markers, found {ruku_end_count}")
        if added_bismillah_count != 112:
            errors.append(f"Expected 112 added Bismillahs, found {added_bismillah_count}")
        forbidden = {"\ufffd": "replacement character", "\u25cc": "dotted circle"}
        for character, label in forbidden.items():
            affected = [key for key, text in verse_text.items() if character in text]
            if affected:
                errors.append(f"Found {label} in {len(affected)} verses")

        for source_name, root in documents.items():
            if not source_name.endswith(".xhtml"):
                continue
            source_dir = PurePosixPath(source_name).parent
            for node in root.iter():
                href = node.attrib.get("href") or node.attrib.get("src")
                if not href or "://" in href or href.startswith("mailto:"):
                    continue
                target, _, fragment = href.partition("#")
                target_name = str((source_dir / target).as_posix()) if target else source_name
                normalized = posixpath.normpath(target_name)
                if normalized not in names:
                    errors.append(f"Broken link in {source_name}: {href}")
                elif fragment and fragment not in ids.get(normalized, set()):
                    errors.append(f"Missing fragment in {source_name}: {href}")

        opf = documents.get("EPUB/package.opf")
        if opf is not None:
            spine = next((node for node in opf.iter() if node.tag.endswith("spine")), None)
            if spine is None or spine.attrib.get("page-progression-direction") != "rtl":
                errors.append("Package spine is not RTL")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epubs", nargs="+", type=Path)
    arguments = parser.parse_args()
    failed = False
    for epub in arguments.epubs:
        errors = validate(epub)
        if errors:
            failed = True
            print(f"FAIL {epub}")
            for error in errors:
                print(f"  - {error}")
        else:
            print(f"PASS {epub}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
