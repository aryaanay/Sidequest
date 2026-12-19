[![Sidequest. Follow a passage into a side chat.](docs/banner.svg)](https://aryaanay.github.io/Sidequest/)

# Sidequest

You found the paragraph you wanted to ask about, 40 messages up. Select it and press **Alt + Shift + Q**. Ask your question right there. A reply count marks the spot when you come back.

**[Try the interactive demo](https://aryaanay.github.io/Sidequest/)** · **[Download for Windows x64](https://github.com/aryaanay/Sidequest/releases/latest/download/SidequestSetup.exe)** · [Checksums](https://github.com/aryaanay/Sidequest/releases/latest)

The demo uses prewritten answers. Try both questions, close the popup and click the gold marker to see how a saved thread works.

## Get started

Run the unsigned SidequestSetup.exe, then launch **Sidequest Desktop** from Start. The installer includes Python and Tk and runs only when opened. Choose either connection.

| Connection | How Sidequest finds your chat |
| --- | --- |
| Codex desktop | Open a saved chat in the Windows Store app. Sidequest reads the visible title and GPT model and checks the local Codex history. Requires Windows PowerShell, the standard global npm installation of the Codex CLI and a ChatGPT Plus sign-in. |
| OpenCode | Choose **Saved → OpenCode** and start a chat in the local workspace. Sidequest follows the session and model selected there. See setup below. |

Switch windows to change connections. Check the model and title above your question. Arbitrary terminals, separate OpenCode clients, ChatGPT web and other AI apps are outside this preview.

## Local OpenCode setup

Use Windows x64 with Ollama installed in its default per-user location and running on localhost. The model menu lists installed qwen2.5:1.5b, qwen3-vl:2b, llama3.2:1b and gemma3:1b models. The tested model was qwen2.5:1.5b.

1. Download [OpenCode v2.6.4 for Windows x64](https://github.com/anomalyco/opencode/releases/download/v2.6.4/opencode-windows-x64.zip). Verify the ZIP with Get-FileHash. Its SHA-256 is `7c4144022253c815081f220c9a41ec1dd0177f731b3c82a433d581aea9d7b760`.
2. Extract opencode.exe to `%LOCALAPPDATA%\Sidequest\OpenCode`. Sidequest checks the executable hash on each run. OpenCode and Ollama are separate downloads.
3. Open the workspace and send a message. Select a few words in one message and use the shortcut. A side question forks the real OpenCode session using the selected local model. Small models can miss details, especially in long conversations.

## Ask a question

Select words in a saved Codex chat and press Alt + Shift + Q. Check the title and model in the popup. Press Enter to ask or Shift + Enter for a new line. Sidequest first uses Windows accessibility. If that fails it tries Ctrl+C, which replaces the clipboard.

Drag the six dots, title, model line or empty header area to move the popup. Escape hides it. The shortcut brings it back. Quit removes the overlays.

## Find a fork

Click a gold reply count to reopen a side conversation. Saved shows the conversation map. The top represents the beginning of the transcript. Click a labeled branch to jump to the passage. The percentages are estimates based on the scroll position. Sidequest verifies surrounding text before displaying a highlight. For long or heavily edited chats, you may need to load the relevant section first.

For threads created before the map existed, open Saved, choose the thread, click Reattach and select the original words again with Alt + Shift + Q. This also works after the surrounding text changes. When passages and their surrounding words are indistinguishable, Sidequest may leave the highlight hidden. Selections in code blocks, images or complex formatting may lack accessible text.

## Privacy and storage

Sidequest reads the visible Codex title, model and accessible text locally. It checks the parent again before sending. A question uses Codex quota and a temporary read-only fork with the selected passage and side history. Only saved local Codex chats with readable history and an identifiable model are supported. The OpenCode workspace uses a separate CLI profile with the Ollama provider on loopback. Session history and archived forks can remain under %LOCALAPPDATA%\Sidequest\OpenCode after you delete a marker.

Replies, selections and nearby text are stored in plain SQLite files under %LOCALAPPDATA%\Margin. Anyone with access to your Windows profile can read them. Delete removes a local subchat and its marker. Quit discards unsaved drafts. To uninstall, quit Sidequest and remove the Sidequest Desktop Start menu shortcut and %LOCALAPPDATA%\Programs\Sidequest. Keep the separate data folder if you want to keep saved forks.

## Build

From the repository root with a standard Windows x64 CPython 3.13 installation, run `python installer/build.py`. The build uses the .NET Framework C# compiler, writes an archive under work and places SidequestSetup.exe one directory above the repository. Run `python margin.py` for development.

This independent project uses Windows accessibility and local CLI interfaces that may change between releases. The installer includes the Python license and bundled runtime notices. Codex, OpenCode and Ollama belong to their respective projects.
