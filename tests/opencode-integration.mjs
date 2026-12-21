import assert from "node:assert/strict"
import fs from "node:fs"
import { bindSidequest } from "../opencode/sidequest.mjs"

const [base, first, second, storage, secondModel] = process.argv.slice(2)
const auth = "Basic " + Buffer.from("opencode:" + process.env.OPENCODE_SERVER_PASSWORD).toString("base64")

export async function call(path, body, method = body === undefined ? "GET" : "POST") {
  const r = await fetch(base + "/api/" + path, {
    headers: { authorization: auth, "content-type": "application/json" },
    method,
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(180000),
  })
  if (!r.ok) console.error(path, r.status, await r.clone().text())
  assert(r.ok, path + " " + r.status)
  return r.status === 204 ? undefined : r.json()
}

if (first) {
  let active = first
  let model = { providerID: "ollama", modelID: "qwen2.5:1.5b" }
  let commands, messages
  const notices = []
  const saved = fs.existsSync(storage) ? JSON.parse(fs.readFileSync(storage, "utf8")) : { entries: {} }
  const inputs = []
  const client = {
    session: {
      get: ({ sessionID }) => call("session/" + sessionID),
      update: ({ sessionID, permissions }) => call("session/" + sessionID, { permissions }, "PATCH"),
      fork: ({ sessionID }) => call("session/" + sessionID + "/fork", {}),
      switchModel: ({ sessionID, model }) => call("session/" + sessionID + "/model", { model }),
      prompt: ({ sessionID, text }) => call("session/" + sessionID + "/prompt", { text }),
    },
    config: { get: () => call("config") },
  }
  bindSidequest({
    client,
    data: { session: {
      status: () => "idle",
      message: {
        sync: async (id) => { messages = (await call("session/" + id + "/message")).data },
        list: () => messages,
      },
    } },
    ui: {
      router: {
        current: () => ({ type: "session", sessionID: active }),
        navigate: ({ sessionID }) => { active = sessionID },
      },
      model: { current: () => model },
      dialog: {
        prompt: async () => inputs.shift(),
        select: async ({ options }) => options[0].value === "cancel" ? options[1].value : options[0].value,
      },
      toast: { show: ({ message }) => notices.push(message) },
    },
    renderer: {},
    storage: { store: () => [saved, async (mutate) => {
      mutate(saved)
      fs.writeFileSync(storage, JSON.stringify(saved))
    }] },
    keymap: { layer: (getLayer) => { commands = getLayer().commands } },
  })

  const [ask, open] = commands
  if (Object.keys(saved.entries).length) {
    active = second
    await open.run()
    assert.equal(saved.entries[active]?.parent, second)
    await open.run()
    assert.equal(active, second)
    active = first
    await open.run()
    assert.equal(saved.entries[active]?.parent, first)
    console.log("Reopened each persisted branch after restart")
  } else {
    inputs.push("The test bird is a puffin", "Which bird is named in the quoted passage? Respond with only the bird name.")
    await ask.run()
    assert.deepEqual(notices, ["Branch saved. Use /sidequests to open it."])
    assert.equal(active, first)
    const firstBranch = Object.values(saved.entries)[0]
    active = second
    model = { providerID: "local-test", modelID: secondModel }
    inputs.push("The test bird is a heron", "Which bird is named in the quoted passage? Respond with only the bird name.")
    await ask.run()
    assert.equal(notices.at(-1), "Branch saved. Use /sidequests to open it.")
    assert.equal(active, second)
    const secondBranch = Object.values(saved.entries)[1]
    for (const [branch, parent, bird] of [[firstBranch, first, "puffin"], [secondBranch, second, "heron"]]) {
      assert.equal(branch.parent, parent)
      await call("experimental/session/" + branch.id + "/wait", {})
      const child = (await call("session/" + branch.id + "/message")).data
      const reply = child.find((message) => message.type === "assistant")
      assert(reply?.content.some((part) => part.type === "text" && part.text.toLowerCase().includes(bird)), JSON.stringify(child))
      const source = (await call("session/" + parent + "/message")).data
      assert(!source.some((message) => message.text?.includes("Which bird is named")))
      assert.equal(reply.model?.providerID, branch.model.providerID)
      assert(reply.model?.id === branch.model.modelID, JSON.stringify(reply))
    }
    console.log("Two native forks answered using each chat and the captured model")
  }
}
