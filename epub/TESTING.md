# EPUB and Kindle test checklist

Record the application version, operating system, edition, and result for every
manual test. Do not publish a failed or partially checked build.

## Automated checks

- [ ] Generator completes for both editions.
- [ ] Internal validator passes both editions.
- [ ] EPUBCheck reports zero errors for both editions.
- [ ] Automated unit tests pass.
- [ ] SHA-256 checksums are recorded for both release files.

## Thorium Reader

- [ ] Cover and title metadata display correctly.
- [ ] Reading direction is right-to-left.
- [ ] Every Surah table-of-contents link works.
- [ ] Juz, Ruku, and traditional page boundaries remain present in validation.
- [ ] Arabic search works.
- [ ] Small, medium, and large text sizes reflow without overlap.
- [ ] Light and dark themes remain legible.
- [ ] The embedded font is visibly used.
- [ ] No tofu, dotted circles, black circles, or replacement characters appear.

## Kindle Previewer

The release gate was exercised with Kindle Previewer 3.106.0 on Windows using
`-convert -qualitychecks`. Both editions must produce KPF output with Enhanced
Typesetting supported, zero conversion errors, and zero quality issues.

- [ ] Conversion completes without errors.
- [ ] Enhanced Typesetting is reported as supported.
- [ ] E-reader, phone, and tablet profiles render correctly.
- [ ] Portrait and landscape orientations render correctly.
- [ ] Smallest and largest font settings remain readable.
- [ ] Kindle table of contents works.
- [ ] Auto-Advance traverses the complete book.

## Required visual passages

- [ ] Surah 1 in full.
- [ ] 2:1 and its preceding Bismillah.
- [ ] 2:8–13 (previous missing-glyph regression area).
- [ ] 2:255.
- [ ] 2:282 (longest ayah).
- [ ] Start of Surah 9 (no added Bismillah).
- [ ] Every disconnected-letter opening represented by a sample.
- [ ] A Sajdah ayah.
- [ ] A Ruku boundary and a traditional page boundary.
- [ ] A source page containing two Surahs.
- [ ] Surahs 108–114.
- [ ] 114:6 and the end of the book.

## Human review

- [ ] Two Arabic/Quran readers inspect representative passages.
- [ ] Any discrepancy is checked against the source JSON before changing code.
- [ ] Font and text redistribution terms are confirmed before public release.
