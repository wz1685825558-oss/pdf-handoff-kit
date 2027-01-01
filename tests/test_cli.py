import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

def make_sample(path: Path):
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})
    })
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 72 720 Td (A source fact: water freezes at 0 C.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.add_blank_page(width=612, height=792)
    writer.write(path)

def run_cli(*args):
    return subprocess.run([sys.executable, "-m", "pdf_handoff", *map(str,args)], capture_output=True, text=True, encoding="utf-8")

class CliTests(unittest.TestCase):
    def test_full_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf, out, note, handoff = [root / name for name in ("demo.pdf", "out", "note.md", "handoff.md")]
            make_sample(pdf)
            result = run_cli("extract", pdf, "-o", out, "--max-chars", "256")
            self.assertEqual(result.returncode, 0, result.stderr)
            m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m["total_pages"], 2)
            self.assertEqual(m["empty_pages"], [2])
            self.assertEqual(m["source_sha256"], hashlib.sha256(pdf.read_bytes()).hexdigest())
            texts = []
            for entry in m["chunks"]:
                data = (out / entry["file"]).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"])
                texts.append(data.decode("utf-8"))
            self.assertIn("water freezes", "".join(texts))
            self.assertIn("[[p:1]]", "".join(texts))
            self.assertIn("No extractable text", "".join(texts))
            note.write_text("Water freezes at 0 C. [[p:1]]", encoding="utf-8")
            result = run_cli("audit", note, "--manifest", out / "manifest.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["cited_text_pages"], [1])
            result = run_cli("handoff", note, "--manifest", out / "manifest.json", "-o", handoff)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("unverified secondary note", handoff.read_text(encoding="utf-8"))
            # A blank PDF page cannot substantiate extracted-text evidence.
            note.write_text("Unfounded fact [[p:2]]", encoding="utf-8")
            result = run_cli("audit", note, "--manifest", out / "manifest.json")
            self.assertEqual(result.returncode, 2)
            # Existing output directories and files are never overwritten.
            self.assertNotEqual(run_cli("extract", pdf, "-o", out).returncode, 0)
            self.assertNotEqual(run_cli("handoff", note, "--manifest", out / "manifest.json", "-o", handoff).returncode, 0)

    def test_invalid_page_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_sample(root / "demo.pdf")
            result = run_cli("extract", root / "demo.pdf", "-o", root / "out", "--pages", "4")
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((root / "out").exists())
