// Pi adapter 测试：假 pi + 临时 keel 项目，真实调用主体。运行：node adapters/pi/test.mjs
import { execFileSync } from "node:child_process"
import { mkdtempSync, mkdirSync, writeFileSync, realpathSync } from "node:fs"
import { tmpdir } from "node:os"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const REPO = join(dirname(fileURLToPath(import.meta.url)), "..", "..")
const KEEL = join(REPO, "skills", "shared", "scripts", "keel.py")
const extension = (await import("./extension.ts")).default // 动态 import 即可加载性证明
const tmp = realpathSync(mkdtempSync(join(tmpdir(), "keel-pi-")))
process.env.XDG_CONFIG_HOME = join(tmp, "cfg") // 不碰用户自己的 keel 选择
let n = 0
let failed = 0

const sh = (cmd, args, cwd) => execFileSync(cmd, args, { cwd, stdio: "pipe" })
function newProj(name) {
  const r = join(tmp, name)
  mkdirSync(join(r, "docs", "devdocs"), { recursive: true })
  sh("git", ["init", "-q", "-b", "main"], r)
  sh("git", ["config", "user.email", "t@t"], r)
  sh("git", ["config", "user.name", "t"], r)
  sh("python3", [KEEL, "--root", r, "init", "--main", "main"], r)
  sh("python3", [KEEL, "--root", r, "doc", "new", "baseline"], r)
  sh("git", ["add", "docs"], r)
  sh("git", ["commit", "-qm", "baseline"], r)
  sh("git", ["checkout", "-q", "-b", "feat/x"], r)
  sh("python3", [KEEL, "--root", r, "req", "start", "--title", "x"], r)
  sh("python3", [join(dirname(KEEL), "tests", "helpers.py"), r], r)
  sh("git", ["add", "-A"], r)
  sh("git", ["commit", "-qm", "init"], r)
  return r
}

function load(sent = []) {
  const handlers = {}
  extension({ on: (name, fn) => { handlers[name] = fn }, sendMessage: (msg, opts) => sent.push({ msg, opts }) })
  return handlers
}

async function check(name, fn) {
  n++
  try { await fn() } catch (e) { failed++; console.log(`FAIL ${name}: ${e.message}`) }
}
const ok = (c, msg) => { if (!c) throw new Error(msg) }
const call = (toolName, input) => ({ toolName, toolCallId: "1", input })
const result = (toolName, input) => ({ ...call(toolName, input), content: [{ type: "text", text: "out" }], isError: false })

await check("tool_call: edit 状态文件（带 @ 前缀）被拦", async () => {
  const r = newProj("pre-edit")
  const res = await load().tool_call(call("edit", { path: "@docs/devdocs/state/tasks/T-1.json" }), { cwd: r })
  ok(res?.block === true && res.reason.includes("状态文件只能由 keel 写"), `实际 ${JSON.stringify(res)}`)
})

await check("tool_call: bash keel state accept 被拦", async () => {
  const r = newProj("pre-bash")
  const res = await load().tool_call(call("bash", { command: ".keel/bin/keel state accept" }), { cwd: r })
  ok(res?.block === true && res.reason.includes("另开一个终端"), `实际 ${JSON.stringify(res)}`)
})

await check("tool_result: edit 代码后 content 末项含 devdocs-drift", async () => {
  const r = newProj("post-edit")
  writeFileSync(join(r, "a.txt"), "code\n")
  const res = await load().tool_result(result("write", { path: "a.txt" }), { cwd: r })
  const c = res?.content
  ok(Array.isArray(c) && c.length === 2 && c[0].text === "out" && c[1].type === "text" && c[1].text.includes("devdocs-drift"),
    `实际 ${JSON.stringify(res)}`)
})

await check("tool_result: isError 时不调主体、不改", async () => {
  const r = newProj("post-err")
  writeFileSync(join(r, "a.txt"), "code\n")
  const res = await load().tool_result({ ...result("write", { path: "a.txt" }), isError: true }, { cwd: r })
  ok(res === undefined, `实际 ${JSON.stringify(res)}`)
})

await check("session_start: 未迁移项目 → sendMessage 一次且 nextTurn", async () => {
  const r = join(tmp, "unmigrated")
  mkdirSync(join(r, "docs", "devdocs"), { recursive: true })
  sh("git", ["init", "-q"], r)
  writeFileSync(join(r, "docs/devdocs/04-dev-tasks.md"), "---\nspec_version: tasks.v2\n---\nx\n")
  const sent = []
  await load(sent).session_start({ reason: "startup" }, { cwd: r })
  ok(sent.length === 1 && sent[0].opts?.deliverAs === "nextTurn" && sent[0].msg.content.includes("尚未迁移"),
    `实际 ${JSON.stringify(sent)}`)
})

await check("session_start: 已迁移且有进行中卡 → sendMessage 含 keel 进度", async () => {
  const r = newProj("progress")
  sh("python3", [KEEL, "--root", r, "task", "set", "T-1", "--status", "进行中"], r)
  const sent = []
  await load(sent).session_start({ reason: "startup" }, { cwd: r })
  ok(sent.length === 1 && sent[0].msg.content.includes("keel 进度"), `实际 ${JSON.stringify(sent)}`)
})

await check("session_start: sendMessage 抛错也不外抛", async () => {
  const r = join(tmp, "unmigrated")
  const h = {}
  extension({ on: (name, fn) => { h[name] = fn }, sendMessage: () => { throw new Error("boom") } })
  await h.session_start({ reason: "startup" }, { cwd: r })
})

await check("非 keel 项目：tool_call 返回 undefined", async () => {
  const r = join(tmp, "plain")
  mkdirSync(r)
  const res = await load().tool_call(call("edit", { path: "docs/devdocs/state/tasks/T-1.json" }), { cwd: r })
  ok(res === undefined, `实际 ${JSON.stringify(res)}`)
})

await check("普通项目：session_start 询问一次，tool_result 不改", async () => {
  const r = join(tmp, "plain")
  sh("git", ["init", "-q"], r)
  const sent = []
  const h = load(sent)
  await h.session_start({ reason: "startup" }, { cwd: r })
  ok(sent.length === 1 && sent[0].msg.content.includes("直接走 `pipeline`"), `实际 ${JSON.stringify(sent)}`)
  ok((await h.tool_result(result("write", { path: "a.txt" }), { cwd: r })) === undefined, "post 应静默")
})

await check("主体崩溃：不拦、不改", async () => {
  const r = newProj("crash")
  writeFileSync(join(r, "a.txt"), "code\n")
  process.env.KEEL_PY = join(tmp, "no-such-keel.py")
  try {
    const h = load()
    const pre = await h.tool_call(call("edit", { path: "docs/devdocs/state/tasks/T-1.json" }), { cwd: r })
    const post = await h.tool_result(result("write", { path: "a.txt" }), { cwd: r })
    ok(pre === undefined && post === undefined, `实际 pre=${JSON.stringify(pre)} post=${JSON.stringify(post)}`)
  } finally { delete process.env.KEEL_PY }
})

if (failed) process.exit(1)
console.log(`pi adapter: ${n} 个用例全部通过`)
