# Quran ayah review

The browser review workspace covers all 6,236 ayahs and loads the same Uthmani
and Indo-Pak Nastaleeq sources used by the web reader. It compares the
repository Quran text with a checksum-pinned Tanzil Uthmani 1.1 export.

## Generate the comparison index

```sh
python3 scripts/download_tanzil_reference.py output/tanzil-uthmani-1.1.txt
python3 scripts/build_review_data.py output/tanzil-uthmani-1.1.txt
```

The generated `comparison.json` contains the pinned reference text, comparison
category, and source fingerprints. The repository and font-matched edition
texts are loaded from `docs/data/` instead of being duplicated in the review
file.

## Run locally

```sh
python3 -m http.server 8081 --directory docs
```

Open <http://localhost:8081/review/>.

Decisions always remain in browser local storage as a backup. In a compatible
Chromium browser, select **Connect audit file** and choose a JSON file; every
subsequent saved decision also rewrites that file. The browser requires this
explicit permission and the file must be reconnected after reloading the page.
Use **Export audit JSON** as the fallback in other browsers. To resume from a
previous file, import it first and then connect that same file for autosave.

An audit can be imported later only when all source fingerprints match. A
review decision never changes source Quran text automatically.

## Review model

- `exact`: repository and Tanzil strings are byte-for-byte equal.
- `presentation`: normalized comparison words agree after removing presentation
  marks and alternate Unicode carriers.
- `spacing`: normalized letters agree after removing word boundaries.
- `orthographic`: normalized comparison words still differ and require careful
  review.

Presentation filters further group alternate hamza encoding, the `۞` rubʿ
al-hizb marker, alternate small-yeh encoding, and the single tatweel-carrier
case. These filters intentionally overlap; an ayah is still stored and counted
as one review decision.

Each ayah receives a separate visual result and text decision. Correction
candidates and scholar-review decisions require a note. The exported audit is
review evidence for a later text release, not permission to modify Quran text.

## Reference and license

Reference: Tanzil Quran Text Uthmani 1.1 with pause marks, sajdah signs, and
sequential tanween enabled. The downloaded source is pinned by SHA-256 in
`scripts/download_tanzil_reference.py`.

Tanzil Quran Text copyright (C) 2007-2021 Tanzil Project, distributed under
Creative Commons Attribution 3.0. Verbatim text must not be changed, Tanzil
must be attributed, and applications should link to Tanzil so users can track
updates. See the [Tanzil text license](https://tanzil.net/docs/Text_License),
[verification method](https://tanzil.net/docs/tanzil_project), and
[Uthmani description](https://tanzil.net/docs/uthmani).
