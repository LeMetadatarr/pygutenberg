"""Memory-safe stream of the bulk catalog dump — first N rows, no full download.

Reads ``pg_catalog.csv`` over HTTP row by row; ``limit`` stops early so this
touches only the first few KB of the ~21 MB dump.
"""
from pygutenberg import bulk

for row in bulk.stream_catalog(limit=10):
    print(f"{row.id:>6}  [{row.language}]  {row.title}  — {', '.join(row.authors) or '(no author)'}")
