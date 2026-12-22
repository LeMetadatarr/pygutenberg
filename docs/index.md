# pygutenberg documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

pygutenberg finds Project Gutenberg books and gives you their records and text as Python values.

To install it and make a first request, see the [quickstart](../README.md#quickstart). Read the [terms](../README.md#terms) first.

## Pages

| Page | What you get there |
| :--- | :--- |
| [Search books](metadata.md) | Gutendex calls, the book record, errors, external IDs |
| [Read book text](text.md) | Download a text, remove the licence, use a mirror |
| [Read the catalog](catalog.md) | Stream the catalog file and export JSONL |
