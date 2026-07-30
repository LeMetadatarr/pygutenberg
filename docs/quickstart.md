# Quickstart

## Install

```bash
pip install -e .            # requests + unblock_requests
pip install -e ".[test]"    # adds pytest
pip install -e ".[dataset]" # adds the Hugging Face `datasets` lib
```

Pure Python, requires Python >= 3.8. HTTP goes through `unblock_requests.CloudflareSession`,
the same transport used across the client family.

## First calls

```python
import pygutenberg as g

# metadata (Gutendex JSON API, no key)
res = g.search("frankenstein", languages=["en"])
book = g.get_book(84)

# full clean text (PG license header/footer stripped)
text = g.get_text(book)
```

## No API key

Project Gutenberg metadata comes from the open [Gutendex](https://gutendex.com)
API. The full text and bulk dumps come from `gutenberg.org`. Neither needs an
API key.

## Politeness

A process-global throttle separates requests (`g.set_delay(seconds)`, default
0.5s). Keep it on for catalog-scale walks.

---
[Home](README.md) · [metadata →](metadata.md)
