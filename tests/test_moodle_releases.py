import unittest
from datetime import date

from backend.services.moodle_releases import PAGE_BRANCHES, normalize_moodle_releases

class MoodleReleasesTests(unittest.TestCase):
    def test_selects_latest_formal_release_per_branch(self):
        pages = dict(zip(PAGE_BRANCHES, (
            "Moodle 5.3.2+ Moodle 5.3.2",
            "Moodle 5.2.6+ Moodle 5.2.6 Moodle 5.1.10",
            "Moodle 4.5.16 Moodle 4.5.17+ Moodle 4.5.17",
            "Moodle 5.0.12 Moodle 4.4.12+ Moodle 4.4.12 Moodle 4.3.12 Moodle 4.2.11 Moodle 4.1.22",
        )))
        result = normalize_moodle_releases(pages, date(2026, 12, 13))
        self.assertEqual(["5.3.2", "5.2.6", "5.1.10", "5.0.12", "4.5.17",
                          "4.4.12", "4.3.12", "4.2.11", "4.1.22"],
                         [item["version"] for item in result["releases"]])
        self.assertEqual(list(PAGE_BRANCHES)[0], result["releases"][0]["source_url"])
        self.assertEqual("legacy", result["releases"][-1]["status"])

    def test_rejects_page_without_45_release(self):
        with self.assertRaises(ValueError):
            normalize_moodle_releases({url: "Moodle 5.3.2" for url in PAGE_BRANCHES},
                                      date(2026, 12, 13))
