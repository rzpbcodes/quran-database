import unittest

from scripts.verify_quran_text import compare, comparison_tokens


class QuranTextVerificationTests(unittest.TestCase):
    def test_presentation_marks_do_not_change_comparison_tokens(self):
        self.assertEqual(comparison_tokens("مَرَضٌۭ"), comparison_tokens("مَرَضٌ"))
        self.assertEqual(comparison_tokens("ٱلءاخرة"), comparison_tokens("ٱلٔاخرة"))

    def test_word_boundaries_remain_visible(self):
        self.assertNotEqual(comparison_tokens("بعدما"), comparison_tokens("بعد ما"))

    def test_compare_reports_missing_and_extra_verses(self):
        report = compare({(1, 1): "أ", (1, 2): "ب"}, {(1, 1): "أ", (1, 3): "ج"})
        self.assertEqual(report["missing_from_repository"], ["1:3"])
        self.assertEqual(report["extra_in_repository"], ["1:2"])


if __name__ == "__main__":
    unittest.main()
