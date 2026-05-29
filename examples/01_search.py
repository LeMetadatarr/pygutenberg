"""Search Project Gutenberg by free text via the Gutendex API."""
import pygutenberg as g

res = g.search("frankenstein", languages=["en"])
print(f"{res.count} matches")
for book in res:
    print(f"  {book.id:>6}  {book.title}  — {', '.join(book.author_names)}")
