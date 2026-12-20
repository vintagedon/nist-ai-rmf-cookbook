#!/usr/bin/env python3
"""
Script Name  : rmf_compare.py
Description  : Build offline comparison, citation and provisional migration reports.
Repository   : nist-ai-rmf-cookbook
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-20
Link         : https://github.com/vintagedon/nist-ai-rmf-cookbook

Description
-----------
Each run revalidates its inputs and writes to a fresh directory. An input
change invalidates matching decisions and never replaces prior output.

Usage
-----
    python rmf_compare.py example

Examples
--------
    python rmf_compare.py example
"""

import argparse
import json
import tempfile
from pathlib import Path

import compare
import extract
import references
from sources import URLS, encode, local, require, sha, verify


def load(path):
    return json.loads(local(path))


def publish(destination, products):
    require(
        not destination.exists() and not destination.is_symlink(),
        "choose a fresh result path",
    )
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "results"
        stage.mkdir()
        digests = {}
        for name, value in products.items():
            data = value.encode() if name.endswith(".md") else encode(value)
            (stage / name).write_bytes(data)
            digests[name] = sha(data)
        (stage / "manifest.json").write_bytes(encode(digests))
        require(
            not destination.exists() and not destination.is_symlink(),
            "output collision",
        )
        stage.rename(destination)
    return digests


def analyze(args):
    r = args.inputs
    receipts = r / "receipts"
    for private in [r, args.output]:
        require(
            not private.resolve().is_relative_to(args.repo.resolve()),
            "use paths outside the repository",
        )
    evidence = load(receipts / "source-inventory.json")
    require(set(evidence) == set(URLS), "incomplete input accounting")
    for key in URLS:
        require(
            load(r / "sources" / key / "receipt.json") == evidence[key],
            "receipt differs from frozen inventory",
        )
    layout = (
        load(receipts / "layout.json") if (receipts / "layout.json").exists() else {}
    )
    doc = extract.extract(r / "sources", layout)
    notes = load(args.notes) if args.notes else {}
    proposals = load(args.proposals) if args.proposals else []
    decisions = load(args.decisions) if args.decisions else {}
    index = references.audit(args.repo, args.commit, args.historical)
    comparison = compare.reconcile(doc, notes)
    migration = compare.migration(
        doc["PDF1"]["rows"], doc["IPD2"]["rows"], index, proposals, decisions
    )
    # The migration classification reads only the two PDF populations. The
    # cross-reference to 1.0 comparison slots is by identifier.
    products = {
        "observations.json": dict(version=1, sources=doc),
        "comparison.json": comparison,
        "discrepancies.md": compare.report(comparison),
        "references.json": index,
        "reference-index.md": references.report(index),
        "migration.json": migration,
        "migration.md": compare.migration_report(migration),
    }
    code = Path(__file__).parent
    products["inputs.json"] = dict(
        version=compare.RULES,
        source_digests={k: x["sha256"] for k, x in evidence.items()},
        tools={x.name: sha(x.read_bytes()) for x in sorted(code.glob("*.py"))},
        dependencies=sha(local(code / "requirements.txt")),
        commit=args.commit,
        historical=args.historical,
        analyst={
            k: sha(encode(v))
            for k, v in [
                ("layout", layout),
                ("notes", notes),
                ("proposals", proposals),
                ("decisions", decisions),
            ]
        },
    )
    print(json.dumps(publish(args.output, products), sort_keys=True))
    return analysis_status(doc, migration)


def analysis_status(doc, migration):
    if any(migration["unassigned"].values()) or any(
        x["inventory"]["ambiguous"] for x in doc.values()
    ):
        return 3
    return 0


def example():
    a = extract.outcome("MAP 1.1", "Review the lamp\nand the shade.", {"sample": 1})
    b = extract.outcome("MAP 1.1", "Review the lamp or the shade.", {"sample": 2})
    print(
        json.dumps(
            dict(
                classification=compare.difference(a, b),
                edits=compare.changes(a["text"], b["text"]),
                approval="pending",
            )
        )
    )
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest="action", required=True)
    cmds.add_parser("example")
    init = cmds.add_parser(
        "inventory", help="freeze the receipt set after inspecting each source"
    )
    init.add_argument("inputs", type=Path)
    check = cmds.add_parser("verify")
    check.add_argument("sources", type=Path)
    run = cmds.add_parser("run")
    for flag in ("inputs", "repo", "output", "notes", "proposals", "decisions"):
        run.add_argument(
            "--" + flag, type=Path, required=flag in ("inputs", "repo", "output")
        )
    run.add_argument("--commit", required=True)
    run.add_argument("--historical", required=True)
    args = p.parse_args()
    if args.action == "example":
        return example()
    if args.action == "inventory":
        root = args.inputs / "sources"
        for key in URLS:
            verify(root / key, key)
        target = args.inputs / "receipts"
        target.mkdir(exist_ok=True)
        with (target / "source-inventory.json").open("xb") as f:
            f.write(encode({key: load(root / key / "receipt.json") for key in URLS}))
        return 0
    if args.action == "verify":
        frozen = args.sources.parent / "receipts" / "source-inventory.json"
        inventory = load(frozen) if frozen.exists() else None
        if inventory is not None:
            require(set(inventory) == set(URLS), "incomplete inventory")
        for key in URLS:
            if inventory is not None:
                require(
                    load(args.sources / key / "receipt.json") == inventory[key],
                    "frozen receipt mismatch",
                )
            print(key, sha(verify(args.sources / key, key)))
        return 0
    return analyze(args)


if __name__ == "__main__":
    raise SystemExit(main())
