export function bindSidequest(context) {
  const unwrap = response => response?.data ?? response
  const { client, data, ui, renderer } = context
  const [saved, save] = context.storage.store("branches", { initial: { entries: {} } })
  let busy = false

  const activeSession = () => {
    const route = ui.router.current()
    return route.type === "session" ? route.sessionID : undefined
  }
  const sameModel = (a, b) => a?.providerID === b?.providerID && a?.modelID === b?.modelID && a?.variant === b?.variant
  const open = (sessionID) => ui.router.navigate({ type: "session", sessionID })
  const notice = (message) => ui.toast.show({ title: "Sidequest", message })
  const normalize = (value) => value.trim().replace(/\s+/gu, " ")

  // The server's v2 config API returns the documents contributing to the location.
  async function verifyLocal(sessionID, model) {
    if (model?.providerID !== "ollama" || !model.modelID) return false
    const session = unwrap(await client.session.get({ sessionID }))
    const directory = session?.location?.directory
    if (!directory) return false
    const config = await client.config.get({ location: { directory } })
    const documents = Array.isArray(config) ? config : config?.data
    if (!Array.isArray(documents)) return false
    let provider
    for (const source of documents) {
      if (source.type === "directory") continue
      if (source.type !== "document" || !source.info) return false
      const defined = source.info.providers?.ollama
      if (defined) {
        if (defined.package !== "aisdk:@ai-sdk/openai-compatible" ||
            defined.settings?.baseURL !== "http://127.0.0.1:11434/v1") return false
        provider = defined
      }
    }
    return !!provider?.models?.[model.modelID]
  }

  async function ask() {
    if (busy) return
    const parent = activeSession()
    const model = { ...ui.model.current() }
    if (!model.providerID || !model.modelID) return notice("Select an OpenCode model first.")
    if (!parent) return notice("Open a chat first.")
    busy = true
    try {
      const selected = renderer.getSelection?.()?.getSelectedText?.()
      await data.session.message.sync(parent)
      if (activeSession() !== parent) return
      const texts = data.session.message.list(parent).map(message => {
        if (message.type === "user") return message.text
        if (message.type === "assistant") return message.content
          .filter(part => part.type === "text").map(part => part.text).join("\n")
      }).filter(text => typeof text === "string" && text.trim())
      let passage = selected?.trim()
      if (!passage) {
        const lines = texts.flatMap(text => text.split(/\r?\n/).map(line => line.trim()).filter(Boolean))
        const index = await ui.dialog.select({
          title: "Choose a line or enter a passage",
          options: [{ title: "Enter exact words", value: "manual" },
            ...lines.map((line, i) => ({ title: line.slice(0, 160), value: String(i) })).reverse()],
        })
        if (!index) return
        passage = index === "manual" ? (await ui.dialog.prompt({ title: "Enter a passage from this chat" }))?.trim() : lines[index]
      }
      if (!passage) return
      if (passage.length > 6000) return notice("Select a passage of up to 6,000 characters.")
      const matches = texts.filter(text => normalize(text).includes(normalize(passage)))
      if (matches.length !== 1) return notice("Choose a passage that appears in exactly one loaded message.")
      const question = (await ui.dialog.prompt({ title: "Ask about this passage" }))?.trim()
      if (!question) return
      if (question.length > 6000) return notice("Use a question of up to 6,000 characters.")
      if (activeSession() !== parent || !sameModel(model, ui.model.current()) || data.session.status(parent) !== "idle") {
        return notice("The chat changed or is still running. Try again in an idle chat.")
      }
      if (!await verifyLocal(parent, model)) {
        const target = [model.providerID, model.modelID].join("/")
        if (target.length > 160 || /[\p{Cc}\p{Cf}]/u.test(target)) return notice("Cannot display the provider safely.")
        const decision = await ui.dialog.select({
          title: "Send chat history and question? Charges may apply.",
          options: [{ title: "Cancel", value: "cancel" },
            { title: "Send once to " + target, value: "send" }],
        })
        if (decision !== "send") return
      }
      if (activeSession() !== parent || !sameModel(model, ui.model.current()) || data.session.status(parent) !== "idle") {
        return notice("The chat changed. Run Sidequest again.")
      }
      const child = unwrap(await client.session.fork({ sessionID: parent }))
      if (!child?.id || child.id === parent || (child.fork?.sessionID ?? child.parentID) !== parent) throw new Error("Unexpected fork")
      await save((draft) => {
        draft.entries[child.id] = { id: child.id, parent, passage, question, model }
      })
      const permissions = [{ action: "*", resource: "*", effect: "deny" }]
      await client.session.update({ sessionID: child.id, permissions })
      await client.session.switchModel({
        sessionID: child.id,
        model: { providerID: model.providerID, id: model.modelID, variant: model.variant },
      })
      const ready = unwrap(await client.session.get({ sessionID: child.id }))
      if (ready?.model?.providerID !== model.providerID || ready.model.id !== model.modelID ||
          (ready.model.variant ?? "default") !== (model.variant ?? "default") ||
          ready.permissions?.length !== 1 || ready.permissions[0].effect !== "deny" ||
          ready.permissions[0].action !== "*" || ready.permissions[0].resource !== "*") {
        return notice("The fork is saved. OpenCode could not confirm its model and tool restrictions.")
      }
      const queued = await client.session.prompt({
        sessionID: child.id,
        text: "Passage from the parent chat (quoted for context):\n" + passage + "\n\nQuestion:\n" + question,
      })
      if (unwrap(queued)?.sessionID !== child.id) throw new Error("Unexpected prompt target")
      notice("Branch saved. Use /sidequests to open it.")
    } catch {
      notice("OpenCode could not complete the branch. Check /sidequests for any saved fork.")
    } finally {
      busy = false
    }
  }

  async function reopen() {
    const current = activeSession()
    if (!current) return notice("Open a chat first.")
    const parent = saved.entries[current]?.parent ?? current
    const entries = Object.values(saved.entries).filter((entry) => entry.parent === parent)
    const options = entries.reverse().map((entry) => ({
      title: entry.question.slice(0, 100),
      description: entry.passage.replace(/\s+/gu, " ").slice(0, 120),
      value: entry.id,
    }))
    if (current !== parent) options.unshift({ title: "Return to parent", value: parent })
    if (!options.length) return notice("This chat has no saved branches.")
    const chosen = await ui.dialog.select({ title: "Saved sidequests", options })
    if (!chosen || current !== activeSession()) return
    try {
      const existing = unwrap(await client.session.get({ sessionID: chosen }))
      if (existing?.id === chosen) open(chosen)
    } catch {
      notice("The saved chat is unavailable on this OpenCode server.")
    }
  }

  context.keymap.layer(() => ({
    mode: "global",
    bindings: ["sidequest.ask"],
    commands: [
      { id: "sidequest.ask", title: "Ask about a passage", group: "Sidequest", palette: true,
        slash: { name: "sidequest" }, bind: "alt+shift+q", run: ask },
      { id: "sidequest.open", title: "Open saved sidequests", group: "Sidequest", palette: true,
        slash: { name: "sidequests" }, run: reopen },
    ],
  }))
}

