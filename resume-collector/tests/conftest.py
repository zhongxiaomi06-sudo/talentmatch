"""Playwright fixtures for resume-collector browser tests."""
from __future__ import annotations

import pytest
from playwright.sync_api import BrowserContext, Page, sync_playwright


@pytest.fixture(scope="session")
def browser():
    """Launch headless Chromium for the test session."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        yield browser
        browser.close()


@pytest.fixture
def context(browser) -> BrowserContext:
    """Fresh browser context for each test."""
    return browser.new_context()


@pytest.fixture
def page(context: BrowserContext) -> Page:
    """Fresh page for each test."""
    return context.new_page()
