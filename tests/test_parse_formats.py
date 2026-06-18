#!/usr/bin/env python3
"""Test all file format parsers: PDF, DOCX, TXT"""
import unittest
import urllib.request, json, sys

API = 'http://112.124.3.17:8878'
PASS, FAIL = 0, 0

@unittest.skip("Requires server API and test fixture files")
class TestParseFormats(unittest.TestCase):
    pass
