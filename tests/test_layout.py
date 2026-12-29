import unittest
from itertools import product

from cell_table_layout import TableLayout, display_width, pad_cell, split_at_starts


class LayoutTests(unittest.TestCase):
    def test_reference_widths(self):
        for text, width in [
            ("A가B", 4), ("東京", 4), ("Ａ", 2), ("é", 1), ("e\u0301", 1),
            ("가", 2), ("🇰🇷", 2), ("👩🏾‍💻", 2), ("1️⃣", 2), ("Ω", 1),
            ("", 0), ("a\tb", 3), ("x\r\n", 3),
        ]:
            with self.subTest(text=text):
                self.assertEqual(display_width(text), width)
                self.assertEqual(pad_cell(text, width + 1), text + " ")
                self.assertEqual(pad_cell(text, 0), text)

    def test_known_row(self):
        layout = TableLayout([4, 3, 2], gap=2)
        row = "가    e\u0301    OK"
        self.assertEqual(layout.width, 13)
        self.assertEqual(layout.format_row(["가", "e\u0301", "OK"]), row)
        self.assertEqual(layout.parse_row(row), ["가", "e\u0301", "OK"])

    def test_round_trip(self):
        corpus = ["", " A", "a b", "한", "가", "e\u0301", "😀", "🇯🇵", "👩‍💻", "東京"]
        for gap in (0, 1, 3):
            layout = TableLayout([4, 4], gap=gap)
            for cells in product(corpus, repeat=2):
                line = layout.format_row(cells)
                self.assertEqual(display_width(line), 8 + gap)
                self.assertEqual(layout.parse_row(line), list(cells))
                self.assertEqual(layout.parse_row(line.rstrip(" "), allow_short=True), list(cells))

    def test_legacy_boundaries(self):
        self.assertEqual(split_at_starts("e\u0301Z", [0, 1]), ["e\u0301", "Z"])
        self.assertEqual(split_at_starts("👩‍💻Z", [0, 1, 2]), ["👩‍💻", "", "Z"])
        self.assertEqual(split_at_starts("A가Z", [1, 2, 8]), ["가", "Z", ""])
        self.assertEqual(split_at_starts("abc", [0, 0, 2]), ["", "ab", "c"])
        self.assertEqual(split_at_starts("abc", []), [])
        for starts in ([-1], [1, 0], [False], [1.0]):
            with self.assertRaises(ValueError):
                split_at_starts("xyz", starts)

    def test_reject_ambiguous_or_malformed_rows(self):
        layout = TableLayout([1, 1], gap=1)
        for row in ("abc", " x ", "가 ", "a b!", "a\tb", "a\nb", "a\x00b", "a\u2028b", "a b "):
            with self.subTest(row=row), self.assertRaises(ValueError):
                layout.parse_row(row, allow_short=True)
        with self.assertRaises(ValueError):
            layout.parse_row("A")
        self.assertEqual(layout.parse_row("A", allow_short=True), ["A", ""])

    def test_lossy_format_is_rejected(self):
        for cells in (["a ", "b"], ["a", "\t"], ["a"], ["가", "b"], ["a", "\u0301"], "ab"):
            with self.subTest(cells=cells), self.assertRaises(ValueError):
                TableLayout([1, 1]).format_row(cells)

    def test_schema(self):
        widths = [1, 3]
        layout = TableLayout(widths)
        widths[0] = 10
        self.assertEqual(layout.width, 4)
        for invalid in ([], [0], [-1], [True], [1.2]):
            with self.assertRaises(ValueError):
                TableLayout(invalid)
        with self.assertRaises(ValueError):
            TableLayout([2], gap=-1)
