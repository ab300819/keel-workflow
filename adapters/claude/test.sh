#!/bin/bash
# Claude Code adapter 的固定用例：bash adapters/claude/test.sh
set -u
for v in $(env | grep -o "^GIT_[A-Z_]*"); do unset "$v"; done   # 夹具 git 不能落到外层仓库
DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$DIR/../.."
KEEL="$REPO/skills/shared/scripts/keel.py"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
export XDG_CONFIG_HOME="$TMP/cfg"   # 不碰用户自己的 keel 选择
fail=0; n=0

# new_proj <名字>：已初始化 keel 状态、含任务 T-1 与一条暂缓项并已提交的项目
new_proj() {
  R="$TMP/$1"; mkdir -p "$R/docs/devdocs"
  git -C "$R" init -q -b main; git -C "$R" config user.email t@t; git -C "$R" config user.name t
  python3 "$KEEL" --root "$R" init --main main >/dev/null && python3 "$KEEL" --root "$R" doc new baseline >/dev/null
  git -C "$R" add docs; git -C "$R" commit -qm baseline; git -C "$R" checkout -q -b feat/x
  python3 "$KEEL" --root "$R" req start --title x >/dev/null && python3 "$(dirname "$KEEL")/tests/helpers.py" "$R"
  python3 "$KEEL" --root "$R" backlog park --slug later --note n --by dev-tasks >/dev/null
  git -C "$R" add -A; git -C "$R" commit -qm init
}
# expect <用例名> <pre|post|session-start> <payload> <应出现的子串；空串 = 应静默>
expect() {
  n=$((n+1))
  out=$(printf '%s' "$3" | CLAUDE_PROJECT_DIR="$R" ${ENVX:-} python3 "$DIR/hook.py" "$2" 2>&1)
  if [ -z "$4" ]; then [ -z "$out" ] && return; echo "FAIL $1: 应静默，实际输出 $out"
  else case "$out" in *"$4"*) return;; esac; echo "FAIL $1: 应含「$4」，实际输出 ${out:-<空>}"
  fi
  fail=1
}

new_proj a
expect "Pre 拒绝 Edit 状态文件" pre \
  '{"tool_name":"Edit","tool_input":{"file_path":"'"$R"'/docs/devdocs/state/tasks/T-1.json"}}' '"permissionDecision": "deny"'
expect "Pre 拦 Bash state accept" pre \
  '{"tool_name":"Bash","tool_input":{"command":".keel/bin/keel state accept"}}' '另开一个终端'
new_proj bash; echo '{"hand":1}' > "$R/docs/devdocs/state/tasks/T-1.json"
expect "Post 发现 Bash 改过的状态文件" post '{"tool_name":"Bash","tool_input":{"command":"echo"}}' '"decision": "block"'
new_proj long; printf '%040000d\n' 0 > "$R/docs/devdocs/02-system-design.md"
expect "Post 文件超体积" post '{"tool_name":"Write","tool_input":{"file_path":"docs/devdocs/02-system-design.md"}}' 'K4'
new_proj drift; echo 'print(1)' > "$R/app.py"
expect "Post 只改代码" post '{"tool_name":"Write","tool_input":{"file_path":"app.py"}}' 'devdocs-drift'
R="$TMP/nokeel"; mkdir -p "$R"
expect "非 keel 项目静默" pre '{"tool_name":"Bash","tool_input":{"command":"keel state accept"}}' ""

# PATH 里无 python3：取 hooks.json 里的真实 command 字符串，用 bash 跑
new_proj nopy
cmd=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hooks"]["PreToolUse"][0]["hooks"][0]["command"])' "$DIR/hooks.json")
n=$((n+1))
out=$(printf '%s' '{"tool_name":"Edit","tool_input":{"file_path":"'"$R"'/docs/devdocs/state/tasks/T-1.json"}}' \
  | CLAUDE_PROJECT_DIR="$R" CLAUDE_PLUGIN_ROOT="$(cd "$REPO" && pwd)" PATH=/nonexistent /bin/bash -c "$cmd" 2>&1)
[ -z "$out" ] || { echo "FAIL PATH 无 python3 须静默: $out"; fail=1; }

# 插件根变量为空 / 文件不存在：hooks.json 的每条 command 都须静默放行（退出 0）
for ev in SessionStart PreToolUse PostToolUse; do
  cmd=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hooks"][sys.argv[2]][0]["hooks"][0]["command"])' "$DIR/hooks.json" "$ev")
  n=$((n+1))
  out=$(echo '{}' | CLAUDE_PLUGIN_ROOT= /bin/bash -c "$cmd" 2>&1); rc=$?
  { [ -z "$out" ] && [ $rc -eq 0 ]; } || { echo "FAIL 插件根为空 $ev 须 exit 0 且静默: rc=$rc $out"; fail=1; }
done

# 主体崩溃（退出 1 且输出乱码）→ 静默
new_proj crash; printf 'import sys; print("garbage{{"); sys.exit(1)\n' > "$TMP/bad.sh.py"
ENVX="env KEEL_PY=$TMP/bad.sh.py" expect "主体崩溃静默" pre \
  '{"tool_name":"Edit","tool_input":{"file_path":"'"$R"'/docs/devdocs/state/tasks/T-1.json"}}' ""
# 主体退出 0 但输出非 JSON → 也静默
printf 'import sys; print("not json")\n' > "$TMP/bad.py"
ENVX="env KEEL_PY=$TMP/bad.py" expect "主体乱码静默" pre \
  '{"tool_name":"Edit","tool_input":{"file_path":"'"$R"'/docs/devdocs/state/tasks/T-1.json"}}' ""

new_proj ss; rm -rf "$R/.keel"
expect "SessionStart 写出 shim" session-start '{}' "可开工 T-1"
[ -x "$R/.keel/bin/keel" ] || { echo "FAIL SessionStart 未写出 .keel/bin/keel"; fail=1; }
python3 "$KEEL" --root "$R" task set T-1 --status 进行中 >/dev/null
expect "SessionStart 注入台账进度" session-start '{}' "keel 进度"
expect "SessionStart 提示由 keel 接手" session-start '{}' '先用 `keel:pipeline`'
R="$TMP/plain"; mkdir -p "$R"; git -C "$R" init -q
expect "普通项目 SessionStart 询问一次" session-start '{}' '直接走 `keel:pipeline`'
expect "普通项目 Post 静默" post '{"tool_name":"Bash","cwd":"'"$R"'","tool_input":{"command":"echo"}}' ""

[ $fail -eq 0 ] && echo "claude adapter: $n 个用例全部通过"
exit $fail
