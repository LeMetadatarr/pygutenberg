# AGENTS.md — pygutenberg

Python client for Project Gutenberg. Metadata comes from the open Gutendex JSON
API (`https://gutendex.com`, no key); full text and the bulk catalog dump come
from `gutenberg.org`. Typed dataclasses, a shared `unblock_requests` transport,
memory-safe bulk streaming, and `books` / `texts` dataset configs.

## Setup

```bash
pip install -e .              # requests + unblock_requests
pip install -e ".[test]"      # adds pytest
pip install -e ".[dataset]"   # adds the Hugging Face datasets lib
```

Pure Python, requires Python >= 3.8.

## Test

```bash
pytest -m 'not live'   # offline, fixture-backed (tests/fixtures/)
pytest -m live         # one live smoke check against the network
```

Offline tests read CSV/text fixtures under `tests/fixtures/`; no network. The
single `live`-marked test fetches one book's metadata and full text.

## Lint/Typecheck

None configured. Source uses `from __future__ import annotations` and `typing`.

## Layout

- `pygutenberg/__init__.py` — public API surface.
- `pygutenberg/transport.py` — shared `CloudflareSession`, throttle (`set_delay`),
  `get_json`, `get_text`, and `stream_lines` / `open_stream` for memory-safe dumps.
- `pygutenberg/models.py` — `Book`, `Person`, `SearchResult` dataclasses (each with
  `as_dict` + `from_api`).
- `pygutenberg/book.py` — `search`, `get_book`, `find_book`, `iter_books`,
  `get_text`, `strip_gutenberg_boilerplate`.
- `pygutenberg/bulk.py` — `stream_catalog` (row-by-row CSV stream), `CatalogRow`,
  cached `download_catalog` / `cache_dir`.
- `pygutenberg/ids.py` — `book_to_extra` / `id_from_url`; canonical `gutenberg_id`
  anchor; produces a flat `str -> str` dict of namespaced external IDs for
  cross-referencing entities across data sources.
- `pygutenberg/dataset.py` — `books` / `texts` configs, `export_jsonl`, HF generators.
- `pygutenberg/_clean.py` — internal string/number helpers.
- `examples/` — runnable scripts; `docs/` — usage docs; `PROVENANCE.md` — sources/licensing.

## Memory safety

The catalog dump (~21 MB CSV, ~75k rows) and any future `.gz`/RDF dump are
**streamed** — `stream_catalog` yields one `CatalogRow` at a time via
`csv.DictReader` over a line iterator; `.gz` is inflated incrementally with
`gzip.GzipFile` over a streaming byte reader. Never load a dump whole. Use
`limit=` for smoke runs and wrap catalogue-scale work in `tools/cap`
(`CAP_MEM=3G CAP_TIME=...`).

## Conventions (org hard rules)

- Branches: work on `dev`, stable on `master`. Never use `main`. `dev` is the
  GitHub default branch.
- Never edit `pygutenberg/version.py`; gh-automations bumps semver from
  conventional-commit prefixes.
- New repos are private by default.
- Commit identity: JarbasAi <jarbasai@mailfence.com>.
- Reference `OpenVoiceOS/gh-automations` reusable workflows at `@dev`.
- No Neon / `neon-*` references.
- No meta-commentary in code/docs/commits/PRs.

## Gotchas

- `text_url` prefers a UTF-8 `text/plain` format from the metadata, else falls
  back to the deterministic `cache/epub/<id>/pg<id>.txt` path.
- `get_book` queries Gutendex `?ids=<id>` and raises `KeyError` on an empty result.
- Throttling and the shared session are process-global module state in
  `transport.py` (`set_delay`/`reset_session`/`use_requests`).
- The `texts` dataset config downloads each body over HTTP. It skips and logs a
  book that is bad for good, and raises on a temporary failure after retries.
- No `.github/workflows/` yet — wiring to gh-automations is a TODO (see TODO.md).
