import json
import unittest
from pathlib import Path

from scripts.build_review_data import category


ROOT = Path(__file__).resolve().parents[1]
COMPARISON = ROOT / "docs" / "review" / "comparison.json"


class ReviewWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(COMPARISON.read_text(encoding="utf-8"))

    def test_comparison_covers_every_ayah_once(self):
        ayahs = self.payload["ayahs"]
        keys = [(ayah[0], ayah[1]) for ayah in ayahs]
        self.assertEqual(len(ayahs), 6236)
        self.assertEqual(len(set(keys)), 6236)
        self.assertEqual(keys[0], (1, 1))
        self.assertEqual(keys[-1], (114, 6))

    def test_locked_comparison_counts(self):
        counts = self.payload["counts"]
        self.assertEqual(self.payload["schema_version"], 2)
        self.assertEqual(counts["all"], 6236)
        self.assertEqual(counts["exact"], 5740)
        self.assertEqual(counts["presentation"], 491)
        self.assertEqual(counts["spacing"], 3)
        self.assertEqual(counts["orthographic"], 2)
        self.assertEqual(counts["differences"], 496)
        self.assertEqual(
            counts["all"],
            sum(counts[name] for name in ("exact", "presentation", "spacing", "orthographic")),
        )

    def test_sources_are_fingerprinted(self):
        sources = self.payload["sources"]
        self.assertEqual(set(sources), {"repository", "uthmani", "nastaleeq", "reference"})
        for source in sources.values():
            self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")

    def test_presentation_issue_counts_and_overlap(self):
        repository_payload = json.loads(
            (ROOT / "docs" / "data" / "quran.json").read_text(encoding="utf-8")
        )
        repository = {
            f"{ayah[0]}:{ayah[1]}": ayah[2]
            for page in repository_payload["pages"]
            for ayah in page["ayahs"]
        }
        counts = {"hamza": 0, "rubu": 0, "small_yeh": 0, "tatweel_only": 0}
        covered = set()
        for surah, ayah, result, reference in self.payload["ayahs"]:
            if result != "presentation":
                continue
            key = f"{surah}:{ayah}"
            current = repository[key]
            tags = []
            if "ء" in current or "ٔ" in reference:
                counts["hamza"] += 1
                tags.append("hamza")
            if "۞" in current and "۞" not in reference:
                counts["rubu"] += 1
                tags.append("rubu")
            if "ۦ" in current or "ۧ" in reference:
                counts["small_yeh"] += 1
                tags.append("small_yeh")
            if not tags and "ـ" not in current and "ـ" in reference:
                counts["tatweel_only"] += 1
                tags.append("tatweel_only")
            if tags:
                covered.add(key)

        self.assertEqual(
            counts,
            {"hamza": 376, "rubu": 199, "small_yeh": 116, "tatweel_only": 1},
        )
        self.assertEqual(len(covered), 491)

    def test_category_model(self):
        self.assertEqual(category("كتاب", "كتاب"), "exact")
        self.assertEqual(category("مَرَضٌۭ", "مَرَضٌ"), "presentation")
        self.assertEqual(category("بعدما", "بعد ما"), "spacing")
        self.assertEqual(category("كتاب", "حساب"), "orthographic")

    def test_browser_review_contract(self):
        html = (ROOT / "docs" / "review" / "index.html").read_text(encoding="utf-8")
        javascript = (ROOT / "docs" / "review" / "review.js").read_text(encoding="utf-8")
        stylesheet = (ROOT / "docs" / "review" / "review.css").read_text(encoding="utf-8")
        self.assertIn("All 6,236 ayahs", html)
        self.assertIn("Import audit JSON", html)
        self.assertIn("Connect audit file", html)
        self.assertIn('id="quick-verify"', html)
        self.assertIn('fetchJson("comparison.json")', javascript)
        self.assertIn('fetchJson("../data/quran.json")', javascript)
        self.assertIn("sourceHashesMatch", javascript)
        self.assertIn("showSaveFilePicker", javascript)
        self.assertIn("createWritable", javascript)
        self.assertIn('rubu_marker: "rubʿ al-hizb marker"', javascript)
        self.assertIn('hamza_encoding: "alternate hamza"', javascript)
        self.assertIn('small_yeh_encoding: "alternate small yeh"', javascript)
        self.assertIn('tatweel_carrier: "tatweel carrier"', javascript)
        self.assertIn("KFGQPCNastaleeq-Regular.ttf", stylesheet)
        self.assertIn("UthmanicHafs_V22.ttf", stylesheet)


if __name__ == "__main__":
    unittest.main()
