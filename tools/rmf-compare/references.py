#!/usr/bin/env python3
"""
Script Name  : references.py
Description  : Index exact token locations at an immutable Git commit.
Repository   : nist-ai-rmf-cookbook
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-20
Link         : https://github.com/vintagedon/nist-ai-rmf-cookbook

Description
-----------
Only tracked, ordinary text blobs are read. A hit means identifier syntax
or a candidate for review, without any verdict about policy meaning.

Usage
-----
    python -m unittest discover -v

Examples
--------
    python -m unittest discover -v
"""

import re
import subprocess
from collections import Counter
from pathlib import PurePosixPath
from urllib.parse import quote

from extract import FN, expected
from sources import require

WORD = r"(?<!\w)(GOVERN|MAP|MEASURE|MANAGE)"
LEGACY = re.compile(WORD + r"([ \t._-]+)(\d+\.\d+)\b", re.I)
TOKEN = re.compile(
    WORD
    + r"(?![^\W_])(?:[*\x60]*[ \t._-]+[*\x60]*(\d+(?:\.\d+)*(?:\.[a-z]\w*|[a-z]\w*)?))?",
    re.I,
)
MORE = re.compile(r"^\s*(?:,|and|to|through|[-–])\s*(\d+\.\d+)\b", re.I)
RANGE = re.compile(
    r"^\s*(?:[-–]|through\b|to\b)\s*(?:(?:GOVERN|MAP|MEASURE|MANAGE)[\s._-]+)?\d", re.I
)
FORMATS = {".md", ".json", ".yaml", ".yml"}


def matches(line, ids):
    for m in TOKEN.finditer(line):
        fn, num = m[1].upper(), m[2]
        level = "function" if not num else "subcategory" if "." in num else "category"
        label = fn if not num else f"{fn} {num}"
        after = line[m.end() :]
        style = "explicit"
        state = "resolved" if label in ids or label in FN else "unknown"
        if not num and (m[1] != fn or fn == "MAP"):
            style = state = "ambiguous"
        if num and not re.fullmatch(r"[1-9]\d*(?:\.[1-9]\d*)?", num):
            state = "malformed"
        if num and RANGE.match(after):
            state = style = "range"
        yield m.start() + 1, m[0], label, level, style, state
        if num:
            offset = m.end()
            while extra := MORE.match(line[offset:]):
                yield (
                    offset + extra.start(1) + 1,
                    extra[1],
                    None,
                    "unknown",
                    "shorthand",
                    "review",
                )
                offset += extra.end()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def files(repo, commit):
    require(re.fullmatch("[0-9a-f]{40}", commit), "full Git commit required")
    require(git(repo, "cat-file", "-t", commit) == b"commit\n", "expected commit")
    for ent in git(repo, "ls-tree", "-rz", commit).split(b"\0"):
        if not ent:
            continue
        meta, path = ent.decode().split("\t", 1)
        mode, kind, oid = meta.split()
        p = PurePosixPath(path)
        reason = "included"
        if kind != "blob" or mode not in ("100644", "100755"):
            reason = "nonregular"
        elif p.suffix.lower() not in FORMATS:
            reason = "extension"
        elif set(p.parts) & {
            "vendor",
            "node_modules",
            "fixtures",
            "tests",
            "internal-files",
            "recycle-bin",
        }:
            reason = "excluded directory"
        elif p.parts[0] == "tools" and set(p.parts) & {
            "output",
            "analysis",
            "generated",
        }:
            reason = "tool output"
        yield dict(path=path, blob=oid, format=p.suffix.lower(), reason=reason)


def count_summary(hits):
    return dict(
        occurrences=len(hits),
        lines=len({(h["path"], h["line"]) for h in hits}),
        documents=len({h["path"] for h in hits}),
        targets=len({h["target"] for h in hits if h["target"]}),
    )


def scan(repo, commit, entries=None):
    ids = expected()
    manifest = sorted(
        entries if entries is not None else files(repo, commit), key=lambda m: m["path"]
    )
    hits, legacy = [], []
    for f in manifest:
        if f["reason"] != "included":
            continue
        path = f["path"]
        text = git(repo, "cat-file", "blob", f["blob"]).decode()
        mapping = False
        for n, line in enumerate(text.split("\n"), 1):
            if line and not line[0].isspace() and not line.startswith("#"):
                mapping = line.strip() == "rmf_function_mapping:" and f["format"] in (
                    ".yaml",
                    ".yml",
                )
            for m in LEGACY.finditer(line):
                legacy.append(
                    dict(
                        path=path,
                        line=n,
                        column=m.start() + 1,
                        target=m[1].upper() + " " + m[3],
                        separator=m[2],
                    )
                )
            for col, match, label, level, kind, status in matches(line, ids):
                if mapping and re.fullmatch(r"  (govern|map|manage|measure):\s*", line):
                    kind, status = "mapping key", "resolved"
                require(line[col - 1 : col - 1 + len(match)] == match, "stale match")
                hits.append(
                    dict(
                        commit=commit,
                        path=path,
                        blob=f["blob"],
                        line=n,
                        column=col,
                        token=match,
                        target=label if status == "resolved" else None,
                        candidate=label,
                        level=level,
                        kind=kind,
                        status=status,
                        link=f"https://github.com/vintagedon/nist-ai-rmf-cookbook/blob/{commit}/{quote(path)}#L{n}",
                    )
                )
    inverse = {k: [] for k in sorted(ids.union(FN))}
    for j, h in enumerate(hits):
        if h["target"]:
            inverse[h["target"]].append(j)

    def scope(h):
        return h["path"].startswith("policies-proxmox-cluster/")

    summary = dict(
        all_candidates=count_summary(hits),
        resolved=count_summary([x for x in hits if x["target"]]),
        by_file=Counter(h["path"] for h in hits),
        by_level=Counter(h["level"] for h in hits),
        by_status=Counter(h["status"] for h in hits),
        policy=count_summary([h for h in hits if scope(h)]),
    )
    return dict(
        commit=commit,
        manifest=manifest,
        hits=hits,
        inverse=inverse,
        summary=summary,
        legacy=dict(
            totals=count_summary(legacy),
            separators=Counter(h["separator"] for h in legacy),
            govern_1_6=sum(h["target"] == "GOVERN 1.6" for h in legacy),
            policy=count_summary([h for h in legacy if scope(h)]),
            by_file=Counter(h["path"] for h in legacy),
            hits=legacy,
        ),
    )


def audit(repo, base, history):
    index = scan(repo, base)
    old = scan(repo, history)
    index["historical"] = {k: old[k] for k in ["commit", "legacy", "summary"]}
    names = sorted(
        set(old["summary"]["by_file"])
        | set(index["summary"]["by_file"])
        | set(old["legacy"]["by_file"])
        | set(index["legacy"]["by_file"])
    )
    index["reconciliation"] = {
        p: [
            old["legacy"]["by_file"][p],
            old["summary"]["by_file"][p],
            index["legacy"]["by_file"][p],
            index["summary"]["by_file"][p],
        ]
        for p in names
    }
    return index


def report(index):
    s = index["summary"]
    lines = [
        "# Citation handoff",
        "",
        f"Revision {index['commit']}. Compare the audit checkout to this pin before reuse.",
        "Candidates include ordinary language and unresolved cases. Only resolved hits feed the inverse index. "
        "Locations identify strings, never semantic correctness.",
        "",
        f"Resolved: {s['resolved']}",
        "",
        f"Status counts: {dict(s['by_status'])}",
        "",
        "| Document | Historical legacy | Historical candidates | Current legacy | Current candidates |",
        "|---|---:|---:|---:|---:|",
    ]
    for path, counts in index["reconciliation"].items():
        lines.append("| " + path + " | " + " | ".join(map(str, counts)) + " |")
    lines.extend(["", "## Audit queue", ""])
    for h in index["hits"]:
        if h["status"] != "resolved":
            lines.append(
                f"- [{h['path']}:{h['line']}:{h['column']}]({h['link']}) {h['status']} ({h['token']})"
            )
    return "\n".join(lines) + "\n"
