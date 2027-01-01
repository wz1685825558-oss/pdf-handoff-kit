"""Command-line interface for PDF Handoff Kit."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from . import __version__
from .core import Page, audit_note, gemini_prompt, gpt_handoff, pack_pages, select_pages, sha256_bytes

def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")

def read_manifest(path: Path) -> dict:
    m = json.loads(path.read_text(encoding="utf-8"))
    if m.get("format") != "pdf-handoff-kit/1":
        raise ValueError("Unsupported manifest format.")
    selected, empty = m.get("selected_pages"), m.get("empty_pages")
    if not isinstance(selected, list) or not all(type(p) is int and p > 0 for p in selected):
        raise ValueError("Invalid selected_pages in manifest.")
    if not isinstance(empty, list) or not all(type(p) is int and p in selected for p in empty):
        raise ValueError("Invalid empty_pages in manifest.")
    return m

def extract(args: argparse.Namespace) -> int:
    from pypdf import PdfReader
    source = Path(args.pdf)
    target = Path(args.output)
    if target.exists():
        raise ValueError(f"Output already exists: {target}. Choose a new folder.")
    reader = PdfReader(source)
    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported. Use an authorized decrypted copy.")
    total = len(reader.pages)
    selected = select_pages(args.pages, total)
    pages = [Page(n, (reader.pages[n-1].extract_text() or "").strip()) for n in selected]
    empty = [p.number for p in pages if not p.text]
    chunks = pack_pages(pages, args.max_chars)
    with source.open("rb") as handle:
        digest = hashlib.sha256()
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    source_hash = digest.hexdigest()
    target.mkdir(parents=True, exist_ok=False)
    entries = []
    for index, (body, page_numbers) in enumerate(chunks, 1):
        name = f"chunk-{index:03d}.md"
        write_text(target / name, body)
        entries.append({"file": name, "pages": page_numbers,
                        "characters": len(body), "sha256": sha256_bytes(body.encode("utf-8"))})
    manifest = {"format": "pdf-handoff-kit/1", "version": __version__,
                "source_name": source.name, "source_sha256": source_hash,
                "total_pages": total, "selected_pages": selected, "empty_pages": empty,
                "max_chars_per_chunk": args.max_chars, "chunks": entries}
    write_text(target / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    write_text(target / "gemini-prompt.md", gemini_prompt(args.goal, selected, empty))
    print(f"Extracted {len(selected)} of {total} pages into {len(chunks)} chunks in {target}.")
    if empty:
        print(f"Warning: {len(empty)} pages have no extractable text; see manifest.json.")
    return 0

def get_audit(args: argparse.Namespace) -> tuple[str, dict]:
    m = read_manifest(Path(args.manifest))
    note = Path(args.note).read_text(encoding="utf-8")
    return note, audit_note(note, m["selected_pages"], m["empty_pages"])

def audit(args: argparse.Namespace) -> int:
    _, result = get_audit(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    failed = result["malformed_citations"] or result["out_of_scope_citations"] or result["citations_to_empty_pages"] or not result["citation_count"]
    return 2 if failed else 0

def handoff(args: argparse.Namespace) -> int:
    note, result = get_audit(args)
    output = Path(args.output)
    if output.exists():
        raise ValueError(f"Output already exists: {output}. Choose a new filename.")
    write_text(output, gpt_handoff(note, args.goal, result))
    print(f"Created {output}; inspect the citation audit before uploading.")
    return 0

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pdf-handoff", description="Package PDF text for an AI-to-AI handoff without calling an API.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("extract", help="Extract page-addressable Markdown chunks and an inventory.")
    e.add_argument("pdf")
    e.add_argument("--output", "-o", required=True, help="A new output directory")
    e.add_argument("--pages", help="Physical PDF page ranges, e.g. 1-5,13,20-24 (default: all)")
    e.add_argument("--max-chars", type=int, default=24000, help="Maximum Unicode characters per chunk, not model tokens")
    e.add_argument("--goal", default="Understand the key concepts", help="Goal for the source-reading AI")
    e.set_defaults(handler=extract)
    for name, handler in (("audit", audit), ("handoff", handoff)):
        a = sub.add_parser(name, help="Check citations" if name == "audit" else "Build a GPT-ready Markdown handoff")
        a.add_argument("note", help="Markdown note using [[p:7]] citations")
        a.add_argument("--manifest", required=True)
        if name == "handoff":
            a.add_argument("--output", "-o", required=True)
            a.add_argument("--goal", default="Answer questions about the source")
        a.set_defaults(handler=handler)
    return p

def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return args.handler(args)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        # A malformed or unsupported PDF can raise library-specific exceptions.
        print(f"Error ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1
