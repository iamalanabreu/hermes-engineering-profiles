# Customizable `SCHEMA.md` Template

Copy and adapt this template into `<WIKI_PATH>/SCHEMA.md` after completing the 5-question Intake:

```markdown
---
title: "LLM Wiki Schema"
type: schema
status: active
context: general
tags:
  - knowledge-management
  - architecture
created: YYYY-MM-DD
updated: YYYY-MM-DD
---

# LLM Wiki Schema

## Domain
{{Line 1: Scope, target domains, and primary use cases.}}
{{Line 2: Portability, Obsidian/Git compatibility, provenance, and privacy boundaries.}}

## Folder Structure
- `raw/` — original source material (read-only after ingestion).
- `raw/assets/` — static images and diagrams.
- `entities/` — people, companies, platforms, tools, and OSS projects.
- `concepts/` — ideas, architectures, protocols, patterns, and playbooks.
- `comparisons/` — evidence-based A-versus-B comparisons.
- `queries/` — synthesized answers worth keeping.
- `index.md` — single live catalog of all wiki pages.
- `log.md` — single append-only chronological log.

## Page Types & Naming (`kebab-case`, English)
- `raw-source`: `raw/YYYY-MM-DD-<source-slug>.md`
- `entity`: `entities/<entity-slug>.md`
- `concept`: `concepts/<concept-slug>.md`
- `comparison`: `comparisons/<a-slug>-vs-<b-slug>.md`
- `query`: `queries/YYYY-MM-DD-<question-slug>.md`

## Approved Tags (10 to 20)
- Domains: `{{tag-1}}`, `{{tag-2}}`, `{{tag-3}}`, `{{tag-4}}`, `{{tag-5}}`
- Cross-cutting: `architecture`, `security`, `knowledge-management`, `decision-record`, `playbook`

## Language & Privacy Policy
- Syntheses/prose: {{prose_language}}
- Filenames, directories, YAML keys, tags, and code: English (`kebab-case`).
- Raw sources: preserve original language.
- Never store credentials, tokens, SSH/API keys, or confidential employer/client data.
```
