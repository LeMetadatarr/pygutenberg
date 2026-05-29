# TODO

- Wire `.github/workflows/` to the `OpenVoiceOS/gh-automations` reusable workflows
  (referenced `@dev`): PR->`dev` alpha, release PR->`master`. Not yet added.
- Add a per-book RDF dump reader (`rdf-files.tar.bz2`) for richer metadata than
  the CSV catalog exposes (LoC subjects, agent links), streamed via
  `tarfile` + `xml.etree.iterparse` with element clearing.
- Publish the `books` / `texts` datasets to Hugging Face with the streaming
  builders in `docs/dataset.md`.
- LibriVox cross-link: helper to resolve a `gutenberg_id` to LibriVox recordings
  for text<->audio alignment.
