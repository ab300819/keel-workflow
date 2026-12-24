// OpenCode adapter 测试：假 ctx + 临时 keel 项目，真实调用主体。运行：node adapters/opencode/test.mjs
import { execFileSync } from "node:child_process"
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, readdirSync, existsSync, realpathSync } from "node:fs"
import { tmpdir } from "node:os"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const REPO = join(dirname(fileURLToPath(import.meta.url)), "..", "..")
const KEEL = join(REPO, "skills", "shared", "scripts", "keel.py")
const plugin = (await import("./plugin.js")).default
const tmp = realpathSync(mkdtempSync(join(tmpdir(), "keel-oc-")))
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

async function load(dir, old = false) {
  const skills = []
  const hooks = {}
  await plugin.setup({
    session: old ? undefined : { hook: (name, fn) => { hooks[name] = fn } },
    location: { directory: dir },
    skill: { transform: (fn) => fn({ add: (s) => skills.push(s) }) },
    tool: { hook: (name, fn) => { hooks[name] = fn } },
  })
  return { skills, hooks }
}

async function check(name, fn) {
  n++
  try { await fn() } catch (e) { failed++; console.log(`FAIL ${name}: ${e.message}`) }
}
const ok = (c, msg) => { if (!c) throw new Error(msg) }

const patch = (p) => `*** Begin Patch\n*** Update File: ${p}\n@@\n-a\n+b\n*** End Patch`
const after = (tool, input, content) => ({ tool, input, status: "completed", result: { content } })

await check("注册 skill 数 = skills/*/SKILL.md 数且不含 shared", async () => {
  const { skills } = await load(newProj("skills"))
  const want = readdirSync(join(REPO, "skills")).filter((d) => existsSync(join(REPO, "skills", d, "SKILL.md")))
  ok(skills.length === want.length && skills.length > 0, `注册 ${skills.length}，应为 ${want.length}`)
  ok(!skills.some((s) => s.id === "shared"), "不应含 shared")
  ok(skills.every((s) => s.name === `keel:${s.id}`), "注册名应带 keel: 前缀")
})

await check("context: 每个会话只算一次，文字相同", async () => {
  const r = join(tmp, "plain")
  mkdirSync(r)
  sh("git", ["init", "-q"], r)
  const calls = join(tmp, "calls")
  const spy = join(tmp, "spy.py")
  writeFileSync(spy, `import subprocess, sys\nopen(${JSON.stringify(calls)}, "a").write("x")\nsys.exit(subprocess.run([sys.executable, ${JSON.stringify(KEEL)}, *sys.argv[1:]]).returncode)\n`)
  process.env.KEEL_PY = spy
  try {
    const { hooks } = await load(r)
    const ask = async (sessionID) => {
      const ev = { sessionID, system: [{ type: "text", text: "base" }] }
      await hooks.context(ev)
      return ev.system
    }
    writeFileSync(calls, "") // setup 那次不算
    const [a, b] = [await ask("s1"), await ask("s1")]
    ok(a.length === 2 && a[1].type === "text" && a[1].text.includes("直接走 `keel:pipeline`"), `实际 ${JSON.stringify(a)}`)
    ok(a[1].text === b[1].text && readFileSync(calls, "utf8") === "x", "同一会话应只调一次主体，文字相同")
    await ask("s2")
    ok(readFileSync(calls, "utf8") === "xx", "新会话应再调一次")
    const ev = after("shell", { command: "echo" }, "out")
    await hooks["execute.after"](ev)
    ok(ev.result.content === "out", "普通项目 post 应静默")
  } finally { delete process.env.KEEL_PY }
})

await check("旧版没有 session.hook：setup 不抛", async () => {
  await load(newProj("old"), true)
})

await check("before: patch 改状态文件抛错", async () => {
  const { hooks } = await load(newProj("pre"))
  let err
  try {
    await hooks["execute.before"]({ tool: "patch", input: { patchText: patch("docs/devdocs/state/tasks/T-1.json") } })
  } catch (e) { err = e }
  ok(err && err.message.includes("状态文件只能由 keel 写"), `应抛含 K1 的错，实际 ${err && err.message}`)
})

await check("after: 字符串 content 追加后仍为字符串并含 devdocs-drift", async () => {
  const r = newProj("post-str")
  const { hooks } = await load(r)
  writeFileSync(join(r, "a.txt"), "code\n")
  const ev = after("shell", { command: "echo" }, "out")
  await hooks["execute.after"](ev)
  ok(typeof ev.result.content === "string" && ev.result.content.startsWith("out") && ev.result.content.includes("devdocs-drift"),
    `实际 ${JSON.stringify(ev.result.content)}`)
})

await check("after: 数组 content 追加一项 text", async () => {
  const r = newProj("post-arr")
  const { hooks } = await load(r)
  writeFileSync(join(r, "a.txt"), "code\n")
  const ev = after("shell", { command: "echo" }, [{ type: "text", text: "out" }])
  await hooks["execute.after"](ev)
  const c = ev.result.content
  ok(Array.isArray(c) && c.length === 2 && c[1].type === "text" && c[1].text.includes("devdocs-drift"), `实际 ${JSON.stringify(c)}`)
})

await check("主体崩溃：before 不抛、after 不改结果", async () => {
  const r = newProj("crash")
  const { hooks } = await load(r)
  writeFileSync(join(r, "a.txt"), "code\n")
  process.env.KEEL_PY = join(tmp, "no-such-keel.py")
  try {
    await hooks["execute.before"]({ tool: "patch", input: { patchText: patch("docs/devdocs/state/tasks/T-1.json") } })
    const ev = after("shell", { command: "echo" }, "out")
    await hooks["execute.after"](ev)
    ok(ev.result.content === "out", `结果被改: ${JSON.stringify(ev.result.content)}`)
  } finally { delete process.env.KEEL_PY }
})

if (failed) process.exit(1)
console.log(`opencode adapter: ${n} 个用例全部通过`)
