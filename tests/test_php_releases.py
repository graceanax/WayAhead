import unittest
from datetime import date

from backend.services.php_releases import normalize_php_releases

class PhpReleasesTests(unittest.TestCase):
    def test_uses_latest_published_version_per_branch(self):
        data = {
            "8.2.35": {"date": "21 Oct 2026"},
            "8.2.36": {"date": "19 Nov 2026"},
            "8.3.37": {"date": "19 Nov 2026"},
        }
        result = normalize_php_releases(data, date(2026, 12, 13), ["8.2", "8.3"])
        self.assertEqual(["8.2.36", "8.3.37"], [x["version"] for x in result["releases"]])
        self.assertEqual("https://www.php.net/releases/", result["source_url"])

    def test_excludes_branches_without_support(self):
        data = {"8.1.34": {"date": "18 Dec 2025"},
                "8.2.36": {"date": "19 Nov 2026"}}
        result = normalize_php_releases(data, date(2026, 12, 13), ["8.2"])
        self.assertEqual(["8.2.36"], [x["version"] for x in result["releases"]])

    def test_rejects_future_or_invented_versions(self):
        for data in ({"9.9.9": {"date": "19 Nov 2026"}},
                     {"8.2.36": {"date": "19 Nov 2027"}},
                     {"8.2.36": {"date": "bad"}}):
            with self.assertRaises(ValueError):
                normalize_php_releases(data, date(2026, 12, 13))
