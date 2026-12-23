# Provenance

## Sources

| data | endpoint | key |
| --- | --- | --- |
| book metadata | `https://gutendex.com/books/` (Gutendex open JSON API) | none |
| full plain text | `https://www.gutenberg.org/cache/epub/<id>/pg<id>.txt` | none |
| bulk catalog | `https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv` | none |
| per-book RDF (future) | `https://www.gutenberg.org/cache/epub/feeds/rdf-files.tar.bz2` | none |

All are official, free, no-key endpoints.

## Licensing

The texts are **Project Gutenberg** ebooks — public domain in the United States;
verify the copyright status in your own jurisdiction before redistribution.
Gutendex metadata is derived from the Project Gutenberg catalog.

The Project Gutenberg trademark and the boilerplate license header/footer carry
their own terms. This client **strips** that header/footer from `texts`-config
bodies to produce the clean work text; if you redistribute the texts under the
Project Gutenberg name and trademark, the full PG License applies — retain the
boilerplate (`get_text(..., strip=False)`) in that case.

See https://www.gutenberg.org/policy/permission.html and
https://www.gutenberg.org/policy/license.html.

## Conduct

Access is rate-limited (`set_delay`, default 0.5s). HTTP flows through
`unblock_requests.CloudflareSession` for uniformity across the client family;
neither Gutendex nor gutenberg.org requires anti-bot handling in normal use.
Bulk dumps are streamed, not hammered;
prefer the cached catalog download over repeated full pulls. Project Gutenberg
asks automated clients to use the bulk feeds rather than crawling page-by-page —
this library honours that by streaming the published dumps.
