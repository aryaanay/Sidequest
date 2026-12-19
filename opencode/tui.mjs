import { Plugin } from "@opencode/plugin/tui"
import { bindSidequest } from "./sidequest.mjs"

export default Plugin.define({ id: "sidequest.tui", setup: bindSidequest })
