<!--
---
title: "rmf-compare"
description: "Reconcile four representations of the AI RMF and inspect a draft migration."
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-12-20"
version: "1.0"
status: "Active"
tags:
  - type: directory-readme
  - domain: documentation
  - framework: [nist-ai-rmf]
---
-->

# rmf-compare

Compare the 1.0 Core across the publication PDF, the AIRC tables, the CPRT document export and the OSCAL catalog. Keep representation differences separate from proposed revisions in the SI RMF 2.0 initial public draft. AI RMF 1.0 remains the implemented baseline.

## Try a synthetic example

From this directory with Python 3.11 or later and Git, run the example and offline tests. Neither command needs a NIST download or PDF dependencies.

```sh
python rmf_compare.py example
python -m unittest discover -v
```

The example compares two invented lamp inspection instructions. Changing “and” to “or” changes the classification to `wording`. A newline alone would count as `formatting`. Both decisions remain subject to review.

## Files

| File | Responsibility |
|---|---|
| [rmf_compare.py](rmf_compare.py) | Verify or inventory inputs and run the full offline analysis |
| [sources.py](sources.py) | Explicit acquisition, identity checks and immutable receipts |
| [extract.py](extract.py) | Native outcome selection, layout handling and locators |
| [compare.py](compare.py) | Pairwise edits, classification, decision binding and reports |
| [references.py](references.py) | Git snapshot scanning and file-level reconciliation |
| [requirements.txt](requirements.txt) | Hash-locked PDF toolchain for the tested platform |
| [test_sources.py](test_sources.py) and [test_analysis.py](test_analysis.py) | Synthetic cases, failed acquisitions, evidence mutations and isolated Git tests |

## Prepare private inputs

Use a private directory outside Git. Set `INPUTS` to that directory, `REPO` to the checkout, `OUTPUT` to a fresh sibling of `INPUTS`, and `BASE` and `HISTORY` to full commit IDs. The historical compatibility check uses the pre-refresh revision. The receipt set pins the input bytes for a run.

The lock covers CPython 3.14 on Linux x86-64. In a dedicated virtual environment install from a previously verified local wheel directory. Wheels for a different platform need separate verification and a new lock.

```sh
python -m pip install --no-index --find-links "$WHEELS" --require-hashes -r requirements.txt
mkdir -p "$INPUTS/sources"
```

Only `sources.py fetch` contacts publishers. To acquire the five artifacts explicitly, use this loop. A verified file can instead be imported with `python sources.py import "$INPUTS/sources" PDF1 --file "$PDF"`. Inspect the native document IDs, versions, timestamps and digests in each receipt before freezing the inventory.

```sh
for role in PDF1 AIRC1 CPRT1 OSCAL1 IPD2
do
    python sources.py fetch "$INPUTS/sources" "$role" || exit 1
done
python rmf_compare.py verify "$INPUTS/sources"
python rmf_compare.py inventory "$INPUTS"
```

The first snapshot of a role stays in place. Changed valid bytes go to a sibling with a digest suffix. Use a new input directory for a new baseline. Missing or invalid receipts, an unrecognized document, a redirect or a changed pin stop verification. Digest equality proves byte identity only. The HTML and export endpoints can change between requests.

NIST publishes the [AI RMF 1.0 PDF](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf), [Core tables](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/), [CPRT catalog](https://csrc.nist.gov/projects/cprt/catalog), [OSCAL release](https://github.com/usnistgov/oscal-content/releases/tag/v1.6.0) and [SP 2400-101 IPD](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-101.ipd.pdf). See [issue 354](https://github.com/usnistgov/oscal-content/issues/354) for the reported discrepancies and source relationship. The [descriptors](sources.py) bind retrieval URLs and identity checks. CPRT supplies OSCAL, so their agreement is correlated. No framework bodies ship with this code.

## Run offline

```sh
python rmf_compare.py run --inputs "$INPUTS" --repo "$REPO" --commit "$BASE" --historical "$HISTORY" --output "$OUTPUT"
```

With no analyst inputs, migration members stay unassigned. Review the outputs even if the program exits successfully. A failed run leaves prior outputs untouched.

| Exit | Meaning |
|---|---|
| 0 | The command succeeded. For a run, accounting is complete. Human approval is separate. |
| 1 | Hard failure. Check the error before retrying. |
| 2 | Invalid command-line syntax. Usage appears on stderr. |
| 3 | The run wrote valid results. Review ambiguous extraction or unassigned migration members. |

For replay use the identical Git snapshots, wheels, tool revision and private files. Add `--notes FILE`, `--proposals FILE` and `--decisions FILE` only when the corresponding JSON inputs exist. Always choose a fresh output directory. No network fallback, database or inference service is used.

## Data contracts

JSON uses UTF-8, LF, sorted object keys and ordered arrays. Strings retain decimal identifier components. `MEASURE 2.10` and `MEASURE 2.1` are different targets. A null target indicates no resolution. Version 1 observations and `core-1` rules are recorded with dependency and source fingerprints. `manifest.json` lists analytical file hashes and excludes itself. Volatile timestamps belong to receipts.

- `observations.json` retains native identifiers, raw and normalized text, headings, hashes and PDF, HTML or JSON locators. PDF file pages are one-based. Coordinates are points from the top left. JSON array indexes are zero-based. OSCAL categories use statement prose. Subcategories use overview prose. The reader never substitutes a suggested action.
- `comparison.json` and `discrepancies.md` retain six pairs per outcome. Edits give the start and exclusive end in the first normalized string, original span and replacement. Canonical comparison applies NFC and whitespace folding. Private `receipts/layout.json` maps each PDF digest to line-break tokens with `join` or `retain`. Unknown wraps remain uncertain. Diagnostic word counts do not change the canonical strings.
- `references.json` and `reference-index.md` scan tracked Markdown, YAML and JSON blobs only. Both the current index and the legacy count exclude the entire top-level `tools/` subtree. The manifest records these paths as `tooling` so examples and configuration cannot inflate the totals. Hits use one-based line and column, with zero-based hit indexes in the inverse map. Ambiguous prose, shorthand and ranges stay outside resolved totals. The scanner never judges a policy mapping.
- `migration.json` and `migration.md` compare the two PDFs. Each group lists its prior and proposed members, evidence, references, body class and heading edits. Look up 1.0 discrepancies by `comparison_slots`. Identical numbers are candidates, never proof of continuity. A review decision cannot adopt a draft.

## Private overlays

Use the output of an initial run to prepare overlays outside Git. The optional notes object maps an ID to its slot `binding`, proposed `significance` and `reason`. The proposals array uses `old` and `new` ID arrays, `relation` and `reason`. Record alternatives separately. A one-sided proposal requires verified `complete` and `moves_checked` flags. Every proposal requires an `evidence` value from `compare.binding_for(group, old, new)`, where `old` and `new` are the PDF1 and IPD2 row dictionaries. Missing or stale bindings fail the run. Review changed evidence before recomputing a binding. Keep unresolved groups explicit. Do not claim the same member twice.

Decisions use a `sample` entry bound to `extraction_basis` and group entries keyed by group binding. Each entry requires `binding`, `reviewer`, `date`, `reason` and `disposition`. Only an explicit `accept` on both the matching sample and matching group permits an accepted-for-review label. Keep this input restricted to authorized reviewers. Bindings detect drift, they do not authenticate reviewers. A change of source bytes, rules or members requires revalidation.

See the [design](../../docs/design.md) for the boundary between private evidence and the public Cookbook.
