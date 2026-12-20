# Sidequest for OpenCode TUI

Sidequest runs in the OpenCode 2.6.4 terminal client. It uses the open
session and selected prompt model each time you ask a question. Keep the
OpenCode server on your computer and use the Ollama OpenAI-compatible
provider at `http://127.0.0.1:11434/v1`.

Add the absolute path to this directory to the `plugins` array in your
OpenCode `cli.json`, keeping the existing entries. Restart the terminal
client. See [OpenCode CLI plugins](https://opencode.ai/docs/build/plugins/cli/).

1. In an idle chat, select text from a message or copy a passage.
2. Run `/sidequest` or press `Alt+Shift+Q`. Paste the passage if prompted.
3. Enter your question. Sidequest creates a native fork containing the parent
   history and sends the question and quoted passage to that fork.
4. Run `/sidequests` from the parent to open a saved fork. From the fork, run
   the same command and choose **Return to parent**.

OpenCode stores the child session, and its TUI storage remembers which passage
and question created it. Sidequest asks on a configured loopback Ollama model.
Follow-up turns in the reopened fork use OpenCode's own composer and settings.

## Verification on Windows

The terminal test uses a disposable profile, a password-protected loopback server and synthetic data. It expects the pinned OpenCode 2.6.4 executable in the Sidequest local workspace folder and both models already available to Ollama. Run from the repository root.

```powershell
$env:SIDEQUEST_TEST_SECOND_MODEL = 'qwen3-vl:2b'
python -B tests/opencode-live.py --terminal
```

1. In the synthetic parent, run `/sidequest` and enter `The test bird is a puffin`. Ask which bird the passage names. Use `/sidequests` to open the saved answer. Check the model beside the answer.
2. Run `/sidequests`, choose **Return to parent**, then use `/models` to select qwen3-vl:2b. Repeat with a differently worded question. Both branches should appear, and the new answer should show the new model. Check the parent still has only its original exchange.
3. Quit the terminal. The fixture removes its profile. To test a packaged plugin, add `--plugin` followed by the extracted plugin directory.

Run the same command without `--terminal` to exercise two synthetic parent chats through a test client against the real server. It checks parent IDs, distinct model routing, answer content, parent isolation and reopening saved forks after a server restart. The restart test uses file-backed test storage.

Verified on 2.6.4 with qwen2.5:1.5b and qwen3-vl:2b. Other providers, the standalone OpenCode desktop GUI and remote servers are outside this plugin's tested scope. The terminal may clear the text selection when you open the command. Use the passage prompt in that case. If the Windows global shortcut is running, use the slash commands.
