"""Run with Python 3. Uses verified OpenCode, configured local Ollama, and synthetic text."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
LOCAL = Path(os.environ.get("SIDEQUEST_TEST_LOCALAPPDATA", os.environ["LOCALAPPDATA"]))
CLI = LOCAL / "Sidequest/OpenCode/opencode.exe"
OLLAMA = LOCAL / "Programs/Ollama/ollama.exe"
DIGEST = "4731e1ebaa0bd111c0bc746c0e1336606f438a83a06d9ab727b8402810793ef7"
MODELS = ("qwen2.5:1.5b", os.environ.get("SIDEQUEST_TEST_SECOND_MODEL", "qwen2.5:1.5b"))
PASSWORD = secrets.token_urlsafe(24)


def request(url, payload=None, auth=None):
    headers = {"Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = auth
    body = json.dumps(payload).encode() if payload is not None else None
    with urlopen(Request(url, data=body, headers=headers), timeout=2) as response:
        return json.load(response)


def until_ready(fn):
    for _ in range(40):
        try:
            return fn()
        except OSError:
            time.sleep(0.25)
    raise RuntimeError("Local service did not start.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--terminal", action="store_true", help="Open the interactive TUI on the synthetic parent")
    parser.add_argument("--plugin", type=Path, default=ROOT / "opencode")
    args = parser.parse_args()
    with CLI.open("rb") as binary:
        assert hashlib.file_digest(binary, "sha256").hexdigest() == DIGEST
    with tempfile.TemporaryDirectory(prefix="sidequest-opencode-") as tmp:
        home = Path(tmp)
        env = {
            key: value for key, value in os.environ.items()
            if key.upper() in {"SYSTEMROOT", "COMSPEC", "WINDIR", "PATH", "PROCESSOR_ARCHITECTURE"}
        }
        env.update({key: tmp for key in (
            "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME",
            "HOME", "USERPROFILE", "TEMP", "TMP", "APPDATA", "LOCALAPPDATA",
        )})
        env.update(
            OPENCODE_DISABLE_MODELS_FETCH="true", OPENCODE_DISABLE_AUTOUPDATE="true",
            OPENCODE_DISABLE_DEFAULT_PLUGINS="true", OPENCODE_DISABLE_PROJECT_CONFIG="true",
            OPENCODE_DISABLE_LSP_DOWNLOAD="true", HTTP_PROXY="http://127.0.0.1:1",
            HTTPS_PROXY="http://127.0.0.1:1", NO_PROXY="127.0.0.1,localhost",
            OPENCODE_SERVER_USERNAME="opencode", OPENCODE_SERVER_PASSWORD=PASSWORD,
            OLLAMA_HOST="127.0.0.1:11434", OLLAMA_KEEP_ALIVE="0",
            OLLAMA_MODELS=str(LOCAL.parents[1] / ".ollama/models"),
        )
        config = home / "opencode.json"
        env["OPENCODE_CONFIG"] = str(config)
        config.write_text(json.dumps({
            "permission": {"*": "deny"}, "enabled_providers": ["ollama", "local-test"],
            "model": f"ollama/{MODELS[0]}", "small_model": f"ollama/{MODELS[0]}",
            "provider": {"ollama": {
                "npm": "@ai-sdk/openai-compatible", "name": "Ollama",
                "options": {"baseURL": "http://127.0.0.1:11434/v1"},
                "models": {name: {"name": name, "limit": {"context": 8192, "output": 4096}} for name in MODELS},
            }, "local-test": {
                "npm": "@ai-sdk/openai-compatible", "name": "Local Test",
                "options": {"baseURL": "http://127.0.0.1:11434/v1"},
                "models": {MODELS[1]: {"name": "Sidequest Test", "limit": {"context": 8192, "output": 4096}}},
            }},
        }), encoding="utf-8")
        if args.terminal:
            cfg = home / "opencode"
            cfg.mkdir(exist_ok=True)
            (cfg / "cli.json").write_text(json.dumps({"plugins": [args.plugin.resolve().as_posix()]}))
            env.update(OPENCODE_CONFIG_DIR=str(cfg), TERM="xterm-256color", COLORTERM="truecolor")
        ollama = None

        def tags():
            return request("http://127.0.0.1:11434/api/tags")["models"]

        try:
            try:
                models = tags()
            except OSError:
                ollama = subprocess.Popen([OLLAMA, "serve"], env=env, cwd=home,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                          creationflags=subprocess.CREATE_NO_WINDOW)
                models = until_ready(tags)
            print("Ollama tags ready", flush=True)
            assert set(MODELS) <= {m["name"] for m in models}, "Install both test models locally"
            with socket.socket() as port_socket:
                port_socket.bind(("127.0.0.1", 0))
                port = str(port_socket.getsockname()[1])
            url = "http://127.0.0.1:" + port
            auth = "Basic " + base64.b64encode(f"opencode:{PASSWORD}".encode()).decode()
            ids = []
            for restarting in [False, True]:
                with subprocess.Popen([CLI, "serve", "--hostname", "127.0.0.1", "--port", port],
                                      env=env, cwd=home, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW) as server:
                    try:
                        until_ready(lambda: request(url + "/api/info", auth=auth))
                        print("OpenCode server ready", flush=True)
                        if not restarting:
                            for bird in (["puffin"] if args.terminal else ["puffin", "heron"]):
                                model = MODELS[0]
                                print("Starting", bird, model, flush=True)
                                run = subprocess.run([
                                    CLI, "run", "--server", url, "--format", "json", "--model", "ollama/" + model,
                                    "--", f"The test bird is a {bird}. What color is snow? Answer in one word.",
                                ], env=env, cwd=home, timeout=120, capture_output=True)
                                assert run.returncode == 0, (run.stdout, run.stderr)
                                output = run.stdout
                                events = [json.loads(line) for line in output.splitlines() if line.startswith(b"{")]
                                ids.append(next(event["sessionID"] for event in events if event["type"] == "text"))
                        if args.terminal:
                            subprocess.run([CLI, "--server", url, "--session", ids[0]],
                                           cwd=home, env=env, timeout=900, check=True)
                            return
                        subprocess.run(["node", ROOT / "tests/opencode-integration.mjs", url,
                                        *ids, home / "test-saved.json", MODELS[1]], env=env, check=True, timeout=380)
                    finally:
                        server.terminate()
                        server.wait(timeout=10)
        finally:
            if ollama:
                ollama.terminate()
                ollama.wait(timeout=10)


if __name__ == "__main__":
    main()
