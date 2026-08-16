# Quran text comparison

The repository Uthmani text is compared against the official **Tanzil Quran
Text, Uthmani 1.1** export. Tanzil describes this text as a Unicode encoding of
the Medina Mushaf and documents manual and expert verification against printed
copies.

The reference is deliberately not copied into this repository. Download and
verify the pinned file, then create the reproducible report:

```sh
python3 scripts/download_tanzil_reference.py output/tanzil-uthmani-1.1.txt
python3 scripts/verify_quran_text.py output/tanzil-uthmani-1.1.txt \
  --report verification/tanzil/report.json
```

The download uses Uthmani text with Quranic marks, sajdah marks, and sequential
tanween enabled. Its required SHA-256 is recorded in the downloader. Tanzil's
text may be copied verbatim under CC BY 3.0, but its terms prohibit changing the
text; see the [Tanzil text license](https://tanzil.net/docs/Text_License),
[verification method](https://tanzil.net/docs/tanzil_project), and
[Uthmani text description](https://tanzil.net/docs/uthmani).

The report has two deliberately separate layers:

1. Exact Unicode equality, suitable for source-version hashes.
2. Comparison-token equality after removing presentation signs whose Unicode
   representation differs between Medina-Mushaf encodings. This does not alter
   repository text and is not a substitute for exact hashes.

Any remaining differences are printed with their verse keys and normalized
tokens. They require review; the verifier never silently declares them equal.
