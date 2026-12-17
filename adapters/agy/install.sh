#!/usr/bin/env bash
# 安装 keel 到 agy：agy 不跟随软链，须先拷成真实文件的暂存目录再 `agy plugin install`。更新拉代码后重跑。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
command -v agy >/dev/null || { echo "未找到 agy 命令，请先安装 Antigravity CLI" >&2; exit 1; }
# KEEL_MANIFEST 仅测试用，指向替代 manifest
VERSION=$(python3 - "${KEEL_MANIFEST:-$ROOT/.claude-plugin/plugin.json}" 2>/dev/null <<'PY'
import json, sys
print(json.load(open(sys.argv[1]))["version"])
PY
) || { echo "读不到 keel 版本号（${KEEL_MANIFEST:-$ROOT/.claude-plugin/plugin.json} 的 version），未安装" >&2; exit 1; }
[ -n "$VERSION" ] || { echo "keel 版本号为空，未安装" >&2; exit 1; }

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
S="$TMP/keel"; mkdir "$S"
cp "$ROOT/adapters/agy/hooks.json" "$ROOT/adapters/agy/hook.py" "$S/"
cp -RL "$ROOT/skills" "$S/skills"
find "$S" \( -name tests -o -name __pycache__ \) -type d -prune -exec rm -rf {} +
python3 - "$ROOT/adapters/agy/plugin.json" "$S/plugin.json" "$VERSION" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["version"] = sys.argv[3]
json.dump(d, open(sys.argv[2], "w"), ensure_ascii=False, indent=2)
PY

agy plugin validate "$S" >/dev/null || { echo "agy plugin validate 失败：agy plugin validate $S" >&2; exit 1; }
if agy plugin list --json | python3 -c 'import json,sys; sys.exit(0 if any(p.get("name")=="keel" for p in json.load(sys.stdin)) else 1)'; then
  agy plugin uninstall keel >/dev/null
fi
agy plugin install "$S" >/dev/null || { echo "keel 旧版可能已卸载但新版安装失败：原因见上，修复后重跑 bash adapters/agy/install.sh" >&2; exit 1; }
echo "已安装 keel $VERSION 到 agy；卸载：agy plugin uninstall keel"
