import unittest

from pdf_handoff.core import Page, audit_note, compact_pages, gpt_handoff, pack_pages, select_pages, split_text

class CoreTests(unittest.TestCase):
    def test_page_selection(self):
        self.assertEqual(select_pages("3,1-2,2,5", 5), [1, 2, 3, 5])
        self.assertEqual(select_pages(None, 3), [1, 2, 3])
        for bad in ("", "0", "6", "3-2", "2,", "a", "1.5"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                select_pages(bad, 5)

    def test_split_keeps_all_characters(self):
        text = "中文abc\n" * 100 + "longword" * 100
        parts = split_text(text, 51)
        self.assertEqual("".join(parts), text)
        self.assertTrue(all(len(part) <= 51 for part in parts))

    def test_packing_respects_strict_limit_and_page_markers(self):
        pages = [Page(1, "hi"), Page(2, "中文" * 400), Page(3, "")]
        chunks = pack_pages(pages, 256)
        self.assertTrue(all(len(text) <= 256 for text, _ in chunks))
        self.assertEqual(set(p for _, ns in chunks for p in ns), {1, 2, 3})
        self.assertTrue(all("[[p:2]]" in text for text, ns in chunks if 2 in ns))
        self.assertEqual(sum(text.count("中文") for text, _ in chunks), 400)
        self.assertIn("No extractable text", "".join(text for text, _ in chunks))

    def test_audit(self):
        result = audit_note("A [[p:1]] B [[p:2-3]] C [[p:x]] D [[p:5]] E [[p:0]] F [[p:3-2]]", [1, 2, 3, 4], [3])
        self.assertEqual(result["citation_count"], 6)
        self.assertEqual(result["cited_text_pages"], [1, 2])
        self.assertEqual(result["uncited_text_pages"], [4])
        self.assertEqual(result["citations_to_empty_pages"], ["[[p:2-3]]"])
        self.assertEqual(result["out_of_scope_citations"], ["[[p:5]]"])
        self.assertEqual(result["malformed_citations"], ["[[p:x]]", "[[p:0]]", "[[p:3-2]]"])

    def test_huge_range_and_blank_note(self):
        self.assertTrue(audit_note("", [1], [])["warnings"])
        self.assertEqual(audit_note("[[p:1-999999999]]", [1], [])["out_of_scope_citations"], ["[[p:1-999999999]]"])

    def test_compact_ranges(self):
        self.assertEqual(compact_pages([1, 2, 3, 5, 7, 8]), "1-3, 5, 7-8")
        self.assertEqual(compact_pages([]), "none")

    def test_handoff_marks_secondary_note(self):
        result = gpt_handoff("sample [[p:1]]", "Test goal", audit_note("sample [[p:1]]", [1], []))
        self.assertIn("unverified secondary note", result)
        self.assertIn("sample [[p:1]]", result)
        self.assertIn("Test goal", result)
