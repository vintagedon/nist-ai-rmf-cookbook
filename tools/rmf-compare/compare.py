#!/usr/bin/env python3
"""
Script Name  : compare.py
Description  : Compare outcomes in four representations and bind human proposals.
Repository   : nist-ai-rmf-cookbook
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-20
Link         : https://github.com/vintagedon/nist-ai-rmf-cookbook

Description
-----------
Keeps raw, layout and wording comparisons distinct. Analysis never changes
source documents or accepts proposed interpretations by default.

Usage
-----
    python -m unittest discover -v

Examples
--------
    python -m unittest discover -v
"""

import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations

from extract import expected
from sources import encode, require, sha

SOURCES = ("PDF1", "AIRC1", "CPRT1", "OSCAL1")
RULES = "core-1"


def stamp(value):
    return sha(encode([RULES, value]))


def changes(a, b):
    return [
        [i, j, a[i:j], b[k:end]]
        for tag, i, j, k, end in SequenceMatcher(
            None, a, b, autojunk=False
        ).get_opcodes()
        if tag != "equal"
    ]


def difference(a, b):
    if not a or not b:
        return "missing"
    if a["uncertain"] or b["uncertain"]:
        return "unresolved"
    if a["original"] == b["original"]:
        return "exact"
    return "formatting" if a["text"] == b["text"] else "wording"


def valid_annotation(mapping, key, binding):
    item = mapping.get(key, {})
    if item.get("binding") == binding and item.get("reason"):
        return item
    return {}


def reconcile(doc, notes):
    totals, counts, findings, slots = defaultdict(Counter), defaultdict(Counter), {}, {}
    ids = set.union(expected(), *(set(doc[k]["rows"]) for k in SOURCES))
    for ident in sorted(ids):
        level = "subcategory" if "." in ident else "category"
        fn = ident.split()[0]
        members = {s: doc[s]["rows"].get(ident) for s in SOURCES}
        binding = stamp(members)
        pairs = {}
        for first, second in combinations(SOURCES, 2):
            a, b = members[first], members[second]
            pair = first + "/" + second
            state = difference(a, b)
            totals[pair][state] += 1
            counts[f"{pair}/{fn}/{level}"][state] += 1
            pairs[pair] = dict(
                state=state, edits=changes(a["text"], b["text"]) if a and b else []
            )
        slots[ident] = dict(members=members, pairs=pairs, binding=binding)
        if any(x["state"] not in ("exact", "formatting") for x in pairs.values()):
            note = valid_annotation(notes, ident, binding)
            label = note.get("significance", "needs review")
            require(
                label in ("needs review", "editorial", "potentially substantive"),
                "invalid significance",
            )
            findings[ident] = dict(
                finding="D-" + ident.replace(" ", "-"),
                status="pending",
                significance=label,
                reason=note.get("reason", "No bound interpretation supplied"),
                binding=binding,
            )
    return dict(
        version=RULES,
        slots=slots,
        totals=totals,
        counts=counts,
        findings=findings,
        pair_count=sum(len(s["pairs"]) for s in slots.values()),
        extras=sorted(ids - expected()),
    )


def report(comparison):
    lines = [
        "# AI RMF 1.0 reconciliation",
        "",
        "The published PDF is the working comparator. CPRT and OSCAL are correlated. "
        "No majority vote is used. Raw differences include line breaks. Wording retains punctuation and case.",
        "",
        "| Pair | Raw differences | Layout only | Wording | Uncertain or missing |",
        "|---|---:|---:|---:|---:|",
    ]
    for key, c in comparison["totals"].items():
        lines.append(
            f"| {key} | {c['formatting'] + c['wording']} | {c['formatting']} | {c['wording']} | {c['unresolved'] + c['missing']} |"
        )
    rows = comparison["slots"]

    def diff(transform):
        return [
            i
            for i, z in rows.items()
            if all(z["members"].values())
            and transform(z["members"]["PDF1"]["text"])
            != transform(z["members"]["OSCAL1"]["text"])
        ]

    strict = diff(lambda x: x)
    words = diff(lambda x: re.findall(r"\w+", x.casefold()))
    compact = diff(lambda x: "".join(re.findall(r"\w+", x.casefold())))

    def sub(ids):
        return [i for i in ids if "." in i]

    lines.extend(
        [
            "",
            "## Prior claims",
            "",
            f"PDF1 versus OSCAL1 differs in {len(strict)} of {len(rows)} outcomes after layout repairs "
            f"({len(sub(strict))} subcategories, {len(strict) - len(sub(strict))} categories). Compare the issue's 44 of 91.",
            f"Case-folded words give {len(sub(words))} subcategory differences. Concatenating those words gives "
            f"{len(sub(compact))} against the prior 22. Neither diagnostic changes the comparison rules. "
            "The prior method was unspecified. Matching a total does not establish identical membership.",
            "",
            "Compact diagnostic IDs: " + ", ".join(sub(compact)),
            "",
            "Additional strict subcategory differences: "
            + ", ".join(sorted(set(sub(strict)) - set(sub(compact)))),
            "",
            "Strict category differences: "
            + ", ".join(i for i in strict if "." not in i),
            "",
            "## Four-source evidence",
            "",
        ]
    )
    for ident, f in comparison["findings"].items():
        lines.extend(
            [
                f"### {f['finding']} | {ident}",
                "",
                f"Proposed {f['significance']}. {f['reason']}",
                "",
            ]
        )
        for src, row in rows[ident]["members"].items():
            lines.append(f"- **{src}** {row['text'] if row else 'Missing'}")
        lines.append("")
    return "\n".join(lines) + "\n"


def binding_for(group, old, new):
    # Only PDF evidence can determine a migration. Representation discrepancies
    # remain cross-references, never inputs to the classification.
    return stamp(
        [
            {k: v for k, v in group.items() if k != "evidence"},
            [old[i] for i in group["old"]],
            [new[i] for i in group["new"]],
        ]
    )


def migration(old, new, index, proposals, decisions=None):
    groups = []
    seen = [set(), set()]
    decisions = decisions or {}
    pdf = decisions.get("sample", {})
    basis = stamp([old, new])
    accepted = (
        pdf.get("binding") == basis
        and pdf.get("disposition") == "accept"
        and all(pdf.get(k) for k in ("reviewer", "date", "reason"))
    )
    for g in proposals:
        require(
            g.get("relation", "same")
            in (
                "same",
                "candidate",
                "moved",
                "reused",
                "unresolved",
                "split",
                "merge",
                "restructured",
            ),
            "unknown relation",
        )
        a, b = g["old"], g["new"]
        require((a or b) and g.get("reason"), "missing proposal evidence")
        for n, (ids, source) in enumerate([(a, old), (b, new)]):
            require(
                set(ids) <= source.keys()
                and not seen[n].intersection(ids)
                and len(set(ids)) == len(ids),
                "dangling or duplicate migration member",
            )
            seen[n].update(ids)
        bind = binding_for(g, old, new)
        require(bind == g.get("evidence"), "missing or stale proposal binding")
        relation = g.get("relation", "same")
        require(not (set(g.get("alternatives", [])) - set(new)), "unknown alternative")
        status = "pending"
        if relation == "unresolved" or any(
            x[i]["uncertain"] for x, ids in [(old, a), (new, b)] for i in ids
        ):
            kind = "unresolved"
        elif not a or not b:
            require(
                g.get("complete") and g.get("moves_checked"), "absence not verified"
            )
            kind = "added" if b else "removed"
        elif relation == "reused":
            kind = "modified"
        elif len(a) != 1 or len(b) != 1 or a != b:
            kind = "restructured"
        else:
            how = difference(old[a[0]], new[b[0]])
            kind = {
                "exact": "identical",
                "wording": "modified",
                "formatting": "formatting",
            }[how]
        item = decisions.get(bind, {})
        if (
            accepted
            and kind != "unresolved"
            and item.get("binding") == bind
            and item.get("disposition") == "accept"
            and all(item.get(k) for k in ("reviewer", "date", "reason"))
        ):
            status = "accepted for review"
        members = [[x[i] for i in ids] for x, ids in ((old, a), (new, b))]

        def parts(field, rows=members):
            return changes(*["\n".join(x[field] for x in side) for side in rows])

        groups.append(
            dict(
                id="M-" + stamp([a, b])[:16],
                old=a,
                new=b,
                kind=kind,
                relation=relation,
                members=members,
                reason=g["reason"],
                alternatives=g.get("alternatives", []),
                heading_diff=parts("heading"),
                body_diff=parts("text"),
                binding=bind,
                references={i: len(index["inverse"].get(i, [])) for i in a},
                comparison_slots=a,
                authority=status,
            )
        )
    return dict(
        version=RULES,
        draft="NIST SP 2400-101 IPD, December 9, 2026",
        extraction_basis=basis,
        extraction_accepted=bool(accepted),
        groups=groups,
        unassigned=dict(
            old=sorted(old.keys() - seen[0]), new=sorted(new.keys() - seen[1])
        ),
        totals=dict(Counter(x["kind"] for x in groups)),
        population=[len(old), len(new)],
    )


def migration_report(result):
    lines = [
        "# Provisional migration",
        "",
        result["draft"],
        "",
        "Extraction review: "
        + ("accepted" if result["extraction_accepted"] else "pending or invalidated")
        + ". No implementation change or automatic adoption.",
        "",
        str(result["totals"]),
        "",
        "| Old | Draft | Body class | Heading changed | Hits | Reason |",
        "|---|---|---|---|---:|---|",
    ]
    for g in result["groups"]:
        lines.append(
            f"| {', '.join(g['old'])} | {', '.join(g['new'])} | {g['kind']} | "
            f"{bool(g['heading_diff'])} | {sum(g['references'].values())} | {g['reason']} |"
        )
    lines.extend(["", "Unassigned members: " + str(result["unassigned"])])
    return "\n".join(lines) + "\n"
