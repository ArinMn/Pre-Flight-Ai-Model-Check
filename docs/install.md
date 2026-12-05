# 📥 Install in LM Studio

[← Back to README](../README.md)

Full setup for the pre-flight tool: the two files, the `mcp.json` entry, restart rules, and how to use it.

> **Not LM Studio-only.** This guide covers LM Studio (the host tested live) and Bionic 1.2.4 build 8 (also tested live — see [Bionic setup](#bionic-setup) below). The same stdio entry works in DSH, OpenCode, Claude Desktop, and any MCP host — add it to that host's MCP config. See the [Works with](../README.md#-works-with) table in the README.

**On this page:**

- [1. Put the two files in LM Studio's own folder](#1-put-the-two-files-in-lm-studios-own-folder)
- [2. Add the server to `mcp.json`](#2-add-the-server-to-mcpjson)
- [3. Restart LM Studio — only when the server file changes](#3-restart-lm-studio--only-when-the-server-file-changes)
- [How to use it](#how-to-use-it)
  - [In LM Studio chat — pre-flight (before loading)](#in-lm-studio-chat--pre-flight-before-loading)
  - [On the command line — pre-flight also runs standalone](#on-the-command-line--pre-flight-also-runs-standalone)
- [Bionic setup](#bionic-setup)
  - [1. Put the same two files in LM Studio's own folder](#1-put-the-same-two-files-in-lm-studios-own-folder)
  - [2. Add the server to Bionic's `ng-mcp.json`](#2-add-the-server-to-bionics-ng-mcpjson)
  - [3. Fully quit and relaunch Bionic](#3-fully-quit-and-relaunch-bionic)
  - [How to use it in Bionic chat — pre-flight (before loading)](#how-to-use-it-in-bionic-chat--pre-flight-before-loading)
- [Requirements](#requirements)

Two hosts, one server file — the setup differs only in the config file:

| | LM Studio | Bionic |
|---|---|---|
| Config file | `mcp.json` | `ng-mcp.json` (in `.lmstudio\apps\bionic\.internal\`) |
| Format | `mcpServers` object | `servers` array |
| Command | `python` (full path if LM Studio cannot find it) | Full Python path (`C:\Python315\python.exe`) |
| Restart after replacing the server file | Fully quit and relaunch | Fully quit and relaunch (check Task Manager) |
| Tested | ✅ Live in chat | ✅ Live, Bionic 1.2.4 build 8 (2026-12-04) |

---

## 1. Put the two files in LM Studio's own folder

On the reference PC, the final home — chosen so the files are safe from accidental deletion — is directly inside LM Studio's user-data folder:

```text
C:\Users\<you>\.lmstudio\
├── model-tools-mcp.py      ← MCP server v1.2.0
└── gguf-preflight.py       ← pre-flight check v1.6
```

Both together. The server looks for the script next to itself first. If the script is missing, the tool does not crash silently — it reports that the script was not found.

> **Note:** An optional environment variable, `MODEL_TOOLS_DIR`, can point the server at a different folder for the script. In the normal setup it is not needed, because the script sits next to the server.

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

> **Warning:** **Use forward slashes in the path inside JSON.** Writing the Windows path with backslashes breaks on this folder: copying strips the backslash before the dot, so `\.lmstudio` arrives as `.lmstudio`, and `\.` is an invalid JSON escape ("bad escaped character"). `C:/Users/<you>/.lmstudio/model-tools-mcp.py` is valid JSON, and Python on Windows accepts forward slashes.

Two other setup lessons from the reference PC:

- **Bare `python` depends on PATH.** If LM Studio cannot find Python even though PowerShell can, use the full interpreter path in `command` instead — the same fix that was needed for the Serena MCP entry on this machine, which uses a full path to `uvx.exe`.
- **Enable only the MCP servers the current task needs.** Every enabled server's tool definitions are injected into every prompt. Enabling a dozen servers costs thousands of context tokens on every message, leaving less room for the conversation. Model Tools is light — one tool — but the rule applies to the whole `mcp.json`.

> **Warning:** **Publish only the `model-tools` entry from `mcp.json`.** A full working `mcp.json` contains other servers and, in at least one case on the reference PC, an authorization token in a header. Never commit a full `mcp.json`, a token, or any other credential.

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

> **Note:** **Use forward slashes in the path you give the model, too.** The `\.` in `.lmstudio` loses its backslash when pasted, so `C:\Users\<you>\.lmstudio\...` arrives as `C:\Users\<you>.lmstudio\...` and the file is "not found". Forward slashes survive every paste, and Python and Windows both accept them.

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

## Bionic setup

Bionic 1.2.4 build 8 is the latest version tested — `gguf_preflight` is confirmed live there. MCPs and skills are **not shared** between LM Studio and Bionic: each app has its own config (LM Studio: `mcp.json`; Bionic: `ng-mcp.json`), so the server must be added to Bionic separately.

### 1. Put the same two files in LM Studio's own folder

```text
C:\Users\<you>\.lmstudio\
├── model-tools-mcp.py      ← MCP server v1.2.0
└── gguf-preflight.py       ← pre-flight check v1.6
```

The server file is the same one LM Studio uses. `gguf_preflight` needs no API, so it works in Bionic as-is.

### 2. Add the server to Bionic's `ng-mcp.json`

Bionic's MCP config is `.lmstudio\apps\bionic\.internal\ng-mcp.json`. It uses a `servers` **array** of objects — a different format from LM Studio's `mcp.json` object. Add this entry to the array, with the full Python path as the command and the server path in **forward slashes**:

```json
{
  "name": "model-tools",
  "description": "Check a GGUF before loading it and measure real tok/s — pre-flight load profiles and speed measurement for the local model.",
  "enabled": true,
  "connection": {
    "type": "stdio",
    "command": "C:\\Python315\\python.exe",
    "args": ["C:/Users/<you>/.lmstudio/model-tools-mcp.py"],
    "env": {
      "MODEL_TOOLS_SERVER": "http://localhost:1235"
    }
  },
  "id": "<generate a new UUID>"
}
```

> **Note:** The `id` must be a unique UUID — generate one (PowerShell: `[guid]::NewGuid()`; Python: `uuid.uuid4()`). The `env` entry sets the API server to Bionic's `localhost:1235`. It is only used by the companion `measure_speed` tool (from the [token-per-second repo](https://github.com/ArinMn/token-per-second-model-speed)) — the pre-flight-only server ignores it, so `env` may be `{}` if you run only the pre-flight server. Use the full Python path as the command — the same pattern Bionic's other servers use — because bare `python` may not be visible in Bionic's environment.

### 3. Fully quit and relaunch Bionic

Bionic only reads `ng-mcp.json` at startup: close the window **and** check Task Manager for a running Bionic process, then relaunch it. Check the server is listed and enabled in Bionic's MCP settings before testing.

Restart rules, because the two files behave differently:

- **Replacing `gguf-preflight.py`: no restart needed.** The server runs it fresh as a subprocess on every call, so a new script takes effect immediately.
- **Replacing `model-tools-mcp.py` (the server itself): fully quit Bionic and relaunch it.** The server is a long-running process; a changed server file only loads when Bionic starts it again.

### How to use it in Bionic chat — pre-flight (before loading)

The model you're checking doesn't need to be loaded — but a working model must be loaded in Bionic to power the agent. Give the model the **full path** to the `.gguf` file and ask for **all three profiles**:

```text
Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: C:/Users/<you>/.lmstudio/models/<publisher>/<model>/<file>.gguf
```

**Verified 2026-12-04, Bionic 1.2.4 build 8:** the model called the tool on the TwIL-8B file and reproduced the **entire** pre-flight report exactly as printed — header, integrity (GGUF v3, 363 tensors), model details, VRAM math, KV cache table, all three profiles, the black-screen warnings, and the footer. Nothing dropped. Same numbers as the LM Studio run (VRAM 8,192 MB, RAM 32,705 MB, Q5_K_S, 40 layers).

> **Warning:** If Bionic says **"No MCP server named 'model-tools'"** and the model loops retrying, Bionic has not reloaded `ng-mcp.json` — the file was replaced while Bionic was still running. Stop the looping chat (start a fresh one), fully quit Bionic, relaunch, and check the server is listed and enabled before retrying. Full detail: [Troubleshooting](troubleshooting.md).

---

## Requirements

- Python 3.8 or newer (the reference PC resolves `python` to Python 3.15, with 3.12 and 3.14 also present)
- LM Studio, for the MCP connection
- Nothing else — no `pip install`, no dependencies, no accounts

---

---

[← Back to README](../README.md) · [Next: Architecture →](architecture.md)
