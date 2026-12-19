"""First-run chooser. No account access, downloads, browser setting changes or startup tasks."""
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
import webbrowser
import winreg

ROOT = Path(__file__).resolve().parent


def main():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            dark = not winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
    except OSError:
        dark = False
    bg, ink, muted, gold, card = (
        ("#10100f", "#fffaf1", "#c6c1b8", "#ffd277", "#21211f") if dark else
        ("#f7f5ef", "#171612", "#635e54", "#794800", "#fffefa")
    )
    window = tk.Tk()
    window.title("Sidequest  /  Get started")
    window.configure(bg=bg, padx=24, pady=20)
    window.resizable(False, False)

    def label(parent, text, size, color, bold=False):
        item = tk.Label(parent, text=text, font=("Segoe UI", size, "bold" if bold else "normal"),
                        bg=parent["bg"], fg=color, justify="left", anchor="w", wraplength=480)
        item.pack(fill="x")
        return item

    def button(parent, text, command):
        tk.Button(parent, text=text, command=command, bg=ink, fg=bg, relief="flat",
                  padx=12, pady=5, cursor="hand2", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 8))

    def row(title, text, actions):
        pane = tk.Frame(window, bg=card, padx=16, pady=12)
        pane.pack(fill="x", pady=5)
        label(pane, title, 12, ink, True)
        label(pane, text, 10, muted)
        buttons = tk.Frame(pane, bg=card)
        buttons.pack(fill="x", pady=(9, 0))
        for name, action in actions:
            button(buttons, name, action)

    def copy(folder):
        window.clipboard_clear()
        window.clipboard_append(str(ROOT / folder))
        status.config(text="Copied the " + folder + " folder path.")

    def launch():
        subprocess.Popen([sys.executable, "-B", str(ROOT / "margin.py")], cwd=ROOT)
        window.destroy()

    label(window, "↳   SIDEQUEST     /     SETUP", 10, gold, True)
    label(window, "Where do you chat?", 21, ink, True)
    row("ChatGPT, Claude and Gemini",
        "Copy the folder path. In Chrome, open chrome://extensions, enable Developer mode and choose Load unpacked. Paste the path, then refresh your chats. Select text and press Alt + Shift + S.",
        [("Copy browser path", lambda: copy("browser")), ("Show files", lambda: os.startfile(ROOT / "browser"))])
    row("Codex desktop",
        "Sign in to the Codex CLI with Plus. Open a saved desktop chat, select a passage and press Alt + Shift + Q.",
        [("Open Sidequest", launch)])
    row("OpenCode terminal",
        "Use the plugin with local Ollama. Follow the setup guide for your CLI version. The desktop app also has a separate local workspace.",
        [("Copy plugin path", lambda: copy("opencode")), ("Setup guide", lambda: webbrowser.open("https://github.com/aryaanay/Sidequest/tree/main/opencode"))])
    status = label(window, "Reopen this window from Start → Sidequest Setup.", 10, muted)
    window.mainloop()


if __name__ == "__main__":
    main()
