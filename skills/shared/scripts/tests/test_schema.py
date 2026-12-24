import unittest

import helpers
from keellib import schema


RECORDS = {r["id"]: r for r in (
    {"id": "F-1"}, {"id": "F-2"}, {"id": "REQ-1", "goal": "F-1"}, {"id": "REQ-2", "goal": "F-2"},
    {"id": "AC-1", "req": "REQ-1"}, {"id": "AC-2", "req": "REQ-2"}, {"id": "BUG-2026-12-23-login-500"}, {"id": "T-2"})}


def errs(**kw):
    task = {**helpers.card_record("T-1", ["AC-1"], batch="F-1"), **kw}
    return schema.validate("task", task, RECORDS.get)


class TaskTest(unittest.TestCase):
    def test_valid_default(self):
        self.assertEqual(errs(), [])

    def test_cancelled_needs_reason(self):
        self.assertIn("cancel_reason", errs(status="已取消")[0])
        self.assertEqual(errs(status="已取消", cancel_reason="需求撤了"), [])

    def test_paths_are_not_refs(self):
        card = {"files": ["docs/T-9 说明.md"], "record": "docs/devdocs/audit/T-9/"}
        self.assertEqual(errs(**card), [])
        self.assertEqual(schema.refs_in("task", card), set())
        self.assertIn("T-9 不存在", errs(description="见 T-9")[0])

    def test_exploration_mode_not_null(self):
        self.assertIn("exploration_mode", errs(exploration_mode=None)[0])
        self.assertEqual(errs(exploration_mode=False), [])

    def test_status_enum(self):
        self.assertTrue(errs(status="乱写"))

    def test_title_cap_counts_chars(self):
        self.assertEqual(errs(title="中" * 80), [])
        self.assertTrue(errs(title="中" * 81))

    def test_rendered_fields_capped(self):  # 进视图的字段有上限
        for f, cap in (("layer", 80), ("record", 200)):
            self.assertEqual(errs(**{f: "中" * cap}), [], f)
            self.assertTrue(errs(**{f: "中" * (cap + 1)}), f)

    def test_test_exempt_reason_cap(self):
        self.assertEqual(errs(test_exempt_reason="x" * 200), [])
        self.assertTrue(errs(test_exempt_reason="x" * 201))

    def test_audit_done_needs_ext_review(self):
        self.assertTrue(errs(review_profile="audit", status="已完成"))
        self.assertEqual(errs(review_profile="audit", status="已完成", ext_review_state="EXT_REVIEWED"), [])
        for profile in ("fast", "guarded", "audit"):
            self.assertTrue(errs(review_profile=profile, status="已完成", ext_review_state="EXT_BLOCKED"))
            self.assertEqual(errs(review_profile=profile, status="review_pending", ext_review_state="EXT_BLOCKED"), [])

    def test_refs_deduplicated(self):
        self.assertEqual(schema.clean("task", "refs", ["AC-1", "AC-2", "AC-1"]), ["AC-1", "AC-2"])

    def test_depends_on(self):
        self.assertTrue(errs(depends_on=["T-9"]))
        self.assertTrue(errs(depends_on=["T-1"]))
        self.assertEqual(errs(depends_on=["T-2"]), [])

    def test_derived_from(self):
        self.assertTrue(errs(derived_from="T-9"))
        self.assertEqual(errs(derived_from="T-2"), [])

    def test_commit_ref(self):
        self.assertTrue(errs(commits=[{"ref": "bad", "note": ""}]))
        self.assertEqual(errs(commits=[{"ref": "app@" + "a" * 40, "note": "x"}]), [])

    def test_commit_kind_test_valid(self):
        self.assertEqual(errs(commits=[{"ref": "app@abcdef1", "note": "n", "kind": "test"}]), [])

    def test_commit_kind_unknown_rejected(self):
        self.assertIn("commits[].kind", errs(commits=[{"ref": "app@abcdef1", "note": "n", "kind": "code"}])[0])
        self.assertIn("commits[].kind", errs(commits=[{"ref": "app@abcdef1", "note": "n", "kind": "integration"}])[0])

    def test_unknown_key(self):
        for f in ("titel", "source", "milestone"):
            self.assertIn(f"`{f}`", errs(**{f: "x"})[0])

    def test_refs_and_batch(self):
        self.assertIn("F-1、F-2", errs(refs=["AC-1", "AC-2"])[0])
        self.assertIn("`batch`", errs(batch="T-1")[0])
        self.assertEqual(errs(refs=["BUG-2026-12-23-login-500"], batch="T-1"), [])

    def test_description_required(self):
        self.assertIn("`description`", errs(description=None)[0])

    def test_review_profiles_and_pending(self):
        self.assertEqual(errs(review_profile="move"), [])
        self.assertEqual(errs(status="review_pending"), [])

    def test_commit_shape(self):
        for bad in ("x", ["x"], [{"ref": "r@abcdef1\n", "note": "n"}], [{"ref": "r@abcdef1", "note": "n" * 201}]):
            self.assertTrue(errs(commits=bad), bad)

    def test_id_trailing_newline(self):
        self.assertTrue(errs(id="T-1\n"))

    def test_error_format(self):
        self.assertIn("；", errs(status="乱写")[0])


class RecordTest(unittest.TestCase):
    def test_only_list_fields_accept_empty_list(self):
        for kind, fields in schema.FIELDS.items():
            for f, spec in fields.items():
                if schema.tool_owned(kind, f):
                    continue
                rec = {**schema.blank(kind), f: []}
                own = [e for e in schema.validate(kind, rec, lambda _: None) if e.startswith(f"`{f}`")]
                with self.subTest(kind=kind, field=f):
                    self.assertEqual(bool(own), spec.type not in ("texts", "refs", "rules", "steps") or spec.required, own)
                    if spec.type not in ("texts", "refs", "rules", "steps"):
                        self.assertNotIn("必填且不能为空", "".join(own))


class DescribeTest(unittest.TestCase):
    def test_describe_lists_all_fields(self):
        for kind, fields in schema.FIELDS.items():
            out = schema.describe(kind)
            for f in fields:
                self.assertIn(f, out)

    def test_cli(self):
        code, out, _ = helpers.run_keel("/nonexistent", "schema", "task")
        self.assertEqual(code, 0)
        self.assertIn("review_profile", out)
        self.assertRegex(out, r"(?m)^refs：.*AC / BUG.*必填")
        self.assertRegex(out, r"(?m)^status：.*keel task set")
        self.assertNotRegex(out, r"(?m)^(source|milestone)：")



if __name__ == "__main__":
    unittest.main()
