"""Browser-level tests for the resume-collector Chrome extension.

These tests use Playwright to load the extension's content script into a mock
recruiting-site page and verify that network responses are captured and
forwarded to the TalentMatch backend.
"""
from __future__ import annotations
import json
import os

import pytest
from playwright.sync_api import Page, Route


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fulfill_json(route: Route, data: dict, status: int = 200) -> None:
    route.fulfill(
        status=status,
        content_type="application/json",
        body=json.dumps(data, ensure_ascii=False),
    )


def _read_content_script() -> str:
    """Return the extension content.js source so tests can inject it."""
    ext_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(ext_dir, "content.js")) as f:
        return f.read()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestZhipinApiCapture:
    """Verify content.js intercepts BOSS直聘 API calls."""

    def test_intercepts_geek_search_and_posts_to_backend(self, page: Page) -> None:
        captured: list[dict] = []

        # Inject the real content script before any page scripts run.
        page.add_init_script(_read_content_script())

        # Route the TalentMatch collection endpoint and record the payload.
        def handle_backend(route: Route) -> None:
            try:
                captured.append(json.loads(route.request.post_data or "{}"))
            except Exception:
                captured.append({"raw": route.request.post_data})
            route.fulfill(
                status=200,
                content_type="application/json",
                headers={"access-control-allow-origin": "*"},
                body=json.dumps({"ok": True}),
            )

        page.route("https://yorkteam.cn/api/collect/resume", handle_backend)

        # Serve a minimal BOSS直聘 page that triggers a fetch to the API.
        def handle_zhipin(route: Route) -> None:
            url = route.request.url
            if url.endswith("/wapi/zpgeek/search/joblist.json"):
                _fulfill_json(route, {
                    "code": 0,
                    "message": "OK",
                    "zpData": {
                        "jobList": [
                            {"securityId": "abc123", "jobName": "Java工程师"}
                        ]
                    }
                })
                return
            route.fulfill(
                status=200,
                content_type="text/html",
                body="""
                <!doctype html>
                <html>
                <head><title>BOSS直聘 Mock</title></head>
                <body>
                  <h1>Mock search page</h1>
                  <script>
                    fetch('/wapi/zpgeek/search/joblist.json', {
                      method: 'POST',
                      headers: {'Content-Type': 'application/json'},
                      body: JSON.stringify({page: 1, city: '101010100'})
                    });
                  </script>
                </body>
                </html>
                """,
            )

        page.route("https://www.zhipin.com/**", handle_zhipin)

        page.goto("https://www.zhipin.com/web/geek/job")

        # Wait until the backend endpoint receives the forwarded payload.
        deadline = 10
        for _ in range(deadline * 2):
            if captured:
                break
            page.wait_for_timeout(500)
        else:
            pytest.fail("Content script did not forward data to backend within 10s")

        assert captured, "Expected content script to forward data to backend"
        payload = captured[0]
        assert payload.get("platform") == "BOSS直聘", f"Unexpected platform: {payload}"
        assert "zpData" in payload.get("data", {}), f"Missing API data: {payload}"


class TestPanelPage:
    """Verify the side panel HTML loads without errors."""

    def test_panel_loads(self, page: Page) -> None:
        """Load panel.html via file:// and assert basic structure."""
        ext_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        panel_url = "file://" + os.path.join(ext_dir, "panel.html")
        page.goto(panel_url)
        assert page.title() == "简历采集助手"
        # The panel should contain at least one recognizable element.
        assert page.locator("body").count() > 0
