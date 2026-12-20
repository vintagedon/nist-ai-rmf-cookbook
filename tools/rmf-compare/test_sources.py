#!/usr/bin/env python3
"""
Script Name  : test_sources.py
Description  : Exercise acquisition without network access.
Repository   : nist-ai-rmf-cookbook
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-20
Link         : https://github.com/vintagedon/nist-ai-rmf-cookbook

Description
-----------
Small artificial documents test rejection and preservation. No live
framework statements are needed.

Usage
-----
    python -m unittest test_sources -v

Examples
--------
    python -m unittest test_sources -v
"""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import sources as s


def fixture(version="demo"):
    docs = [
        {
            "doc_identifier": "AI_100_1_0_0",
            "name": "Synthetic AI RMF 1.0",
            "version": version,
        }
    ]
    elements = [{"element_identifier": "GOVERN 1", "text": "Synthetic outcome."}]
    return s.encode(
        {"response": {"elements": {"documents": docs, "elements": elements}}}
    )


class Stream(BytesIO):
    def __init__(self, data, size=None):
        super().__init__(data)
        self.status = 200
        self.url = s.URLS["CPRT1"]
        self.headers = {} if size is None else {"Content-Length": size}

    def open(self, *args, **kwargs):
        return self


class Acquisition(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = fixture()
        self.key = "CPRT1"

    def accept(self, data=None):
        return s.freeze(
            self.root, self.key, self.data if data is None else data, "local"
        )

    def test_changed_bytes_are_a_separate_candidate(self):
        base = self.accept()
        before = (base / "receipt.json").read_bytes()
        self.assertEqual(s.verify(base, self.key), self.data)
        self.assertEqual(base, self.accept())
        other = self.accept(fixture("next"))
        self.assertNotEqual(base, other)
        self.assertEqual((base / "receipt.json").read_bytes(), before)
        self.assertEqual(s.verify(base, self.key), self.data)

    def test_drift_and_recovery(self):
        base = self.accept()
        path = base / "source"
        path.write_bytes(fixture("changed"))
        with self.assertRaises(ValueError):
            s.verify(base, self.key)
        path.write_bytes(self.data)
        self.assertEqual(s.verify(base, self.key), self.data)

    def test_missing_and_malformed_receipt(self):
        receipt = self.accept() / "receipt.json"
        receipt.write_bytes(b"{")
        with self.assertRaises(ValueError):
            self.accept()
        receipt.unlink()
        with self.assertRaises(ValueError):
            self.accept()
        self.assertFalse(receipt.exists())

    def test_wrong_identity_and_html(self):
        for data in [self.data.replace(b"AI_100", b"XX_100"), b"<html>sign in</html>"]:
            with self.assertRaises(ValueError):
                self.accept(data)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_invalid_path_and_empty_cache(self):
        with self.assertRaises(ValueError):
            s.local(self.root)
        path = self.root / "alias"
        path.symlink_to(self.root)
        with self.assertRaises(ValueError):
            self.accept(s.local(path))
        with patch("sources.fetch", side_effect=AssertionError("offline network")):
            with self.assertRaises(ValueError):
                s.verify(self.root / self.key, self.key)

    def test_response_bounds(self):
        with patch.object(s, "LIMIT", 5):
            for response in (Stream(b"abc", 4), Stream(b"abc", 6), Stream(b"abcdef")):
                with self.assertRaises(ValueError):
                    self.accept(s.fetch(self.key, response))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_interruption(self):
        response = Stream(self.data)
        with patch.object(response, "read", side_effect=[b"{", TimeoutError()]):
            with self.assertRaises(TimeoutError):
                self.accept(s.fetch(self.key, response))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_redirect_blocked_before_following(self):
        with self.assertRaises(ValueError):
            s.Direct().redirect_request(
                None, None, 302, "hop", {}, "https://invalid.example/"
            )

    def test_caption_punctuation_only(self):
        labels = ["GOVERN", "MAP", "MEASURE", "MANAGE"]
        captions = "".join(
            f"<caption>Table {n}: Categories and subcategories for the {fn} function"
            + ("." if n != 3 else "")
            + "</caption>"
            for n, fn in enumerate(labels, 1)
        )
        html = ('<div id="tab:govlongtblr">AI RMF</div>' + captions).encode()
        self.assertEqual(s.identify("AIRC1", html)[0], "HTML")
        with self.assertRaises(ValueError):
            s.identify("AIRC1", html.replace(b"MEASURE", b"MAP"))
