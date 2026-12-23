---
name: pygutenberg
description: Search Project Gutenberg and fetch the text of one book for accessible voice-first reading, for users who cannot navigate the website.
---
# pygutenberg skill

Use this skill when a user asks to find a Project Gutenberg book, or to hear one, and cannot, or chooses not to, navigate the website.

## Install

pygutenberg is not on PyPI. Install it from a clone, as the [README](README.md#install) shows.

## Operations

| Request of the user | Call |
| :--- | :--- |
| "Find a book by Jules Verne" | `search("Jules Verne")`, then read `result.books` |
| One book by its number | `get_book(book_id)`, or `find_book(book_id)` when the number can be wrong |
| "Read me Pride and Prejudice" | `search(...)`, let the user choose, then `get_text(book)` |

See [Search books](docs/metadata.md) and [Read book text](docs/text.md).

## Speak the results

- Say each search result as "title by author" and ask which one to open.
- Remove the licence wrapper with `strip_gutenberg_boilerplate`, then give the text to the speech layer.
- For chapters, split the text on headings such as `CHAPTER` and keep the position, so the user can say "next chapter".
