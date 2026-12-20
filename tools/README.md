<!--
---
title: "Cookbook tools"
description: "Offline tools for checking the sources behind the Cookbook."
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

# Cookbook tools

Use [rmf-compare](rmf-compare/README.md) to trace a changed outcome to a publication, a representation or a particular extraction. The tool also finds references in a pinned Git snapshot. It never changes a policy.

## Contents

| Directory | Purpose |
|---|---|
| [rmf-compare](rmf-compare/) | Python CLI, source descriptors, synthetic tests, dependency lock and replay instructions |

The [design](../docs/design.md) describes the publication boundary. Keep source downloads, analysis files, review notes and real examples outside the checkout.
