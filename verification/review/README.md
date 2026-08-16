# Local Quran text review

Generate the review data from the checksum-pinned Tanzil reference:

```sh
python3 scripts/download_tanzil_reference.py output/tanzil-uthmani-1.1.txt
python3 scripts/build_review_data.py output/tanzil-uthmani-1.1.txt
php -S localhost:8081 -t verification/review
```

Open <http://localhost:8081>. Decisions remain in browser local storage until
you select **Export audit JSON**. Keep the exported file as review evidence; do
not treat it as an automatic authorization to rewrite Quran source data.

The Tanzil text is an Uthmani reference. The Nastaleeq panel shows this
repository's separately font-matched edition for visual review; Tanzil text is
not automatically substituted into that edition.

For each ayah, record both a visual result (both fonts, one font, neither, or
uncertain) and a separate text decision. Both fields are preserved in the audit
JSON.

Reference: Tanzil Quran Text Uthmani 1.1. See the [Tanzil text license](https://tanzil.net/docs/Text_License), [verification method](https://tanzil.net/docs/tanzil_project), and [Uthmani text description](https://tanzil.net/docs/uthmani).
