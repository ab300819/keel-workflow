/**
 * keel OpenCode 适配层（仅 v2，v1 插件 API 不再支持）—— 做两件事：
 *   1. 把包内 skills/<name>/SKILL.md 注册进 OpenCode（ctx.skill.transform），免软链；
 *   2. 把 tool.hook("execute.before" / "execute.after")、session.hook("context") 与 setup 各接到 `keel.py event`，
 *      判定逻辑全在主体，本文件只翻译 OpenCode 的事件形状、落实 block/message。
 *
 * 安装：opencode plugin add github:ab300819/keel-workflow
 *   包入口由仓库根 package.json 的 main 指向本文件。
 *
 * 契约依据（官方，opencode 2.0.20 实测）：
 *   - 插件形状与发现 https://opencode.ai/v2/docs/build/plugins
 *     默认导出 { id, setup(ctx) }；Plugin.define 只是恒等函数，故不 import @opencode/plugin，
 *     软链文件无需解析依赖。
 *   - execute.after 事件见 @opencode/plugin 的 dist/promise/tool.d.ts：
 *     { tool, input, status } & ({ status:"completed", result } | { status:"error", error })；
 *     result.content（string | {type:"text",text}[]）是模型读到的工具结果文本。
 *   - 实测工具名：改文件走 edit / write / patch（patch 用 input.patchText，无路径字段），shell 走 `shell`。
 *   - OpenCode 无 additionalContext 通道：工具后的提示追加进 result.content；会话开始提示追加进 context hook 的
 *     event.system（@opencode/plugin 2.5.0 的 dist/promise/session.d.ts：SessionContext）。
 */

import { execFile } from "node:child_process"
import { existsSync, readFileSync, readdirSync } from "node:fs"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..")
const SKILLS_DIR = join(ROOT, "skills")
const EDIT_TOOLS = new Set(["edit", "write", "patch"])
const PATCH_HEADER = /^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$/gm

/** 调一次主体；出错、非零退出、输出非法 JSON 一律当作无结果（放行）。 */
function keelEvent(root, event, extra = []) {
  // 调用前提：pre / post 只在 keel 项目或 skill 库自身调；session-start 一律调，说不说由主体定
  if (event !== "session-start" && !existsSync(join(root, "docs", "devdocs")) && !existsSync(join(root, "skills", "pipeline", "scripts", "health-lint.py"))) {
    return Promise.resolve(null)
  }
  const keel = process.env.KEEL_PY || join(SKILLS_DIR, "shared", "scripts", "keel.py") // KEEL_PY 仅测试用
  return new Promise((resolve) => {
    execFile(
      "python3",
      [keel, "--root", root, "event", event, "--client", "opencode", ...extra],
      { cwd: root, timeout: 30_000 },
      (err, stdout) => {
        if (err) return resolve(null)
        try {
          resolve(stdout.trim() ? JSON.parse(stdout) : null)
        } catch {
          resolve(null)
        }
      },
    )
  })
}

function pathsOf(tool, input = {}) {
  if (tool === "patch") return [...String(input.patchText || "").matchAll(PATCH_HEADER)].map((m) => m[1])
  const p = input.filePath || input.path
  return p ? [p] : []
}

function eventArgs(tool, input = {}) {
  return tool === "shell"
    ? ["--kind", "shell", `--command=${input.command || ""}`]
    : ["--kind", "edit", ...pathsOf(tool, input).map((p) => `--path=${p}`)]
}

/** 读 skills/<name>/SKILL.md；无 SKILL.md 的目录（如 shared/）跳过。description 支持单行与 >/| 块。 */
function loadSkills() {
  const skills = []
  for (const dir of readdirSync(SKILLS_DIR, { withFileTypes: true })) {
    if (!dir.isDirectory()) continue
    const path = join(SKILLS_DIR, dir.name, "SKILL.md")
    let text
    try {
      text = readFileSync(path, "utf8")
    } catch {
      continue
    }
    const m = text.match(/^---\n([\s\S]*?)\n---\n?/)
    const front = m ? m[1] : ""
    const d = front.match(/^description:[ \t]*(?:[>|][+-]?[ \t]*\n((?:[ \t]+.*\n?)+)|(.*))$/m)
    const description = d ? (d[1] ? d[1].trim().split(/\s*\n\s*/).join(" ") : d[2].trim()) : undefined
    skills.push({ id: dir.name, name: `keel:${dir.name}`, description, path, content: m ? text.slice(m[0].length) : text })
  }
  return skills
}

export default {
  id: "keel",
  async setup(ctx) {
    const root = ctx.location?.directory || process.cwd()
    const skills = loadSkills()
    await ctx.skill.transform((editor) => {
      for (const skill of skills) editor.add(skill)
    })
    const sessionStart = () => keelEvent(root, "session-start", ["--skill-prefix", "keel:"])
    await sessionStart() // setup 无注入通道，message 丢弃；调用只为让主体装垫片
    // 每个会话首次请求时算一次、之后原样追加：每次重算要多跑主体，文字变了还会让提示缓存失效
    const started = new Map()
    await ctx.session?.hook?.("context", async (event) => {
      if (!started.has(event.sessionID)) started.set(event.sessionID, sessionStart())
      const r = await started.get(event.sessionID)
      if (r?.message) event.system.push({ type: "text", text: r.message })
    })
    await ctx.tool.hook("execute.before", async (event) => {
      if (!EDIT_TOOLS.has(event.tool) && event.tool !== "shell") return
      const r = await keelEvent(root, "pre", eventArgs(event.tool, event.input))
      if (r?.action === "block") throw new Error(r.message)
    })
    await ctx.tool.hook("execute.after", async (event) => {
      if (event.status !== "completed") return
      if (!EDIT_TOOLS.has(event.tool) && event.tool !== "shell") return
      const r = await keelEvent(root, "post", eventArgs(event.tool, event.input))
      if (!r?.message) return
      const c = event.result.content
      event.result = {
        ...event.result,
        content: typeof c === "string" ? `${c}\n\n${r.message}` : [...(c || []), { type: "text", text: r.message }],
      }
    })
  },
}
