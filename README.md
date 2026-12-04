# ✈️ Pre-Flight AI Model Check

**No more black screens. No more blue screens of death. Before you load a newly downloaded model you're not sure will work on your system, pre-check it — Pre-Flight AI Model Check tells you the exact settings to use, and warns you about the crashes waiting past the max.**

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue?style=flat-square&logo=python)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/Dependencies-stdlib_only-green?style=flat-square)]()
[![MCP](https://img.shields.io/badge/MCP-2024--11--05-purple?style=flat-square)]()
[![LM Studio](https://img.shields.io/badge/LM_Studio-orange?style=flat-square)]()
[![Bionic](https://img.shields.io/badge/Bionic-blue?style=flat-square)]()
[![DSH](https://img.shields.io/badge/DSH-green?style=flat-square)]()
[![OpenCode](https://img.shields.io/badge/OpenCode-purple?style=flat-square)]()
[![Claude Desktop](https://img.shields.io/badge/Claude_Desktop-red?style=flat-square)]()
[![Pre-flight v1.6](https://img.shields.io/badge/Pre--flight-v1.6-brightgreen?style=flat-square)]()
[![Server v1.2.0](https://img.shields.io/badge/Server-v1.2.0-blueviolet?style=flat-square)]()
[![License](https://img.shields.io/badge/License-Apache_2.0-blue?style=flat-square)](LICENSE)

---

## Works with

This is **not LM Studio-only**. The server speaks standard MCP (2024-11-05) over stdio, so any host that supports stdio MCP servers can run it. The standalone script (`gguf-preflight.py`) needs no host at all — it is plain Python.

| Host | Status |
|---|---|
| **LM Studio** | ✅ Tested — confirmed live in chat |
| **Bionic** | Should work — same company, same MCP runtime as LM Studio |
| **DSH** | Should work — standard MCP |
| **OpenCode** | Should work — standard MCP |
| **Claude Desktop** | Should work — standard MCP |
| **Cursor, Cline, Continue, VS Code, Zed, Windsurf** | Should work — standard MCP |

LM Studio is the host tested live. The others use the same protocol, so the same stdio entry works there too. Bionic is the most certain of the untested hosts — it runs inside LM Studio's own Electron process, so it shares the same MCP runtime.

## What it does

A tiny MCP server for any MCP host with one tool, `gguf_preflight`. It reads a `.gguf` file directly — the model you're checking doesn't need to be loaded — verifies its integrity, detects your GPU VRAM and system RAM, and prints **three load profiles** so you pick the trade-off instead of guessing it:

> **One thing to know:** you do need a working model loaded in your host to power the agent that calls the tool. The model being checked stays on disk; the model doing the checking is the one already running in chat.

| | Profile | What you get |
|---|---|---|
| 🟢 | **A: Safe** | Guaranteed to load. Real headroom built in. |
| 🟡 | **B: Optimal** *(recommended)* | Best balance — fastest without risking a crash. |
| 🔴 | **C: Max** | Everything at the limit. With a warning: go higher and the machine black-screens. |

**Check first, load once, no surprises.**

---

## How it works

```mermaid
flowchart TD
    classDef you fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1,font-size:16px,font-weight:bold
    classDef model fill:#fff3e0,stroke:#ef6c00,stroke-width:2px,color:#e65100,font-size:16px,font-weight:bold
    classDef server fill:#ede7f6,stroke:#6a1b9a,stroke-width:2px,color:#4a148c,font-size:16px,font-weight:bold
    classDef script fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20,font-size:16px,font-weight:bold
    classDef file fill:#fce4ec,stroke:#c62828,stroke-width:2px,color:#880e4f,font-size:16px,font-weight:bold

    U(("👤 You<br/>In Your<br/>MCP Host")):::you --> M(("🧠 Model<br/>In Your<br/>Host")):::model
    M -->|"tools/call<br/>stdio JSON-RPC"| S(("model-tools-mcp.py<br/>MCP Server v1.2.0")):::server
    S -->|"Subprocess"| P(("gguf-preflight.py<br/>v1.6")):::script
    P -->|"Reads File Directly"| G(("📦 model.gguf")):::file
```

Pure Python standard library. No pip packages, no accounts, no network calls of its own.

---

## The algorithm

```mermaid
flowchart TD
    classDef start fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1,font-size:16px,font-weight:bold
    classDef check fill:#fff8e1,stroke:#f9a825,stroke-width:2px,color:#f57f17,font-size:16px,font-weight:bold
    classDef ok fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20,font-size:16px,font-weight:bold
    classDef fail fill:#ffebee,stroke:#c62828,stroke-width:2px,color:#b71c1c,font-size:16px,font-weight:bold
    classDef profile fill:#ede7f6,stroke:#6a1b9a,stroke-width:2px,color:#4a148c,font-size:16px,font-weight:bold
    classDef warn fill:#fce4ec,stroke:#c62828,stroke-width:2px,color:#880e4f,font-size:16px,font-weight:bold

    A(("📂 Read the<br/>.gguf File")):::start --> B(("Magic Bytes<br/>= GGUF?<br/>Version +<br/>Tensors Parse?")):::check
    B -- No --> F(("❌ Integrity Fail<br/>Do Not Load —<br/>Re-Download")):::fail
    B -- Yes --> C(("🔍 Detect<br/>Hardware<br/>VRAM via<br/>nvidia-smi ·<br/>RAM via OS")):::check
    C --> D(("🧮 Compute<br/>the Budget<br/>VRAM − 900 MB<br/>for Weights<br/>KV Budget<br/>from System RAM")):::ok
    D --> E(("📊 Emit<br/>Three Profiles")):::profile
    E --> A1(("🟢 A: Safe<br/>75% Offload ·<br/>ctx 8192 ·<br/>Q8_0 KV")):::ok
    E --> B1(("🟡 B: Optimal<br/>Max Offload ·<br/>Largest ctx ·<br/>Best KV")):::ok
    E --> C1(("🔴 C: Max<br/>Full Offload<br/>Largest ctx<br/>Most Aggressive KV")):::warn
    C1 --> W(("⚠️ Above C =<br/>Black Screen ·<br/>Freeze · Load Failure<br/>Stay at or Below C —<br/>No Safe Setting<br/>Above It")):::warn
```

The budget maximizes in a fixed order: **GPU offload** first, then **context length**, then **KV quality**, then **CPU threads**. Full detail: [docs/architecture.md](docs/architecture.md).

---

## Load profiles at a glance

Live result for **TwIL-8B** (Granite 8B, 40 layers) on the reference PC — RTX 3070 8 GB, 32 GB RAM — 2026-12-04. Hardware detection confirmed on the run.

| Profile | Offload | Context | K / V cache |
|---|---|---|---|
| 🟢 A: Safe | 30 of 40 | 8,192 | Q8_0 |
| 🟡 B: Optimal *(recommended)* | 40 of 40 (whole model on GPU) | 131,072 | F16 |
| 🔴 C: Max | 40 of 40 (whole model on GPU) | 131,072 | IQ4_NL |

All three with KV offload **OFF** and 8 CPU threads. More results: [docs/measured-results.md](docs/measured-results.md).

---

## Quick start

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

Using Bionic, DSH, OpenCode, or another host? Add the same stdio entry to that host's MCP config — the server file is the same. See the [Works with](#works-with) table above.

Full install, restart rules, and command-line use: [docs/install.md](docs/install.md).

---

## How to ask

The model you're checking doesn't need to be loaded — but a working model must be loaded in your host to power the agent. Give the model the **full path** to the `.gguf` file — with **forward slashes** — and ask for **all three profiles**:

```text
Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: C:/Users/<you>/.lmstudio/models/<publisher>/<model>/<file>.gguf
```

## 📋 Copy-paste this message

Copy this exactly into your chat — replace the path with your own `.gguf` file. It is the message that makes the model show all three profiles instead of picking just one:

```text
Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: C:/Users/Arin-Mn/.lmstudio/models/<publisher>/<model-name>/<file>.gguf
```

> **Do not** ask for "the exact best settings" — that makes the model show only profile B (Optimal) and skip A and C.

---

---

## Example output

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

## Docs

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

*Pre-flight v1.6 / MCP server v1.2.0. Built 2026-12-03 for a single RTX 3070 workstation running LM Studio, after one too many blind loads. Check first, load once.*
