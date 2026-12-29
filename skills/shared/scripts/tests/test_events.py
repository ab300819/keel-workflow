import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from helpers import (
    CLEAN_ENV,
    SCRIPTS,
    add_card,
    card_record,
    dangling_merge,
    git,
    make_guarded,
    make_project,
    run_keel,
    start_requirement,
)
import keel  # noqa: E402  须在 helpers 把 scripts 加进 sys.path 之后
from keellib import events, install, store, tasks
from keellib.common import dump
from keellib.store import Project

STATE_T1 = "docs/devdocs/state/tasks/T-1.json"
DESIGN = "docs/devdocs/02-system-design.md"
TASKS = "docs/devdocs/04-dev-tasks.md"
CLIENT_SHAPE = ("hookSpecificOutput", "permissionDecision")


class EventsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(self._t.name)

    def event(self, *args: str, root: "str | None" = None) -> str:
        rc, out, err = run_keel(root or self.root, "event", *args)
        self.assertEqual((rc, err), (0, ""))
        for s in CLIENT_SHAPE:  # test_output_has_no_client_shape：所有输出都过这里
            self.assertNotIn(s, out)
        return out

    def result(self, *args: str, root: "str | None" = None) -> "dict[str, str]":
        out = self.event(*args, root=root)
        self.assertEqual(len(out.strip().splitlines()), 1, out)
        d: dict[str, str] = json.loads(out)
        return d

    def migrated(self) -> None:
        start_requirement(self.root)
        add_card(self.root)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "state")

    def write(self, rel: str, text: str, root: "str | None" = None) -> None:
        path = os.path.join(root or self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def skill_repo(self) -> str:
        """无 docs/devdocs/ 的 skill 库（同 checks/test-checks.sh 的 flag-lint 夹具）。"""
        r = os.path.join(self._t.name, "lib")
        os.makedirs(os.path.join(r, "skills", "pipeline", "scripts"))
        git(r, "init", "-q")
        shutil.copy(os.path.join(SCRIPTS, "..", "..", "pipeline", "scripts", "health-lint.py"),
                    os.path.join(r, "skills", "pipeline", "scripts", "health-lint.py"))
        shutil.copytree(SCRIPTS, os.path.join(r, "skills", "shared", "scripts"))
        self.write("skills/x/SKILL.md", "---\nname: y\ndescription: d\n---\n", root=r)
        return os.path.realpath(r)

    # Pre
    def test_pre_edit_denies_state(self) -> None:
        self.migrated()
        d = self.result("pre", "--kind", "edit", "--path", self.root + "/" + STATE_T1, "--client", "t")
        self.assertEqual(d["action"], "block")
        self.assertIn("状态文件只能由 keel 写", d["message"])
        self.assertEqual(self.result("pre", "--kind", "edit", "--path", ".keel/manifest.json", "--client", "t")["action"],
                         "block")
        with open(os.path.join(self.root, ".keel", "gate-log.jsonl"), encoding="utf-8") as f:
            self.assertEqual([json.loads(x)["client"] for x in f], ["t", "t"])

    def blocked(self, path: str) -> bool:
        out = self.event("pre", "--kind", "edit", "--path", path)
        return bool(out) and json.loads(out)["action"] == "block"

    def test_pre_path_aliases_denied(self) -> None:
        self.migrated()
        self.assertTrue(self.blocked(self.root + "/docs/devdocs/State/tasks/T-1.json"))
        os.symlink(os.path.join(self.root, STATE_T1), os.path.join(self.root, "docs", "link.json"))
        self.assertTrue(self.blocked("docs/link.json"))
        self.assertTrue(self.blocked(self.root + "/docs/devdocs/state/x.ipynb"))
        self.assertTrue(self.blocked("docs/devdocs/records/adr/ADR-x.json"))
        self.assertFalse(self.blocked("docs/devdocs/statex/a.md"))

    def test_pre_edit_any_path_blocks(self) -> None:
        self.migrated()
        d = self.result("pre", "--kind", "edit", "--path", "src/a.py", "--path", STATE_T1)
        self.assertEqual(d["action"], "block")
        self.assertEqual(self.event("pre", "--kind", "edit", "--path", "src/a.py"), "")

    def test_pre_shell_human_only(self) -> None:
        d = self.result("pre", "--kind", "shell", "--command", ".keel/bin/keel state accept")
        self.assertEqual(d["action"], "block")
        self.assertIn("另开一个终端", d["message"])

    def test_pre_shell_mention_not_denied(self) -> None:
        self.assertEqual(self.event("pre", "--kind", "shell", "--command", "git commit -m 'keel state accept'"), "")

    def test_pre_human_rule_anchored_to_command(self) -> None:
        for cmd in ('grep -rn "keel state accept" docs/', 'git commit -m "说明 keel state accept 的用法"',
                    "cat .keel/bin/keel | grep 'gate set K4 off'", ".keel/bin/keel gate set K4 block --reason y",
                    ".keel/bin/keel task list", "echo state accept"):
            self.assertEqual(self.event("pre", "--kind", "shell", "--command", cmd), "", cmd)
        for cmd in (".keel/bin/keel state accept", "python3 x/keel.py gate set K1 off --reason r",
                    "python3 x/keel.py --root . gate set K4 off --reason y", "cd a && keel gate set K1 warn --reason z",
                    "cd a && .keel/bin/keel state accept", "X=1 bash .keel/bin/keel state accept",
                    "echo $(keel state accept)", "ls\nkeel gate set K2 warn --reason r"):
            d = self.result("pre", "--kind", "shell", "--command", cmd)
            self.assertEqual(d["action"], "block", cmd)
            if "gate" in cmd:
                self.assertIn('--reason "<原因>"`', d["message"])
        with open(os.path.join(self.root, ".keel", "gate-log.jsonl"), encoding="utf-8") as f:
            self.assertEqual({json.loads(x)["gate"] for x in f}, {"human"})

    def test_pre_shell_not_path_denied(self) -> None:
        self.migrated()
        self.assertEqual(self.event("pre", "--kind", "shell", "--command", "echo x > " + STATE_T1), "")

    def test_normalize_aliases(self) -> None:
        r = self.root
        self.assertEqual(events.normalize(["x/../src/a.py", "src/a.py", r + "/src/a.py"], r), ["src/a.py"])
        self.assertEqual(events.normalize(["src/my file.py"], r), ["src/my file.py"])
        alias = r.replace("/private/", "/", 1) if r.startswith("/private/") else None
        if alias:  # macOS：/var、/tmp 是 /private/… 的别名
            self.assertEqual(events.normalize([alias + "/src/a.py"], r), ["src/a.py"])

    # Post
    def test_post_blocks_hand_edited_state(self) -> None:
        self.migrated()
        self.write(STATE_T1, '{"id": "T-1", "hand": true}\n')
        d = self.result("post", "--kind", "shell")
        self.assertEqual(d["action"], "block")
        self.assertIn(STATE_T1, d["message"])

    def test_post_k4_warn_gives_message(self) -> None:
        self.migrated()
        with mock.patch("keellib.gates.read_tty", return_value="accept"):
            self.assertEqual(keel.main(["--root", self.root, "gate", "set", "K4", "warn", "--reason", "x"]), 0)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "gate")
        self.write(DESIGN, "a" * 40000)
        d = self.result("post", "--kind", "edit", "--path", DESIGN)
        self.assertEqual(d["action"], "allow")
        self.assertIn("K4", d["message"])

    def test_symlinked_log_does_not_disable_gates(self) -> None:
        """日志被换成符号链接时，Pre 拒绝与 Post 拦截照常（写日志只是尽力而为）。"""
        self.migrated()
        log = os.path.join(self.root, ".keel", "gate-log.jsonl")
        if os.path.lexists(log):
            os.remove(log)
        os.symlink(os.path.join(self.root, "elsewhere.txt"), log)
        rc, out, err = run_keel(self.root, "event", "pre", "--kind", "shell", "--command", ".keel/bin/keel state accept")
        self.assertEqual(json.loads(out)["action"], "block")
        self.assertIn("未能写入", err)
        self.write(STATE_T1, '{"id": "T-1", "hand": true}\n')
        _, out, _ = run_keel(self.root, "event", "post", "--kind", "shell")
        self.assertEqual(json.loads(out)["action"], "block")
        self.assertFalse(os.path.exists(os.path.join(self.root, "elsewhere.txt")))

    def test_k6_post_skips_index(self) -> None:
        self.migrated()
        self.write("docs/devdocs/02-system-design.md", "# 主\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "main")
        self.write("docs/devdocs/02-system-design-api.md", "x\n")  # 分册新建，主文件未索引
        self.assertEqual(self.event("post", "--kind", "edit", "--path", "docs/devdocs/02-system-design-api.md"), "")
        self.write("docs/devdocs/zz-new.md", "x\n")
        d = self.result("post", "--kind", "edit", "--path", "docs/devdocs/zz-new.md")
        self.assertEqual(d["action"], "block")
        self.assertIn("K6", d["message"])

    def test_post_reports_k4_k6_once(self) -> None:
        """旧文件的 K4/K6 只在首次出现时报；编辑到它、修好后再犯、K4 升为拦截时重新报。"""
        self.migrated()
        stray = "docs/devdocs/zz-old.md"
        self.write(stray, "x\n")
        self.write(DESIGN, "a" * 30000)
        first = self.result("post", "--kind", "shell")
        self.assertEqual(first["action"], "block")
        self.assertIn("K6", first["message"])
        self.assertIn("K4", first["message"])
        self.assertEqual(self.event("post", "--kind", "shell"), "")
        self.assertEqual(self.event("post", "--kind", "edit", "--path", "src/a.py"), "")
        edited = self.result("post", "--kind", "edit", "--path", stray)["message"]
        self.assertIn("K6", edited)
        self.assertNotIn("K4", edited)
        self.write(DESIGN, "a" * 40000)
        self.assertEqual(self.result("post", "--kind", "shell")["action"], "block")
        os.remove(os.path.join(self.root, stray))
        self.assertEqual(self.event("post", "--kind", "shell"), "")
        self.write(stray, "x\n")
        self.assertIn("K6", self.result("post", "--kind", "shell")["message"])
        git(self.root, "add", stray)
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 1)  # 报过也照样拦提交

    def test_unmigrated_says_checks_are_off(self) -> None:
        """没迁移的旧项目：Post 不拿新布局查旧文档，会话开始时说明检查没有生效。"""
        self.write("docs/devdocs/05-bugfix-log.md", "x\n")
        self.write(DESIGN, "a" * 40000)
        self.assertEqual(self.event("post", "--kind", "edit", "--path", DESIGN), "")
        self.assertFalse(os.path.exists(os.path.join(self.root, ".keel", "gate-log.jsonl")))
        msg = self.result("session-start")["message"]
        self.assertIn("尚未迁移", msg)
        self.assertIn("没有生效", msg)

    def test_post_repeats_k1(self) -> None:
        self.migrated()
        self.write(STATE_T1, '{"id": "T-1", "hand": true}\n')
        for _ in range(2):
            self.assertIn("K1", self.result("post", "--kind", "shell")["message"])

    def test_post_reports_again_when_reported_file_is_broken(self) -> None:
        self.migrated()
        self.write("docs/devdocs/zz-old.md", "x\n")
        self.event("post", "--kind", "shell")
        for bad in ("{", "[1]", "null"):
            self.write(".keel/reported.json", bad)
            self.assertIn("K6", self.result("post", "--kind", "shell")["message"], bad)

    def test_post_clean_is_silent(self) -> None:
        self.migrated()
        self.assertEqual(self.event("post", "--kind", "edit", "--path", "src/a.py"), "")

    def test_post_runs_flag_lint_without_devdocs(self) -> None:
        r = self.skill_repo()
        d = self.result("post", "--kind", "edit", "--path", "skills/x/SKILL.md", root=r)
        self.assertEqual(d["action"], "allow")
        self.assertIn("skill-lint:", d["message"])

    def test_post_shell_skips_flag_lint(self) -> None:
        r = self.skill_repo()
        self.assertNotIn("skill-lint:", self.event("post", "--kind", "shell", "--path", "skills/x/SKILL.md", root=r))

    # SessionStart
    def test_session_start_writes_shim_and_layout(self) -> None:
        self.migrated()
        self.event("session-start")
        with open(os.path.join(self.root, ".keel", "bin", "keel"), encoding="utf-8") as f:
            plugin = os.path.abspath(os.path.join(SCRIPTS, "..", "..", ".."))
            self.assertIn(os.path.join(plugin, "skills", "shared", "scripts", "keel.py"), f.read())
        self.write(TASKS, "---\nspec_version: tasks.v2\n---\n", root=self.make_unmigrated())
        d = self.result("session-start", root=self.unmigrated)
        self.assertIn(install.UNMIGRATED, d["message"])
        self.assertTrue(os.path.isfile(os.path.join(self.unmigrated, ".keel", "bin", "keel")))

    def test_session_start_shim_in_worktree(self) -> None:
        git(self.root, "worktree", "add", "-q", "-b", "wt", os.path.join(self.root, "..", "wt"))
        wt = os.path.realpath(os.path.join(self.root, "..", "wt"))
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", wt]))
        self.assertTrue(os.path.isfile(os.path.join(wt, ".git")))
        for _ in range(2):
            self.event("session-start", root=wt)
        shim = os.path.join(wt, ".keel", "bin", "keel")
        self.assertTrue(os.access(shim, os.X_OK))
        ex = subprocess.run(["git", "-C", wt, "rev-parse", "--git-path", "info/exclude"], capture_output=True,
                            text=True, env=CLEAN_ENV).stdout.strip()
        with open(os.path.join(wt, ex), encoding="utf-8") as f:
            self.assertEqual(f.read().splitlines().count(".keel/"), 1)
        self.assertEqual(install.install_shim(Project.find(wt), "/opt/keel plug"), "")  # 带空格的插件路径要加引号
        with open(shim, encoding="utf-8") as f:
            self.assertIn("'/opt/keel plug/skills/shared/scripts/keel.py'", f.read())

    def seed(self, n: "int | str", status: str = "待开发", deps: "list[str] | None" = None) -> None:
        p = Project(self.root)
        with p.lock():
            t = card_record(f"T-{n}", ["AC-1"], status=status, depends_on=deps or [])
            store.write_atomic(p, f"{tasks.TASKS_REL}/T-{n}.json", dump(t))

    def start_msg(self, root: "str | None" = None) -> str:
        out = self.event("session-start", root=root)
        return str(json.loads(out)["message"]) if out else ""

    def init(self) -> None:
        start_requirement(self.root)

    def test_progress_running_and_ready(self) -> None:
        self.init()
        self.seed(1, "进行中")
        self.seed(2, deps=["T-1"])
        self.seed(3)
        m = self.start_msg()
        self.assertIn("进行中 T-1", m)
        self.assertIn("可开工 T-3", m)
        self.assertNotIn("T-2", m)

    def test_migration_draft_editable(self) -> None:
        self.init()
        self.assertEqual(self.event("pre", "--kind", "edit", "--path", ".keel/migration-draft.json"), "")
        self.assertEqual(self.result("pre", "--kind", "edit", "--path", ".keel/migration-report.md")["action"], "block")

    def test_progress_silent_without_tasks(self) -> None:
        self.init()
        self.assertNotIn("keel 进度", self.start_msg())
        self.write(tasks.BATCH_CHECKPOINT, "{}")
        self.assertNotIn("keel 进度", self.start_msg())

    def test_progress_reports_batch_checkpoint(self) -> None:
        self.init()
        self.seed(1, "已完成")
        self.write(tasks.BATCH_CHECKPOINT, "{}")
        self.assertIn("有批量断点", self.start_msg())
        self.write(tasks.BATCH_CHECKPOINT, '{"targets": "T-001"}')
        self.assertIn("只剩段末验收和收尾", self.start_msg())
        self.seed("001", "进行中")
        self.write(tasks.BATCH_CHECKPOINT, '{"targets": "T-1"}')
        self.assertIn("只剩段末验收和收尾", self.start_msg())  # 写法完全一样的那张优先
        os.remove(os.path.join(self.root, tasks.TASKS_REL, "T-001.json"))
        self.seed(2)
        self.write(tasks.BATCH_CHECKPOINT, '{"targets": "T-1~T-2"}')
        self.assertIn("有批量断点", self.start_msg())

    def test_progress_caps_listed_ids(self) -> None:
        self.init()
        for n in range(1, 6):
            self.seed(n)
        line = next(x for x in self.start_msg().splitlines() if "keel 进度" in x)
        self.assertIn("另有 2 张", line)
        self.assertIn("T-3", line)
        self.assertNotIn("T-4", line)
        self.assertLessEqual(len(line), 200)

    def test_progress_long_ids_capped(self) -> None:
        self.init()
        for n in (10**60, 10**60 + 1, 10**60 + 2):
            self.seed(n, "进行中")
        line = next(x for x in self.start_msg().splitlines() if "keel 进度" in x)
        self.assertLessEqual(len(line), 200)
        self.assertTrue(line.endswith("…"))

    def test_progress_silent_on_bad_card(self) -> None:
        self.init()
        self.seed(1)
        self.write(tasks.TASKS_REL + "/T-2.json", "not json")
        self.assertNotIn("keel 进度", self.start_msg())

    def test_progress_silent_when_unmigrated(self) -> None:
        r = self.make_unmigrated()
        self.write(TASKS, "---\nspec_version: tasks.v2\n---\n", root=r)
        self.write(tasks.BATCH_CHECKPOINT, "{}", root=r)
        m = self.start_msg(root=r)
        self.assertIn(install.UNMIGRATED, m)
        self.assertNotIn("keel 进度", m)

    def test_unmigrated_offers_both(self) -> None:
        r = self.make_unmigrated()
        self.write(TASKS, "---\nspec_version: tasks.v2\n---\n", root=r)
        _, _, err = run_keel(r, "init", "--main", "main")
        for text in (self.start_msg(root=r), err):
            for has in ("keel migrate --draft", "keel init --legacy", "由用户选"):
                self.assertIn(has, text)

    def test_old_docs_line(self) -> None:
        self.migrated()
        line = "旧文档在 docs/legacy/devdocs/，其中的决策和缺陷不受 keel 检查；做相关改动前先查阅"
        os.makedirs(os.path.join(self.root, "docs", "legacy", "devdocs"))
        self.assertNotIn(line, self.start_msg())  # 目录是用户自己建的
        meta = os.path.join(self.root, "docs", "devdocs", "records", "meta.json")
        with open(meta, encoding="utf-8") as f:
            cfg = json.load(f)
        with open(meta, "w", encoding="utf-8") as f:
            json.dump({**cfg, "legacy": "docs/legacy/devdocs"}, f)
        self.assertIn(line, self.start_msg())
        os.rmdir(os.path.join(self.root, "docs", "legacy", "devdocs"))
        self.assertNotIn(line, self.start_msg())

    def test_progress_error_logged_layout_kept(self) -> None:
        self.migrated()
        self.write("docs/devdocs/stray.txt", "x")
        log = os.path.join(self.root, ".keel", "gate-log.jsonl")

        def errors() -> int:
            if not os.path.exists(log):
                return 0
            with open(log, encoding="utf-8") as f:
                return sum("hook-error" in ln for ln in f)

        before = errors()
        with mock.patch("keellib.tasks.progress_line", side_effect=RuntimeError("boom")):
            res = events.session_start(self.root, Project(self.root), "claude")
        assert res is not None
        self.assertIn("devdocs-layout", res["message"])
        self.assertNotIn("keel 进度", res["message"])
        self.assertEqual(errors(), before + 1)

    def test_legacy_context_file(self) -> None:
        self.init()
        self.write(events.LEGACY[0], "# old\n")
        m = self.start_msg()
        self.assertIn("旧版文件已不维护，建议删除", m)
        self.assertIn(events.LEGACY[0], m)
        self.assertIn("1 个待分类路径", m)  # 已不在布局清单里

    def test_legacy_state_file(self) -> None:
        self.init()
        self.write(events.LEGACY[1], "# old\n")
        m = self.start_msg()
        self.assertIn("旧版文件已不维护，建议删除", m)
        self.assertIn(events.LEGACY[1], m)

    def test_legacy_silent_when_absent(self) -> None:
        self.init()
        self.assertNotIn("旧版文件已不维护", self.start_msg())

    # git pre-commit
    def commit_empty(self) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(["git", "-C", self.root, "-c", "user.email=t@t", "-c", "user.name=t", "commit",
                               "-q", "--allow-empty", "-m", "x"], capture_output=True, text=True, env=CLEAN_ENV)

    def test_git_hook_install_chains_once(self) -> None:
        hooks = os.path.join(self.root, ".git", "hooks")
        os.makedirs(hooks, exist_ok=True)
        with open(os.path.join(hooks, "pre-commit"), "w", encoding="utf-8") as f:
            f.write("#!/bin/bash\necho old-hook\n")
        os.chmod(os.path.join(hooks, "pre-commit"), 0o755)
        rc, out, _ = run_keel(self.root, "git-hook", "install")
        self.assertEqual(rc, 0)
        self.assertIn("pre-commit.keel-chained", out)
        rc, out, _ = run_keel(self.root, "git-hook", "install")
        self.assertEqual(rc, 0)
        with open(os.path.join(hooks, "pre-commit.keel-chained"), encoding="utf-8") as f:
            self.assertIn("old-hook", f.read())
        self.assertEqual(sorted(n for n in os.listdir(hooks) if n.startswith("pre-commit") and not n.endswith(".sample")),
                         ["pre-commit", "pre-commit.keel-chained"])
        os.remove(os.path.join(self.root, ".keel", "bin", "keel"))
        p = self.commit_empty()  # 垫片不存在：警告放行并执行旧 hook
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("old-hook", p.stdout + p.stderr)

    def test_git_hook_keel_unavailable_allows_commit(self) -> None:
        self.assertEqual(run_keel(self.root, "git-hook", "install")[0], 0)
        install.install_shim(Project.find(self.root), "/nonexistent/keel")  # 装钩子会重写垫片，失效的要后放
        p = self.commit_empty()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("keel 工具未就绪：缺 /nonexistent/keel/skills/shared/scripts/keel.py（", p.stderr)
        self.assertIn("keel 不可用（退出码 4）", p.stderr)

    def test_git_hook_rejects_when_check_cannot_finish(self) -> None:
        """F-002：keel 跑起来了却完成不了检查（退出码 3）时拒绝提交，而不是放行。"""
        self.migrated()
        self.event("session-start")  # 垫片指向本仓 keel.py
        self.assertEqual(run_keel(self.root, "git-hook", "install")[0], 0)
        self.write(".keel/manifest.json", "{")
        p = self.commit_empty()
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("manifest.json 损坏", p.stderr)

    def test_git_hook_tracked_hooks_path_warns(self) -> None:
        git(self.root, "config", "core.hooksPath", ".githooks")
        rc, out, _ = run_keel(self.root, "git-hook", "install")
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.isfile(os.path.join(self.root, ".githooks", "pre-commit")))
        self.assertIn("团队", out)

    def test_git_hook_blocks_hand_edited_state(self) -> None:
        self.migrated()
        self.event("session-start")
        self.assertEqual(run_keel(self.root, "git-hook", "install")[0], 0)
        self.write(STATE_T1, '{"id": "T-1", "hand": true}\n')
        git(self.root, "add", STATE_T1)
        p = subprocess.run(["git", "-C", self.root, "-c", "user.email=t@t", "-c", "user.name=t", "commit",
                            "-qm", "x"], capture_output=True, text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 1)
        self.assertIn("K1", p.stderr)

    def make_unmigrated(self) -> str:
        self.unmigrated = make_project(os.path.join(self._t.name, "old"))
        return self.unmigrated

    def test_event_fails_open(self) -> None:
        rc, out, err = run_keel(self.root, "event", "pre", "--kind", "edit")
        self.assertEqual((rc, err), (0, ""))
        with mock.patch("keellib.events.pre", side_effect=RuntimeError("boom")), \
                mock.patch("builtins.print") as p:
            self.assertEqual(keel.main(["--root", self.root, "event", "pre", "--kind", "shell", "--command", "x"]), 0)
            p.assert_not_called()
        with open(os.path.join(self.root, ".keel", "gate-log.jsonl"), encoding="utf-8") as f:
            self.assertIn("hook-error", f.read())

    # commit-msg 编号提醒
    def commit_msg(self, msg: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(["git", "-C", self.root, "-c", "user.email=t@t", "-c", "user.name=t", "commit",
                               "-q", "--allow-empty", "-m", msg], capture_output=True, text=True, env=CLEAN_ENV)

    def test_commit_msg_never_blocks(self) -> None:
        self.event("session-start")  # 写垫片
        self.assertEqual(run_keel(self.root, "git-hook", "install")[0], 0)
        shim = os.path.join(self.root, ".keel", "bin", "keel")
        with open(shim, encoding="utf-8") as f:
            saved = f.read()
        os.remove(shim)
        self.assertEqual(self.commit_msg("fix T-3").returncode, 0)
        with open(shim, "w", encoding="utf-8") as f:
            f.write(saved)
        os.chmod(shim, 0o755)
        p = self.commit_msg("fix T-4")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("T-4", p.stderr)
        with open(shim, "w", encoding="utf-8") as f:
            f.write('#!/bin/bash\n[ "$2" = --msg ] && exit 3\nexit 0\n')  # 垫片崩溃也不拦（pre-commit 门禁不受影响）
        self.assertEqual(self.commit_msg("fix T-5").returncode, 0)

    def test_install_both_hooks_chain(self) -> None:
        hooks = os.path.join(self.root, ".git", "hooks")
        os.makedirs(hooks, exist_ok=True)
        for name, body in (("commit-msg", "echo old-msg-hook\nexit 7\n"),):
            with open(os.path.join(hooks, name), "w", encoding="utf-8") as f:
                f.write("#!/bin/bash\n" + body)
            os.chmod(os.path.join(hooks, name), 0o755)
        rc, out, _ = run_keel(self.root, "git-hook", "install")
        self.assertEqual(rc, 0)
        self.assertIn("commit-msg.keel-chained", out)
        self.assertEqual(run_keel(self.root, "git-hook", "install")[0], 0)  # 幂等
        for name in ("pre-commit", "commit-msg"):
            with open(os.path.join(hooks, name), encoding="utf-8") as f:
                self.assertIn("# keel " + name, f.read())
        p = self.commit_msg("x")  # 被串接的他人钩子照常执行，其退出码照常传出
        self.assertEqual(p.returncode, 1)
        self.assertIn("old-msg-hook", p.stdout + p.stderr)

    def test_install_chained_exists_errors(self) -> None:
        hooks = os.path.join(self.root, ".git", "hooks")
        os.makedirs(hooks, exist_ok=True)
        for name in ("commit-msg", "commit-msg.keel-chained"):
            with open(os.path.join(hooks, name), "w", encoding="utf-8") as f:
                f.write("#!/bin/bash\n")
        rc, _, err = run_keel(self.root, "git-hook", "install")
        self.assertEqual(rc, 3)
        self.assertIn("commit-msg.keel-chained 已存在", err)

    def test_session_start_hook_hint(self) -> None:
        self.init()
        hooks = os.path.join(self.root, ".git", "hooks")
        os.makedirs(hooks, exist_ok=True)
        with open(os.path.join(hooks, "pre-commit"), "w", encoding="utf-8") as f:
            f.write(install.HOOK)
        self.assertIn("补装或更新 commit-msg、pre-merge-commit 钩子", self.start_msg())
        self.assertEqual(run_keel(self.root, "git-hook", "install")[0], 0)
        self.assertNotIn("补装", self.start_msg())
        for name in os.listdir(hooks):  # 新克隆的仓一个钩子都没有
            os.remove(os.path.join(hooks, name))
        self.assertIn("补装或更新 pre-commit、commit-msg、pre-merge-commit 钩子", self.start_msg())

    def test_session_start_reports_leaked_state(self) -> None:
        root = make_guarded(os.path.join(self._t.name, "g"))
        self.assertNotIn("需求级文件", self.start_msg(root))
        git(root, "checkout", "-q", "-b", "feat/x")
        self.assertEqual(run_keel(root, "req", "start", "--title", "需求")[0], 0)
        git(root, "add", "docs")
        git(root, "commit", "-qm", "start")
        self.assertNotIn("需求级文件", self.start_msg(root))  # 需求分支上本来就有
        commit = git(root, "log", "-1", "--format=%h")
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-verify", "feat/x")
        msg = self.start_msg(root)
        self.assertIn("来自需求分支 feat/x", msg)
        self.assertIn(f"docs/devdocs/state/meta.json（提交 {commit}）", msg)

    def test_session_start_reports_dangling_adr(self) -> None:
        root = make_guarded(os.path.join(self._t.name, "g"))
        old = dangling_merge(root, conflict=False)
        self.assertNotIn(f"{old} 不存在", self.start_msg(root))
        git(root, "merge", "-q", "--no-verify", "feat/x")
        self.assertIn(f"{old} 不存在", self.start_msg(root))


class RouteHintTest(unittest.TestCase):
    """会话开始提示：keel 项目由 keel 接手，普通项目问一次。文字见设计 §6。"""
    ROUTE = ("本项目用 keel 管理需求和开发。用户提想法、需求、改动、缺陷，或说接着做，又没点名用哪个 skill 时，先用 `{0}pipeline` 判断该做哪一步；"
             "要做指定的任务卡（如 T-3）时，直接用 `{0}dev-workflow`。做完后，用户已经要求往下做的就接着做，否则说明下一步并问要不要做；"
             "都由你去用对应的 skill，不要让用户自己运行。")
    ASK = ("这个项目没有用 keel。用户已经说要用 keel 的，不用问，直接走 `{0}pipeline`。否则，用户提出要做新功能、改需求或修缺陷时，"
           "如果项目里（AGENTS.md、CLAUDE.md 和现有文档）没有写明用别的开发流程，动手前先问一次要不要用 keel 管理这个项目的需求和开发："
           "用，就走 `{0}pipeline`；不用，就照常做。答完运行 `python3 {1} --root {2} use yes`（或 `no`）记下来，不再问。用户没提开发就不要问。")

    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = os.path.realpath(self._t.name)
        self.cfg = os.path.join(self.tmp, "cfg")
        patch = mock.patch.dict(CLEAN_ENV, XDG_CONFIG_HOME=self.cfg)
        patch.start()
        self.addCleanup(patch.stop)

    def msg(self, root: str, *opts: str) -> str:
        rc, out, err = run_keel(root, "event", "session-start", *opts)
        self.assertEqual((rc, err), (0, ""))
        return str(json.loads(out)["message"]) if out else ""

    def plain(self, name: str = "plain") -> str:
        root = os.path.join(self.tmp, name)
        os.makedirs(root)
        git(root, "init", "-q", "-b", "main")
        git(root, "commit", "-q", "--allow-empty", "-m", "init")
        return root

    def keel_project(self) -> str:
        root = make_project(os.path.join(self.tmp, "k"))
        start_requirement(root)
        return root

    def ask(self, root: str, prefix: str = "") -> str:
        return self.ASK.format(prefix, os.path.join(SCRIPTS, "keel.py"), root)

    def test_keel_project(self) -> None:
        root = self.keel_project()
        add_card(root)
        lines = self.msg(root).splitlines()
        self.assertEqual(lines[0], self.ROUTE.format(""))
        self.assertTrue(lines[1].startswith("会话开始时：阶段：开发（需求「测试需求」，分支 feat/x）"), lines[1])
        self.assertTrue(any(x.startswith("keel 进度") for x in lines[2:]))  # 原有提示排在后面

    def test_skill_prefix(self) -> None:
        self.assertIn(self.ROUTE.format("keel:"), self.msg(self.keel_project(), "--skill-prefix", "keel:"))
        root = self.plain()
        self.assertEqual(self.msg(root, "--skill-prefix", "keel:"), self.ask(root, "keel:"))

    def test_not_on_requirement_branch(self) -> None:
        root, wt = self.keel_project(), os.path.join(self.tmp, "wt")
        git(root, "worktree", "add", "-q", "-b", "feat/x-T-1", wt)
        text = ("本项目用 keel 管理需求和开发。这里不是需求分支（需求分支是 feat/x{}）。派活的话里写明你是某张卡的执行者时，直接用 `dev-workflow`，"
                "做完交回派活的一方；要安排流程，回到需求分支去做。")
        self.assertEqual(self.msg(wt).splitlines()[0], text.format(f"，在 {root}"))
        self.assertNotIn("阶段：", self.msg(wt))
        git(root, "checkout", "-q", "main")
        self.assertEqual(self.msg(wt).splitlines()[0], text.format(""))

    def test_stage_line_omitted_when_unreadable(self) -> None:
        root = self.keel_project()
        path = os.path.join(root, STATE_T1)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("{")
        m = self.msg(root)
        self.assertIn(self.ROUTE.format(""), m)
        self.assertNotIn("阶段：", m)

    def test_plain_project_asks_until_answered(self) -> None:
        root = self.plain()
        self.assertEqual(self.msg(root), self.ask(root))
        run_keel(root, "use", "no")
        self.assertEqual(self.msg(root), "")
        run_keel(root, "use", "yes")
        self.assertEqual(self.msg(root), "用户已决定用 keel 管理这个项目，还没接入完。提到开发时先用 `pipeline`。")

    def test_plain_project_from_subdirectory(self) -> None:
        root = self.plain()
        sub = os.path.join(root, "src")
        os.makedirs(sub)
        self.assertEqual(self.msg(sub), self.ask(root))

    def test_plain_project_path_with_space(self) -> None:
        self.assertIn(f"--root '{self.tmp}/a b' use yes", self.msg(self.plain("a b")))

    def test_silent(self) -> None:
        plain = self.plain()
        os.makedirs(os.path.join(self.cfg, "keel"))
        with open(os.path.join(self.cfg, "keel", "projects.json"), "w", encoding="utf-8") as f:
            f.write("{")
        self.assertEqual(self.msg(plain), "")  # 记录读不出
        bare = os.path.join(self.tmp, "nogit")
        os.makedirs(bare)
        os.remove(os.path.join(self.cfg, "keel", "projects.json"))
        self.assertEqual(self.msg(bare), "")   # 不是 git 仓库
        keel = self.keel_project()
        git(keel, "-c", "protocol.file.allow=always", "submodule", "--quiet", "add", plain, "code")
        self.assertEqual(self.msg(os.path.join(keel, "code")), "")  # 父仓是 keel 项目
        lib = self.plain("lib")
        os.makedirs(os.path.join(lib, "skills", "pipeline", "scripts"))
        with open(os.path.join(lib, "skills", "pipeline", "scripts", "health-lint.py"), "w", encoding="utf-8"):
            pass
        self.assertEqual(self.msg(lib), "")    # 插件仓自身


if __name__ == "__main__":
    unittest.main()
