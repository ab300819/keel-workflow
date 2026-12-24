#!/bin/bash
# agy adapter 的固定用例：bash adapters/agy/test.sh
set -u
for v in $(env | grep -o "^GIT_[A-Z_]*"); do unset "$v"; done   # 夹具 git 不能落到外层仓库
DIR="$(cd "$(dirname "$0")" && pwd)"
KEEL="$DIR/../../skills/shared/scripts/keel.py"
export KEEL_PY="$KEEL"   # 仓内无暂存布局，显式指向主体
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
export XDG_CONFIG_HOME="$TMP/cfg"   # 不碰用户自己的 keel 选择
fail=0; n=0

# new_proj <名字>：已初始化 keel 状态、含任务 T-1 并已提交的项目
new_proj() {
  R="$TMP/$1"; mkdir -p "$R/docs/devdocs"
  git -C "$R" init -q -b main; git -C "$R" config user.email t@t; git -C "$R" config user.name t
  python3 "$KEEL" --root "$R" init --main main >/dev/null && python3 "$KEEL" --root "$R" doc new baseline >/dev/null
  git -C "$R" add docs; git -C "$R" commit -qm baseline; git -C "$R" checkout -q -b feat/x
  python3 "$KEEL" --root "$R" req start --title x >/dev/null && python3 "$(dirname "$KEEL")/tests/helpers.py" "$R"
  git -C "$R" add -A; git -C "$R" commit -qm init
}
# run <事件> <payload>：设 OUT / RC，并校验输出是单个合法 JSON
run() {
  OUT=$(printf '%s' "$2" | ${ENVX:-env} python3 "$DIR/hook.py" "$1" 2>&1); RC=$?
  printf '%s' "$OUT" | python3 -c 'import json,sys; json.loads(sys.stdin.read())' 2>/dev/null || { echo "FAIL $3: 输出不是合法 JSON: $OUT"; fail=1; }
}
# has <用例名> <子串>
has() { n=$((n+1)); local k=$1; shift; for x in "$@"; do case "$OUT" in *"$x"*) ;; *) echo "FAIL $k: 应含「$x」，实际 ${OUT:-<空>}"; fail=1;; esac; done; }
# pl <事件名> <工具> <args JSON> [result JSON]：拼实测形状的 payload（cwd = $R）
pl() { python3 -c 'import json,sys; d={"hookEventName":sys.argv[1],"cwd":sys.argv[4],"toolCall":{"name":sys.argv[2],"args":json.loads(sys.argv[3])}}
if sys.argv[5]: d["result"]=json.loads(sys.argv[5]); d["error"]=""
print(json.dumps(d))' "$1" "$2" "$3" "$R" "${4:-}" ; }

new_proj a
run pre "$(pl PreToolUse write_file '{"Content":"x","Path":"'"$R"'/docs/devdocs/state/tasks/T-1.json"}')" 状态文件
has "pre 写状态文件" '"decision": "deny"' '状态文件只能由 keel 写'
run pre "$(pl PreToolUse run_command '{"CommandLine":".keel/bin/keel state accept","WaitMsBeforeAsync":5000}')" 命令
has "pre 手工 accept" '"decision": "deny"' '另开一个终端'

new_proj drift; echo 'print(1)' > "$R/src.py"; mkdir -p "$R/src"; echo 'print(2)' > "$R/src/a.py"
run post "$(pl PostToolUse edit_file '{"Path":"'"$R"'/src/a.py","Target":"1","Replacement":"2"}' '"Made 1 replacement"')" post
has "post 以原 result 开头且含 drift" '"overwriteResult": "Made 1 replacement' 'devdocs-drift'
new_proj drift2; mkdir -p "$R/src"; echo 'print(2)' > "$R/src/a.py"
run post "$(pl PostToolUse edit_file '{"Path":"'"$R"'/src/a.py"}')" post-noresult
n=$((n+1)); case "$OUT" in *None*) echo "FAIL post 无 result: 含 None: $OUT"; fail=1;; esac
has "post 无 result 不含 None" 'overwriteResult'

R="$TMP/ss"; mkdir -p "$R/docs/devdocs"; git -C "$R" init -q; printf -- '---\nspec_version: tasks.v2\n---\nx\n' > "$R/docs/devdocs/04-dev-tasks.md"
run session-start '{"hookEventName":"SessionStart","cwd":"'"$R"'"}' ss
has "session-start 未迁移" '"injectSteps"' '尚未迁移'
new_proj prog; python3 "$KEEL" --root "$R" task set T-1 --status 进行中 >/dev/null
run session-start '{"hookEventName":"SessionStart","cwd":"'"$R"'"}' prog
has "session-start 台账进度" '"injectSteps"' 'keel 进度'

R="$TMP/nokeel"; mkdir -p "$R"
run pre "$(pl PreToolUse run_command '{"CommandLine":"keel state accept"}')" nokeel
n=$((n+1)); [ "$OUT" = "{}" ] || { echo "FAIL 非 keel 项目: 应恰为 {}，实际 $OUT"; fail=1; }

R="$TMP/plain"; mkdir -p "$R"; git -C "$R" init -q
run session-start '{"hookEventName":"SessionStart","cwd":"'"$R"'"}' plain
has "普通项目 session-start 询问一次" '"injectSteps"' '直接走 `pipeline`'
run post "$(pl PostToolUse edit_file '{"Path":"a"}' '"ok"')" plain-post
n=$((n+1)); [ "$OUT" = "{}" ] || { echo "FAIL 普通项目 post: 应恰为 {}，实际 $OUT"; fail=1; }

new_proj crash; printf '#!/bin/sh\necho garbage\nexit 1\n' > "$TMP/bad.sh"
ENVX="env KEEL_PY=$TMP/bad.sh" run pre "$(pl PreToolUse run_command '{"CommandLine":".keel/bin/keel state accept"}')" crash
n=$((n+1)); { [ "$OUT" = "{}" ] && [ $RC -eq 0 ]; } || { echo "FAIL 主体崩溃: 应 {} 且 exit 0，实际 rc=$RC $OUT"; fail=1; }

# payload 缺 cwd：不能回退到进程 cwd，应放行
run pre '{"hookEventName":"PreToolUse","toolCall":{"name":"run_command","args":{"CommandLine":"keel state accept"}}}' nocwd
n=$((n+1)); [ "$OUT" = "{}" ] || { echo "FAIL 缺 cwd: 应恰为 {}，实际 $OUT"; fail=1; }

# 安装：HOME 指到临时目录隔离，用户真实 ~/.gemini 不受影响
if command -v agy >/dev/null 2>&1; then
  REPO="$(cd "$DIR/../.." && pwd)"
  H="$TMP/home"; mkdir -p "$H"
  pdir() { ls -d "$H"/.gemini/config/plugins/*/ 2>/dev/null | head -1; }
  ver() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$1"; }
  n=$((n+1)); HOME="$H" bash "$DIR/install.sh" >"$TMP/i1.log" 2>&1 || { echo "FAIL 安装: exit 非 0: $(cat "$TMP/i1.log")"; fail=1; }
  P=$(pdir)
  n=$((n+1)); [ -n "$P" ] && [ -f "$P/skills/pipeline/SKILL.md" ] && [ ! -L "$P/skills/pipeline/SKILL.md" ] || { echo "FAIL 安装: 缺 skills/pipeline/SKILL.md 真实文件"; fail=1; }
  n=$((n+1)); [ -z "$P" ] || [ -z "$(find "$P" -type l)" ] || { echo "FAIL 安装: 含软链"; fail=1; }
  n=$((n+1)); [ -z "$P" ] || [ -z "$(find "$P" -name tests -o -name __pycache__)" ] || { echo "FAIL 安装: 含 tests/ 或 __pycache__"; fail=1; }
  n=$((n+1)); [ -n "$P" ] && [ "$(ver "$P/plugin.json")" = "$(ver "$REPO/.claude-plugin/plugin.json")" ] || { echo "FAIL 安装: version 与 .claude-plugin/plugin.json 不一致"; fail=1; }
  n=$((n+1)); HOME="$H" bash "$DIR/install.sh" >"$TMP/i2.log" 2>&1 || { echo "FAIL 重装: exit 非 0: $(cat "$TMP/i2.log")"; fail=1; }
  H2="$TMP/home2"; mkdir -p "$H2"
  n=$((n+1)); HOME="$H2" KEEL_MANIFEST="$TMP/nope.json" bash "$DIR/install.sh" >/dev/null 2>&1 && { echo "FAIL 无版本: 应失败退出"; fail=1; }
  n=$((n+1)); [ ! -d "$H2/.gemini/config/plugins" ] || [ -z "$(ls -A "$H2/.gemini/config/plugins")" ] || { echo "FAIL 无版本: 不应装入插件"; fail=1; }
else
  echo "SKIP 安装用例：未找到 agy"
fi

[ $fail -eq 0 ] && echo "agy adapter: $n 个用例全部通过"
exit $fail
