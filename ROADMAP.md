<!--
---
title: "Roadmap"
description: "Where the NIST AI RMF Cookbook is headed: v0.3 milestones, tooling and later work"
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-12-20"
version: "0.1"
status: "Draft"
tags:
  - type: reference
  - domain: documentation
  - status: draft
  - framework: [nist-ai-rmf]
related_documents:
  - "[README](README.md)"
  - "[Mission Statement](mission-statement.md)"
---
-->

# 🗺️ Roadmap

Where the Cookbook is headed and what is in progress. Dates are targets, not commitments. Status changes as work lands.

---

## Direction

v0.2 documented how a six-person team governs its use of AI. v0.3 shows that governance working: how we evaluate a provider, authorize a deployment, constrain an agent, measure behavior, keep evidence without creating new exposure, and respond when something changes.

NIST sets the pace. The initial public draft of the SI RMF 2.0 (NIST SP 2400-101) is open for public comment until February 8, 2027, and the v0.3 schedule is built around it. AI RMF 1.0 remains the published baseline the Cookbook implements; the SI RMF 2.0 draft is a migration target, adopted once the comparison is reviewed and NIST publishes a final version.

---

## Milestones

| Milestone | Target | Status |
|-----------|--------|--------|
| v0.2.x corrections and repository refresh | December 2026 to January 2027 | In progress |
| SI RMF 2.0 analysis and public comment | Comment period closes February 8, 2027 | Planned |
| `rmf-compare` source reconciliation | January 2027 | Implemented, review pending |
| `ai-evals` and first experiment | Late January 2027 | Planned |
| `rmf-compare` migration analysis and reference index; second experiment | February 2027 | rmf-compare analysis and index in review. Second experiment planned. |
| OSCAL AI RMF profile | March 2027 | Planned |
| v0.3 release with Zenodo DOI | March 2027 | Planned |
| OSCAL assessment artifacts | Q2 2027 | Planned |

---

## v0.2.x Corrections and Repository Refresh

Fixes to what is already published, before new content is added.

- Agent instructions, README and this roadmap brought current
- Model registry refresh: the DeepInfra open-weight API route, and the access path for each approved service
- Framework crosswalk audit, starting with GOVERN subcategory assignments known to be wrong
- Risk scenarios reconciled with the standards on retention claims, logging, secrets handling and MEASURE references
- Colorado references updated from SB 24-205 to SB 26-189
- FedRAMP terminology updated for the 2026 consolidated rules (Class D, formerly High)
- Model cards that overstate vendor data-handling commitments corrected

## SI RMF 2.0

- Comparison of the initial public draft with AI RMF 1.0, subcategory by subcategory
- Public comments where our operational experience applies
- Cookbook references stay on AI RMF 1.0 until the migration analysis is reviewed; changes then land as tracked updates

## Tooling

Both tools are small, offline-first Python command-line utilities under `tools/`, published with their tests.

- **`rmf-compare`** reconciles the published forms of the AI RMF (PDF, AIRC, CPRT and OSCAL), classifies changes from AI RMF 1.0 to the SI RMF 2.0 draft, and indexes every Cookbook reference to each subcategory, so a change in the framework can be traced to the documents it affects. Source reconciliation comes first (January); the migration analysis and reference index follow (February).
- **`ai-evals`** tests whether AI-assisted operations stay inside their approved boundaries, using synthetic fixtures and deterministic scoring. The first experiments ask whether a model treats an empty log query as proof that nothing happened, and whether its conclusions follow the evidence it is given.

## v0.3 Content

- AI system lifecycle and reassessment triggers
- Vendor, privacy and compelled-disclosure guidance
- Model card restructure: separate records for the model, the service offering that serves it, and the deployment that uses it, with evidence states in place of yes/no assurance claims
- A representative set of cards in place of cards for every model
- Agent authority and explainability standards
- An OSCAL starting point: an AI RMF profile, with one component definition as a stretch goal
- The first experiment published as a case study
- Zenodo release with a DOI

## Later (Q2 2027 and Beyond)

- OSCAL system security plan, assessment plan and assessment results built from Cookbook evidence
- Wider model card modernization
- Further explainability experiments

---

## Not Planned

- Cards for every available model
- Databases, dashboards or hosted services
- Mechanistic interpretability research

---

## How This Roadmap Changes

It is updated when a milestone lands or scope changes. The commit history records earlier versions.
