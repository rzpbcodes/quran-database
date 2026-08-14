# Quran EPUB editions

This directory contains the maintained source assets and documentation for two
separate reflowable EPUB 3 editions:

- QPC Hafs Uthmani
- KFGQPC Indo-Pak Nastaleeq

The Quran text is read from the font-matched JSON files under `docs/data/`.
Generated books are written to the ignored `dist/` directory and must never be
edited by hand.

## Build

```sh
python3 scripts/build_epub.py
```

This creates:

```text
dist/quran-uthmani.epub
dist/quran-nastaleeq.epub
```

The generator is dependency-free. It produces deterministic archives when the
same source tree and `SOURCE_DATE_EPOCH` are used.

Raster PNG covers are stored under `epub/assets/`. Do not replace them with SVG
covers: Kindle Previewer 3.106.0 fails Enhanced Typesetting conversion for this
book when the cover image is SVG.

## Validation

```sh
python3 scripts/validate_epub.py dist/quran-uthmani.epub
python3 scripts/validate_epub.py dist/quran-nastaleeq.epub
python3 -m unittest discover -s tests -v
```

For standards validation, also run EPUBCheck 5.3.0:

```sh
java -jar tools/epubcheck/epubcheck.jar dist/quran-uthmani.epub
java -jar tools/epubcheck/epubcheck.jar dist/quran-nastaleeq.epub
```

Before a public release, open both books in Thorium Reader and Kindle Previewer.
The manual checklist is in `epub/TESTING.md`.

The repository text can also be compared reproducibly with the pinned official
Tanzil Uthmani 1.1 reference; see `verification/tanzil/README.md`.

## Data integrity

The generator does not normalize or rewrite Quran text. Every stored verse is
copied from its matching JSON dataset. It adds only structural EPUB markup,
navigation anchors, headings, and a derived Bismillah before the first ayah of
Surahs 2–8 and 10–114. Surahs form the Kindle table of contents; Juz, Ruku, and
traditional page positions remain embedded in the text.
