# Project status

Updated: 2026-08-27

## Current scope

The immediate deliverable is the GitHub Pages Quran reader and ayah review
workspace. The reader publishes the complete Quran in Uthmani and Indo-Pak
Nastaleeq display modes. The review workspace covers all 6,236 ayahs, compares
the repository text with a checksum-pinned Tanzil Uthmani 1.1 reference, and
exports reviewer decisions without changing source text.

EPUB generation remains separate until the text review is complete. The Ruku
dataset has been accepted upstream. The next upstream contribution is the
standalone database-to-web-data exporter requested by the maintainer in #13.

## Branches and publication targets

| Branch | Purpose | State |
| --- | --- | --- |
| `main` | Fork's published GitHub Pages reader | Reader published; receives the completed web review workspace |
| `feat/web-quran-review` | Complete all-ayah comparison and Pages integration | Active web release branch |
| `feat/ruku-boundaries` | Ruku-only contribution based on `upstream/main` | Complete; upstream PR #22 merged on 2026-08-22 |
| `agent/static-quran-reader` | Original reader implementation | Merged into the fork's `main`; retained for history |
| `agent/kindle-epub-editions` | EPUB experiments and original review prototype | Deferred until Quran text review is complete |

The web and EPUB branches are fork work. New upstream contributions must use
fresh, narrowly scoped branches based on `upstream/main`. The closed upstream
reader PR #13 does not need to be deleted; it is historical and was superseded
by the merged Ruku-only PR and the planned standalone exporter PR.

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
- Submitted the sourced 558-Ruku dataset as upstream PR #22. The maintainer
  merged it after adding the exporter to CI and documenting the dataset in the
  architecture guide.
- Submitted the checksum-tied web JSON exporter as upstream draft PR #23. Its
  Python and archive CI jobs pass; the Markdown job is blocked by the existing
  README banner lint failure on upstream `main`.

## Next work

1. Track upstream draft PR #23 for review and respond with focused follow-up
   commits. Mark it ready after the base branch's README banner lint failure is
   resolved; do not mix that unrelated fix into the exporter contribution.
2. Complete the 496-ayah visual audit in [issue #3][issue-3], then validate and
   publish its final report through [issue #4][issue-4]. Preserve review exports
   as evidence and do not automatically rewrite Quran text.
3. Generate reproducible per-ayah manifests for every text edition in
   [issue #5][issue-5]. Resolve correction candidates only with documented
   evidence and appropriate scholarly review.
4. Split the web reader into its own repository in [issue #6][issue-6], deploy
   and verify it through [issue #7][issue-7], then request the upstream Related
   Projects listing in [issue #8][issue-8].
5. Keep EPUB/Kindle work deferred under [issue #9][issue-9] until the audit and
   manifests are complete.

## Task tracking

GitHub Issues in `rzpbcodes/quran-database` are the authoritative backlog.
This file is a concise status snapshot and should link to issues rather than
duplicate their detailed checklists. Audit JSON is review evidence, manifests
are integrity evidence, and neither replaces the issue tracker.

[issue-3]: https://github.com/rzpbcodes/quran-database/issues/3
[issue-4]: https://github.com/rzpbcodes/quran-database/issues/4
[issue-5]: https://github.com/rzpbcodes/quran-database/issues/5
[issue-6]: https://github.com/rzpbcodes/quran-database/issues/6
[issue-7]: https://github.com/rzpbcodes/quran-database/issues/7
[issue-8]: https://github.com/rzpbcodes/quran-database/issues/8
[issue-9]: https://github.com/rzpbcodes/quran-database/issues/9
