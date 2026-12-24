#!/bin/bash
# Codex adapter 的固定用例：bash adapters/codex/test.sh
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
  out=$(printf '%s' "$3" | ${ENVX:-} python3 "$DIR/hook.py" "$2" 2>&1)
  if [ -z "$4" ]; then [ -z "$out" ] && return; echo "FAIL $1: 应静默，实际输出 $out"
  else case "$out" in *"$4"*) return;; esac; echo "FAIL $1: 应含「$4」，实际输出 ${out:-<空>}"
  fi
  fail=1
}

# patch <头部行...>：拼出 apply_patch 的 JSON payload（cwd = $R）
patch() { python3 -c 'import json,sys; print(json.dumps({"tool_name":"apply_patch","cwd":sys.argv[1],"tool_input":{"command":"*** Begin Patch\n"+"\n".join(sys.argv[2:])+"\n*** End Patch"}}))' "$R" "$@"; }

new_proj a
expect "apply_patch 改暂缓项记录" pre "$(patch '*** Update File: docs/devdocs/records/backlog/BL-2026-12-23-later.json' '@@')" '"permissionDecision": "deny"'
expect "多文件补丁第二个路径命中" pre "$(patch '*** Update File: src/a.py' '@@' '*** Update File: docs/devdocs/state/tasks/T-1.json' '@@')" '"permissionDecision": "deny"'
expect "Move to 目标命中" pre "$(patch '*** Update File: docs/a.md' '*** Move to: docs/devdocs/state/tasks/T-1.json' '@@')" '"permissionDecision": "deny"'
# 官方文档写明 shell 的工具名是 Bash，没写明 command 是字符串还是数组，两种都要认
expect "Bash 字符串命令" pre \
  '{"tool_name":"Bash","cwd":"'"$R"'","tool_input":{"command":".keel/bin/keel state accept"}}' '"permissionDecision": "deny"'
expect "Bash 数组命令" pre \
  '{"tool_name":"Bash","cwd":"'"$R"'","tool_input":{"command":["bash","-lc",".keel/bin/keel state accept"]}}' '另开一个终端'
new_proj drift; echo 'print(1)' > "$R/app.py"
expect "Post 只改代码" post "$(patch '*** Add File: app.py' '+print(1)')" 'devdocs-drift'
R="$TMP/nokeel"; mkdir -p "$R"
expect "非 keel 项目静默" pre '{"tool_name":"Bash","cwd":"'"$R"'","tool_input":{"command":"keel state accept"}}' ""

# matcher 不含这两个工具名，客户端就不会调用 hook
for ev in PreToolUse PostToolUse; do
  n=$((n+1))
  m=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hooks"][sys.argv[2]][0]["matcher"])' "$DIR/hooks.json" "$ev")
  [ "$m" = "apply_patch|Bash" ] || { echo "FAIL $ev matcher: $m"; fail=1; }
done

# 插件根变量为空 / 文件不存在：hooks.json 的每条 command 都须静默放行（退出 0）
for ev in SessionStart PreToolUse PostToolUse; do
  cmd=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hooks"][sys.argv[2]][0]["hooks"][0]["command"])' "$DIR/hooks.json" "$ev")
  n=$((n+1))
  out=$(echo '{}' | PLUGIN_ROOT= /bin/bash -c "$cmd" 2>&1); rc=$?
  { [ -z "$out" ] && [ $rc -eq 0 ]; } || { echo "FAIL 插件根为空 $ev 须 exit 0 且静默: rc=$rc $out"; fail=1; }
done

new_proj bash; echo '{"hand":1}' > "$R/docs/devdocs/state/tasks/T-1.json"
expect "Post 发现手改的状态文件" post '{"tool_name":"Bash","cwd":"'"$R"'","tool_input":{"command":"echo"}}' '"decision": "block"'
new_proj ss; rm -rf "$R/.keel"
expect "SessionStart 写出 shim" session-start '{"cwd":"'"$R"'"}' "可开工 T-1"
[ -x "$R/.keel/bin/keel" ] || { echo "FAIL SessionStart 未写出 .keel/bin/keel"; fail=1; }
python3 "$KEEL" --root "$R" task set T-1 --status 进行中 >/dev/null
expect "SessionStart 注入台账进度" session-start '{"cwd":"'"$R"'"}' "keel 进度"
expect "SessionStart 提示由 keel 接手" session-start '{"cwd":"'"$R"'"}' '先用 `keel:pipeline`'
R="$TMP/plain"; mkdir -p "$R"; git -C "$R" init -q
expect "普通项目 SessionStart 询问一次" session-start '{"cwd":"'"$R"'"}' '直接走 `keel:pipeline`'
expect "普通项目 Post 静默" post '{"tool_name":"Bash","cwd":"'"$R"'","tool_input":{"command":"echo"}}' ""

[ $fail -eq 0 ] && echo "codex adapter: $n 个用例全部通过"
exit $fail
