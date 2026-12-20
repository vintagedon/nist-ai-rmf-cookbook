#!/usr/bin/env python3
"""
Script Name  : extract.py
Description  : Read RMF outcome tables from five separate representations.
Repository   : nist-ai-rmf-cookbook
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-20
Link         : https://github.com/vintagedon/nist-ai-rmf-cookbook

Description
-----------
Keep source labels, original strings and native locators with each outcome.
Validate identity and parentage before doing any comparison.

Usage
-----
    python -m unittest discover -v

Examples
--------
    python -m unittest discover -v
"""

import io
import json
import re
import unicodedata
from collections import Counter
from html.parser import HTMLParser

from sources import URLS, require, sha, verify

FN = ("GOVERN", "MAP", "MEASURE", "MANAGE")
LABEL = r"(?:GOVERN|MAP|MEASURE|MANAGE)[ _][1-9]\d*(?:\.[1-9]\d*)?"
ROW = re.compile(rf"^({LABEL})\s*:\s*", re.M | re.I)
# Core table dimensions by parent in the published edition only.
WIDTHS = {
    "GOVERN": [7, 3, 2, 3, 2, 2],
    "MAP": [6, 3, 5, 2, 2],
    "MEASURE": [3, 13, 3, 3],
    "MANAGE": [4, 4, 2, 3],
}


def expected():
    return {
        f"{fn} {i}{suffix}"
        for fn, counts in WIDTHS.items()
        for i, n in enumerate(counts, 1)
        for suffix in [""] + [f".{j}" for j in range(1, n + 1)]
    }


def clean(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def digest(value):
    return sha(value.encode())


def parent(label):
    return label.rsplit(".", 1)[0] if "." in label else label.split()[0]


def outcome(label, text, where, owner=None, heading="", repairs=None):
    ident = label.upper().replace("_", " ")
    require(re.fullmatch(LABEL, ident) and clean(text), f"invalid row {label}")
    require(
        owner is None or parent(ident) == owner, f"wrong parent {ident} under {owner}"
    )
    edits, pending = [], []

    def join(m):
        key = m[0].replace("\n", "")
        action = (repairs or {}).get(key, "pending")
        require(action in ("retain", "join", "pending"), "bad hyphen action")
        edits.append([key, action])
        if action == "pending":
            pending.append(key)
            return m[0]
        return key if action == "retain" else key.replace("-", "")

    fixed = (
        re.sub(r"(?<!\w)[^\W\d_]+-\n[^\W\d_]+", join, text)
        if "segments" in where
        else text
    )
    canonical = clean(fixed)
    return dict(
        id=ident,
        level="subcategory" if "." in ident else "category",
        parent=parent(ident),
        native=label,
        original=text,
        text=canonical,
        heading=heading,
        locator=where,
        raw_sha256=digest(text),
        text_sha256=digest(canonical),
        heading_sha256=digest(heading),
        repairs=edits,
        uncertain=pending,
    )


def inventory(rows, draft=False):
    counts = Counter(x["id"] for x in rows)
    ids = set(counts)
    ref = ids if draft else expected()
    invalid = [
        x["id"]
        for x in rows
        if x["parent"] != parent(x["id"]) or x["parent"] not in ids.union(FN)
    ]
    return dict(
        counts=dict(Counter(x["level"] for x in rows)),
        rejected=[],
        missing=sorted(ref - ids),
        extra=sorted(ids - ref),
        duplicates=sorted(i for i in ids if counts[i] != 1),
        invalid_parents=invalid,
        ambiguous=[x["id"] for x in rows if x["uncertain"]],
    )


def oscal(raw):
    rows, context = [], {}

    def part(node, level, path):
        name = "statement" if level == "category" else "overview"
        require(node["class"] == level, "wrong OSCAL nesting")
        matches = [(i, p) for i, p in enumerate(node["parts"]) if p["name"] == name]
        require(
            len(matches) == 1 and matches[0][1].get("prose"),
            "missing or ambiguous " + name,
        )
        i, item = matches[0]
        return item["prose"], dict(
            element=node["id"], part=item.get("id"), pointer=f"{path}/parts/{i}/prose"
        )

    for i, fn in enumerate(json.loads(raw)["catalog"]["groups"]):
        path = f"/catalog/groups/{i}"
        context[fn["id"]] = part(fn, "function", path)
        for j, cat in enumerate(fn["controls"]):
            subpath = f"{path}/controls/{j}"
            rows.append(outcome(cat["id"], *part(cat, "category", subpath), fn["id"]))
            for k, sub in enumerate(cat["controls"]):
                rows.append(
                    outcome(
                        sub["id"],
                        *part(sub, "subcategory", f"{subpath}/controls/{k}"),
                        cat["id"].replace("_", " "),
                    )
                )
    require(set(context) == set(FN), "OSCAL function set")
    return rows, dict(
        functions=context,
        excluded="non-outcome parts, actions and supplemental guidance",
    )


def cprt(raw):
    data = json.loads(raw)["response"]["elements"]
    rows, context, excluded = [], {}, Counter()
    for i, x in enumerate(data["elements"]):
        level, name = x["element_type"], x["element_identifier"]
        if x["doc_identifier"] != "AI_100_1_0_0":
            excluded["foreign document"] += 1
        elif level == "function":
            context[name] = x["text"]
        elif level in ("category", "subcategory"):
            require((level == "category") == ("." not in name), "CPRT level")
            rows.append(
                outcome(
                    name,
                    x["text"],
                    dict(element=name, pointer=f"/response/elements/elements/{i}/text"),
                )
            )
        else:
            excluded[level] += 1
    require(set(context) == set(FN), "CPRT function set")
    return rows, dict(
        functions=context,
        excluded=dict(excluded),
        parent_rule="native dotted identifier within document",
    )


class CoreHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.table, self.cell = [], None, None
        self.remaining = 0
        self.tables = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table" and "rmf-table" in a.get("class", "").split():
            self.table = a["id"]
            self.tables.append(self.table)
            self.row = 0
        if not self.table:
            return
        if tag == "tr":
            self.row += 1
            self.col = 0
        if tag in ("th", "td"):
            self.col += 1
            if a.get("scope") in ("rowgroup", "row") or tag == "td":
                self.cell = []
                self.span = int(a.get("rowspan", "1"))

    def handle_data(self, text):
        if self.cell is not None:
            self.cell.append(text)

    def handle_endtag(self, tag):
        if tag == "table" and self.table:
            require(self.remaining == 0, "incomplete category span")
            self.table = None
        if tag in ("th", "td") and self.cell is not None:
            raw = "".join(self.cell).strip()
            self.cell = None
            m = ROW.match(raw)
            require(m, f"unparsed HTML row {self.row}")
            label = m[1]
            where = dict(table=self.table, row=self.row, cell=self.col)
            if "." not in label:
                if self.remaining:
                    require(
                        label.upper() == self.owner
                        and clean(raw[m.end() :]) == self.previous,
                        "inconsistent category span",
                    )
                    return
                self.remaining = self.span
                self.owner, self.previous = label.upper(), clean(raw[m.end() :])
                if self.rows and self.rows[-1]["parent"] == self.owner:
                    require(
                        self.previous
                        == next(x["text"] for x in self.rows if x["id"] == self.owner),
                        "changed repeated category",
                    )
                    return
                self.rows.append(
                    outcome(label, raw[m.end() :], where, FN[len(self.tables) - 1])
                )
            else:
                require(self.remaining > 0, "subcategory outside its span")
                self.remaining -= 1
                self.rows.append(outcome(label, raw[m.end() :], where, self.owner))


def airc(raw):
    p = CoreHTML()
    p.feed(raw.decode("utf-8"))
    p.close()
    require(len(p.tables) == 4 and not p.table and not p.remaining, "incomplete Core")
    return p.rows, dict(tables=p.tables, excluded="page text outside Core data cells")


def segment(page, box, printed, table):
    return dict(
        page=page.page_number,
        printed=printed,
        table=table,
        bbox=[round(v, 2) for v in box],
    )


def pdf_rows(raw, draft, repairs):
    import pdfplumber

    rows, joins = [], []
    with pdfplumber.open(io.BytesIO(raw)) as pdf:
        # Locate body bounds from table rules, not from the length of any
        # other representation. Keep the two 1.0 columns independent.
        columns = [[], []]
        for p in pdf.pages:
            n = p.page_number
            if draft:
                rules = [
                    x["top"] for x in p.rects if x["width"] > 450 and x["height"] < 2
                ]
                if not rules:
                    continue
                box = (70, min(rules), 540, max(rules) + 0.5)
                if box[3] <= box[1] + 2:
                    continue
                tx = p.crop(box).extract_text(x_tolerance=1)
                if not ROW.search(tx):
                    continue
                require(ROW.match(tx), f"unparsed draft span p{n}")
                cols = [(1, box, tx)]
            else:
                edges = sorted(
                    {
                        round(x["top"], 2)
                        for x in p.lines
                        if 89 < x["x0"] < 91 and x["x1"] < 205
                    }
                )
                if len(edges) < 3 or "Subcategories" not in p.extract_text(
                    x_tolerance=1
                ):
                    continue
                cols = []
                for col, (x1, x2) in enumerate(((90, 201), (201, 522))):
                    box = (x1, edges[1], x2, edges[-1])
                    cols.append((col, box, p.crop(box).extract_text(x_tolerance=1)))
            printed = re.search(r"Page\s*(\d+)", p.extract_text(x_tolerance=1))
            for col, box, tx in cols:
                matches = list(ROW.finditer(tx))
                first = tx[: matches[0].start()].strip() if matches else tx.strip()
                if first:
                    require(columns[col] and not draft, f"orphan continuation p{n}")
                    item = columns[col][-1]
                    item[1] += "\n" + first
                    item[2].append(
                        segment(
                            p, box, printed[1] if printed else None, item[2][0]["table"]
                        )
                    )
                    joins.append([item[0], n])
                for i, m in enumerate(matches):
                    stop = matches[i + 1].start() if i + 1 < len(matches) else len(tx)
                    table = FN.index(m[1].split()[0]) + 1 + int(draft)
                    loc = segment(p, box, printed[1] if printed else None, table)
                    loc["row_in_column"] = i + 1
                    require(draft or ("." in m[1]) == bool(col), "wrong PDF column")
                    columns[col].append([m[1], tx[m.end() : stop].strip(), [loc]])
        for entries in columns:
            for label, text, segments in entries:
                heading = ""
                if draft and ":" in text:
                    heading, text = text.split(":", 1)
                    heading, text = clean(heading), text.strip()
                rows.append(
                    outcome(
                        label,
                        text,
                        dict(segments=segments),
                        heading=heading,
                        repairs=repairs,
                    )
                )
    require(rows, "no PDF outcome rows")
    return rows, dict(
        page_joins=joins,
        title_absent=[x["id"] for x in rows if draft and not x["heading"]],
    )


def verify_pdf_labels(rows, labels):
    # A second reader enumerates the whole file, including pages outside the
    # recognized tables. A new layout cannot silently drop a heading.
    observed = Counter((x["locator"]["segments"][0]["page"], x["id"]) for x in rows)
    native = Counter((n, label) for n, names in labels.items() for label in names)
    require(
        observed == native,
        f"PDF label or page mismatch. Unparsed {native - observed}. Unexpected {observed - native}.",
    )


def enumerate_pdf(raw):
    import pypdfium2 as pdfium

    labels = {}
    with pdfium.PdfDocument(raw) as document:
        for i in range(len(document)):
            text = document[i].get_textpage().get_text_bounded()
            found = re.findall(
                r"\b(GOVERN|MAP|MEASURE|MANAGE)\s+(\d+(?:\.\d+)?)\s*:", text
            )
            if found:
                labels[i + 1] = [fn + " " + number for fn, number in found]
    return labels


def extract(root, layout):
    output = {}
    for key in URLS:
        raw = verify(root / key, key)
        source = sha(raw)
        if key in ("PDF1", "IPD2"):
            rules = layout.get(source, {})
            rows, details = pdf_rows(raw, key == "IPD2", rules)
            labels = enumerate_pdf(raw)
            verify_pdf_labels(rows, labels)
            details["second_reader"] = labels
        else:
            rows, details = {"AIRC1": airc, "CPRT1": cprt, "OSCAL1": oscal}[key](raw)
        counts = inventory(rows, key == "IPD2")
        require(
            not any(
                counts[x] for x in ("duplicates", "invalid_parents", "missing", "extra")
            ),
            f"{key} needs investigation: {counts}",
        )
        for x in rows:
            x.update(source=key, source_sha256=source)
        output[key] = dict(
            inventory=counts, details=details, rows={x["id"]: x for x in rows}
        )
    return output
