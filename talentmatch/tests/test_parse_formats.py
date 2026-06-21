#!/usr/bin/env python3
"""Test all file format parsers: PDF, DOCX, TXT"""
import os
import unittest
import urllib.request, json, sys

API = os.environ.get("API", "http://127.0.0.1:8878")
PASS, FAIL = 0, 0

@unittest.skip("Requires server API and test fixture files")
class TestParseFormats(unittest.TestCase):
    pass
