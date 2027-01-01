# PDF Handoff Kit

**Extract locally. Cite physical pages. Transfer only the context you need.**

A small, local-first CLI for using one AI to read a long PDF and another AI to
reason about the distilled notes. It doesn't call an AI API, require a model
subscription, or upload documents. It creates bounded, page-addressable
Markdown chunks, an inventory, and reusable prompts. A citation audit catches
out-of-range references and missing or unreadable pages before handoff.

[中文说明](README.zh-CN.md)

### Why?

Copying a whole long PDF between AI tools repeats processing and makes it
hard to locate the original evidence. A compact note with physical page
references lets the next AI reason about the relevant context and request
only the pages it needs. This can reduce input size; actual usage or monetary
savings depend on the selected service, model and task.

### Installation

Python 3.10+ is required.

```sh
python -m pip install .
```

The command is `pdf-handoff`. If it isn't on PATH, replace it with
`python -m pdf_handoff` throughout. On Windows, `py -m pip install .`
and `py -m pdf_handoff` are alternatives.

### Try the bundled synthetic example

```sh
python -m pdf_handoff extract examples/sample.pdf -o demo
python -m pdf_handoff audit examples/notes.md --manifest demo/manifest.json
python -m pdf_handoff handoff examples/notes.md --manifest demo/manifest.json -o demo/handoff.md
```

The bundled two-page PDF is generated solely for demonstration. The second
page is intentionally blank, so the extraction warning is expected.

### Workflow

1. **Prepare the source.** The following exports all pages into a fresh
   folder called `output`. Add `--pages 1-10,25,40-42` to limit the scope.

   ```sh
   pdf-handoff extract textbook.pdf -o output --max-chars 24000 --goal "Review for an exam"
   ```

   Output includes `chunk-001.md` etc., `manifest.json` (source hash,
   chunk hashes, selected pages and pages with no extractable text), and
   `gemini-prompt.md` (also works with other source-reading AIs).

2. **Read with the first AI.** Supply the chunks you need and the generated
   prompt, or supply the original PDF with that prompt. Save the resulting
   note as UTF-8 Markdown, e.g. `notes.md`. Ask the model to use citations
   such as `[[p:7]]` or `[[p:7-9]]`. Page numbers are one-based **physical
   PDF pages**, not the numbers printed in the footer.

3. **Audit the note.**

   ```sh
   pdf-handoff audit notes.md --manifest output/manifest.json
   ```

   This lists cited and uncited text pages, malformed and out-of-scope
   citations, and references to pages with missing text. An exit code of 2
   indicates no citations or a citation issue. It neither verifies factual
   claims nor requires every page to be cited; selective notes can be valid.

4. **Create a handoff for the next AI.**

   ```sh
   pdf-handoff handoff notes.md --manifest output/manifest.json -o gpt-note.md --goal "Explain the material and make a revision plan"
   ```

   Open or upload `gpt-note.md` into the next AI. If a claim is uncertain,
   return to the original PDF before relying on it.

### Limitations

- Image-only or scanned PDFs require OCR or visual review; text extraction
  does not recover images, tables, equations, or reading order reliably in
  every layout. Check important material against the original PDF.
- Chunk size is measured in Unicode characters including page markers, not
  exact model tokens. It is a size boundary, not an estimate of API cost.
- Page citations only establish reference validity, not correctness of
  quotations or claims; the first AI may still hallucinate.
- Encrypted PDFs are unsupported. The new output directory/file requirement
  avoids accidental overwrite. Always handle sensitive source material
  according to its authorization and the receiving AI's privacy terms.
- The package makes no AI or network calls at runtime. Installing the
  dependency may require internet access.

### Development and contribution

```sh
python -m pip install .
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for reporting real documents' extraction
issues without publishing private material. See [ROADMAP.md](ROADMAP.md)
for areas where contributions would be useful.

License: MIT.
