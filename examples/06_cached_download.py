"""Download the full catalog once into the cache dir, then stream it from disk.

Cache location: ``$PYGUTENBERG_CACHE`` or ``~/.cache/pygutenberg``.
"""
from pygutenberg import bulk

print("cache dir:", bulk.cache_dir())
path = bulk.download_catalog()      # streamed to disk in blocks; reused next time
print("catalog at:", path)

count = sum(1 for _ in bulk.stream_catalog(use_cache=True))
print(f"{count:,} ebooks in the catalogue")
