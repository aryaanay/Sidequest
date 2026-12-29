# Sidequest for OpenCode TUI

Sidequest runs in the OpenCode 2.6.4 terminal client. It uses the open
session and selected prompt model each time you ask a question. Keep the
OpenCode server on your computer. Use a model configured in OpenCode.

Add the absolute path to this directory to the `plugins` array in your
OpenCode `cli.json`, keeping the existing entries. Restart the terminal
client. See [OpenCode CLI plugins](https://opencode.ai/docs/build/plugins/cli/).

1. In an idle chat, select text from a message or copy a passage.
2. Run `/sidequest` or press `Alt+Shift+Q`. If selection clears, choose a line or enter exact words.
3. Enter your question. Sidequest creates a native fork containing the parent
   history and sends the question and quoted passage to that fork.
4. Run `/sidequests` from the parent to open a saved fork. From the fork, run
   the same command and choose **Return to parent**.

OpenCode stores the child session, and its TUI storage remembers which passage
and question created it. The verified loopback Ollama configuration runs directly. Other models require confirmation for each fork. Your configured provider can receive the parent history and charge your account. Cancel if you do not trust the endpoint.
Follow-up turns in the reopened fork use OpenCode's own composer and settings.

## Verification on Windows

The terminal test uses a disposable profile, a password-protected loopback server and synthetic data. It expects the pinned OpenCode 2.6.4 executable in the Sidequest local workspace folder and both models already available to Ollama. Run from the repository root.

```powershell
$env:SIDEQUEST_TEST_SECOND_MODEL = 'qwen3-vl:2b'
python -B tests/opencode-live.py --terminal
```

1. In the synthetic parent, run `/sidequest` and choose **Enter exact words**. Enter `The test bird is a puffin`. Ask which bird the passage names. Use `/sidequests` to open the saved answer. Check the model beside the answer.
2. Run `/sidequests`, choose **Return to parent**, then use `/models` to select **Sidequest Test** under **Local Test**. Choose the default variant if prompted. Run `/sidequest`, search for puffin and choose the matching line. Ask a second question. Check that Cancel is first and select Send once for the local test provider. Both branches should appear, and the new answer should show the new model. Check the parent still has only its original exchange.
3. Quit the terminal. The fixture removes its profile. To test a packaged plugin, add `--plugin` followed by the extracted plugin directory.

Run the same command without `--terminal` to exercise two synthetic parent chats through a test client against the real server. It checks parent IDs, provider and model routing, answer content, parent isolation and reopening saved forks after a server restart. The restart test uses file-backed test storage.

## Coverage

OpenCode 2.6.4 returned answers with qwen2.5:1.5b through both `ollama` and `local-test`. These are distinct provider configurations backed by the same local OpenAI-compatible endpoint. The earlier two-model test also exercised qwen3-vl:2b on Ollama. Run `node tests/opencode-providers.mjs` for simulated checks of cancellation, selection, provider changes and model mismatches.

Hosted providers have not been tested with live accounts. OpenCode handles authentication, routing and billing. A local endpoint can itself forward requests. Only use configurations you trust. The standalone OpenCode desktop GUI and remote servers are untested. If the Windows global shortcut is running, use the slash commands.

## Hosted free-tier check

OpenCode 2.6.4 reached the hosted OpenCode provider with Big Pickle and DeepSeek V4.1 Flash Free in separate disposable profiles. Each profile enabled only the named model and used no provider credentials. Both synthetic parent requests returned HTTP 429 with OpenCode's free-usage-limit error, so the test stopped before creating a Sidequest fork. Hosted end-to-end verification is pending. Check the current [OpenCode model list](https://opencode.ai/docs/console/models/) before trying again. Free model availability and quota can change.

## If a hosted provider fails

OpenCode supplies the provider account and model. Check that the intended connection is already configured and that the model appears under `/models`. The confirmation names the captured provider and model. Cancel if the target is unexpected or you have not checked its pricing.

If the branch appears in `/sidequests`, open it and inspect its status before retrying. A provider error in the fork can indicate unavailable credentials, quota or a model that the account cannot access. A Sidequest model or tool-restriction warning means the plugin could not confirm the fork's settings before sending. Leave credentials in OpenCode and share only the provider ID, model ID and redacted error when reporting a problem.
