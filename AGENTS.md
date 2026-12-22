# pygutenberg

Python client for Project Gutenberg: Gutendex for records, `gutenberg.org` for the catalog file and book text.

## Map

| Path | Holds |
| :--- | :--- |
| `pygutenberg/book.py` | Search, lookup, text |
| `pygutenberg/bulk.py` | Catalog stream and cache |
| `pygutenberg/models.py` | `Book`, `Person`, `SearchResult` |
| `pygutenberg/transport.py` | Session and delay |
| `pygutenberg/dataset.py` | `books` and `texts` export |
| `pygutenberg/ids.py` | External ID dict and URL parser |
| `tests/` | Tests and fixtures |
| `docs/fixtures/` | Responses for the examples of the docs |

## Commands

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow -e ".[test]"
pytest -m "not live"
git clone https://github.com/LeMetadatarr/.github ../.github  # once
python ../.github/scripts/check_examples.py
```

The examples of the README and `docs/` are checked by the shared checker in [LeMetadatarr/.github](https://github.com/LeMetadatarr/.github). CI calls it in `.github/workflows/docs.yml`.

## Rules

- Never hold the whole catalog in memory: `stream_catalog` yields one row at a time.
- Tests marked `live` use the network. All other tests and the docs checks do not.
- Keep tests and examples off the main website of Project Gutenberg: its terms keep it for human users.
- A model change changes the table in `docs/metadata.md`.
- Never edit `pygutenberg/version.py` or `CHANGELOG.md`. The release workflows write them.
