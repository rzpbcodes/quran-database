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
        self.assertIn('id="quick-verify"', html)
        self.assertIn('fetchJson("comparison.json")', javascript)
        self.assertIn('fetchJson("../data/quran.json")', javascript)
        self.assertIn("sourceHashesMatch", javascript)
        self.assertIn("KFGQPCNastaleeq-Regular.ttf", stylesheet)
        self.assertIn("UthmanicHafs_V22.ttf", stylesheet)


if __name__ == "__main__":
    unittest.main()
