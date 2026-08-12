#!/usr/bin/env python3
"""Build separate, deterministic Uthmani and Nastaleeq Quran EPUB 3 files."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "dist"
QURAN_DATA = ROOT / "docs" / "data" / "quran.json"
RUKU_DATA = ROOT / "docs" / "data" / "rukus.json"
CSS_SOURCE = ROOT / "epub" / "styles" / "quran.css"
INTRODUCTION_SOURCE = ROOT / "epub" / "templates" / "introduction.xhtml"
ZIP_TIME = (2026, 1, 1, 0, 0, 0)


@dataclass(frozen=True)
class Edition:
    slug: str
    title: str
    script_path: Path
    font_path: Path
    font_sha256: str


EDITIONS = {
    "uthmani": Edition(
        slug="uthmani",
        title="The Noble Quran — QPC Hafs Uthmani Edition",
        script_path=ROOT / "docs" / "data" / "uthmani.json",
        font_path=ROOT / "docs" / "fonts" / "UthmanicHafs_V22.ttf",
        font_sha256="aa68bffce289b4c0ebac68e90502eb69e42356abcd1603cb2b8e99c2c723f145",
    ),
    "nastaleeq": Edition(
        slug="nastaleeq",
        title="The Noble Quran — Indo-Pak Nastaleeq Edition",
        script_path=ROOT / "docs" / "data" / "nastaleeq.json",
        font_path=ROOT / "docs" / "fonts" / "KFGQPCNastaleeq-Regular.ttf",
        font_sha256="de174e33ae14cb581097940de298c8bb9cfa60f7a34d7d0ab0ba2bd5126f912c",
    ),
}


def xml(value: object) -> str:
    return html.escape(str(value), quote=True)


def arabic_surah_name(name: str) -> str:
    return re.sub(r"^سورة\s+", "", name)


def load_sources(edition: Edition) -> tuple[dict, dict[str, str], dict]:
    quran = json.loads(QURAN_DATA.read_text(encoding="utf-8"))
    script = json.loads(edition.script_path.read_text(encoding="utf-8"))
    rukus = json.loads(RUKU_DATA.read_text(encoding="utf-8"))
    verse_keys = {
        f"{ayah[0]}:{ayah[1]}"
        for page in quran["pages"]
        for ayah in page["ayahs"]
    }
    if len(verse_keys) != 6236 or set(script) != verse_keys:
        raise ValueError(f"{edition.slug} script does not match all 6,236 ayahs")
    digest = hashlib.sha256(edition.font_path.read_bytes()).hexdigest()
    if digest != edition.font_sha256:
        raise ValueError(f"Unexpected {edition.slug} font checksum: {digest}")
    if rukus.get("ruku_count") != 558:
        raise ValueError("Expected 558 Ruku boundaries")
    return quran, script, rukus


def boundary_maps(quran: dict, ruku_data: dict) -> tuple[dict, dict, dict, dict]:
    pages: dict[str, int] = {}
    juzs: dict[str, int] = {}
    rubs: dict[str, int] = {}
    previous_juz = previous_rub = None
    for page in quran["pages"]:
        first = page["ayahs"][0]
        pages[f"{first[0]}:{first[1]}"] = page["number"]
        for surah, ayah, _text, juz, rub in page["ayahs"]:
            key = f"{surah}:{ayah}"
            if juz != previous_juz:
                juzs[key] = juz
                previous_juz = juz
            if rub != previous_rub:
                rubs[key] = rub
                previous_rub = rub
    ruku_starts = {item["start_verse_key"]: item["id"] for item in ruku_data["rukus"]}
    ruku_ends = {item["end_verse_key"]: item["id"] for item in ruku_data["rukus"]}
    return pages, juzs, ruku_starts, ruku_ends


def bismillah(script: dict[str, str]) -> str:
    value = script["1:1"]
    result = re.sub(r"[\s\u00a0]*١\s*$", "", value)
    if result == value:
        raise ValueError("Could not derive Bismillah from 1:1")
    return result


def xhtml_document(title: str, body: str, *, language: str = "ar", direction: str = "rtl") -> str:
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{language}" xml:lang="{language}" dir="{direction}">
<head><meta charset="utf-8"/><title>{xml(title)}</title><link rel="stylesheet" href="../styles/quran.css"/></head>
<body>{body}</body>
</html>
'''


def render_surahs(quran: dict, script: dict[str, str], ruku_data: dict, text_dir: Path) -> dict:
    pages, juz_starts, ruku_starts, ruku_ends = boundary_maps(quran, ruku_data)
    ayah_metadata = {
        f"{ayah[0]}:{ayah[1]}": ayah
        for page in quran["pages"]
        for ayah in page["ayahs"]
    }
    surah_links = []
    juz_links: dict[int, str] = {}
    ruku_links: dict[int, str] = {}
    page_links: dict[int, str] = {}
    basmala = bismillah(script)

    for surah in quran["surahs"]:
        surah_id = surah["id"]
        filename = f"surah-{surah_id:03d}.xhtml"
        name = arabic_surah_name(surah["nameAr"])
        parts = [f'<h1 class="surah-name" id="surah-{surah_id}">سورة {xml(name)}</h1>']
        if surah_id not in (1, 9):
            parts.append(f'<p class="bismillah">{xml(basmala)}</p>')
        parts.append('<p class="ayahs">')
        ayah_number = 1
        while (key := f"{surah_id}:{ayah_number}") in script:
            metadata = ayah_metadata[key]
            anchor = f"ayah-{surah_id}-{ayah_number}"
            if key in pages:
                page = pages[key]
                parts.append(
                    f'<span id="page-{page}" class="pagebreak" epub:type="pagebreak" title="{page}"></span>'
                )
                page_links[page] = f"text/{filename}#page-{page}"
            if key in juz_starts:
                juz = juz_starts[key]
                parts.append(f'<span id="juz-{juz}" class="division">الجزء {juz}</span> ')
                juz_links[juz] = f"text/{filename}#juz-{juz}"
            if key in ruku_starts:
                ruku = ruku_starts[key]
                parts.append(f'<span id="ruku-{ruku}" class="division"></span>')
                ruku_links[ruku] = f"text/{filename}#ruku-{ruku}"
            parts.append(f'<span id="{anchor}" class="ayah">{xml(script[key])}</span> ')
            if key in ruku_ends:
                ruku = ruku_ends[key]
                parts.append(f'<span class="ruku-end" title="End of Ruku {ruku}">ع</span> ')
            ayah_number += 1
        parts.append("</p>")
        (text_dir / filename).write_text(
            xhtml_document(f"Surah {surah_id}: {name}", "".join(parts)),
            encoding="utf-8",
            newline="\n",
        )
        surah_links.append((surah_id, name, f"text/{filename}#surah-{surah_id}"))

    if set(juz_links) != set(range(1, 31)):
        raise ValueError("Juz navigation is incomplete")
    if set(ruku_links) != set(range(1, 559)):
        raise ValueError("Ruku navigation is incomplete")
    if set(page_links) != set(range(1, 605)):
        raise ValueError("Traditional page navigation is incomplete")
    return {"surahs": surah_links, "juzs": juz_links, "rukus": ruku_links, "pages": page_links}


def render_navigation(links: dict, output: Path) -> None:
    surahs = "".join(
        f'<li><a href="{xml(href)}">{number}. سورة {xml(name)}</a></li>'
        for number, name, href in links["surahs"]
    )
    juzs = "".join(
        f'<li><a href="{xml(links["juzs"][number])}">Juz {number}</a></li>'
        for number in range(1, 31)
    )
    rukus = "".join(
        f'<li><a href="{xml(links["rukus"][number])}">Ruku {number}</a></li>'
        for number in range(1, 559)
    )
    pages = "".join(
        f'<li><a href="{xml(links["pages"][number])}">{number}</a></li>'
        for number in range(1, 605)
    )
    body = f'''<nav epub:type="toc" id="toc"><h1>Contents</h1>
<ol><li><a href="text/introduction.xhtml">About this edition</a></li>{surahs}</ol></nav>
<nav epub:type="landmarks" hidden="hidden"><ol>
<li><a epub:type="cover" href="text/cover.xhtml">Cover</a></li>
<li><a epub:type="frontmatter" href="text/introduction.xhtml">About</a></li>
<li><a epub:type="bodymatter" href="text/surah-001.xhtml">Quran</a></li>
</ol></nav>
<nav epub:type="lot" id="juz-list"><h2>Juz / Para</h2><ol>{juzs}</ol></nav>
<nav epub:type="lot" id="ruku-list"><h2>Ruku</h2><ol>{rukus}</ol></nav>
<nav epub:type="page-list" id="page-list"><h2>Traditional Mushaf pages</h2><ol>{pages}</ol></nav>'''
    output.write_text(
        xhtml_document("Contents", body, language="en", direction="ltr").replace(
            'href="../styles/quran.css"', 'href="styles/quran.css"'
        ),
        encoding="utf-8",
        newline="\n",
    )


def render_cover(edition: Edition, epub_dir: Path) -> None:
    cover_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="2560" viewBox="0 0 1600 2560">
<rect width="1600" height="2560" fill="#173d31"/><rect x="90" y="90" width="1420" height="2380" rx="30" fill="none" stroke="#d8c78d" stroke-width="8"/>
<text x="800" y="1030" text-anchor="middle" fill="#fffdf6" font-family="serif" font-size="190" direction="rtl">القرآن الكريم</text>
<text x="800" y="1320" text-anchor="middle" fill="#d8c78d" font-family="serif" font-size="74">{xml(edition.title)}</text>
</svg>'''
    (epub_dir / "images" / "cover.svg").write_text(cover_svg, encoding="utf-8", newline="\n")
    cover_body = '<section epub:type="cover"><img src="../images/cover.svg" alt="Book cover" style="max-width:100%;height:auto"/></section>'
    (epub_dir / "text" / "cover.xhtml").write_text(
        xhtml_document("Cover", cover_body, language="en", direction="ltr"),
        encoding="utf-8",
        newline="\n",
    )


def render_package(edition: Edition, quran: dict, epub_dir: Path) -> None:
    manifests = [
        '<item id="nav" href="navigation.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="css" href="styles/quran.css" media-type="text/css"/>',
        '<item id="font" href="fonts/quran.ttf" media-type="font/ttf"/>',
        '<item id="cover-image" href="images/cover.svg" media-type="image/svg+xml" properties="cover-image"/>',
        '<item id="cover" href="text/cover.xhtml" media-type="application/xhtml+xml"/>',
        '<item id="introduction" href="text/introduction.xhtml" media-type="application/xhtml+xml"/>',
    ]
    spine = ['<itemref idref="cover" linear="no"/>', '<itemref idref="introduction"/>']
    for surah in quran["surahs"]:
        item_id = f'surah-{surah["id"]:03d}'
        manifests.append(
            f'<item id="{item_id}" href="text/{item_id}.xhtml" media-type="application/xhtml+xml"/>'
        )
        spine.append(f'<itemref idref="{item_id}"/>')
    identifier = f"urn:sha256:{hashlib.sha256((edition.title + edition.font_sha256).encode()).hexdigest()}"
    modified = os.environ.get("EPUB_MODIFIED", "2026-08-12T00:00:00Z")
    package = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="ar" dir="rtl" prefix="rendition: http://www.idpf.org/vocab/rendition/#">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="book-id">{identifier}</dc:identifier>
<dc:title>{xml(edition.title)}</dc:title><dc:language>ar</dc:language>
<dc:creator>The Quran</dc:creator><dc:publisher>quran-database contributors</dc:publisher>
<dc:description>Reflowable Arabic Quran with Surah, Juz, Ruku, and traditional Mushaf-page navigation.</dc:description>
<meta property="dcterms:modified">{xml(modified)}</meta>
<meta property="rendition:layout">reflowable</meta><meta property="rendition:orientation">auto</meta><meta property="rendition:spread">auto</meta>
</metadata><manifest>{''.join(manifests)}</manifest>
<spine page-progression-direction="rtl">{''.join(spine)}</spine></package>'''
    (epub_dir / "package.opf").write_text(package, encoding="utf-8", newline="\n")


def write_zip(source: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w") as archive:
        mimetype_info = zipfile.ZipInfo("mimetype", ZIP_TIME)
        mimetype_info.compress_type = zipfile.ZIP_STORED
        archive.writestr(mimetype_info, "application/epub+zip")
        for path in sorted(source.rglob("*")):
            if not path.is_file() or path.name == "mimetype":
                continue
            relative = path.relative_to(source).as_posix()
            info = zipfile.ZipInfo(relative, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())


def build_edition(edition: Edition, output_dir: Path) -> Path:
    quran, script, rukus = load_sources(edition)
    with tempfile.TemporaryDirectory(prefix=f"quran-{edition.slug}-") as temporary:
        root = Path(temporary)
        epub_dir = root / "EPUB"
        for directory in ("META-INF", "EPUB/text", "EPUB/styles", "EPUB/fonts", "EPUB/images"):
            (root / directory).mkdir(parents=True, exist_ok=True)
        (root / "mimetype").write_text("application/epub+zip", encoding="ascii")
        (root / "META-INF" / "container.xml").write_text(
            '<?xml version="1.0" encoding="utf-8"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
            encoding="utf-8",
            newline="\n",
        )
        shutil.copyfile(CSS_SOURCE, epub_dir / "styles" / "quran.css")
        shutil.copyfile(INTRODUCTION_SOURCE, epub_dir / "text" / "introduction.xhtml")
        shutil.copyfile(edition.font_path, epub_dir / "fonts" / "quran.ttf")
        render_cover(edition, epub_dir)
        links = render_surahs(quran, script, rukus, epub_dir / "text")
        render_navigation(links, epub_dir / "navigation.xhtml")
        render_package(edition, quran, epub_dir)
        output = output_dir / f"quran-{edition.slug}.epub"
        write_zip(root, output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition", choices=["all", *EDITIONS], default="all")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()
    selected = EDITIONS.values() if arguments.edition == "all" else [EDITIONS[arguments.edition]]
    for edition in selected:
        output = build_edition(edition, arguments.output_dir)
        digest = hashlib.sha256(output.read_bytes()).hexdigest()
        print(f"Built {output} ({output.stat().st_size:,} bytes, SHA-256 {digest})")


if __name__ == "__main__":
    main()
