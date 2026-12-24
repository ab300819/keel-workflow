import unittest

import helpers  # noqa: F401  （把 keellib 加进 sys.path）
from keellib import ids, store


class IdsTest(unittest.TestCase):
    def test_registry(self) -> None:
        self.assertEqual({k.prefix for k in ids.KINDS},
                         {"F", "M", "REQ", "AC", "Q", "TC", "T", "BUG", "ADR", "BL"})
        self.assertEqual(ids.by_kind("case").rel_dir, "state/cases")

    def test_kind_of(self) -> None:
        for rid, kind in (("T-3", "task"), ("TC-3", "case"), ("BUG-2026-12-23-login-2", "bug"),
                          ("ADR-2026-12-23-" + "a" * 40 + "-2", "adr")):
            found = ids.kind_of(rid)
            self.assertEqual(found.kind if found else None, kind, rid)
        for rid in ("BUG-3", "REQ-2026-12-23-abc", "UT-1", "REQ-3a", "T-1\n"):
            self.assertIsNone(ids.kind_of(rid), rid)

    def test_find_refs(self) -> None:
        self.assertEqual(
            ids.find_refs("见 REQ-9 与 UTF-8、SHA-256、`AC-3`、BUG-2026-12-23-login-timeout"),
            ["REQ-9", "BUG-2026-12-23-login-timeout"])
        self.assertEqual(ids.find_refs("见AC-1和T-2，再看AC-1\n```\nT-9\n```\n"), ["AC-1", "T-2"])

    def test_code_span_stops_at_blank_line(self) -> None:
        self.assertEqual(ids.find_refs("落单的 ` 反引号\n\n见 REQ-9\n\n又一个 ` 在这"), ["REQ-9"])
        self.assertEqual(ids.find_refs("```\nT-1\n\nT-2\n```\n见 T-3，``a ` T-4`` 与 `T-5\n跨行`"), ["T-3"])

    def test_code_span_stops_at_keel_marker(self) -> None:
        marker = "<!-- keel:section 背景 required -->"
        text = f"落单的 ` 反引号\n{marker}\n## 背景\n又一个 ` 在这"
        self.assertEqual(ids.strip_code(text), text)

    def test_crlf_and_tilde_fence(self) -> None:
        for text, refs in (("落单的 ` 反引号\n\n见 REQ-9\n\n又一个 ` 在这", ["REQ-9"]), ("~~~\nT-1 `\n~~~\n见 T-3 `", ["T-3"]),
                           ("```\nT-1\n~~~\nT-2\n```\nT-3", ["T-3"])):
            self.assertEqual(ids.find_refs(text), refs)
            self.assertEqual(ids.find_refs(text.replace("\n", "\r\n")), refs)

    def test_url_and_comment_are_not_refs(self) -> None:
        for text, refs in (("见 https://x.test/browse/REQ-123，另见 AC-1", ["AC-1"]), ("<http://x.test/T-1>AC-1", ["AC-1"]),
                           ("(https://x.test/a_(b)/T-1)AC-1", ["AC-1"]), ("| https://x.test/T-1|AC-1 |", ["AC-1"]),
                           ("[AC-1](../a_(b)/T-1.md)、[x](T-2 \"T-3\")AC-2", ["AC-1", "AC-2"]),
                           ("[需求]: ./REQ-1\n[^1]: AC-1", ["AC-1"]), ("<!-- T-1\n\nT-2 -->AC-1", ["AC-1"]),
                           ("`<!--` AC-1 `-->`", ["AC-1"])):
            self.assertEqual(ids.find_refs(text), refs, text)

    def test_fullwidth_digits_not_ids(self) -> None:
        self.assertIsNone(ids.kind_of("REQ-９"))
        self.assertEqual(ids.find_refs("见 REQ-９"), [])

    def test_unknown_kind(self) -> None:
        with self.assertRaises(store.KeelError) as cm:
            ids.by_kind("nope")
        self.assertIn("goal", str(cm.exception))

    def test_dated_id(self) -> None:
        taken = {"ADR-2026-12-23-auth"}
        self.assertEqual(ids.dated_id("ADR", "2026-12-23", "auth", taken), "ADR-2026-12-23-auth-2")
        taken.add("ADR-2026-12-23-auth-2")
        self.assertEqual(ids.dated_id("ADR", "2026-12-23", "auth", taken), "ADR-2026-12-23-auth-3")
        for slug in ("Ab", "a", "a" * 41):
            with self.assertRaises(store.KeelError):
                ids.dated_id("ADR", "2026-12-23", slug, set())


if __name__ == "__main__":
    unittest.main()
