import os
import tempfile
import unittest

import helpers  # noqa: F401  把 scripts 加进 sys.path
from keellib import layout


class LayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        self.rows = layout.load_layout()

    def test_parses_real_doc(self) -> None:
        self.assertGreater(len(self.rows), 20)

    def test_match(self) -> None:
        self.assertIsNotNone(layout.match(self.rows, "audit/T-16/dev-review.md"))
        self.assertIsNone(layout.match(self.rows, "design/x.md"))

    def test_size_gate(self) -> None:
        for rel in ("archive/index.md", "archive/01-requirements-archive.md",
                    "00-feature-log.md", "backlog.md"):
            row = layout.match(self.rows, rel)
            assert row is not None
            self.assertEqual(row.size_gate, "只警告", rel)
        for rel in ("05-bugfix-log.md", "02-system-design.md"):
            row = layout.match(self.rows, rel)
            assert row is not None
            self.assertEqual(row.size_gate, "拦", rel)

    def test_specific_rows_first(self) -> None:
        row = layout.match(self.rows, "audit/T-3/ledger-record.md")
        assert row is not None
        self.assertEqual(row.owner, "keel")
        row = layout.match(self.rows, "archive/2026/foo.md")
        assert row is not None
        self.assertEqual(row.size_gate, "只警告")

    def test_unknown_gate_raises(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write("## 清单\n\n| 相对路径模式 | b | c | d |\n|---|---|---|---|\n| `x.md` | o | — | 拦截 |\n")
            with self.assertRaises(RuntimeError) as cm:
                layout.load_layout(p)
            self.assertIn("x.md", str(cm.exception))

    def test_bad_data_row_raises_with_line(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write("## 清单\n\n| 相对路径模式 | b | c |\n|---|---|---|\n| `ok.md` | o | — |\n| `bad.md` | o | oops |\n")
            with self.assertRaises(RuntimeError) as cm:
                layout.load_layout(p)
            self.assertIn("l.md:6", str(cm.exception))

    def test_old_three_column_table_ok(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write("## 清单\n\n| 相对路径模式 | b | c |\n|---|---|---|\n| `ok.md` | o | — |\n")
            self.assertEqual(layout.load_layout(p)[0].size_gate, "拦")

    def _load(self, body: str) -> list:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write("## 清单\n\n| 相对路径模式 | 属主 | 父 | 体积门 |\n|:--|---|---|---|\n" + body)
            return layout.load_layout(p)

    def test_compact_row_parsed(self) -> None:
        rows = self._load("|`legit.md`|o|—|\n|`b.md`|o|`legit.md`|只警告|\n")
        self.assertEqual([r.size_gate for r in rows], ["拦", "只警告"])
        self.assertEqual(rows[1].parent, "legit.md")

    def test_row_without_backticks_raises(self) -> None:
        with self.assertRaises(RuntimeError) as cm:
            self._load("| `ok.md` | o | — |\n| nobt.md | o | — |\n")
        self.assertIn("l.md:6", str(cm.exception))

    def test_empty_owner_raises(self) -> None:
        with self.assertRaises(RuntimeError) as cm:
            self._load("| `ok.md` | o | — |\n| `x.md` |  | — |\n")
        self.assertIn("l.md:6", str(cm.exception))

    def test_indexed(self) -> None:
        self.assertTrue(layout.indexed("见 04-dev-tasks-api.md", "04-dev-tasks-api.md"))
        self.assertFalse(layout.indexed("无", "04-dev-tasks-api.md"))


if __name__ == "__main__":
    unittest.main()
