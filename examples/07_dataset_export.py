"""Export tiny ``books`` and ``texts`` JSONL datasets (bounded with limit)."""
from pygutenberg import dataset

n = dataset.export_jsonl("gutenberg_books.jsonl", config="books", limit=100)
print(f"books config -> gutenberg_books.jsonl ({n} records)")

# texts config fetches each body over HTTP; keep the smoke run small.
m = dataset.export_jsonl("gutenberg_texts.jsonl", config="texts", limit=3)
print(f"texts config -> gutenberg_texts.jsonl ({m} records, full stripped bodies)")
