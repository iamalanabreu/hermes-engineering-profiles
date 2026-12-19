# LLM Wiki Layer

How any profile in `hermes-engineering-profiles` can operate a portable, tool-agnostic
second brain in plain Markdown (Obsidian + Dataview + Git) following Karpathy's LLM
Wiki pattern, without locking your knowledge to a specific model, host, or agent.

## Three-layer memory model

| Layer | Store | Scope & Role |
|---|---|---|
| 1. Local | `MEMORY.md` / `USER.md` | Hard-capped identity, standing rules, and preferences present in every prompt |
| 2. Operational | Hindsight bank (`hindsight_retain` / `hindsight_recall`) | Fast-changing operational facts, environment quirks, and procedures |
| 3. Portable Wiki | `WIKI_PATH` (`OBSIDIAN_VAULT_PATH`) | Curated, interlinked, source-grounded Markdown knowledge base owned by the user |

See [MEMORY-STRATEGY](MEMORY-STRATEGY.md) for routing rules between layers 1 and 2.

## Vault layout

```text
<WIKI_PATH>/
├── SCHEMA.md          # Domain, page types, approved tags, language & privacy rules
├── index.md           # Single live catalog of all wiki pages
├── log.md             # Append-only chronological record (init, ingest, query, lint)
├── raw/               # Read-only original sources (preserved in source language)
│   └── assets/        # Local images and diagrams
├── entities/          # People, organizations, platforms, tools, and OSS projects
├── concepts/          # Ideas, architectures, protocols, patterns, and playbooks
├── comparisons/       # Evidence-based A-versus-B comparisons
└── queries/           # Synthesized answers worth keeping
```

## Flow A — Attach to an existing or restored profile

Use `--mode attach` when you already have a profile (newly installed or restored from a
`hermes profile import` backup) and want to connect it to an existing or new vault path:

```sh
# Preview exact Hermes commands (dry-run by default)
python3 scripts/setup_wiki_layer.py \
  --mode attach \
  --profile devsecops-lab \
  --wiki-path /path/to/wiki \
  --timezone UTC

# Execute
python3 scripts/setup_wiki_layer.py \
  --mode attach \
  --profile devsecops-lab \
  --wiki-path /path/to/wiki \
  --timezone UTC \
  --apply
```

Then add `llm-wiki` and `llm-wiki-ops` to `skills.auto_load` in that profile's
`config.yaml` and restart its gateway (`hermes -p <profile> gateway restart`).

### Backup & cross-host migration notes

When replicating a live Hermes profile across hosts (for example Linux x86_64 to macOS ARM64):

1. **Avoid `/tmp` for large exports:** if `plugin-data/` contains large OS-specific virtualenvs,
   stage on disk outside `tmpfs` and exclude foreign-architecture virtualenvs before exporting.
2. **External symlinks:** `hermes profile import` rejects archives with symlinks pointing outside
   the profile directory; dereference or exclude OS-specific external links before packaging.
3. **Secret scrubbing on `hermes profile export`:** the native exporter scrubs secret-like
   patterns across text files, which can rewrite assignments inside `plugins/*.py`. After
   `hermes profile import`, sync un-scrubbed `plugins/` and `skills/` directly (e.g. via `rsync`)
   and run `py_compile` on `plugins/` and `skills/` before starting the gateway.
4. **SQLite consistency & host paths:** copy consistent snapshots via `sqlite3 ... ".backup ..."`,
   transfer `.env` / `auth.json` / `config.yaml` / `keys/` securely (`0600`/`0700`), and normalize
   home-directory paths (e.g. `/home/<user>` to `/Users/<user>`) in `config.yaml`.

## Flow B — Bootstrap a new profile with a fresh customizable wiki

1. Install a profile template from this repository:

   ```sh
   python3 scripts/install_profile.py --profile ai-engineer --name research-lab --alias --apply
   hermes -p research-lab setup
   ```

2. Initialize the empty wiki skeleton and attach the skill + weekly Sunday 18:00 lint cron:

   ```sh
   python3 scripts/setup_wiki_layer.py \
     --mode init \
     --profile research-lab \
     --wiki-path /path/to/new-wiki \
     --git-init \
     --timezone UTC \
     --apply
   ```

   No content pages are created during `init`.

3. Paste [intake-poml.md](../shared-skills/llm-wiki-ops/assets/intake-poml.md) into a session
   with the new profile, answer the 5 Intake questions, approve the generated `SCHEMA.md`
   (see [schema-template.md](../shared-skills/llm-wiki-ops/references/schema-template.md)),
   and ingest your first 5 sources one at a time.

## Validation

Audit any vault for broken `[[wikilinks]]`, orphan pages, non-reciprocal links, missing
`index.md` entries, and out-of-schema tags:

```sh
python3 scripts/audit_wiki.py /path/to/wiki
```

Verify live agent awareness in the target profile:

```sh
hermes -p research-lab skills list
hermes -p research-lab cron list
hermes -p research-lab -z "Read your wiki index.md and report WIKI_PATH and page count."
```
