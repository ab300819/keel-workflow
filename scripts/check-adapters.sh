#!/usr/bin/env bash
# 主体 / adapter 边界检查（设计稿 docs/superpowers/specs/2026-12-17-client-adapters-design.md §5.4）。
# 违规逐条打印「文件:行: 原因」并退出 1；通过打印 check-adapters OK。不随插件分发。
cd "$(dirname "$0")/.." || exit 3
fail=0
bad() { echo "$1"; fail=1; }

# 1. 主体代码不认识客户端：客户端名大小写不敏感，环境变量名大小写敏感。
#    豁免 .claude/rules/（devdocs 协议规定的用户项目路径）与行内标记 check-adapters: allow（文档内容 lint 的规则 id 等）。
body=$(find skills/*/scripts -type f ! -path '*/tests/*' ! -path '*/fixtures/*' ! -path '*/__pycache__/*' \
  ! -path '*/checks/test-*.sh' | sort)
if [ -n "$body" ]; then
  # shellcheck disable=SC2086
  { grep -HnIiE 'adapters/|claude|codex|opencode|\bpi\b|\bagy\b' $body; grep -HnIE 'CLAUDE_[A-Z]|PLUGIN_ROOT' $body; } \
    | grep -vE '\.claude/rules/|"\.claude", "rules"|check-adapters: allow' | sort -u -t: -k1,1 -k2,2n \
    | while IFS=: read -r f n _; do echo "$f:$n: 主体代码出现客户端名 / adapters 路径 / 客户端环境变量"; done \
    | grep . && fail=1
fi

# 2. adapter 之间不互相引用
for d in adapters/*/; do
  x=$(basename "$d")
  while IFS=: read -r f n m; do
    [ "$m" = "adapters/$x" ] || bad "$f:$n: 引用了别的 adapter（$m）"
  done < <(grep -rHnoI 'adapters/[A-Za-z0-9_.-]*' "$d")
done

# 3. adapters/ 顶层只允许 README.md 与各端目录
for e in adapters/* adapters/.[!.]*; do
  [ -e "$e" ] || continue
  case "$(basename "$e")" in
    README.md) [ -f "$e" ] || bad "$e:0: 应为文件" ;;
    claude|codex|opencode|pi|agy) [ -d "$e" ] || bad "$e:0: 应为目录" ;;
    *) bad "$e:0: adapters/ 顶层只允许 README.md 与 claude codex opencode pi agy" ;;
  esac
done

[ $fail = 0 ] && echo "check-adapters OK"
exit $fail
