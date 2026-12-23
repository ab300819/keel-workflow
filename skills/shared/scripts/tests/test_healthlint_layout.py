import importlib.util
import os
import tempfile
import unittest

import helpers  # noqa: F401  把 scripts 加进 sys.path
from keellib import layout

HL = os.path.join(helpers.SCRIPTS, "..", "..", "pipeline", "scripts", "health-lint.py")


def load_health_lint():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("health_lint", HL)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class HealthLintLayoutTest(unittest.TestCase):
    def scan(self, files: dict) -> list:
        hl = load_health_lint()
        with tempfile.TemporaryDirectory() as root:
            dd = os.path.join(root, "docs", "devdocs")
            for rel, text in files.items():
                p = os.path.join(dd, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8") as f:
                    f.write(text)
            return [(x["rule_id"], x["file"]) for x in hl.scan_layout(root, dd, layout.load_layout())]

    def test_split_index_uses_k6_row(self) -> None:
        main, split = "04-dev-tasks.md", "04-dev-tasks-api.md"
        self.assertIn(("layout/unregistered-split", "docs/devdocs/" + split),
                      self.scan({main: "# 主\n", split: "x\n"}))
        self.assertNotIn("layout/unregistered-split",
                         [r for r, _ in self.scan({main: "# 主\n" + split + "\n", split: "x\n"})])


if __name__ == "__main__":
    unittest.main()
