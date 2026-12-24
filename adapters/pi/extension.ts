/**
 * keel Pi 适配层：把 Pi 的 tool_call / tool_result / session_start 各接到一次 `keel.py event`，
 * 判定逻辑全在主体，本文件只翻译 Pi 的事件形状、落实 block/message。skill 由根 package.json 的
 * "pi".skills 交给 Pi 自己发现，不在这里注册。
 *
 * 契约依据（pi-coding-agent 1.7.0 docs/extensions.md）：
 *   - "Writing an Extension"：默认导出 factory(pi)，经 jiti 加载，TS 无需编译；不 import 宿主包，
 *     只用类型擦除后 node 也能直接跑的写法（测试即用 node 动态 import 本文件）。
 *   - "tool_call"：返回 { block: true, reason } 拦截；内置 bash 的 input 为 { command }。
 *     edit / write 的 input 为 { path }（dist/core/tools/{edit,write}.d.ts）；"Custom Tools" 节注明
 *     模型可能给路径加前导 @，内置工具会去掉，这里同样去掉。
 *   - "tool_result"：可返回部分补丁；替换 content 而不回传 structuredContent 会丢掉后者，可接受。
 *   - 会话开始提示："pi.sendMessage" 节——自定义消息参与 LLM 上下文；deliverAs "nextTurn"
 *     排到下一次用户提示，不触发回合。session_start 时会话空闲，故用它而非 before_agent_start。
 */

import { execFile } from "node:child_process"
import { existsSync } from "node:fs"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const KEEL = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "skills", "shared", "scripts", "keel.py")

/** 调一次主体；出错、非零退出、输出非法 JSON 一律当作无结果（放行）。 */
function keelEvent(root: string, event: string, extra: string[] = []): Promise<any> {
  // 调用前提：pre / post 只在 keel 项目或 skill 库自身调；session-start 一律调，说不说由主体定
  if (event !== "session-start" && !existsSync(join(root, "docs", "devdocs")) && !existsSync(join(root, "skills", "pipeline", "scripts", "health-lint.py"))) {
    return Promise.resolve(null)
  }
  const keel = process.env.KEEL_PY || KEEL // KEEL_PY 仅测试用
  return new Promise((resolve) => {
    execFile(
      "python3",
      [keel, "--root", root, "event", event, "--client", "pi", ...extra],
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

/** 只关心的工具返回主体参数，其余返回 null。 */
function eventArgs(toolName: string, input: any): string[] | null {
  if (toolName === "bash") return ["--kind", "shell", `--command=${input?.command ?? ""}`]
  if (toolName !== "edit" && toolName !== "write") return null
  return ["--kind", "edit", `--path=${String(input?.path ?? "").replace(/^@/, "")}`]
}

const rootOf = (ctx: any): string => ctx?.cwd || process.cwd()

export default function (pi: any): void {
  pi.on("session_start", async (_event: any, ctx: any) => {
    const r = await keelEvent(rootOf(ctx), "session-start")
    if (!r?.message) return
    try {
      pi.sendMessage({ customType: "keel", content: r.message, display: true }, { deliverAs: "nextTurn" })
    } catch {} // 提示送不出去也不能让会话启动失败
  })
  pi.on("tool_call", async (event: any, ctx: any) => {
    const args = eventArgs(event.toolName, event.input)
    if (!args) return
    const r = await keelEvent(rootOf(ctx), "pre", args)
    if (r?.action === "block") return { block: true, reason: r.message }
  })
  pi.on("tool_result", async (event: any, ctx: any) => {
    if (event.isError) return // 工具执行失败没改到东西，同 OpenCode 只看成功结果
    const args = eventArgs(event.toolName, event.input)
    if (!args) return
    const r = await keelEvent(rootOf(ctx), "post", args)
    if (r?.message) return { content: [...(event.content || []), { type: "text", text: r.message }] }
  })
}
