import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

from scripts.build_epub import EDITIONS, build_edition
from scripts.validate_epub import validate


ROOT = Path(__file__).resolve().parents[1]


class QuranEpubTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name)
        cls.books = {
            slug: build_edition(edition, cls.output)
            for slug, edition in EDITIONS.items()
        }

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_both_editions_pass_internal_validation(self):
        for book in self.books.values():
            self.assertEqual(validate(book), [], book.name)

    def test_epubs_are_deterministic(self):
        with tempfile.TemporaryDirectory() as second_directory:
            second = Path(second_directory)
            for slug, edition in EDITIONS.items():
                rebuilt = build_edition(edition, second)
                self.assertEqual(
                    hashlib.sha256(self.books[slug].read_bytes()).digest(),
                    hashlib.sha256(rebuilt.read_bytes()).digest(),
                )

    def test_epub_container_contract(self):
        for book in self.books.values():
            with ZipFile(book) as archive:
                first = archive.infolist()[0]
                self.assertEqual(first.filename, "mimetype")
                self.assertEqual(first.compress_type, ZIP_STORED)
                self.assertEqual(archive.read("mimetype"), b"application/epub+zip")
                names = set(archive.namelist())
                self.assertIn("EPUB/package.opf", names)
                self.assertIn("EPUB/navigation.xhtml", names)
                self.assertEqual(
                    len([name for name in names if "/surah-" in name]), 114
                )

    def test_editions_embed_different_verified_fonts(self):
        hashes = set()
        for book in self.books.values():
            with ZipFile(book) as archive:
                hashes.add(hashlib.sha256(archive.read("EPUB/fonts/quran.ttf")).hexdigest())
        self.assertEqual(hashes, {edition.font_sha256 for edition in EDITIONS.values()})


if __name__ == "__main__":
    unittest.main()
