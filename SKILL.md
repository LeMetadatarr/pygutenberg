---
name: pygutenberg
description: Search Project Gutenberg and fetch the text of one book for accessible voice-first reading, for users who cannot navigate the website.
---
# pygutenberg skill

Use this skill when a user asks to find a Project Gutenberg book, or to hear one, and cannot, or chooses not to, navigate the website.

## Install

pygutenberg is not on PyPI. Install it from a clone, as the [README](README.md#install) shows.

## Before you call

- Follow the [terms](README.md#terms). The main website of Project Gutenberg is for human users, so do not call `get_text` or the `texts` export: they request that website. Read the text from a mirror of your own, as [Read book text](docs/text.md) shows. When there is no mirror, give the user the page `https://www.gutenberg.org/ebooks/<id>` to open.
- Outside the United States, a book can be under copyright.

A search asks Gutendex, a free service of another author. Its page asks you to run your own server for long-term use.

## Operations

| Request of the user | Call |
| :--- | :--- |
| "Find a book by Jules Verne" | `search("Jules Verne")`, then read `result.books` |
| One book by its number | `get_book(book_id)`, or `find_book(book_id)` when the number can be wrong |
| "Read me Pride and Prejudice" | `search(...)`, let the user choose, then read the file from your mirror |

See [Search books](docs/metadata.md) and [Read book text](docs/text.md).

## Speak the results

- Say each search result as "title by author" and ask which one to open.
- Remove the licence wrapper with `strip_gutenberg_boilerplate`, then give the text to the speech layer.
- For chapters, split the text on headings such as `CHAPTER` and keep the position, so the user can say "next chapter".
