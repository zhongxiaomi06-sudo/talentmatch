"""Basic validation tests for the resume-collector Chrome extension.

These tests do not require a browser; they validate manifest structure,
content script API endpoints, and JSON syntax. For full UI tests, see
`test_extension_browser.py` (Playwright/Puppeteer) if available.
"""
from __future__ import annotations
import json
import os
import re
import unittest


class TestExtensionManifest(unittest.TestCase):
    """Validate manifest.json"""

    def setUp(self):
        self.dir_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(self.dir_path, "manifest.json")) as f:
            self.manifest = json.load(f)

    def test_manifest_version(self):
        self.assertEqual(self.manifest["manifest_version"], 3)

    def test_required_fields(self):
        for field in ("name", "version", "permissions", "host_permissions",
                      "content_scripts", "background"):
            self.assertIn(field, self.manifest)

    def test_content_script_matches_https(self):
        matches = self.manifest.get("content_scripts", [{}])[0].get("matches", [])
        self.assertTrue(all(m.startswith("https://") for m in matches))

    def test_background_is_service_worker(self):
        self.assertEqual(self.manifest["background"].get("service_worker"), "background.js")


class TestContentScript(unittest.TestCase):
    """Validate content.js basics"""

    def setUp(self):
        self.dir_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(self.dir_path, "content.js")) as f:
            self.content = f.read()

    def test_api_endpoint_uses_domain(self):
        self.assertIn("https://yorkteam.cn/api/candidates", self.content)
        self.assertIn("https://yorkteam.cn/api/collect/resume", self.content)

    def test_no_hardcoded_ip(self):
        # Disallow IPv4 addresses
        self.assertIsNone(re.search(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", self.content))

    def test_platform_list_not_empty(self):
        # Look for the PLATFORMS array
        self.assertIn("BOSS直聘", self.content)
        self.assertIn("脉脉", self.content)


class TestPanelHtml(unittest.TestCase):
    """Validate panel.html can be parsed as HTML-ish"""

    def setUp(self):
        self.dir_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(self.dir_path, "panel.html")) as f:
            self.html = f.read()

    def test_has_title(self):
        self.assertIn("<title>", self.html)
        self.assertIn("</title>", self.html)

    def test_no_inline_secrets(self):
        self.assertNotIn("password", self.html.lower())
        self.assertNotIn("secret", self.html.lower())


if __name__ == "__main__":
    unittest.main()
