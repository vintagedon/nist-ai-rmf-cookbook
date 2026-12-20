#!/usr/bin/env python3
"""
Script Name  : test_analysis.py
Description  : Test evidence selection, membership, references and decision scope.
Repository   : nist-ai-rmf-cookbook
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-20
Link         : https://github.com/vintagedon/nist-ai-rmf-cookbook

Description
-----------
These tests use invented outcomes and isolated Git snapshots. Mutations
preserve superficial row counts where a count alone would be misleading.

Usage
-----
    python -m unittest -v test_analysis

Examples
--------
    python -m unittest -v test_analysis
"""

import subprocess
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

import compare
import extract
import references
import rmf_compare
from sources import encode


def row(name, text="Check the lamp and the shade.", title=""):
    return extract.outcome(name, text, {"case": name}, heading=title)


def corpus(*ids):
    return {key: row(key) for key in ids}


def proposed(a, b):
    return dict(old=a, new=b, reason="Test evidence", complete=True, moves_checked=True)


def result(a, b, groups, decisions=None):
    return compare.migration(a, b, {"inverse": {}}, groups, decisions)


class Evidence(unittest.TestCase):
    def test_pdf_reader_detects_omitted_and_shifted_labels(self):
        sample = extract.outcome("MAP 1", "Lamp.", {"segments": [{"page": 2}]})
        extract.verify_pdf_labels([sample], {2: ["MAP 1"]})
        for second in (
            {2: ["MAP 1", "MAP 2"]},
            {3: ["MAP 1"]},
            {2: ["MAP 1", "MAP 1"]},
        ):
            with self.assertRaises(ValueError):
                extract.verify_pdf_labels([sample], second)

    def test_duplicate_replaces_missing(self):
        rows = list(corpus(*sorted(extract.expected())).values())
        rows[0] = rows[1]
        status = extract.inventory(rows)
        self.assertEqual(len(rows), 91)
        self.assertEqual(len(status["missing"]), 1)
        self.assertEqual(len(status["duplicates"]), 1)

    def test_invalid_parent(self):
        with self.assertRaises(ValueError):
            extract.outcome("MAP 1.1", "Lamp.", {}, "MAP 2")

    def test_independent_representations_and_swap(self):
        a, b = row("MAP 1.1"), row("MAP 1.2", "Test a lamp.")
        self.assertEqual(compare.difference(a, deepcopy(a)), "exact")
        pairs = {k: {"rows": {a["id"]: a, b["id"]: b}} for k in compare.SOURCES}
        original = compare.reconcile(pairs, {})
        self.assertNotIn("MAP 1.1", original["findings"])
        # Keep identifiers and count unchanged while moving text between rows.
        pairs["AIRC1"]["rows"] = {
            a["id"]: row(a["id"], b["text"]),
            b["id"]: row(b["id"], a["text"]),
        }
        changed = compare.reconcile(pairs, {})
        self.assertIn("MAP 1.1", changed["findings"])
        self.assertIn("MAP 1.2", changed["findings"])
        self.assertEqual(changed["totals"]["PDF1/AIRC1"]["missing"], 89)

    def test_oscal_rejects_action_instead_of_overview(self):
        def part(name, text):
            return dict(name=name, prose=text)

        action = part("statement", "Install a bulb.")
        sub = {
            "class": "subcategory",
            "id": "MAP_1.1",
            "parts": [action, part("overview", "Check a lamp.")],
        }
        cat = {
            "class": "category",
            "id": "MAP_1",
            "parts": [part("statement", "Lamp condition.")],
            "controls": [sub],
        }
        groups = [
            {
                "class": "function",
                "id": fn,
                "parts": [part("overview", "Example.")],
                "controls": [cat] if fn == "MAP" else [],
            }
            for fn in extract.FN
        ]
        doc = {"catalog": {"groups": groups}}
        self.assertEqual(extract.oscal(encode(doc))[0][-1]["text"], "Check a lamp.")
        sub["parts"] = [action]
        with self.assertRaises(ValueError):
            extract.oscal(encode(doc))
        sub["parts"] = [part("overview", "One."), part("overview", "Two.")]
        with self.assertRaises(ValueError):
            extract.oscal(encode(doc))

    def test_retain_operative_changes(self):
        a = row("MAP 1", "A team must not skip power and heat checks.")
        self.assertEqual(
            compare.difference(a, row("MAP 1", a["text"].replace(" and ", "\nand "))),
            "formatting",
        )
        for word, new in [("team", "vendor"), (" and ", " or "), (" not ", " ")]:
            self.assertEqual(
                compare.difference(a, row("MAP 1", a["text"].replace(word, new))),
                "wording",
            )
        unresolved = extract.outcome("MAP 1", "Power-\ncheck.", {"segments": []})
        self.assertEqual(compare.difference(a, unresolved), "unresolved")

    def test_published_outputs_survive_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "results"
            rmf_compare.publish(path, {"one.md": "valid"})
            with self.assertRaises(ValueError):
                rmf_compare.publish(path, {"one.md": "wrong"})
            self.assertEqual((path / "one.md").read_text(), "valid")


class Migration(unittest.TestCase):
    def test_classifications(self):
        for left, right, expected in [
            (["MAP 1"], ["MAP 2"], "restructured"),
            (["MAP 1"], ["MAP 2", "MAP 3"], "restructured"),
            (["MAP 2", "MAP 3"], ["MAP 1"], "restructured"),
            (["MAP 1"], [], "removed"),
            ([], ["MAP 1"], "added"),
        ]:
            a, b = corpus(*left), corpus(*right)
            g = result(a, b, [proposed(left, right)])["groups"][0]
            self.assertEqual(g["kind"], expected)
            self.assertEqual((g["old"], g["new"]), (left, right))
        a = corpus("MAP 1")
        b = {"MAP 1": row("MAP 1", title="New title")}
        q = proposed(list(a), list(b))
        g = result(a, b, [q])["groups"][0]
        self.assertEqual(g["kind"], "identical")
        self.assertTrue(g["heading_diff"])
        q["relation"] = "reused"
        b["MAP 1"] = row("MAP 1", "Review a switch.")
        self.assertEqual(result(a, b, [q])["groups"][0]["kind"], "modified")

    def test_missing_negative_evidence_and_double_claim(self):
        a = corpus("MAP 1")
        g = proposed(list(a), [])
        del g["moves_checked"]
        with self.assertRaises(ValueError):
            result(a, {}, [g])
        g = proposed(list(a), list(a))
        with self.assertRaises(ValueError):
            result(a, a, [g, g])
        self.assertEqual(result(a, {}, [])["unassigned"]["old"], ["MAP 1"])

    def test_rejected_sample_and_reused_approval(self):
        a = corpus("MAP 1")
        g = proposed(list(a), list(a))
        s = result(a, a, [g])
        self.assertEqual(s["groups"][0]["authority"], "pending")
        k = s["groups"][0]["binding"]

        def answer(binding):
            return dict(
                binding=binding,
                reviewer="Test",
                date="2026-01-01",
                reason="Fixture",
                disposition="accept",
            )

        decisions = {"sample": answer(s["extraction_basis"]), k: answer(k)}
        self.assertEqual(
            result(a, a, [g], decisions)["groups"][0]["authority"],
            "accepted for review",
        )
        changed = {"MAP 1": row("MAP 1", "Different.")}
        self.assertEqual(
            result(a, changed, [g], decisions)["groups"][0]["authority"], "pending"
        )
        decisions["sample"]["disposition"] = "reject"
        self.assertEqual(
            result(a, a, [g], decisions)["groups"][0]["authority"], "pending"
        )

    def test_oscal_is_not_a_migration_input(self):
        d = {k: corpus("MAP 1") for k in ["PDF1", "IPD2", "OSCAL1"]}

        def run():
            return result(d["PDF1"], d["IPD2"], [proposed(["MAP 1"], ["MAP 1"])])

        before = run()
        d["OSCAL1"]["MAP 1"] = row("MAP 1", "Only this representation changes.")
        self.assertEqual(run(), before)


class References(unittest.TestCase):
    def test_grammar(self):
        def tokens(text):
            return list(references.matches(text, extract.expected()))

        hits = tokens("**MEASURE** 2.1 and mEaSuRe-2.10, GOVERN_1.6")
        self.assertEqual(
            [h[2] for h in hits], ["MEASURE 2.1", "MEASURE 2.10", "GOVERN 1.6"]
        )
        self.assertEqual(tokens("A map of the area")[0][-1], "ambiguous")
        self.assertEqual(tokens("MAP 8.9")[0][-1], "unknown")
        self.assertEqual(tokens("MAP 3.2.1")[0][-1], "malformed")
        self.assertEqual(tokens("MAP 2")[0][3], "category")
        self.assertEqual([v[4] for v in tokens("MAP 1.1-1.3")], ["range", "shorthand"])

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)

            def git(*args):
                return subprocess.check_output(
                    ["git", "-C", d, *args], text=True
                ).strip()

            git("init", "-q")
            (path / "a.md").write_text("GOVERN 1.6 and GOVERN 1.6")
            (path / "b.yml").write_text("example: MAP-1.1")
            (path / ".gitignore").write_text("ignored.md\n")
            git("add", "a.md", "b.yml", ".gitignore")
            tree = git("write-tree")
            commit = git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=fixture@example.invalid",
                "commit-tree",
                tree,
                "-m",
                "Test",
            )
            original = references.scan(d, commit)
            self.assertEqual(len(original["hits"]), 3)
            (path / "a.md").write_text("MAP 9.9")
            (path / "ignored.md").write_text("MAP 7.1")
            self.assertEqual(
                references.scan(d, commit, reversed(original["manifest"])), original
            )
