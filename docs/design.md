<!--
---
title: "NIST AI RMF Cookbook design"
description: "What the Cookbook repository owns, how its parts fit together, the rules that always hold, and the decisions that shape it"
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-12-20"
version: "0.1"
status: "Draft"
owner: "Donald Fountain"
repository: "vintagedon/nist-ai-rmf-cookbook"
tags:
  - type: reference
  - domain: governance
  - status: draft
  - framework: [nist-ai-rmf]
related_documents:
  - "[README](../README.md)"
  - "[Roadmap](../ROADMAP.md)"
  - "[Agent instructions](../AGENTS.md)"
  - "[Framework Decision Rationale](framework-decision-rationale.md)"
---
-->

# 🧭 Cookbook Design

**Design status.** Version 0.1, written during the repository refresh (the roadmap's v0.2.x corrections milestone). The two licensing decisions are Locked. The twelve architectural decisions in section 6 are Proposed until the owner reviews them. Start with sections 1, 5 and 6.

**Locked** decisions have the owner's approval. **Proposed** choices await review. **Deferred** ideas stay out of the current build.

---

## 1. Purpose and boundaries

The Cookbook publishes the AI governance system RadioAstronomy.io actually runs, together with the reusable patterns extracted from it: policy, standards, a model registry, risk scenarios, model cards and templates that put the NIST AI RMF into practice for a small team whose work other people depend on. Version 0.3 adds evidence that the governance works, produced by small tools published alongside the documents.

| This repository owns | It does not own |
|---|---|
| The governance implementation in `policies-proxmox-cluster/`: policy, standards, model registry, risk scenarios, appendices and deployment model cards | The infrastructure those documents govern, which belongs to `proxmox-astronomy-lab` |
| Vendor model cards in `model-cards/` | Astro's routing of work by data class, which belongs to `engineering-assistant-agent` and reads this repository's registry and standards as its policy authority |
| Reusable templates in `policy-templates/`, `standards/`, `risk-scenario-templates/`, `appendices-templates/` and `model-cards-templates/` | The public model wiki, which belongs to `aimodels-wiki` |
| Documentation standards in `docs/documentation-standards/` | Private planning material, which stays out of the repository |
| The `tools/` directory and its public examples | The framework text itself, which NIST publishes |

### Shared resources

| Resource | Owner | How this repo uses it | Change path |
|---|---|---|---|
| Zenodo concept record [10.5281/zenodo.17332822](https://doi.org/10.5281/zenodo.17332822) | Donald Fountain | Archives each release under a version DOI; the README cites it | A manual "New version" on the existing concept record. The GitHub integration is not used, because it would start a separate concept record. |
| The public GitHub repository | Donald Fountain | Remote for all work; pull requests are the review surface | Pull requests merged by the owner |
| The central spec queue and work registry on ml01a | The workspace (see `/opt/agents/repos/AGENTS.md`) | Specs that change this repository, with their worklogs and registry rows | The `spec-startup` and `spec-closeout` lifecycle skills |

---

## 2. System overview

The Cookbook is a documentation system with an offline comparison tool. Nothing in it runs as a service.

```mermaid
flowchart LR
  NIST[NIST AI RMF and related frameworks] --> P[Policy and standards]
  P --> R[Model registry]
  P --> S[Risk scenarios]
  R --> C[Model cards]
  P -.->|patterns extracted| T[Templates]
  S -.->|patterns extracted| T
  C -.->|patterns extracted| T
  R --> A[Astro routing, external]
  X[rmf-compare] -.->|evidence| P
```

| Component | Location | Responsibility |
|---|---|---|
| Governance policy and acceptable use | `policies-proxmox-cluster/01-ai-governance-policy.md`, `policies-proxmox-cluster/ai-acceptable-use-policy-formal.md` | Commitments, review board, risk tolerance, acceptable use |
| Standards | `policies-proxmox-cluster/standards/` | How risk assessment, secure AI systems and transparency are carried out |
| Model registry | `policies-proxmox-cluster/ai-model-registry.md` | Approved services, data classification boundaries and access paths |
| Risk scenarios | `policies-proxmox-cluster/risk-scenarios/` | Scenarios R01 to R10, each with controls and monitoring |
| Appendices | `policies-proxmox-cluster/appendices/` | Framework crosswalk, glossary, inventory, review board charter, version control, references and decision log |
| Model cards | `model-cards/`, `policies-proxmox-cluster/model-cards/` | Vendor model assessments (YAML) and deployment-specific cards |
| Templates | the five template directories listed in section 1 | Reusable patterns extracted from the implementation |
| Schemas | `schemas/` | Validation schemas, planned; the directory documents them today |
| Tools | [rmf-compare](../tools/rmf-compare/README.md) and planned `tools/ai-evals/` | Source reconciliation, reference indexing and provisional draft analysis. Evaluation remains planned. |

---

## 3. Data

| Store or dataset | Location | Written by | Read by | Retention and sensitivity |
|---|---|---|---|---|
| Governance documents and templates | Markdown in this repository | Pull requests merged by the owner | Readers, the team, Astro | Public; permanent in Git history |
| Model cards | YAML in `model-cards/` and `policies-proxmox-cluster/model-cards/` | Pull requests | Readers, the public model wiki | Public |
| Release archives | Zenodo records under the concept DOI above | The owner, once per release | Citers | Public; permanent |
| Comparison evidence | Outside the checkout | rmf-compare | Reviewers | Private source snapshots, receipts, reports, decision overlays and audit index. Only synthetic examples enter Git. |
| Planning material | Outside the repository | The owner | The owner | Private; never committed |

Everything in this repository is public. Sensitivity is handled by keeping private material out, not by access control.

---

## 4. Interfaces

| Interface | Direction | Contract | Consumers |
|---|---|---|---|
| Model registry and standards | Out | Data classification boundaries and approved services; they change only by owner decision | Astro (`engineering-assistant-agent`) |
| Model card YAML | Out | Card template fields and NIST trustworthiness mapping | Readers, the public model wiki |
| Templates | Out | Reusable patterns under the MIT license | Other small teams |
| Zenodo DOIs | Out | A concept DOI for the project and a version DOI per release | Citers |
| rmf-compare CLI | In and out | Pinned inputs and Git commits produce deterministic offline JSON and Markdown | Reviewers |

---

## 5. Invariants and constraints

The comparison tool treats source representation differences separately from changes between publications. CPRT and OSCAL share a lineage. A missing record, malformed receipt or changed pin stops the affected analysis. PDF interpretation and migration proposals remain provisional through human review. A citation hit identifies a location only.

- The repository is public. Nothing private is committed: no credentials, client or employer material, internal infrastructure detail beyond what published documents already name, or private planning. Public design records carry the technical decision, its rationale, the alternatives considered and its approval status.
- Everything authored for the repository is MIT licensed (L1); `CODE_OF_CONDUCT.md` keeps the Contributor Covenant's CC BY 4.0.
- New work adds no CIS-derived data; third-party material is referenced, not copied (P9).
- Data classification boundaries, service approvals and risk acceptances are the owner's decisions. Agents document evidence and propose changes; they never change a boundary.
- AI RMF 1.0 remains the implemented baseline until a reviewed migration analysis says otherwise (P6).
- Project application code lives only under the `tools/` directory (P5). Existing development tooling (`shared/generate_tree.py`, `.vscode/`) stays where it is.
- Nothing is deleted. Tracked documentation is retired in place with a pointer to its replacement.

---

## 6. Decisions

| ID | Date | Decision | Alternatives considered | Why | Status and authority |
|---|---|---|---|---|---|
| L1 | 2026-12-20 | MIT license for all content authored for this repository: code, documentation, model cards, templates and data. Third-party files keep their upstream license. | MIT for code with CC BY 4.0 for content (the March 2026 documentation split, never in a published release). | One license is simpler to apply, cite and enforce. | Locked: owner decision, 2026-12-20 |
| L2 | 2026-12-20 | The copyright holder is Donald Fountain. | None. | He owns and authors the repository. | Locked: owner decision, 2026-12-20 |
| P1 | 2026-12-20 | Model cards become three linked records: model, service offering and deployment assessment. | One card per model. | Training and retention depend on the serving path, not the model; one model has many offerings and deployments. | Proposed |
| P2 | 2026-12-20 | Assurance fields use evidence states (contractually committed, vendor documented, independently assessed, internally verified, unknown, not applicable) instead of yes or no. | Boolean fields. | Yes/no fields overclaim, and several states can hold for one property at once. | Proposed |
| P3 | 2026-12-20 | Cards keep separate fields for data handling, origin and eligibility, federal authorization, and export control. | One combined compliance field. | Each answers a different question; a federal authorization does not establish export-control compliance. | Proposed |
| P4 | 2026-12-20 | Cards cover a representative set of deployments rather than every available model. | A card for every model. | The distinct trust situations are few; other models map to one of them. | Proposed |
| P5 | 2026-12-20 | Project application code will live under the planned `tools/` directory as small standalone Python command-line tools, starting with rmf-compare and ai-evals. | Separate repositories; no code. | Both tools serve the governance content directly and are published with it. | Proposed |
| P6 | 2026-12-20 | AI RMF 1.0 stays the implemented baseline. SI RMF 2.0 is adopted only after a reviewed migration analysis built on reconciled published sources. | Adopt the draft directly; compare machine-readable releases without reconciling them. | The draft is not final, and the published forms of the framework differ textually. | Proposed |
| P7 | 2026-12-20 | OSCAL is a planned output format, staged: an AI RMF profile first, then a component definition, then assessment artifacts. | No machine-readable output; full OSCAL at once. | Staging keeps each artifact validated before the next depends on it. | Proposed |
| P8 | 2026-12-20 | Experiments call inference directly, with no agent framework, database or dashboard. | An agent framework or an evaluation platform. | The experiments test governance controls, not frameworks, and fewer moving parts make results easier to trust. | Proposed |
| P9 | 2026-12-20 | No new CIS-derived data. Third-party material is referenced, not copied. Public exercises use synthetic data. | Reproducing third-party text; publishing real operational examples. | Licensing and confidentiality. | Proposed |
| P10 | 2026-12-20 | The policy, standard, risk scenario and model card architecture stays. Other published policy suites serve as gap checks. | Adopting another suite's structure. | The architecture suits the small-team audience the Cookbook serves. | Proposed |
| P11 | 2026-12-20 | The evaluation harness is written in-house. Published evaluation frameworks are cited as design references; no code is copied. | Forking or depending on an existing framework. | Governance acceptance needs mandatory checks without score averaging, stable case identifiers and minimized retention. | Proposed |
| P12 | 2026-12-20 | Assurance claims rest on deterministic controls, and each kind of evidence is claimed only for what it establishes. Sampling measures model behavior. | Assurance from sampled model evaluations alone. | With zero failures in n independent trials sharing a common failure probability, the one-sided 95% upper confidence bound on that probability is approximately 3/n. Unit tests show how the control behaves on specified inputs. | Proposed |

---

## 7. Operations

| Concern | Approach |
|---|---|
| Deploy | A change reaches `main` through a pull request the owner merges. A release is a GitHub release archived on Zenodo as a new version of the concept record. |
| Run | Invoke rmf-compare on demand. Only explicit acquisition accesses the network. |
| Observe | Verify receipts, source identity, complete membership and output hashes. A failed check preserves previous evidence. |
| Recover | Git history for content; Zenodo for every release. |

---

## 8. Risks and open questions

| Item | Kind | Owner | Next step |
|---|---|---|---|
| Some published mappings and risk scenarios disagree with the standards, for example on logging and retention | risk | Donald Fountain | Correction backlog, one reviewed change at a time |
| Schema validation is documented but not implemented | risk | Donald Fountain | On the correction backlog; not yet on the roadmap |
| SI RMF 2.0 is an initial public draft | question | Donald Fountain | Migration analysis before anything is adopted |
| Twelve architectural decisions in section 6 are Proposed | question | Donald Fountain | Owner review |

---

## 9. Change history

| Date | Spec | Sections changed |
|---|---|---|
| 2026-12-20 | 2026-12-20-cookbook-spec-02-rmf-compare | 1 to 5, 7 and 9. Offline tool, data boundaries and review limits. |
| 2026-12-20 | 2026-12-20-cookbook-spec-01a-review-fixes | Design status, 5, 6 (L1), 8, frontmatter |
| 2026-12-20 | 2026-12-20-cookbook-spec-01-repository-refresh | All (created) |
