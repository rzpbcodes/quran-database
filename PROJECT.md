# Project status

Updated: 2026-08-21

## Current scope

The immediate deliverable is the GitHub Pages Quran reader and ayah review
workspace. The reader publishes the complete Quran in Uthmani and Indo-Pak
Nastaleeq display modes. The review workspace covers all 6,236 ayahs, compares
the repository text with a checksum-pinned Tanzil Uthmani 1.1 reference, and
exports reviewer decisions without changing source text.

EPUB generation remains separate until the text review is complete. The
upstream contribution remains a small, independent Ruku-boundaries PR.

## Branches and publication targets

| Branch | Purpose | State |
| --- | --- | --- |
| `main` | Fork's published GitHub Pages reader | Reader published; receives the completed web review workspace |
| `feat/web-quran-review` | Complete all-ayah comparison and Pages integration | Active web release branch |
| `feat/ruku-boundaries` | Ruku-only contribution based on `upstream/main` | Pushed separately; upstream draft PR #22 |
| `agent/static-quran-reader` | Original reader implementation | Merged into the fork's `main`; retained for history |
| `agent/kindle-epub-editions` | EPUB experiments and original review prototype | Deferred until Quran text review is complete |

The web and EPUB branches are fork work. Only `feat/ruku-boundaries` is intended
for the upstream `gaitco/quran-database` repository. The closed upstream reader
PR #13 does not need to be deleted; it is historical and was superseded by the
small Ruku-only PR.

## Completed

- Built a dependency-free 604-page Quran reader with Uthmani and Indo-Pak
  Nastaleeq modes and locally hosted, checksum-documented fonts.
- Kept font-matched text editions separate from the canonical database text.
- Added sourced Ruku boundaries to the reader while maintaining the upstream
  contribution on its own clean branch.
- Compared all 6,236 repository ayahs with a pinned Tanzil reference: 5,740 are
  exact Unicode matches and 496 need human review (491 presentation, 3 spacing,
  and 2 orthographic).
- Added an all-ayah browser review workspace with filtering, Unicode inspection,
  local decisions, source-fingerprint validation, and audit import/export.
- Added overlapping presentation-issue filters and permission-based audit-file
  autosave, with browser storage retained as a safety backup.

## Next work

1. Complete and export the human review of all ayahs, prioritizing the five
   spacing or orthographic cases and then the presentation-only cases.
2. Preserve review exports as evidence; do not automatically rewrite Quran text.
3. Resolve correction candidates only with documented evidence and appropriate
   scholarly review.
4. After the text is verified, rebase or rebuild EPUB work from the approved web
   text and rerun edition-specific visual checks.
