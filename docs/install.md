# 📥 Install in LM Studio

[← Back to README](../README.md)

Full setup for the pre-flight tool: the two files, the `mcp.json` entry, restart rules, and how to use it.

> **Not LM Studio-only.** This guide covers LM Studio (the host tested live). The same stdio entry works in Bionic, DSH, OpenCode, Claude Desktop, and any MCP host — add it to that host's MCP config. See the [Works with](../README.md#works-with) table in the README.

---

## 1. Put the two files in LM Studio's own folder

On the reference PC, the final home — chosen so the files are safe from accidental deletion — is directly inside LM Studio's user-data folder:

```text
C:\Users\<you>\.lmstudio\
├── model-tools-mcp.py      ← MCP server v1.2.0
└── gguf-preflight.py       ← pre-flight check v1.6
```

Both together. The server looks for the script next to itself first. If the script is missing, the tool does not crash silently — it reports that the script was not found.

> [!NOTE]
> An optional environment variable, `MODEL_TOOLS_DIR`, can point the server at a different folder for the script. In the normal setup it is not needed, because the script sits next to the server.

---

## 2. Add the server to `mcp.json`

Add only this entry to LM Studio's `mcp.json`:

```json
{
  "mcpServers": {
    "model-tools": {
      "command": "python",
      "args": [
        "C:/Users/<you>/.lmstudio/model-tools-mcp.py"
      ]
    }
  }
}
```

> [!WARNING]
> **Use forward slashes in the path inside JSON.** Writing the Windows path with backslashes breaks on this folder: copying strips the backslash before the dot, so `\.lmstudio` arrives as `.lmstudio`, and `\.` is an invalid JSON escape ("bad escaped character"). `C:/Users/<you>/.lmstudio/model-tools-mcp.py` is valid JSON, and Python on Windows accepts forward slashes.

Two other setup lessons from the reference PC:

- **Bare `python` depends on PATH.** If LM Studio cannot find Python even though PowerShell can, use the full interpreter path in `command` instead — the same fix that was needed for the Serena MCP entry on this machine, which uses a full path to `uvx.exe`.
- **Enable only the MCP servers the current task needs.** Every enabled server's tool definitions are injected into every prompt. Enabling a dozen servers costs thousands of context tokens on every message, leaving less room for the conversation. Model Tools is light — one tool — but the rule applies to the whole `mcp.json`.

> [!WARNING]
> **Publish only the `model-tools` entry from `mcp.json`.** A full working `mcp.json` contains other servers and, in at least one case on the reference PC, an authorization token in a header. Never commit a full `mcp.json`, a token, or any other credential.

---

## 3. Restart LM Studio — only when the server file changes

Restart LM Studio so it starts the server. There is nothing else to start, and nothing runs on its own: **MCP tools never call themselves.** The model calls a tool when you ask, or when it decides a request matches the tool. Nothing is checked in the background.

Restart rules, because the two files behave differently:

- **Replacing `gguf-preflight.py`: no restart needed.** The server runs it fresh as a subprocess on every call, so a new script takes effect immediately.
- **Replacing `model-tools-mcp.py` (the server itself): fully quit LM Studio and relaunch it.** The server is a long-running process; a changed server file only loads when LM Studio starts it again. Close the window **and** right-click the tray icon → Quit, then reopen LM Studio.

---

## How to use it

### In LM Studio chat — pre-flight (before loading)

The model you're checking doesn't need to be loaded — but a working model must be loaded in your host to power the agent. Give the model the **full path** to the `.gguf` file and ask for **all three profiles** — ask for one setting and the model may report only the recommended profile:

```text
Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: C:/Users/<you>/.lmstudio/models/<publisher>/<model>/<file>.gguf
```

Swap in any other model's path after the colon. The model calls `gguf_preflight`, the tool reads the file directly, and the reply gives you the three profiles to choose from: GPU offload layers, context length, K/V cache type, and CPU threads for each.

> [!NOTE]
> **Use forward slashes in the path you give the model, too.** The `\.` in `.lmstudio` loses its backslash when pasted, so `C:\Users\<you>\.lmstudio\...` arrives as `C:\Users\<you>.lmstudio\...` and the file is "not found". Forward slashes survive every paste, and Python and Windows both accept them.

Then load the model yourself in LM Studio using the settings of the profile you picked.

### On the command line — pre-flight also runs standalone

Pre-flight, from PowerShell:

```powershell
python "C:\Users\<you>\.lmstudio\gguf-preflight.py" "C:\path\to\model.gguf"
```

Useful `gguf-preflight.py` options:

| Option | Default | What it does |
|---|---|---|
| `--vram-mb N` | Detected via `nvidia-smi` | Override the GPU VRAM used for the math, in MB |
| `--ram-mb N` | Detected from the OS | Override the system RAM used for the math, in MB |

Exit codes for `gguf-preflight.py`: `0` = check OK (even if a profile is tight — read the warnings), `1` = file not found, not a GGUF, truncated, or empty.

---

## Requirements

- Python 3.8 or newer (the reference PC resolves `python` to Python 3.15, with 3.12 and 3.14 also present)
- LM Studio, for the MCP connection
- Nothing else — no `pip install`, no dependencies, no accounts

---

[← Back to README](../README.md)
