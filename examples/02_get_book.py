"""Fetch one book's metadata by its Gutenberg ebook id."""
import pygutenberg as g

book = g.get_book(84)
print("title       ", book.title)
print("authors     ", book.author_names)
print("languages   ", book.languages)
print("subjects    ", book.subjects[:3])
print("bookshelves ", book.bookshelves)
print("downloads   ", book.download_count)
print("text url    ", book.text_url)
