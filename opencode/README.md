# Sidequest for OpenCode TUI

Sidequest runs in the OpenCode 2.6.4 terminal client. It uses the open
session and selected prompt model each time you ask a question. Keep the
OpenCode server on your computer and use the Ollama OpenAI-compatible
provider at `http://127.0.0.1:11434/v1`.

Add the absolute path to this directory to the `plugins` array in your
OpenCode `cli.json`, keeping the existing entries. Restart the terminal
client. See [OpenCode CLI plugins](https://opencode.ai/docs/cli/plugins/).

1. In an idle chat, select text from a message or copy a passage.
2. Run `/sidequest` or press `Alt+Shift+Q`. Paste the passage if prompted.
3. Enter your question. Sidequest creates a native fork containing the parent
   history and sends the question and quoted passage to that fork.
4. Run `/sidequests` from the parent to open a saved fork. From the fork, run
   the same command and choose **Return to parent**.

OpenCode stores the child session, and its TUI storage remembers which passage
and question created it. Sidequest asks on a configured loopback Ollama model.
Follow-up turns in the reopened fork use OpenCode's own composer and settings.

## Verification

`python -B tests/opencode-live.py` runs synthetic chats against the pinned
Windows OpenCode binary and local Ollama. The test drives the plugin through
a fixture for the TUI context, checks both native replies, and reopens saved
forks after restarting the OpenCode server. Set `SIDEQUEST_TEST_SECOND_MODEL`
to an additional installed Ollama model to test changing model IDs.

The native terminal check covered loading the plugin, finding its command,
and opening both dialogs. The terminal run stopped at provider validation.
The two-model test with Qwen3-VL did not complete within the test timeout.
