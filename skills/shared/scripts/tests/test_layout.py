import json
import os
import tempfile
import unittest

import helpers  # noqa: F401  把 scripts 加进 sys.path
from keellib import layout

BEFORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "layout-before.json")
RETIRED = {"00-context.md", "00-feature-log.md", ".health-report.md", ".realign-plan.md", ".runlog.yaml",
           "backlog.md", "state/backlog/x-y.json", "04-dev-tasks-x-y.md",
           "05-bugfix-log.md", "05-insights.md", "insights/INS-1.md", "insights/index.md",
           "adr/index.md", "requirements/F-1.md", "requirements/index.md", "bugs/BUG-1.md", "bugs/d/e/BUG-1.md", "bugs/index.md", "bugs/d/e/index.md"}
ROW = {"path": "x.md", "owner": "o", "parent": None, "lifetime": "项目"}


class LayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        self.rows = layout.load_layout()

    def test_same_matches_as_before(self) -> None:
        with open(BEFORE, encoding="utf-8") as f:
            before = json.load(f)
        for old in before:
            if old["path"] in RETIRED:
                self.assertIsNone(layout.match(self.rows, old["path"]), old["path"])
                continue
            row = layout.match(self.rows, old["path"])
            assert row is not None, old["path"]
            self.assertEqual((row.owner, row.parent), (old["owner"], old["parent"]), old["path"])

    def test_lifetime(self) -> None:
        want = {
            "需求": ("01-requirements.md", "00-progress-report.md", "audit/F-1/review.diff",
                     "state/reqs/REQ-1.json", "state/meta.json"),
            "项目": ("00-baseline.md", "adr/ADR-2026-12-23-x.md", "audit/migration-v3.md",
                     "audit/migration-v3-backlog.md", "archive/a.md",
                     "records/bugs/BUG-2026-12-23-x.json", "records/meta.json"),
        }
        for lifetime, paths in want.items():
            for rel in paths:
                self.assertEqual(layout.lifetime_of(self.rows, rel), lifetime, rel)
        self.assertIsNone(layout.lifetime_of(self.rows, "design/x.md"))

    def test_requirement_volumes(self) -> None:
        for rel, owner in (("01-requirements-background.md", "requirements"), ("01-requirements-F-1.md", "keel"),
                           ("01-requirements-F-1-2.md", "keel")):
            row = layout.match(self.rows, rel)
            assert row is not None, rel
            self.assertEqual((row.owner, row.parent, row.lifetime), (owner, "01-requirements.md", "需求"))

    def test_trailing_double_star(self) -> None:
        for rel, pattern_owner in (("archive/raw/data.bin", "keel"), ("audit/F-1/x/y.bin", "dev-workflow")):
            row = layout.match(self.rows, rel)
            assert row is not None, rel
            self.assertEqual(row.owner, pattern_owner)
        self.assertIsNone(layout.match(self.rows, "archive"))

    def _load(self, data: object) -> list:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            return layout.load_layout(p)

    def test_bad_layout_raises(self) -> None:
        with self.assertRaises(RuntimeError):
            layout.load_layout("/nonexistent/l.json")
        bad: list = [{}, [], ["x.md"], [dict(ROW, lifetime="永久")],
                     [dict(ROW, owner="")], [dict(ROW, parent=1)], [dict(ROW, path="x-<bogus>.md")],
                     [dict(ROW, path="x-{a,b.md")]]
        bad += [[{k: v for k, v in ROW.items() if k != key}] for key in ROW]
        for data in bad:
            with self.subTest(data=data), self.assertRaises(RuntimeError):
                self._load(data)

    def test_indexed(self) -> None:
        self.assertTrue(layout.indexed("见 04-dev-tasks-api.md", "04-dev-tasks-api.md"))
        self.assertFalse(layout.indexed("无", "04-dev-tasks-api.md"))


if __name__ == "__main__":
    unittest.main()
