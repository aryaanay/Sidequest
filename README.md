[![Sidequest. Follow a passage into a side chat.](docs/banner.svg)](https://aryaanay.github.io/Sidequest/)

# Sidequest

Select the line that raised a question. Ask it there, keep reading, and come back through the gold reply marker.

**[Download for Chrome](https://github.com/aryaanay/Sidequest/releases/latest/download/Sidequest-browser.zip)** · **[Try the interactive demo](https://aryaanay.github.io/Sidequest/)** · [All downloads and checksums](https://github.com/aryaanay/Sidequest/releases/latest)

## Choose your app

Windows x64 users can run the [unsigned Windows installer](https://github.com/aryaanay/Sidequest/releases/tag/v0.2.3). Open **Sidequest Setup** from Start to find each connector. The installer includes the Python and Tk runtime, browser extension files and terminal plugin. For Chrome, use the current browser ZIP above. It leaves browser permissions and provider sign-ins to you.

| Where you chat | Get started |
| --- | --- |
| ChatGPT, Claude or Gemini in Chrome | Download the browser ZIP and follow [Browser setup](#browser-setup). |
| Codex on Windows | Choose **Open Sidequest**. Requires the Store desktop app, Windows PowerShell, the global npm Codex CLI and ChatGPT Plus sign-in. |
| OpenCode terminal | [Terminal plugin and compatibility notes](opencode/README.md). Experimental. Other configured providers require confirmation per fork and may charge for usage. |
| Sidequest’s local workspace | Choose **Saved → OpenCode** in Sidequest Desktop. Follow [local setup](#local-opencode-setup). |

## Prefer a text-only side thread?

[Sidequest for agents](skills/sidequest/SKILL.md) works with a quoted passage in the current chat. Ask a question, then try **show my sidequests**, **reopen #1**, or **back**. Export the Markdown index before switching chats. This version needs no installation or browser access and has no popup.

![The Sidequest extension answering a question in a sample conversation](docs/store/sidequest.png)

## Browser setup

1. [Download Sidequest-browser.zip](https://github.com/aryaanay/Sidequest/releases/latest/download/Sidequest-browser.zip) and extract it to a folder you plan to keep.
2. In Chrome, open `chrome://extensions`. Turn on **Developer mode**, choose **Load unpacked** and select the extracted folder containing `manifest.json`.
3. Refresh a saved chat on chatgpt.com, claude.ai or gemini.google.com. Select text within one message and click **Ask here** or press **Alt + Shift + S**. Open **Saved** to revisit threads, or click a marker to jump to its passage.

If you used the Windows installer, **Copy browser path** gives you the folder to select in step 2. To update an existing unpacked install, close active Sidequest questions, extract the new files over the same folder, click the reload arrow on the Sidequest card and refresh the chat. Reusing the folder helps preserve local data. The browser shortcut also accepts Alt + Shift + Q when the Windows app is closed.

### What goes into a browser question?

Sidequest opens a separate tab on the same site and sends the selected text, your question, side history and loaded message text. Above 24,000 characters of transcript, it uses excerpts around the selection. A combined prompt over 36,000 characters stops before submission. It leaves the provider tab open for inspection. Each question can create a chat in provider history and consume your normal quota.

The extension checks the visible model or mode label in both tabs. If the label differs, it stops. Auto modes can route to different underlying models. Attachments, tools, account settings, project context and unloaded history do not transfer. Use your own trusted account and verify the active workspace. This preview targets English controls on standard saved chats. Site updates, login prompts, or a streaming pause can interfere with sending or reading a response. Check the new tab before retrying.

Selections, nearby text, drafts and answers stay in local browser extension storage keyed by site and conversation URL. Deleting a thread here leaves the provider’s history intact. The extension requests access to the three chat sites and storage. It has no analytics or separate API keys.

## Windows app

## Local OpenCode setup

Use Windows x64 with Ollama installed in its default per-user location and running on localhost. The model menu lists installed qwen2.5:1.5b, qwen3-vl:2b, llama3.2:1b and gemma3:1b models. The tested model was qwen2.5:1.5b.

1. Download [OpenCode v2.6.4 for Windows x64](https://github.com/anomalyco/opencode/releases/download/v2.6.4/opencode-windows-x64.zip). Verify the ZIP with Get-FileHash. Its SHA-256 is `7c4144022253c815081f220c9a41ec1dd0177f731b3c82a433d581aea9d7b760`.
2. Extract opencode.exe to `%LOCALAPPDATA%\Sidequest\OpenCode`. Sidequest checks the executable hash on each run. OpenCode and Ollama are separate downloads.
3. Open the workspace and send a message. Select a few words in one message and use the shortcut. A side question forks the real OpenCode session using the selected local model. Small models can miss details, especially in long conversations.

## Ask in Codex

Select words in a saved Codex chat and press Alt + Shift + Q. Check the title and model in the popup. Press Enter to ask or Shift + Enter for a new line. Sidequest first uses Windows accessibility. If that fails it tries Ctrl+C, which replaces the clipboard.

Drag the six dots, title, model line or empty header area to move the popup. Escape hides it. The shortcut brings it back. Quit removes the overlays.

## Find a fork

Click a gold reply count to reopen a side conversation. Saved shows the conversation map. The top represents the beginning of the transcript. Click a labeled branch to jump to the passage. The percentages are estimates based on the scroll position. Sidequest verifies surrounding text before displaying a highlight. For long or heavily edited chats, you may need to load the relevant section first.

For threads created before the map existed, open Saved, choose the thread, click Reattach and select the original words again with Alt + Shift + Q. This also works after the surrounding text changes. When passages and their surrounding words are indistinguishable, Sidequest may leave the highlight hidden. Selections in code blocks, images or complex formatting may lack accessible text.

## Privacy and storage

Sidequest reads the visible Codex title, model and accessible text locally. It checks the parent again before sending. A question uses Codex quota and a temporary read-only fork with the selected passage and side history. Only saved local Codex chats with readable history and an identifiable model are supported. The OpenCode workspace uses a separate CLI profile with the Ollama provider on loopback. Session history and archived forks can remain under %LOCALAPPDATA%\Sidequest\OpenCode after you delete a marker.

Replies, selections and nearby text are stored in plain SQLite files under %LOCALAPPDATA%\Margin. Anyone with access to your Windows profile can read them. Delete removes a local subchat and its marker. Quit discards unsaved drafts. To uninstall, quit Sidequest and remove the Sidequest Desktop and Sidequest Setup shortcuts and %LOCALAPPDATA%\Programs\Sidequest. Keep the separate data folder if you want to keep saved forks.

## Build

From the repository root with a standard Windows x64 CPython 3.13 installation, run `python installer/build.py`. The build uses the .NET Framework C# compiler, writes an archive under work and places SidequestSetup.exe one directory above the repository. Run `python margin.py` for development.

This independent project uses Windows accessibility and local CLI interfaces that may change between releases. The installer includes the Python license and bundled runtime notices. Codex, OpenCode and Ollama belong to their respective projects.

## Verification

Run `node tests/browser.cjs` with Playwright and Chromium available. Set `SIDEQUEST_CHROMIUM` to select a local Chromium executable. The test loads the unpacked extension in an isolated profile with synthetic provider pages and a blocked network proxy. It checks repeated words, the submitted context, reply persistence, model mismatch, deletion across tabs and navigation. The hosted demo uses prewritten answers.

In signed-in Chrome, Sidequest 0.2.3 returned answers in the popup on ChatGPT, Claude and Gemini using synthetic conversations. ChatGPT also restored the exact highlight, reply count and saved answer after reload. An earlier Claude run timed out. A fresh question succeeded after the recovery update. The isolated Claude test forces a full page replacement after submission to check recovery without resending. Edge has not been tested.

## Browser distribution

[Extension privacy policy](https://aryaanay.github.io/Sidequest/privacy.html) · [Chrome publishing checklist](browser/STORE.md)

The free browser preview is distributed through GitHub as an unpacked extension. Chrome Web Store submission is on hold.
