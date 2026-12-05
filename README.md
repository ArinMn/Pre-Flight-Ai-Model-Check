<div align="center">

# ✈️ Pre-Flight AI Model Check

**No more black screens. No more blue screens of death.**
**Before you load a newly downloaded model you're not sure will work on your system, pre-check it — Pre-Flight AI Model Check tells you the exact settings to use, and warns you about the crashes waiting past the max.**

<p align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python" alt="Python 3.8+"></a>
  <img src="https://img.shields.io/badge/Dependencies-stdlib_only-green?style=for-the-badge" alt="Dependencies: stdlib only">
  <img src="https://img.shields.io/badge/MCP-2024--11--05-purple?style=for-the-badge" alt="MCP 2024-11-05">
  <img src="https://img.shields.io/badge/LM_Studio-orange?style=for-the-badge" alt="LM Studio">
  <img src="https://img.shields.io/badge/Bionic-blue?style=for-the-badge" alt="Bionic">
  <img src="https://img.shields.io/badge/DSH-green?style=for-the-badge" alt="DSH">
  <img src="https://img.shields.io/badge/OpenCode-purple?style=for-the-badge" alt="OpenCode">
  <img src="https://img.shields.io/badge/Claude_Desktop-red?style=for-the-badge" alt="Claude Desktop">
  <img src="https://img.shields.io/badge/Pre--flight-v1.6-brightgreen?style=for-the-badge" alt="Pre-flight v1.6">
  <img src="https://img.shields.io/badge/Server-v1.2.0-blueviolet?style=for-the-badge" alt="Server v1.2.0">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-blue?style=for-the-badge" alt="License: Apache 2.0"></a>
</p>

[🤔 Why pre-flight?](#-why-pre-flight) • [🚀 Quick start](#-quick-start) • [✅ Works with](#-works-with) • [📊 Load profiles](#-load-profiles-at-a-glance) • [📚 Docs](#-docs)

</div>

---

## 🤔 Why pre-flight?

- **It checks before you load.** Integrity, hardware, and three load profiles, read from the file on disk — so a bad file or a too-big setting is caught before the load, not after the black screen.
- **Three answers, not one.** Safe, Optimal, and Max, so you pick the trade-off instead of guessing it.
- **It knows your machine.** GPU VRAM and system RAM are detected on the run (8,192 MB VRAM, 32,705 MB RAM on the reference PC), and the budget is maximized in a fixed order: GPU offload, then context length, then KV quality, then CPU threads.
- **Nothing to install.** Pure Python standard library — no pip packages, no accounts, no network calls of its own.
- **Any MCP host.** LM Studio and Bionic are tested live; any host that speaks stdio MCP should work.

---

## 🚀 Quick start

**1. Put the two files in LM Studio's own folder.**

```text
C:\Users\<you>\.lmstudio\
├── model-tools-mcp.py      ← MCP server v1.2.0
└── gguf-preflight.py       ← pre-flight check v1.6
```

**2. Add the server to `mcp.json`** — only this entry, path in **forward slashes**:

```json
{
  "mcpServers": {
    "model-tools": {
      "command": "python",
      "args": ["C:/Users/<you>/.lmstudio/model-tools-mcp.py"]
    }
  }
}
```

**3. Fully quit and relaunch LM Studio** (close the window **and** right-click the tray icon → Quit).

Using Bionic, DSH, OpenCode, or another host? Add the same stdio entry to that host's MCP config — the server file is the same. See the [Works with](#-works-with) table below. Full Bionic setup (ng-mcp.json, restart rules, test): [Bionic setup](#-bionic-setup).

Full install, restart rules, and command-line use: [docs/install.md](docs/install.md).

---

## ✅ Works with

This is **not LM Studio-only**. The server speaks standard MCP (2024-11-05) over stdio, so any host that supports stdio MCP servers can run it. The standalone script (`gguf-preflight.py`) needs no host at all — it is plain Python.

| Host | Status |
|---|---|
| **LM Studio** | ✅ Tested — confirmed live in chat |
| **Bionic** | ✅ Tested — gguf_preflight confirmed live in Bionic 1.2.4 build 8 (2026-12-04) |
| **DSH** | Should work — standard MCP |
| **OpenCode** | Should work — standard MCP |
| **Claude Desktop** | Should work — standard MCP |
| **Cursor, Cline, Continue, VS Code, Zed, Windsurf** | Should work — standard MCP |

LM Studio and Bionic are tested live. The others use the same protocol, so the same stdio entry works there too. Bionic runs inside LM Studio's own Electron process, so it shares the same MCP runtime — and gguf_preflight is now confirmed there too (2026-12-04, Bionic 1.2.4 build 8). See [Measured results](docs/measured-results.md).

---

## 🧭 What it does

A tiny MCP server for any MCP host with one tool, `gguf_preflight`. It reads a `.gguf` file directly — the model you're checking doesn't need to be loaded — verifies its integrity, detects your GPU VRAM and system RAM, and prints **three load profiles** so you pick the trade-off instead of guessing it:

> **One thing to know:** you do need a working model loaded in your host to power the agent that calls the tool. The model being checked stays on disk; the model doing the checking is the one already running in chat.

| | Profile | What you get |
|---|---|---|
| 🟢 | **A: Safe** | Guaranteed to load. Real headroom built in. |
| 🟡 | **B: Optimal** *(recommended)* | Best balance — fastest without risking a crash. |
| 🔴 | **C: Max** | Everything at the limit. With a warning: go higher and the machine black-screens. |

**Check first, load once, no surprises.**

⚠️ **Never download models from LM Studio Community** — those downloads get corrupted with LM Studio and crash the system on load. Download the same model from Hugging Face directly from the publisher instead.

---

## 🔄 How it works

![Pre-Flight AI Model Check – 5 Steps](https://raw.githubusercontent.com/ArinMn/pre-flight-ai-model-check/main/docs/images/how-it-works.svg)

1. **You** — ask in your MCP host.
2. **Model** — in your host, calls the tool.
3. **MCP Server** — `model-tools-mcp.py` v1.2.0, over stdio JSON-RPC.
4. **Pre-flight script** — `gguf-preflight.py` v1.6, runs as a subprocess.
5. **model.gguf** — read directly from disk; no model load needed.

Pure Python standard library. No pip packages, no accounts, no network calls of its own.

---

## 🧮 The algorithm

![Pre-Flight AI Model Check – 7 Steps](https://raw.githubusercontent.com/ArinMn/pre-flight-ai-model-check/main/docs/images/algorithm.svg)

1. **Read the .gguf file** — header, metadata, tensor table.
2. **Check integrity** — magic bytes = GGUF, version and tensors parse.
3. **Detect hardware** — VRAM via `nvidia-smi`, RAM via OS, CPU threads.
4. **Compute the budget** — VRAM − 900 MB for weights, KV budget from system RAM.
5. **A: Safe** — 75% offload, context 8192, Q8_0 KV, guaranteed to load.
6. **B: Optimal (recommended)** — max offload, largest context, best KV.
7. **C: Max** — full offload, largest context, most aggressive KV. Above C = black screen, freeze, load failure.

The budget maximizes in a fixed order: **GPU offload** first, then **context length**, then **KV quality**, then **CPU threads**. Full detail: [docs/architecture.md](docs/architecture.md).

---

## 📊 Load profiles at a glance

Live result for **TwIL-8B** (Granite 8B, 40 layers) on the reference PC — RTX 3070 8 GB, 32 GB RAM — 2026-12-04. Hardware detection confirmed on the run.

| Profile | Offload | Context | K / V cache |
|---|---|---|---|
| 🟢 A: Safe | 30 of 40 | 8,192 | Q8_0 |
| 🟡 B: Optimal *(recommended)* | 40 of 40 (whole model on GPU) | 131,072 | F16 |
| 🔴 C: Max | 40 of 40 (whole model on GPU) | 131,072 | IQ4_NL |

All three with KV offload **OFF** and 8 CPU threads. More results: [docs/measured-results.md](docs/measured-results.md).

🔴 **Profile C confirmed max-stable live** — 2026-12-04 ~15:56 PST, TwIL-8B loaded with the max settings (40 of 40 offload, context 131,072, Q8_0 KV, KV offload OFF, 8 threads, Flash Attention ON, MTP 3) and did not crash: **20.45 tok/s** (150 tokens, 7.33 s). Full config and run history: [docs/measured-results.md](docs/measured-results.md).

---

## 💬 How to ask

The model you're checking doesn't need to be loaded — but a working model must be loaded in your host to power the agent. Give the model the **full path** to the `.gguf` file — with **forward slashes** — and ask for **all three profiles**:

```text
Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: C:/Users/<you>/.lmstudio/models/<publisher>/<model>/<file>.gguf
```

### 📋 Copy-paste this message

Copy this exactly into your chat — replace the path with your own `.gguf` file. It is the message that makes the model show all three profiles instead of picking just one:

```text
Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: C:/Users/Arin-Mn/.lmstudio/models/<publisher>/<model-name>/<file>.gguf
```

> **Do not** ask for "the exact best settings" — that makes the model show only profile B (Optimal) and skip A and C.

---

<details>
<summary><b>🧪 Bionic setup</b> — gguf_preflight confirmed live in Bionic 1.2.4 build 8 (2026-12-04). Click to expand.</summary>

## 🧪 Bionic setup

Bionic 1.2.4 build 8 is the latest version tested — `gguf_preflight` is confirmed live there. MCPs and skills are **not shared** between LM Studio and Bionic: each app has its own config (LM Studio: `mcp.json`; Bionic: `ng-mcp.json`), so the server must be added to Bionic separately.

**1. Put the same two files in LM Studio's own folder.**

```text
C:\Users\<you>\.lmstudio\
├── model-tools-mcp.py      ← MCP server v1.2.0
└── gguf-preflight.py       ← pre-flight check v1.6
```

The server file is the same one LM Studio uses. `gguf_preflight` needs no API, so it works in Bionic as-is.

**2. Add the server to Bionic's `ng-mcp.json`** — in `.lmstudio\apps\bionic\.internal\`.

Bionic's config uses a `servers` **array** (different from LM Studio's `mcp.json` object). Add this entry to the array, with the full Python path as the command and the server path in **forward slashes**:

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

> [!NOTE]
> The `id` must be a unique UUID — generate one (PowerShell: `[guid]::NewGuid()`; Python: `uuid.uuid4()`). The `env` entry sets the API server to Bionic's `localhost:1235`. It is only used by the companion `measure_speed` tool (from the [token-per-second repo](https://github.com/ArinMn/token-per-second-model-speed)) — the pre-flight-only server ignores it, so `env` may be `{}` if you run only the pre-flight server. Use the full Python path as the command — the same pattern Bionic's other servers use — because bare `python` may not be visible in Bionic's environment.

**3. Fully quit and relaunch Bionic.** Bionic only reads `ng-mcp.json` at startup: close the window **and** check Task Manager for a running Bionic process, then relaunch it. Check the server is listed and enabled in Bionic's MCP settings before testing.

**4. Test it in a Bionic chat** — same ask as LM Studio:

```text
Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: C:/Users/<you>/.lmstudio/models/<publisher>/<model>/<file>.gguf
```

**Verified 2026-12-04, Bionic 1.2.4 build 8:** the model called the tool on the TwIL-8B file and reproduced the **entire** pre-flight report exactly as printed — header, integrity (GGUF v3, 363 tensors), model details, VRAM math, KV cache table, all three profiles, the black-screen warnings, and the footer. Nothing dropped. Same numbers as the LM Studio run (VRAM 8,192 MB, RAM 32,705 MB, Q5_K_S, 40 layers).

> [!WARNING]
> If Bionic says **"No MCP server named 'model-tools'"** and the model loops retrying, Bionic has not reloaded `ng-mcp.json` — the file was replaced while Bionic was still running. Stop the looping chat (start a fresh one), fully quit Bionic, relaunch, and check the server is listed and enabled before retrying. Full detail: [Troubleshooting](docs/troubleshooting.md).

</details>

---

## 📄 Example output

Trimmed from the live TwIL-8B run. The real report is one pre-formatted block the model copies exactly — header, integrity, model details, VRAM math, KV table, all three profiles, warnings.

```text
================================================================
GGUF PRE-FLIGHT CHECK
================================================================
File: .../TwIL-8B-Q4_K_M-balanced.gguf
Size on disk: 4.98 GB
VRAM: 8,192 MB (detected via nvidia-smi)
System RAM: 32,705 MB (detected via GlobalMemoryStatusEx)

--- INTEGRITY -------------------------------------------------
  Magic bytes:        GGUF  OK
  GGUF version:       3
  Tensors:            363
  Structure:          OK — header + metadata + tensors parse cleanly

--- MODEL -----------------------------------------------------
  Name:               Granite8B L2Sv2 S30
  Architecture:       granite
  Quantization:       Q5_K_S
  Layers:             40
  Native context:     131,072

🟢  A: SAFE — 30 of 40 layers · ctx 8,192 · Q8_0 KV
🟡  B: OPTIMAL — 40 of 40 layers · ctx 131,072 · F16 KV
🔴  C: MAX — 40 of 40 layers · ctx 131,072 · IQ4_NL KV
    ⚠️  Do NOT go higher than C — black screen · freeze · load failure.

Full report: [docs/example-output.md](docs/example-output.md)
```

If **Integrity says FAIL, do not load the model.**

---

## 📚 Docs

| Page | What's in it |
|---|---|
| [📥 Install](docs/install.md) | Full setup, `mcp.json`, restart rules, command-line use |
| [🏗️ Architecture](docs/architecture.md) | How it works, the algorithm, hardware detection, the rules that keep loads from crashing |
| [📋 Example output](docs/example-output.md) | The full TwIL-8B pre-flight report, KV table, VRAM math |
| [📊 Measured results](docs/measured-results.md) | Live profiles on the reference PC |
| [🛠️ Troubleshooting](docs/troubleshooting.md) | Every common failure and its exact fix |
| [🕘 Fix history](docs/fix-history.md) | v1.1 → v1.6 — what broke, what changed, why the output looks the way it does |
| [🚀 Posting](docs/posting.md) | Repo layout and pre-push checklist |

---

<div align="center">

*Pre-flight v1.6 / MCP server v1.2.0. Built 2026-12-03 for a single RTX 3070 workstation running LM Studio, after one too many blind loads. Check first, load once.*

</div>
