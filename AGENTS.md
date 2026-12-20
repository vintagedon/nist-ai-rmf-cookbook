# Agent Instructions

## Repository Identity

The NIST AI RMF Cookbook publishes the AI governance system RadioAstronomy.io actually runs: policies, standards, risk scenarios, model cards and reusable templates that turn the NIST AI RMF into practice for a small team. Version 0.3 moves from documenting that governance to demonstrating that it works, with small comparison and evaluation tools as the evidence.

- Repository: https://github.com/vintagedon/nist-ai-rmf-cookbook (public)
- Owner: `vintagedon`
- Repo short: `cookbook`, used in spec and worklog filenames
- Brief: none. Purpose is in [mission-statement.md](mission-statement.md); direction and milestone status are in [ROADMAP.md](ROADMAP.md)

## Current State

v0.2 (October 2025) is the latest published release; the `v0.2.1` tag points to the same commit. v0.3 is in progress for Q1 2027. [ROADMAP.md](ROADMAP.md) holds milestones and status; this file does not repeat them.

## Context Loading

Agents working on this repository should load context in this order:

1. On ml01a, `/opt/agents/repos/AGENTS.md`, which routes to the workspace layout and the lifecycle skills
2. This file (`AGENTS.md`), which covers identity, constraints and conventions
3. `README.md` for the project overview and `ROADMAP.md` for direction
4. `docs/design.md` for what this repository owns, its invariants and its decisions
5. The active spec, which governs scope for the run
6. `docs/documentation-standards/` for templates, tagging and writing style
7. Domain documents the spec references, typically `docs/framework-decision-rationale.md`, `docs/glossary-of-terms.md` and `policies-proxmox-cluster/`
8. On ml01a only, the current plan checkpoint in `internal-files/`, when the spec points to it. It is gitignored, never committed, and never overrides the spec.

## Architectural Constraints

- **Public repository.** Anything committed becomes public when the working branch is pushed, before any merge. The execution-environment references in this file (the ml01a host and its `/opt/agents` paths) are approved for publication. Other infrastructure detail stays out unless an existing published document already names it: IP addresses, internal hostnames, network layout and service endpoints. Never commit credentials or tokens, client or employer material, or private training material. Exercises based on real work are recreated with synthetic data. Public design records carry the technical decision, its rationale, the alternatives considered and its approval status; scheduling, vendor correspondence, personal study goals, unrelated projects and private operational context stay internal.
- **Documentation first.** Project application code lives only under `tools/`. Existing development tooling (`shared/generate_tree.py`, `.vscode/activate_venv.ps1`) stays where it is. Each tool is a standalone Python CLI with its own README and tests, standard library first, and no database, web UI or agent framework. Tests run offline, and continuous integration never calls an inference provider; only an explicitly invoked experiment run may.
- **Licensed reference material stays out.** Third-party books, policy suites and vendor documents are read from outside the repository (on ml01a, `/opt/agents/reference-files/`). Cite them; never copy their text. Publication policy: everything authored for this repository is MIT licensed, so it publishes only content it can release under MIT. Third-party material under other terms is referenced, not copied in; the one exception is `CODE_OF_CONDUCT.md`, a standard community file adapted from the Contributor Covenant that keeps its CC BY 4.0 license and attribution.
- **No new CIS-derived data.** New work adds no CIS control text or CIS-derived datasets. Existing v0.2 CIS references stay as they are unless a spec says otherwise.
- **Synthetic, minimized evidence.** Experiments use synthetic fixtures. Retained results keep only what is needed to show that a control operated.
- **Implementation versus templates.** `policies-proxmox-cluster/` is our implementation; the `*-templates/` directories are the reusable patterns. Change one without the other only when a spec says so.
- **Boundaries are the owner's decisions.** Data classification boundaries, service approvals and risk acceptances in the registry and standards record the repository owner's decisions. An agent documents evidence and proposes changes; it never changes a boundary on its own.
- **Model cards** are YAML with NIST trustworthiness mappings; follow `model-cards-templates/`.

## Documentation Conventions

- New and refreshed Markdown files carry YAML frontmatter wrapped in an HTML comment, as shown in `docs/documentation-standards/tagging-strategy.md` section 8, using tags from that vocabulary. Many legacy files predate the convention; bring a file into line when a change touches it. This repository keeps that convention even though the shared project template now uses bare frontmatter.
  - Exempt: `AGENTS.md`, `CLAUDE.md`, license and community files, and anything in `internal-files/`
- New directories require an interior README (see `docs/documentation-standards/interior-readme-template.md`), or an empty `README-pending.md` marker until one is written. Markers are local working notes: `*-pending.md` is gitignored, so they are never committed.
- Script files require language-appropriate headers (see `docs/documentation-standards/script-header-*.md`).
- Follow dual-audience commenting (see `docs/documentation-standards/code-commenting-dual-audience.md`).
- Follow writing style conventions (see `docs/documentation-standards/writing-style-guide.md`); no em dashes.

## Local-Only Folders

These folders are gitignored and never committed. They exist only where they are needed, on the host that uses them.

| Folder | Holds |
|--------|-------|
| `internal-files/` | Working notes and plans. Ignored because this repository is public. |
| `staging/` | Working material that is never synced |
| `recycle-bin/` | Files an agent has retired, with the reason logged in its README |
| `reference-files*/` | Licensed third-party material, if a local copy is ever needed |

`spec/` is also ignored as a legacy entry. Specs are central (see below).

## Retiring Files

- Agents never delete files. An untracked or non-documentation file moves to `recycle-bin/`, with the reason logged in its README table.
- A tracked specification or documentation file is retired in place: mark it deprecated with a pointer to its replacement and leave it tracked. Moving tracked content into the gitignored `recycle-bin/` reads as a deletion.
- Tracked source code (under `tools/` or `shared/`) is retired in place too: mark it deprecated in its header and README with a pointer to its replacement, and stop invoking it. Removing tracked code requires a spec that names the files, so the removal is reviewed in its pull request.

## Executing a Work Spec

Specs, worklogs and the work registry are central on ml01a. This repository has no `spec/` or `work-logs/` folder. The lifecycle skills in `local-agent-skills` govern each run; this section names them rather than restating them.

| Element | Convention |
|---------|-----------|
| Spec | `/opt/agents/repos/spec/YYYY-MM-DD-cookbook-spec-NN-<topic>.md`; on completion it moves to the month folder beside it |
| Startup | `spec-startup`: preflight, clean-tree check, and the working branch `spec/YYYY-MM-DD-cookbook-NN-<topic>` |
| Gates | Each gate ends in a worklog checkpoint; commits follow the active spec and `spec-closeout` |
| Closeout | `spec-closeout`: docs and consistency passes, attestation trailers, push of the working branch, one pull request, then the central worklog and registry row |

Agents push their working branch and open or update the pull request. Agents never push the default branch, never force-push and never merge. A pull request merges only on the owner's specific approval of that pull request.

## Commit Messages

- Conventional prefix (`feat:`, `fix:`, `docs:`, `data:`), then present tense, imperative mood
- 72-character first line limit
- Reference the authorizing spec after the first line; closeout adds the attestation trailers

## Session Pattern

1. Load context (this file, README, ROADMAP, `docs/design.md` and the active spec)
2. Work within the active spec's scope
3. Refresh the interior READMEs and indexes the change touches, and update `docs/design.md` when the change alters what it records
4. Close out through `spec-closeout`, which writes the central worklog and registry row

## Repository Map

Top level only. Most directories have a README describing their contents; `appendices-templates/`, `model-cards-templates/` and `risk-scenario-templates/` do not yet.

```text
nist-ai-rmf-cookbook/
├── .vscode/                    # Editor settings and venv helper (development tooling)
├── appendices-templates/       # Reusable appendix templates
├── docs/                       # Design, getting started, rationale, glossary, article templates, documentation standards
├── internal-files/             # Local working notes (gitignored)
├── model-cards/                # Vendor model assessments (YAML)
├── model-cards-templates/      # Reusable model card templates
├── policies-proxmox-cluster/   # Our operational implementation: policy, standards, registry, risk scenarios
├── policy-templates/           # Reusable policy templates
├── risk-scenario-templates/    # Reusable risk scenario templates
├── schemas/                    # Planned validation schemas (documentation only so far)
├── shared/                     # Cross-project utilities
├── standards/                  # Reusable standard templates
├── tools/                      # Planned for v0.3: rmf-compare, ai-evals
├── AGENTS.md / CLAUDE.md       # Agent context (CLAUDE.md points here)
├── LICENSE / LICENSE-DATA      # MIT for authored content; LICENSE-DATA retired
├── README.md / ROADMAP.md      # Overview and direction
└── mission-statement.md        # Why this repository exists
```

## Related Repositories

| Repository | Relationship |
|-----------|-------------|
| `proxmox-astronomy-lab` | Infrastructure these governance artifacts document |
| `engineering-assistant-agent` | Astro; routes work by data class, with this repository's registry and standards as its policy authority |
| `aimodels-wiki` | Public model governance data derived from this work |
| `ethops` | Autonomous IT operations framework governed under this policy stack |
| `nistcrosswalk-com-website` | Multi-framework crosswalk explorer; its source-acquisition and receipt patterns are a reference for the planned `tools/rmf-compare` |
