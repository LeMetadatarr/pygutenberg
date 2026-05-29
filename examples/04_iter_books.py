"""Paginate the API, following the ``next`` cursor, bounded for safety."""
import pygutenberg as g

# Walk up to 50 English science-fiction books across pages.
for i, book in enumerate(g.iter_books(topic="science fiction", languages=["en"], limit=50)):
    print(f"{i:>3}  {book.id:>6}  {book.title}")
