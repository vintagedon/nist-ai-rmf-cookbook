#!/usr/bin/env python3
"""
Script Name  : sources.py
Description  : Acquire and verify five RMF inputs.
Repository   : nist-ai-rmf-cookbook
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-20
Link         : https://github.com/vintagedon/nist-ai-rmf-cookbook

Description
-----------
The network is used only by the explicit fetch command. Each immutable
snapshot includes its own receipt so a partial transfer is never accepted.

Usage
-----
    python sources.py --help

Examples
--------
    python sources.py --help
"""

import argparse
import datetime as dt
import hashlib
import io
import json
import re
import tempfile
import time
import urllib.request
from pathlib import Path

URLS = {
    "PDF1": "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf",
    "AIRC1": "https://airc.nist.gov/airmf-resources/airmf/5-sec-core/",
    "CPRT1": "https://csrc.nist.gov/extensions/nudp/services/json/nudp/framework/version/AI_100_1_0_0/export/json?element=all",
    "OSCAL1": "https://raw.githubusercontent.com/usnistgov/oscal-content/v1.6.0/nist.gov/AI100-1/ver1/json/NIST_AI-RMF_v1_catalog.json",
    "IPD2": "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-101.ipd.pdf",
}
PDF_SHA = "7576edb531d9848825814ee88e28b1795d3a84b435b4b797d3670eafdc4a89f1"
BLOB = "ccde851fc61ad2c5a5b5be7bd91b2902f9fe8056"
EXPECTED = {
    "PDF1": "AI 100-1, January 2023",
    "AIRC1": "AI RMF 1.0 Core",
    "CPRT1": "AI_100_1_0_0",
    "OSCAL1": "v1.6.0",
    "IPD2": "SP 2400-101 IPD, December 9, 2026",
}
LIMIT = 32 * 1024 * 1024


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (
        json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode()


def identify(key, raw):
    """Reject a plausible filename if the native identity does not match."""
    require(0 < len(raw) <= LIMIT, "empty or oversize input")
    if key == "PDF1":
        require(
            raw.startswith(b"%PDF-") and sha(raw) == PDF_SHA, "PDF1 local pin mismatch"
        )
        return "PDF", "AI 100-1, January 2023", "exact reference bytes"
    if key == "IPD2":
        require(raw.startswith(b"%PDF-"), "expected a PDF")
        import pdfplumber

        with pdfplumber.open(io.BytesIO(raw)) as pdf:
            text = " ".join(p.extract_text() for p in pdf.pages[:4])
            text = " ".join(text.split())
        require(
            all(
                t in text
                for t in [
                    "SI RMF 2.0",
                    "Initial Public Draft",
                    "December 9, 2026",
                    "2400-101",
                ]
            ),
            "incorrect IPD identity",
        )
        return "PDF", EXPECTED[key], "draft title, publication ID and date"
    if key == "AIRC1":
        html = raw.decode("utf-8")
        captions = re.findall(r"<caption\b[^>]*>(.*?)</caption>", html, re.S | re.I)
        require(
            len(captions) == 4
            and all(
                f"Table {i}: Categories and subcategories for the {fn} function"
                == " ".join(c.split()).removesuffix(".")
                for i, (fn, c) in enumerate(
                    zip(("GOVERN", "MAP", "MEASURE", "MANAGE"), captions, strict=True),
                    1,
                )
            ),
            "incorrect Core table captions",
        )
        require(
            "AI RMF" in html and 'id="tab:govlongtblr"' in html, "wrong AIRC document"
        )
        return "HTML", EXPECTED[key], "Core identity and four ordered table captions"
    body = json.loads(raw)
    if key == "CPRT1":
        data = body["response"]["elements"]
        docs = [x for x in data["documents"] if x["doc_identifier"] == EXPECTED[key]]
        require(
            len(docs) == 1
            and "AI RMF 1.0" in docs[0]["name"]
            and docs[0]["version"]
            and data["elements"],
            "wrong CPRT framework",
        )
        return (
            "JSON",
            EXPECTED[key] + " export " + docs[0]["version"],
            "document identifier, name and version",
        )
    require(key == "OSCAL1", "unknown source")
    blob = hashlib.sha1(
        b"blob %d\0" % len(raw) + raw, usedforsecurity=False
    ).hexdigest()
    cat = body["catalog"]
    require(
        blob == BLOB
        and cat["uuid"] == "2cbeb73c-3204-4a37-b490-610f8d758fb3"
        and cat["metadata"]["version"] == "1.0.0"
        and cat["metadata"]["oscal-version"] == "v1.2.3",
        "catalog pin mismatch",
    )
    return (
        "JSON",
        "v1.6.0, catalog 1.0.0, OSCAL v1.2.3",
        "UUID, versions and git blob " + blob,
    )


class Direct(urllib.request.HTTPRedirectHandler):
    # No source needs redirects. Check the next hop before any new request.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("redirect refused")


def fetch(key, opener=None):
    url = URLS[key]
    request = urllib.request.Request(
        url, headers={"User-Agent": "rmf-compare/0.2 (public framework verification)"}
    )
    opener = opener or urllib.request.build_opener(Direct())
    deadline = time.monotonic() + 60
    with opener.open(request, timeout=20) as response:
        require(response.status == 200 and response.url == url, "unexpected response")
        size = int(response.headers.get("Content-Length", -1))
        require(-1 <= size <= LIMIT, "invalid stated length")
        data = bytearray()
        while True:
            require(time.monotonic() < deadline, "download deadline")
            chunk = response.read(min(65536, LIMIT + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
            require(len(data) <= LIMIT, "size limit")
        require(size == -1 or size == len(data), "interrupted download")
        return bytes(data)


def local(path):
    require(not path.is_symlink() and path.is_file(), "expected an ordinary input file")
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    require(0 < len(data) <= LIMIT, "invalid file size")
    return data


def metadata(key, data):
    fmt, version, checked = identify(key, data)
    return dict(
        role=key,
        publisher="NIST",
        url=URLS[key],
        expected=EXPECTED[key],
        observed=version,
        format=fmt,
        checks=checked,
        sha256=sha(data),
        bytes=len(data),
    )


def verify(folder, key):
    require(folder.is_dir() and not folder.is_symlink(), "missing or invalid snapshot")
    receipt = json.loads(local(folder / "receipt.json"))
    data = local(folder / "source")
    route = receipt["route"]
    require(route in ("publisher", "local"), "bad acquisition route")
    when = dt.datetime.fromisoformat(receipt["utc"])
    require(when.utcoffset() == dt.timedelta(0), "expected UTC receipt")
    check = dict(
        metadata(key, data),
        route=route,
        utc=receipt["utc"],
        final_url=URLS[key] if route == "publisher" else None,
        disposition="frozen candidate",
    )
    require(receipt == check, "source or receipt drift")
    return data


def freeze(root, key, data, route):
    # A digest never authorizes replacing a prior receipt. Keep changed versions
    # beside the original, outside the ordinary offline input set.
    require(key in URLS and route in ("publisher", "local"), "invalid acquisition")
    require(root.is_dir() and not root.is_symlink(), "invalid root")
    target = root / key
    if target.exists() or target.is_symlink():
        if verify(target, key) == data:
            return target
        target = root / (key + "-" + sha(data))
        if target.exists() or target.is_symlink():
            require(verify(target, key) == data, "conflicting candidate")
            return target
    receipt = dict(
        metadata(key, data),
        route=route,
        utc=dt.datetime.now(dt.UTC).isoformat(),
        final_url=URLS[key] if route == "publisher" else None,
        disposition="frozen candidate",
    )
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir()
        (stage / "source").write_bytes(data)
        (stage / "receipt.json").write_bytes(encode(receipt))
        verify(stage, key)
        require(not target.exists() and not target.is_symlink(), "snapshot collision")
        stage.rename(target)
    return target


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["fetch", "import", "verify"])
    p.add_argument("directory", type=Path)
    p.add_argument("key", choices=URLS)
    p.add_argument("--file", type=Path)
    a = p.parse_args()
    require((a.action == "import") == bool(a.file), "use --file for local import only")
    if a.action == "verify":
        folder = a.directory / a.key
    else:
        data = local(a.file) if a.file else fetch(a.key)
        folder = freeze(a.directory, a.key, data, "local" if a.file else "publisher")
    print(folder.name, sha(verify(folder, a.key)))


if __name__ == "__main__":
    main()
