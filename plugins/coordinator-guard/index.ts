// coordinator-guard: deterministic dispatch/completion gate for the pack's
// subagents (builder/explorer/verifier/comment-sweeper). Envelope *shape* checks delegate to
// scripts/validate-envelope.py (single source of truth, also runnable by
// hand); this plugin adds what only a plugin can do: validate a dispatch
// BEFORE the subagent tool runs, bind the background child session to its
// TASK, capture the child's final text on completion, and maintain
// .agent/tree.json nodes for dispatched tasks (only when a ledger exists).
//
// Deliberately NOT here (coordinator judgment / existing mechanisms):
// reprompting invalid replies, retry/verify-round caps, Tier 0/1/2 checks,
// diff-vs-rw attribution (see scripts/check-diff.py, run by the coordinator
// at integration), and log spilling (kernel `tool_output` already caps it).
// Any unexpected plugin error fails open (warn + allow) so a guard bug can
// never wedge a session; explicit validation failures fail closed.
import { Plugin } from "@opencode/plugin"
import { execFileSync } from "node:child_process"
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"

const PACK_AGENTS = new Map([
  ["builder", "write_isolated"],
  ["explorer", "read_only"],
  ["verifier", "read_only"],
  ["comment-sweeper", "read_only"],
])

type Task = {
  t: "TASK"; id: string; p: string; mode: string; obj: string
  refs: string[]; rw: string[]; ro: string[]; verify: string
  bud: { tok: number; turns: number; s: number }
}

const globToRe = (g: string) =>
  new RegExp(
    "^" +
      g
        .replace(/[.+^${}()|[\]\\]/g, "\\$&")
        .replace(/\*\*\/?/g, ".*")
        .replace(/\*/g, "[^/]*")
        .replace(/\?/g, "[^/]") +
      "$",
  )

// Conservative overlap: nested literal prefixes, or either glob matching
// the other's literal prefix (mirrors scripts/validate-tree.py).
const globsOverlap = (a: string, b: string) => {
  const pa = a.split("*")[0]
  const pb = b.split("*")[0]
  return a === b || pa.startsWith(pb) || pb.startsWith(pa) || globToRe(a).test(pb) || globToRe(b).test(pa)
}

const parseTask = (prompt: string): Task => {
  const text = prompt.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/, "$1")
  return JSON.parse(text)
}

export default Plugin.define({
  id: "coordinator.guard",
  async setup(ctx) {
    const root = (ctx as any).location?.directory as string
    const validator = join(root, ".opencode", "scripts", "validate-envelope.py")
    const treePath = join(root, ".agent", "tree.json")

    const pending = new Map<string, Task[]>() // parent sessionID -> FIFO tasks
    const bound = new Map<string, Task>() // child sessionID -> task
    const lastText = new Map<string, string>()
    const running = new Map<string, { agent: string; rw: string[] }>()

    // Returns null when python/validator is unavailable (fail open).
    const validate = (payload: string): { ok: boolean; out: string } | null => {
      if (!existsSync(validator)) return null
      try {
        const out = execFileSync("python3", [validator], { input: payload, encoding: "utf8", cwd: root })
        return { ok: true, out: String(out).trim() }
      } catch (e: any) {
        if (e && typeof e.status === "number") return { ok: false, out: String(e.stdout ?? e.message ?? "") }
        return null // spawn failure etc: fail open
      }
    }

    const readTree = (): any | null => {
      try {
        if (!existsSync(treePath)) return null
        return JSON.parse(readFileSync(treePath, "utf8"))
      } catch {
        return null
      }
    }

    const upsertNode = (task: Task, patch: Record<string, unknown>) => {
      const tree = readTree()
      if (!tree || typeof tree !== "object") return // no ledger: in-memory only
      const parent = tree.nodes?.[task.p] ? task.p : tree.nodes?.[tree.root_id] ? tree.root_id : null
      const base = {
        id: task.id, parent, status: "RUNNING", obj: task.obj, deps: [],
        rw: task.rw, ro: task.ro, refs: task.refs, verify: task.verify,
        receipt: null, verdict: null, log_ref: null, summary: "",
      }
      tree.nodes = { ...(tree.nodes ?? {}), [task.id]: { ...base, ...(tree.nodes?.[task.id] ?? {}), ...patch } }
      tree.updated_at = new Date().toISOString()
      writeFileSync(treePath, JSON.stringify(tree, null, 2) + "\n")
    }

    const runningRw = (): Array<{ id: string; rw: string[] }> => {
      const out = [...running.entries()]
        .filter(([, n]) => n.agent === "builder")
        .map(([id, n]) => ({ id, rw: n.rw }))
      const tree = readTree()
      if (tree?.nodes) {
        for (const [id, n] of Object.entries<any>(tree.nodes)) {
          if (n.status === "RUNNING" && !running.has(id)) out.push({ id, rw: n.rw ?? [] })
        }
      }
      return out
    }

    await ctx.tool.hook("execute.before", async (event: any) => {
      if (event.tool !== "subagent") return
      const input = event.input ?? {}
      const target = String(input.agent ?? "")
      if (!PACK_AGENTS.has(target)) return // foreign agents: untouched
      if (input.sessionID) return // follow-up/reprompt to an existing child
      let task: Task | undefined
      try {
        try {
          task = parseTask(String(input.prompt ?? ""))
        } catch {
          throw new Error("DENIED: subagent prompt must be one raw JSON TASK envelope (no prose preamble)")
        }
        if (task.t !== "TASK" || task.mode !== PACK_AGENTS.get(target)) {
          throw new Error(`DENIED: TASK mode must be '${PACK_AGENTS.get(target)}' for agent '${target}'`)
        }
        if ((target === "verifier" || target === "comment-sweeper") && (task.rw ?? []).length !== 0) {
          throw new Error(`DENIED: ${target} TASK requires rw: []`)
        }
        const verdict = validate(String(input.prompt ?? ""))
        if (verdict && !verdict.ok) {
          throw new Error(`DENIED: invalid TASK envelope:\n${verdict.out}`)
        }
        const tree = readTree()
        if (running.has(task.id) || tree?.nodes?.[task.id]?.status === "RUNNING") {
          throw new Error(`DENIED: duplicate RUNNING task id '${task.id}'`)
        }
        if (target === "builder") {
          for (const other of runningRw()) {
            for (const g1 of task.rw ?? []) {
              for (const g2 of other.rw) {
                if (globsOverlap(g1, g2)) {
                  throw new Error(
                    `DENIED: rw overlap (${g1} <-> ${g2}) with RUNNING task ${other.id}; serialize`,
                  )
                }
              }
            }
          }
        }
        running.set(task.id, { agent: target, rw: task.rw ?? [] })
        upsertNode(task, { status: "RUNNING" })
        const queue = pending.get(event.sessionID) ?? []
        queue.push(task)
        pending.set(event.sessionID, queue)
      } catch (e: any) {
        if (task?.id) running.delete(task.id)
        if (String(e?.message ?? "").startsWith("DENIED:")) throw e
        console.warn(`[coordinator-guard] dispatch check skipped: ${e?.message ?? e}`)
      }
    })

    await ctx.tool.hook("execute.after", async (event: any) => {
      try {
        if (event.tool !== "subagent" || event.status !== "completed") return
        const out = event.result?.output
        const childID =
          (out && typeof out === "object" ? String(out.sessionID ?? "") : "") ||
          (JSON.stringify(out ?? "").match(/ses_[A-Za-z0-9_-]+/) ?? [""])[0]
        if (!childID) return
        const task = pending.get(event.sessionID)?.shift()
        if (!task) return
        bound.set(childID, task)
        lastText.set(childID, "")
      } catch (e: any) {
        console.warn(`[coordinator-guard] session binding skipped: ${e?.message ?? e}`)
      }
    })

    const finalize = (childID: string, failed: boolean) => {
      const task = bound.get(childID)
      if (!task) return
      const text = lastText.get(childID) ?? ""
      try {
        mkdirSync(join(root, ".artifacts"), { recursive: true })
        if (text) writeFileSync(join(root, ".artifacts", `${task.id}.json`), text)
      } catch {}
      let status = "FAIL"
      let patch: Record<string, unknown> = { summary: failed ? "child execution failed" : "" }
      if (!failed && text) {
        const verdict = validate(text)
        let env: any = null
        try { env = parseTask(text) } catch {}
        if (verdict && !verdict.ok) {
          patch.summary = `invalid envelope: ${verdict.out.split("\n").slice(0, 3).join(" ")}`
        } else if (env) {
          if (env.t === "RES") {
            status = String(env.st ?? "FAIL")
            patch = { receipt: env.chk ?? null, summary: `RES ${status}` }
          } else if (env.t === "VER") {
            status = String(env.v ?? "FAIL")
            patch = { verdict: env.v ?? null, summary: `VER ${status}` }
          } else {
            patch.summary = "child replied with a TASK envelope, not RES/VER"
          }
        }
      }
      upsertNode(task, { status, ...patch })
      if (!(patch.summary ?? "").startsWith("invalid envelope")) {
        // Valid (or failed) terminal reply: unbind. Invalid envelopes stay
        // bound so a coordinator reprompt round is re-captured.
        bound.delete(childID)
        lastText.delete(childID)
        running.delete(task.id)
      }
    }

    const ac = new AbortController()
    void (async () => {
      try {
        for await (const ev of ctx.event.subscribe({
          types: ["session.execution.started", "session.execution.succeeded", "session.execution.failed", "session.text.ended"],
          signal: ac.signal,
        }) as any) {
          try {
            const data = ev.data ?? {}
            const sessionID = String(data.sessionID ?? "")
            if (!sessionID || !bound.has(sessionID)) continue
            if (ev.type === "session.execution.started") lastText.set(sessionID, "")
            else if (ev.type === "session.text.ended") {
              if (data.native?.phase !== "commentary" && typeof data.text === "string") {
                lastText.set(sessionID, data.text)
              }
            } else if (ev.type === "session.execution.succeeded") finalize(sessionID, false)
            else if (ev.type === "session.execution.failed") finalize(sessionID, true)
          } catch (e: any) {
            console.warn(`[coordinator-guard] completion handling skipped: ${e?.message ?? e}`)
          }
        }
      } catch {}
    })()

    return () => ac.abort()
  },
})
