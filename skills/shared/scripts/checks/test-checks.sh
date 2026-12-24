#!/bin/bash
# checks/ 三个脚本的固定用例。改脚本后跑：bash skills/shared/scripts/checks/test-checks.sh
# 以本文件为准，⛔ 不靠审查者临时想文件名来验证。
set -u
D="$(cd "$(dirname "$0")" && pwd)"
LINT_SRC="$D/../../../pipeline/scripts/health-lint.py"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
fail=0

# new_repo <名字>：建一个已提交 records/meta.json 的 keel 项目
new_repo() {
  R="$TMP/$1"; mkdir -p "$R/docs/devdocs/records" "$R/src"
  git -C "$R" init -q; git -C "$R" config user.email t@t; git -C "$R" config user.name t
  echo '{}' > "$R/docs/devdocs/records/meta.json"; echo x > "$R/src/old.ts"; echo x > "$R/README.md"
  git -C "$R" add -A; git -C "$R" commit -qm init
}
run() { bash "$D/devdocs-drift" "$R"; }
# check <用例名> <输出> <应出现的子串；空串 = 应静默>
check() {
  case "$2" in *hookSpecificOutput*) echo "FAIL $1: 输出含 hookSpecificOutput"; fail=1; return;; esac
  if [ -z "$3" ]; then [ -z "$2" ] && return; echo "FAIL $1: 应静默，实际输出 $2"
  else case "$2" in *"$3"*) return;; esac; echo "FAIL $1: 应含「$3」，实际输出 ${2:-<空>}"
  fi
  fail=1
}
expect() { check "$1" "$(run)" "$2"; }

new_repo code;     echo y > "$R/src/a.ts";                          expect "只改代码" "（src/a.ts）"
new_repo space;    echo y > "$R/src/my file.ts";                    expect "代码文件名带空格" "（src/my file.ts）"
new_repo arrowdoc; echo y > "$R/docs/note -> example.ts";           expect "docs 下文件名带箭头" ""
new_repo md;       echo y > "$R/notes with spaces.md";              expect "只改带空格的 Markdown" ""
new_repo intodoc;  git -C "$R" mv README.md docs/devdocs/02-system-design.md; echo y > "$R/src/a.ts"
                                                                    expect "重命名进 devdocs 且改了代码" ""
new_repo arrowmv;  git -C "$R" mv src/old.ts "src/a -> b.ts";       expect "重命名目标带箭头" "（src/a -> b.ts）"
new_repo cool;     echo y > "$R/src/a.ts"; run >/dev/null;          expect "5 分钟冷却内第二次" ""
R="$TMP/nokeel"; mkdir -p "$R"; git -C "$R" init -q; echo y > "$R/a.ts"; expect "非 keel 项目" ""

# skill-flag-lint：目录名与 frontmatter name 不符会触发 skill/name-mismatch
R="$TMP/lint"; mkdir -p "$R/skills/pipeline/scripts" "$R/skills/x"; git -C "$R" init -q
cp "$LINT_SRC" "$R/skills/pipeline/scripts/health-lint.py"   # health-lint 依赖 shared/scripts/keellib
mkdir -p "$R/skills/shared"; cp -R "$D/.." "$R/skills/shared/scripts"
printf -- '---\nname: y\ndescription: d\n---\n' > "$R/skills/x/SKILL.md"
check "flag-lint 编辑 skills 下 md 有问题时提示" "$(bash "$D/skill-flag-lint" "$R" "$R/skills/x/SKILL.md")" "skill-lint:"
# size-cap：别的 skill 超限不显示，被编辑 skill 自己超限才显示（先清 2 分钟冷却戳）
mkdir -p "$R/skills/big"; { printf -- '---\nname: big\ndescription: d\n---\n'; head -c 25000 /dev/zero | tr '\0' a; echo; } > "$R/skills/big/SKILL.md"
STAMP="$(git -C "$R" rev-parse --absolute-git-dir)/skill-flag-lint.stamp"
rm -f "$STAMP"; o=$(bash "$D/skill-flag-lint" "$R" "$R/skills/x/SKILL.md")
case "$o" in *size-cap*) echo "FAIL flag-lint 他 skill 的 size-cap 不应显示: $o"; fail=1;; esac
check "flag-lint 他 skill size-cap 不挤掉真问题" "$o" "skill/name-mismatch"
rm -f "$STAMP"; check "flag-lint 被编辑 skill 的 size-cap 显示" "$(bash "$D/skill-flag-lint" "$R" "$R/skills/big/SKILL.md")" "skill/size-cap"
check "flag-lint 非 skills 路径静默" "$(bash "$D/skill-flag-lint" "$R" src/a.py)" ""

# devdocs-layout：非 keel 项目静默
R="$TMP/empty"; mkdir -p "$R"
check "layout 非 keel 项目静默" "$(bash "$D/devdocs-layout" "$R")" ""

# devdocs-layout：布局有问题时提示；判定全交 health-lint
new_repo lay; check "layout 布局正常时静默" "$(bash "$D/devdocs-layout" "$R")" ""
echo x > "$R/docs/devdocs/stray.txt"
check "layout 有待分类路径时提示" "$(bash "$D/devdocs-layout" "$R")" "检出 1 个待分类路径（共 1 项"

[ $fail -eq 0 ] && echo "checks: 16 个用例全部通过"
exit $fail
