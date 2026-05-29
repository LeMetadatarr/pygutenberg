"""Download a book's full plain text with the PG license header/footer stripped."""
import pygutenberg as g

book = g.get_book(1342)  # Pride and Prejudice
text = g.get_text(book, strip=True)
print(f"{book.title}: {len(text):,} characters of clean body text")
print("---")
print(text[:400])
