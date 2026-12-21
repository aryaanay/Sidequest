import assert from "node:assert/strict"
import { bindSidequest } from "../opencode/sidequest.mjs"

for (const providerID of ["anthropic", "openai", "custom-local"]) {
  for (const decision of ["cancel", "send", "change", "mismatch"]) {
    const model = { providerID, modelID: "test", variant: "low" }
    let ask, target, permissions, sent, forked
    bindSidequest({
      renderer: {},
      storage: { store: () => [{ entries: {} }, fn => fn({ entries: {} })] },
      keymap: { layer: layer => { ask = layer().commands[0].run } },
      ui: {
        router: { current: () => ({ type: "session", sessionID: "parent" }) },
        model: { current: () => model },
        toast: { show() {} },
        dialog: {
          prompt: () => "What bird?",
          select: ({ options }) => {
            if (options[0].value === "manual") return options[1].value
            assert.equal(options[0].value, "cancel")
            assert.ok(options[1].title.includes(providerID + "/test"))
            if (decision === "change") model.modelID = "changed"
            return decision === "cancel" ? "cancel" : "send"
          },
        },
      },
      data: { session: { status: () => "idle", message: {
        sync() {}, list: () => [{ type: "user", text: "First line\nA puffin" }],
      } } },
      client: { session: {
        fork: () => { forked = true; return { id: "child", parentID: "parent" } },
        update: args => { permissions = args.permissions },
        switchModel: args => { target = args.model },
        get: () => ({ permissions, model: decision === "mismatch" ? {} : target }),
        prompt: args => { sent = args; return args },
      } },
    })
    await ask()
    assert.equal(!!forked, ["send", "mismatch"].includes(decision))
    assert.equal(!!sent, decision === "send")
    if (sent) {
      assert.deepEqual(target, { providerID, id: "test", variant: "low" })
      assert.equal(sent.sessionID, "child")
      assert.match(sent.text, /A puffin/)
      assert.doesNotMatch(sent.text, /First line/)
    }
  }
}
console.log("12 simulated provider and passage checks passed")
