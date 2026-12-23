"""Build a flat external-id dict from a Book and recover the id from a URL.

The canonical anchor is ``gutenberg_id``; ``id_from_url`` recovers it from any
gutenberg.org URL — the join key for LibriVox text<->audio alignment.
"""
import pygutenberg as g

book = g.get_book(84)
extra = g.book_to_extra(book)
for k, v in extra.items():
    print(f"{k:>26}  {v}")

print()
print("id_from_url(text_url) =", g.id_from_url(extra["gutenberg_text_url"]))
