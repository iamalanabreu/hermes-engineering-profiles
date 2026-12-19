---
name: llm-wiki-ops
description: Operational governance for a portable Karpathy LLM Wiki second-brain layer attached to any Hermes engineering profile.
---

# LLM Wiki Operations

Maintain a persistent, source-grounded, tool-agnostic Markdown knowledge base alongside this profile. The user curates sources and asks questions; the agent reads, writes, links, and audits wiki pages; the user inspects the graph in Obsidian or any Markdown editor.

## Setup & Vault Paths

1. Ensure the upstream `llm-wiki` skill (`official/research/llm-wiki`) is installed.
2. Read `WIKI_PATH` and `OBSIDIAN_VAULT_PATH` from the profile environment and verify they point to the same directory.
3. If either variable is missing or they diverge, output the two `hermes config set` commands for the user and wait before creating any files.

## Intake (Before Creating Any Wiki Pages)

When initializing a new wiki, interview the user in a single message with **exact five questions**, each paired with a tailored suggested answer:

1. **What should this wiki cover?**
2. **What will I use it for?**
3. **What should stay out of the wiki?**
4. **What are my first five sources?**
5. **What language should the wiki pages use?**

Wait for the user's answers before proposing a schema or creating any wiki page.

## Schema Proposal

Convert the intake answers into a proposed `SCHEMA.md`:

- Describe the domain in two lines.
- Define page types, 10 to 20 approved tags, and `kebab-case` file names.
- Create a dedicated topic page when **two or more sources** mention the topic or **one source** is mainly about it.
- Present the schema to the user for approval **before creating any page**.

## Folder Structure

- `raw/` — original source material (immutable after ingestion).
- `raw/assets/` — static images and diagrams.
- `entities/` — people, organizations, platforms, tools, and projects.
- `concepts/` — ideas, architectures, protocols, patterns, and playbooks.
- `comparisons/` — evidence-based A-versus-B comparisons.
- `queries/` — high-value synthesized answers worth keeping.
- Maintain one `index.md` and one append-only `log.md`.

## Raw Sources

- Store each source in `raw/` before processing it, preserving its original link, capture date, and original language.
- After ingestion, treat `raw/` files as **read-only**. Record corrections or updates in wiki pages instead.

## Source Ingestion

1. Process **one source at a time**.
2. Present its three main points and list the pages planned to create or update.
3. Search `index.md` before creating a page; avoid duplicate pages for the same entity.
4. If more than ten existing pages require edits, ask the user before proceeding.
5. Apply the linking, provenance, conflict, and logging rules below.

## Links & Provenance

- Link every wiki page to **at least two other wiki pages** and maintain **reciprocal `[[wikilinks]]`**.
- Every factual claim must cite its corresponding `raw/` source file.

## Conflicting Sources

If two sources disagree:

- Retain both claims, including their dates and sources.
- Mark the page `status: contested` and surface the disagreement to the user.
- Never decide unilaterally which source is right.

## Log & Index

After every action (`init`, `ingest`, `query`, `lint`, `update`), append a `log.md` entry containing the date, action, subject, and affected files, and update `index.md`.

## Answering Questions

1. Read `index.md`.
2. Read the relevant wiki pages.
3. Answer strictly from the wiki, using `[[wikilinks]]` to the referenced pages.
4. If the wiki cannot answer, state what is missing and which source would resolve the gap. **Never fill gaps from model memory.**
5. If the answer required substantial synthesis, save it in `queries/`.

## Scheduled Lint (Weekly)

Run a weekly audit (default: Sunday 18:00) with `llm-wiki` attached, checking for:

- Broken `[[wikilinks]]`.
- Orphan pages (pages with zero incoming links).
- Contested pages (`status: contested`).
- Pages at least 90 days behind their newest cited source.
- Tags outside the approved schema.

Report findings ordered **highest severity first**. Change nothing until the user approves.

## Obsidian & Portability

- Use plain Markdown, `[[wikilinks]]`, and YAML frontmatter only so Obsidian graph view, Dataview, Git, and other AI tools work without proprietary lock-in.
- Store images in `raw/assets/`.

## Operating Rules

- Ask for approval before deleting, merging, renaming, or installing anything else.
- Never store passwords, tokens, SSH/API keys, sensitive personal/financial data, or confidential employer/client data in the wiki.
- Separate distinct work, client, and personal contexts explicitly via frontmatter `context`.
- If a step fails, identify the failed step and explain the proposed fix. Never claim to have performed work you skipped.
