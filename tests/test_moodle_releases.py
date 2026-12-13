import unittest
from datetime import date

from backend.services.moodle_releases import normalize_moodle_releases

class MoodleReleasesTests(unittest.TestCase):
    def test_selects_latest_formal_45_release(self):
        html = "Moodle 4.5.16 Moodle 4.5.17+ Moodle 4.5.17"
        result = normalize_moodle_releases(html, date(2026, 12, 13))
        self.assertEqual("4.5.17", result["releases"][0]["version"])

    def test_rejects_page_without_45_release(self):
        with self.assertRaises(ValueError):
            normalize_moodle_releases("Moodle 5.3.2", date(2026, 12, 13))
