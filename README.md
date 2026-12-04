# Model Tools MCP

**Check a GGUF before you load it — integrity, three load profiles, and a black-screen warning — from inside LM Studio chat.**

`Python 3.8+` · `Dependencies: none (stdlib only)` · `Protocol: MCP 2024-11-05` · `Works with: LM Studio` · `Detects your GPU + RAM` · `Pre-flight: v1.6` · `Server: v1.2.0 (pre-flight only)`

> A tiny Model Context Protocol (MCP) server that gives the model running in LM Studio a pre-flight check it cannot fake: it reads a `.gguf` file directly and returns the full report — integrity, model facts, VRAM math, KV table, and three load profiles. A speed-measurement tool (`measure_speed`) is in testing and is **not** in this release; it will be added in a later release once it has been verified in a live chat.

---

## Summary

**What this MCP does — this release is pre-flight only.** Model Tools MCP is a small MCP server for LM Studio chat. This release ships one tool: `gguf_preflight`. It reads a `.gguf` file directly — no model needs to be loaded — verifies its integrity, detects your GPU VRAM and system RAM, and prints three load profiles: **A Safe** (guaranteed to load), **B Optimal** (recommended), and **C Max** (everything at the limit, with a warning that going higher black-screens the machine).

**What is NOT in this release.** `measure_speed` — the tool that runs a short test generation through LM Studio's local API and reports the real tokens per second — is in testing and is **not included here**. There is no `tok-speed.py` in this repo. It will be added in a later release once it has been verified in a live chat. (An earlier live-chat test could not reach the LM Studio local API, so the measurement was never confirmed end to end.)

**What needs to be installed.** Python 3 and LM Studio. Nothing else — no pip packages, no extra servers. Both scripts are pure Python standard library.

**How to set it up.** (1) Put the two `.py` files together in LM Studio's own folder. (2) Add the `model-tools` entry to `mcp.json`, with the path written in forward slashes. (3) Fully quit and relaunch LM Studio. Full steps: [Install in LM Studio](#install-in-lm-studio).

**How to configure it.** One `mcp.json` entry: stdio, command `python`, args the forward-slash path to `model-tools-mcp.py`. If LM Studio cannot find `python`, use the full interpreter path instead. Enable only the MCP servers the current task needs — every enabled server's tool definitions are injected into every prompt.

**If something goes wrong.** See [Troubleshooting](#troubleshooting). It covers the common failures — the model showing only one profile, an old file still in place, a path that lost its backslash, `mcp.json` that will not parse, a server that will not start — with the exact fix for each. The `measure_speed` rows in that table apply once that tool ships.

## Contents

- [Summary](#summary)
- [The problem it solves](#the-problem-it-solves)
- [How it works](#how-it-works)
- [The tools](#the-tools)
- [Load profiles (A / B / C)](#load-profiles-a--b--c)
- [Files in this project](#files-in-this-project)
- [Hardware detection](#hardware-detection)
- [Install in LM Studio](#install-in-lm-studio)
- [How to use it](#how-to-use-it)
- [Example output](#example-output)
- [Measured results](#measured-results)
- [Why the output looks the way it does](#why-the-output-looks-the-way-it-does)
- [Rules that keep loads from crashing](#rules-that-keep-loads-from-crashing)
- [Troubleshooting](#troubleshooting)
- [Fix history](#fix-history)
- [Posting this to GitHub](#posting-this-to-github)
- [Limitations](#limitations)

---

## The problem it solves

Two failures kept repeating when working with large local models:

1. **Loading blind.** A model is downloaded, loaded with guessed settings — wrong offload, context left huge from the previous model, KV cache in the wrong place — and it fails to allocate, spills badly to the CPU, or crashes the machine.
2. **Asking the model how fast it is.** A language model will happily invent a tokens-per-second number. It has no access to its own timing.

This release fixes the first one. The second is what `measure_speed` is for — that tool is in testing and is **not** in this release; it will be added once verified in a live chat.

```text
  BEFORE loading
  ──────────────
  gguf_preflight
  "Will this file load,
   and with what settings?"
        │
        ▼
  Reads the .gguf file itself
  Verifies integrity
  Calculates offload / context / KV
```

**Check first, load once, no surprises.**

---

## How it works

### Architecture

```mermaid
flowchart LR
    U["You<br/>in LM Studio chat"] --> M["Model loaded<br/>in LM Studio"]
    M -->|"tools/call<br/>stdio JSON-RPC"| S["model-tools-mcp.py<br/>MCP server v1.2.0"]
    S -->|"subprocess"| P["gguf-preflight.py"]
    P -->|"reads file directly"| G[("model.gguf")]
```

The server speaks MCP over **stdio** (newline-delimited JSON-RPC, protocol `2024-11-05`) — exactly what LM Studio expects from an MCP entry in `mcp.json`. It is pure Python standard library: no packages to install, no API keys, no network calls of its own. It only starts the one script it wraps (`gguf-preflight.py`), in the same folder as itself.

### Pre-flight sequence

```mermaid
sequenceDiagram
    participant You
    participant Model as Model in LM Studio
    participant MCP as model-tools MCP
    participant File as .gguf file
    You->>Model: Check this model file before I load it: C:\...\model.gguf
    Model->>MCP: gguf_preflight(model_path)
    MCP->>File: Parse header, metadata, tensor table
    File-->>MCP: Architecture, layers, quant, native context
    MCP-->>Model: Integrity + three load profiles (A / B / C)
    Model-->>You: Reports all three profiles as-is
    Note over You,File: No model needs to be loaded for this to work
```

### Speed measurement — coming later

`measure_speed` is in testing and is not in this release. When it ships, it will run a short test generation through LM Studio's local API and return only the RESULT block (prompt tokens, completion tokens, total time, time to first token, exact tokens per second), so the model reports the number as returned instead of inventing one. The sequence will be documented here when the tool is added.

---

## The tools

This release ships **one** tool. A second, `measure_speed`, is in testing and will be added in a later release once verified in a live chat.

| Tool | Call it when | Input | It returns |
|---|---|---|---|
| `gguf_preflight` | Before loading any model, or when asked "will this load / fit / crash?" | `model_path` — full path to a `.gguf` file (required) | The FULL pre-flight report — integrity verdict, model facts, VRAM math, KV-vs-context table, THREE load profiles (A Safe, B Optimal, C Max), warnings — as one pre-formatted block |

**Coming later — `measure_speed`.** After a model is loaded, when asked for speed, tok/s, or a benchmark, it will run a short test generation through LM Studio's local API and return prompt tokens, completion tokens, total time, time to first token, and the exact tokens per second. It is not in this release because it has not yet been verified in a live chat.

The tool description in the server tells the calling model the same thing, in plain terms: **report the tool output as-is — do not estimate, calculate, round, or second-guess it.** For `gguf_preflight` that means reproducing the WHOLE report exactly as printed, character for character, from the header to the footer — emojis, columns, and separators included — and showing the entire report, not only the profiles. That instruction is part of the design, not decoration. See [Why the output looks the way it does](#why-the-output-looks-the-way-it-does).

---

## Files in this project

Both files must sit **together in the same folder**. The server looks for the script next to itself first.

| File | Role | Size | Lines |
|---|---|---:|---:|
| `model-tools-mcp.py` | The MCP server (v1.2.0, pre-flight only). Exposes `gguf_preflight` over stdio and runs the script below. | 8,266 bytes | 215 |
| `gguf-preflight.py` | Parses a GGUF, verifies it, detects your hardware, and calculates three load profiles (v1.6). | 29,536 bytes | 677 |

(`measure_speed` and its script `tok-speed.py` are not in this release — in testing, coming later.)

Requirements:

- Python 3.8 or newer (the reference PC resolves `python` to Python 3.15, with 3.12 and 3.14 also present)
- LM Studio, for the MCP connection
- Nothing else — no `pip install`, no dependencies, no accounts

> [!NOTE]
> An optional environment variable, `MODEL_TOOLS_DIR`, can point the server at a different folder for the script. In the normal setup it is not needed, because the script sits next to the server.

---

## Load profiles (A / B / C)

Since v1.3, every pre-flight check returns **three** load profiles instead of one recommendation, so you pick the trade-off you want instead of guessing it:

| Profile | What it is | When to use it |
|---|---|---|
| 🟢 **A: Safe** | 75% of the max offload layers, context 8,192, Q8_0 KV, KV offload OFF. Real headroom built in. | First load of a model you have never run, or any time you just want it to work. |
| 🟡 **B: Optimal (recommended)** | The max offload that fits, the largest context, the best KV type that fits at that context. The old best setting. | The default. The best speed without risking a crash. |
| 🔴 **C: Max** | Full offload if the model fits, the largest context, the most aggressive KV type that fits. | Only when you want the longest context and accept being at the edge. |

**C carries an explicit warning.** It names, in plain language, why going higher crashes the machine: (1) VRAM exhaustion — more offload layers than fit fails with `"unable to allocate CUDA0 buffer"` and the model does not load; (2) KV cache in VRAM — turning "Offload KV Cache to GPU" ON at a large context moves the KV cache into VRAM, and when model + KV exceed VRAM the whole PC black-screens, freezes, and needs a forced restart (the proven pattern: context 120,700 + F16 KV + KV offload ON already crashed the reference machine); (3) context past the limit — the KV cache grows bigger than RAM can hold, so the load fails or the system freezes. If C ends up with the same numbers as B, the tool says so: the hardware is already at its limit, and there is no higher setting.

A final section, 🚫 **WHAT HAPPENS IF YOU GO ABOVE MAX**, lists the three failures again — black screen, system freeze, model fails to load — and ends with: *stay at or below the C: MAX numbers; there is no safe setting above them.*

---

## Hardware detection

The pre-flight maths is **not** tied to one machine any more. Since v1.2 it detects the hardware it runs on:

| What | How it is found |
|---|---|
| GPU VRAM | `nvidia-smi` — total memory of the first GPU |
| System RAM | `ctypes` `GlobalMemoryStatusEx` on Windows; `MemTotal` from `/proc/meminfo` on Linux |
| CPU threads | Physical cores, detected automatically (logical cores ÷ 2 on a hyper-threaded machine, capped sensibly) |
| Overrides | `--vram-mb N` and `--ram-mb N` on the command line, for testing or for a machine where detection cannot run |

If detection fails (no `nvidia-smi`, no readable memory info), the tool falls back to 8,192 MB VRAM / 32,768 MB RAM and **prints the fallback and why** in the header, so a wrong number is never silent. The output header always shows the values in use and where they came from.

**Confirmed live:** on the reference PC (RTX 3070, 32 GB RAM) the detection returned `VRAM: 8,192 MB (detected via nvidia-smi)` and `System RAM: 32,705 MB (detected via GlobalMemoryStatusEx)` — the RAM figure is the usable total, slightly below the installed 32,768 MB.

How the VRAM budget is split, for the detected VRAM (the CUDA and compute reserves are fixed; the rest scales with your card):

```text
  GPU VRAM                                       (detected)
  − CUDA context + driver reserve                    400 MB
  − Compute reserve (activations / scratch)          500 MB
  ─────────────────────────────────────────────────────────
  = Available for model weights              VRAM − 900 MB
```

On the reference RTX 3070 that is 8,192 − 900 = **7,292 MB** for weights.

Recommendations are maximised in a fixed order:

1. **GPU offload** — as many layers on the GPU as fit
2. **Context length** — the largest that fits, with the KV cache sized against system RAM
3. **KV quality** — the best cache type that fits at that context (F16 first, then Q8_0, Q4_0, Q4_1, IQ4_NL)
4. **CPU threads** — physical cores

---

## Install in LM Studio

### 1. Put the two files in LM Studio's own folder

On the reference PC, the final home — chosen so the files are safe from accidental deletion — is directly inside LM Studio's user-data folder:

```text
C:\Users\Arin-Mn\.lmstudio\
├── model-tools-mcp.py
└── gguf-preflight.py
```

Both together. If the script is missing, the tool does not crash silently — it reports that the script was not found. That exact failure happened once; see [Fix history](#fix-history).

### 2. Add the server to `mcp.json`

Add only this entry to LM Studio's `mcp.json`:

```json
{
  "mcpServers": {
    "model-tools": {
      "command": "python",
      "args": [
        "C:/Users/Arin-Mn/.lmstudio/model-tools-mcp.py"
      ]
    }
  }
}
```

> [!WARNING]
> **Use forward slashes in the path inside JSON.** Writing the Windows path with backslashes breaks on this folder: the `\.` in `.lmstudio` becomes `\.` after a backslash is stripped in a copy, and `\.` is an invalid JSON escape ("bad escaped character"). `C:/Users/Arin-Mn/.lmstudio/model-tools-mcp.py` is valid JSON, and Python on Windows accepts forward slashes.

Two other setup lessons from the reference PC:

- **Bare `python` depends on PATH.** If LM Studio cannot find Python even though PowerShell can, use the full interpreter path in `command` instead — the same fix that was needed for the Serena MCP entry on this machine, which uses a full path to `uvx.exe`.
- **Enable only the MCP servers the current task needs.** Every enabled server's tool definitions are injected into every prompt. Enabling a dozen servers costs thousands of context tokens on every message, leaving less room for the conversation. Model Tools is light — one tool — but the rule applies to the whole `mcp.json`.

### 3. Restart LM Studio — only when the server file changes

Restart LM Studio so it starts the server. There is nothing else to start, and nothing runs on its own: **MCP tools never call themselves.** The model calls a tool when you ask, or when it decides a request matches the tool. Nothing is measured or checked in the background.

Restart rules, because the two files behave differently:

- **Replacing `gguf-preflight.py`: no restart needed.** The server runs it fresh as a subprocess on every call, so a new script takes effect immediately.
- **Replacing `model-tools-mcp.py` (the server itself): fully quit LM Studio and relaunch it.** The server is a long-running process; a changed server file only loads when LM Studio starts it again. Close the window **and** right-click the tray icon → Quit, then reopen LM Studio.

---

## How to use it

### In LM Studio chat — pre-flight (before loading)

No model needs to be loaded. Give the model the **full path** to the `.gguf` file and ask for **all three profiles** — ask for one setting and the model may report only the recommended profile:

```text
Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: C:/Users/Arin-Mn/.lmstudio/models/webAI-Official/TwIL-8B/TwIL-8B-Q4_K_M-balanced.gguf
```

Swap in any other model's path after the colon. The model calls `gguf_preflight`, the tool reads the file directly, and the reply gives you the three profiles to choose from: GPU offload layers, context length, K/V cache type, and CPU threads for each.

> [!NOTE]
> **Use forward slashes in the path you give the model, too.** The `\.` in `.lmstudio` loses its backslash when pasted, so `C:\Users\Arin-Mn\.lmstudio\...` arrives as `C:\Users\Arin-Mn.lmstudio\...` and the file is "not found". Forward slashes survive every paste, and Python and Windows both accept them.

Then load the model yourself in LM Studio using the settings of the profile you picked.

### In LM Studio chat — speed (after loading) — in testing, not in this release

`measure_speed` is not in this release. When it ships, you will load a model first, make sure LM Studio's local server is running, and ask in plain words ("Measure your speed"), and the tool will run a fresh, short generation through the local API and return the measurement. It **cannot** look back at an earlier chat message — the speed of a past reply only exists in LM Studio's own stats line under that message.

### On the command line — pre-flight also runs standalone

Pre-flight, from PowerShell:

```powershell
python "C:\Users\Arin-Mn\.lmstudio\gguf-preflight.py" "C:\path\to\model.gguf"
```

Useful `gguf-preflight.py` options:

| Option | Default | What it does |
|---|---|---|
| `--vram-mb N` | Detected via `nvidia-smi` | Override the GPU VRAM used for the maths, in MB |
| `--ram-mb N` | Detected from the OS | Override the system RAM used for the maths, in MB |

Exit codes for `gguf-preflight.py`: `0` = check OK (even if a profile is tight — read the warnings), `1` = file not found, not a GGUF, truncated, or empty.

(`tok-speed.py` and its command-line options are not in this release — in testing, coming later.)

---

## Example output

### Pre-flight — what a good result contains

Since v1.6, the tool prints the **entire report as one pre-formatted block** (inside a code fence) — header, integrity, model details, VRAM math, KV table, all three profiles, and warnings — plus an instruction line telling the calling model to reproduce the whole report exactly as printed. The block is the answer — the model copies it, it does not rewrite it. See [Why the output looks the way it does](#why-the-output-looks-the-way-it-does) for why it is shaped this way.

Live result for TwIL-8B on the reference PC (RTX 3070 8 GB, 32 GB RAM), 2026-12-04 — hardware detection confirmed on this run (`VRAM: 8,192 MB (detected via nvidia-smi)`, `System RAM: 32,705 MB (detected via GlobalMemoryStatusEx)`). The v1.6 live chat test passed: the model showed this full report, nothing dropped.

~~~text
SHOW THE ENTIRE REPORT BELOW EXACTLY AS PRINTED, CHARACTER FOR CHARACTER —
from the header to the footer, including the file check, the integrity
check, the model details, the VRAM math, the KV table, and all three
profiles. Do not show only the profiles. Do not summarize.
```
================================================================
GGUF PRE-FLIGHT CHECK
================================================================
File: C:/Users/Arin-Mn/.lmstudio/models/webAI-Official/TwIL-8B/TwIL-8B-Q4_K_M-balanced.gguf
Size on disk: 4.98 GB
VRAM: 8,192 MB (detected via nvidia-smi)
System RAM: 32,705 MB (detected via GlobalMemoryStatusEx)

--- INTEGRITY -------------------------------------------------
  Magic bytes:        GGUF  OK
  GGUF version:       3
  Tensors:            363
  Metadata entries:   37
  Structure:          OK — header + metadata + tensors parse cleanly

--- MODEL -----------------------------------------------------
  Name:               Granite8B L2Sv2 S30
  Architecture:       granite
  Quantization:       Q5_K_S
  Layers:             40
  Hidden size:        4096
  Attention heads:    32  (KV heads: 8)
  FFN size:           12800
  Vocab:              100352
  Native context:     131,072
  File size:          4.98 GB
  Est. parameters:    ~7.7B

--- VRAM MATH (8,192 MB VRAM) ------------------------------
  Total VRAM:         8192 MB
  CUDA overhead:      -400 MB
  Compute reserve:    -500 MB
  VRAM for weights:   7292 MB
  Model size:         5100 MB
  Embedding table:    ~255 MB (not a layer)
  Size per layer:     ~121 MB
  Full offload:       YES — whole model fits in VRAM
  RAM for KV cache:   ~28609 MB (32 GB RAM minus reserve minus CPU layers)

--- KV CACHE vs CONTEXT (KV lives in RAM — KV offload OFF) -----
  K cache and V cache use the same type unless set separately.
    Context       F16      Q8_0      Q4_0      Q4_1    IQ4_NL
      4,096    640 MB    320 MB    160 MB    160 MB    160 MB
      8,192   1280 MB    640 MB    320 MB    320 MB    320 MB
     16,384   2560 MB   1280 MB    640 MB    640 MB    640 MB
     32,768   5120 MB   2560 MB   1280 MB   1280 MB   1280 MB
     65,536  10240 MB   5120 MB   2560 MB   2560 MB   2560 MB
    131,072  20480 MB  10240 MB   5120 MB   5120 MB   5120 MB

  If KV offload were ON, that same KV would have to fit in VRAM
  alongside the model — that is what crashed the system before.

════════════════════════════════════════════════════════════════
🟢  A: SAFE — guaranteed to load
════════════════════════════════════════════════════════════════
  GPU offload layers  : 30 of 40 (75% of the max that fits — real headroom)
  Context length      : 8,192
  K cache type        : Q8_0
  V cache type        : Q8_0
  Offload KV to GPU   : OFF
  CPU threads         : 8

  ✅ Trade-off: a bit slower, but it will always load.

════════════════════════════════════════════════════════════════
🟡  B: OPTIMAL (recommended) — best balance of speed and quality
════════════════════════════════════════════════════════════════
  GPU offload layers  : 40 of 40 (whole model on GPU)
  Context length      : 131,072 (largest that fits in RAM for KV cache)
  K cache type        : F16
  V cache type        : F16
  Offload KV to GPU   : OFF
  CPU threads         : 8

  ⭐ Trade-off: the best speed without risking a crash.

════════════════════════════════════════════════════════════════
🔴  C: MAX — everything at the limit
════════════════════════════════════════════════════════════════
  GPU offload layers  : 40 of 40 (whole model on GPU)
  Context length      : 131,072 (largest that fits in RAM, IQ4_NL KV)
  K cache type        : IQ4_NL
  V cache type        : IQ4_NL
  Offload KV to GPU   : OFF
  CPU threads         : 8

  ⚠️  WARNING — do NOT go higher than C. C is the fastest on paper —
  the longest context — but you are at the edge. One step higher and
  the load fails or the machine black-screens. This is why it crashes:
    1. 🔴 More GPU offload → VRAM runs out. This GPU has 7,292 MB for weights.
       Ask for more offload layers than fit and the loader fails with
       "unable to allocate CUDA0 buffer" — the model does not load.
    2. 🔴 KV cache in VRAM. Turning "Offload KV Cache to GPU" ON at a
       large context moves the KV cache into VRAM. At 131,072 context
       with F16 KV that cache alone is ~20480 MB — on top
       of the model weights. When the two together exceed the 8,192 MB
       of VRAM, the whole PC crashes: black screen, system freeze,
       forced restart. This exact pattern (context 120,700 + F16 KV +
       KV offload ON) already crashed this machine. Keep KV offload OFF.
    3. 🔴 Larger context → KV cache bigger than RAM can hold. The load
       fails, or the system runs out of memory and freezes.

════════════════════════════════════════════════════════════════
🚫  WHAT HAPPENS IF YOU GO ABOVE MAX
════════════════════════════════════════════════════════════════
  💥 Black screen — the display goes black and the system stops responding.
  💥 System freeze — forced restart, unsaved work lost.
  💥 Model fails to load — "unable to allocate CUDA0 buffer".
  Stay at or below the C: MAX numbers. There is no safe setting above them.

  Same for all profiles:
  Flash Attention : ON
  MTP             : 3  (Qwen-family sweet spot; 4 was slower)
  Keep loaded     : ON
  mmap            : ON

--- WARNINGS --------------------------------------------------
  ! Context 120,700 with F16 KV needs ~18859 MB of KV cache.
    That fits in RAM with KV offload OFF, but NOT in 8,192 MB VRAM —
    turning KV offload ON at that context is what crashed the system.

================================================================
Pre-flight complete. If all checks above say OK, load the model
with the recommended settings.
================================================================
```
~~~

If **Integrity says FAIL, do not load the model.** The failure gives the reason — not a GGUF, truncated, or corrupt — and that is the answer.

> [!NOTE]
> The file above is named `TwIL-8B-Q4_K_M-balanced.gguf`, but its metadata reads **Q5_K_S** — most likely a mixed "balanced" quantisation, where the name reflects the dominant type. The profiles are calculated from the file's real size and layer count, so they are correct either way; the name is only a label.

### Speed — the RESULT block is the whole answer (in testing, not in this release)

When `measure_speed` ships, it will return only this block through the MCP server (plus one line telling the model to report it exactly):

```text
--- RESULT ---
  Prompt tokens:      ...
  Completion tokens:  150
  Total time:         ... s
  Time to 1st token:  ... s
  Tokens per second:  ... tok/s
```

Run directly on the command line, `tok-speed.py` will also print the first 500 characters of the generated response after the RESULT block. Through MCP, it deliberately will not — the generated text gives the calling model something to second-guess instead of reporting the number.

---

## Measured results

Real measurements on the reference PC (RTX 3070 8 GB, 32 GB RAM), taken with these tools — not estimates, and not numbers the model reported about itself. The speed figures below were measured with the speed tooling that is in testing; this release does not include `measure_speed`, so use LM Studio's own stats line under a message to reproduce a number until that tool ships.

| Model | Settings | Measured speed |
|---|---|---:|
| TwIL-8B Q4_K_M (8.8B, Granite-based, text-only) | Full offload, context 8,192, Q8_0 KV | 27.84 tok/s |
| Qwen3.8-27B — Unsloth UD-IQ2_XXS (7.27 GB) | Full offload (62 layers), context 8,192, Q4 KV | 12.08 tok/s |
| Qwen3.8-27B Q4_K_M | Offload 30, threads 8, F16 KV, MTP 3, Reasoning Medium, context 120,700 | 7.00 tok/s |
| Qwen3.8-27B Q4_K_M | Offload 32, MTP 4, Reasoning Low | 4.40 tok/s |
| Qwen3.8-27B IQ2_XXS | Offload 30 (partial — CPU spill) | 3.66 tok/s |

What the table shows:

- **Fitting fully in VRAM is the big jump.** The same 27B model goes from 3.66 tok/s spilling to the CPU to 12.08 tok/s fully offloaded, even at a much smaller quantisation.
- **More is not always faster.** Raising offload from 30 to 32 and MTP from 3 to 4 made the Q4_K_M run slower, not faster. MTP 3 is the sweet spot on this machine; 4 regressed.
- One later Qwen3.8-27B run collapsed to **0.89 tok/s** (57.9% draft accepted). Its settings were never reported, so its cause is unresolved — it is kept here as a warning that an unrecorded configuration cannot be diagnosed afterwards.

### Pre-flight profiles, live (TwIL-8B, 2026-12-04)

The same run that produced the [Example output](#example-output) above returned these profiles on the reference PC — hardware detection confirmed on the run:

| Profile | Offload | Context | K / V cache |
|---|---|---|---|
| 🟢 A: Safe | 30 of 40 | 8,192 | Q8_0 |
| 🟡 B: Optimal (recommended) | 40 of 40 (whole model on GPU) | 131,072 | F16 |
| 🔴 C: Max | 40 of 40 (whole model on GPU) | 131,072 | IQ4_NL |

All three with KV offload OFF and 8 CPU threads. The v1.5 live chat test passed 2026-12-04 01:30 PST — the model reproduced the pre-formatted profiles block verbatim in LM Studio chat (emojis, aligned columns, warning, 🚫 section). The v1.6 live chat test passed the same night at 01:42 PST — the model showed the full report, nothing dropped.

---

## Why the output looks the way it does

Four design fixes, all learned from real failures. The first two concern `measure_speed`, which is in testing and not in this release; the last two concern the pre-flight report, which is what this release ships.

### v1.1.0 — return the RESULT only

At first, `measure_speed` returned the full tool output, including the model's generated paragraph. The calling model then had a paragraph of text to chew on — and started re-deriving, rounding, and second-guessing the speed instead of reporting it.

The fix in `model-tools-mcp.py` (`extract_speed_result`): cut everything except the `--- RESULT ---` block, and append one instruction — report the "Tokens per second" value exactly as shown. The generated text never reaches the calling model.

### v1.1 — cap the measurement at 150 tokens

The original standard test asked for a 300-word paragraph — roughly 400 tokens, taking 30–60 seconds on Qwen3.8-27B. That is longer than LM Studio's MCP tool-call timeout, so the call failed with **MCP error -32001** even though the measurement itself was working.

The fix in `tok-speed.py`: `max_tokens = 150` by default. 150 tokens is a stable speed sample and finishes in roughly 10–20 seconds even on the slowest model tested. Direct command-line runs can remove the cap with `--max-tokens 0`; the MCP path always uses the cap.

```mermaid
flowchart TD
    A["Full 400-token test<br/>30–60 s on a 27B model"] --> B["LM Studio MCP<br/>tool-call timeout"]
    B --> C["MCP error -32001<br/>Tool looks broken"]
    D["Capped 150-token test<br/>~10–20 s"] --> E["RESULT block<br/>returned in time"]
    E --> F["Exact tok/s<br/>reported as-is"]
    C -.->|"fix in v1.1"| D
```

### v1.3 — three profiles instead of one recommendation

The first pre-flight returned a single "RECOMMENDED SETTINGS" block. That is one answer to a question with three honest answers: the setting that always loads, the setting that is fastest without risk, and the setting at the edge. v1.3 returns all three — A Safe, B Optimal, C Max — with the black-screen warning on C, so the choice is the user's, not a guess baked into the tool.

### v1.4 — separate visual sections (and what the model did to them)

v1.4 gave each profile its own section — 🟢 Safe / 🟡 Optimal / 🔴 Max headers, Markdown tables, emojis, a ⚠️ warning inside Max, and a final 🚫 "WHAT HAPPENS IF YOU GO ABOVE MAX" section. Live result: the model showed all three profiles, but **reformatted them** — it dropped the emojis, turned the tables into plain code, and dropped the final section. The content survived; the readability did not. v1.4 was superseded the same night.

### v1.5 — one pre-formatted block, copied verbatim

The model rewrites Markdown tables, so v1.5 stops giving it Markdown to rewrite. The profiles now ship as **one code-fenced block** with plain-text aligned columns, the emojis inside it, and zero Markdown table syntax — plus an instruction line telling the model to reproduce the block exactly as printed, character for character. The server description (v1.1.2) says the same thing: reproduce the whole block, do not reformat it into headers, tables, or lists, do not show only the recommended profile.

Live result, 2026-12-04 01:30 PST: the model reproduced the block verbatim — emojis, aligned columns, warning, 🚫 section, all three profiles. The block worked. But the model showed **only the block** and dropped everything the tool prints around it: the file and hardware header, the integrity check, the model details, the VRAM math, the KV table, and the final warnings. The profiles read right; the pre-flight check around them was gone.

Real text colour is not possible in LM Studio chat, so there is no coloured text to lose: the 🟢🟡🔴 emojis are the colour system, and they survive because they sit inside the block the model copies.

### v1.6 — the whole report is one block

v1.6 extends the block to the **entire report**. The header, integrity, model details, VRAM math, KV table, all three profiles, warnings, and footer ship as one code-fenced block, with an instruction line telling the model to reproduce the whole report exactly as printed, from the header to the footer, and not to show only the profiles. The KV table was converted from Markdown pipe syntax to plain-text aligned columns, so there are zero `|` characters anywhere in the report — nothing left for the model to rewrite. The server description (v1.1.3) says the same thing: reproduce the WHOLE block, do not show only the profiles.

Live result, 2026-12-04 01:42 PST: the model showed the full report, nothing dropped. See [Example output](#example-output).

---

## Rules that keep loads from crashing

These are not preferences. Each one cost a crash, a failed load, or a wasted download on the reference PC.

- **Pick a profile, don't invent settings.** A is the setting that always loads, B is the fastest without risk, C is the edge with the warning attached. If you change anything from a profile, change one setting at a time and re-measure.
- **Ask for all three profiles.** Asking for "the best settings" makes the model report only B. Ask for A Safe, B Optimal, and C Max in full, and it shows all three.
- **Keep "Offload KV Cache to GPU" OFF.** With it OFF, the KV cache lives in system RAM and VRAM holds model weights only — that is why a 120,700 context with F16 KV works at all on an 8 GB card. Turning it ON at that context crashed the whole system. At 120,700 context, F16 KV alone needs more than the card's 8 GB.
- **Check the context before loading a new model.** LM Studio carries the context setting over between models. A huge context left over from the last load fails the next model with "failed to allocate buffer for kv cache".
- **GPU offload is a manual split, not automatic overflow.** Setting offload to maximum tells the loader to put *all* layers on the GPU; if they do not fit, the load fails instead of spilling to RAM. A 7.27 GB IQ2 model at full offload initially failed with "unable to allocate CUDA0 buffer", then loaded cleanly at context 8,192 with Q4 KV. Pick the split *before* loading — that is what pre-flight calculates.
- **Model folders need the model-name subfolder.** The layout LM Studio sees is `models\<publisher>\<model-name>\<file>.gguf`. A GGUF placed directly in the publisher folder is invisible.
- **The mmproj file must sit next to the model GGUF**, in the same folder — not in a separate folder. One mmproj serves all variants of the same base model.
- **Never ask a model for its own tok/s.** It will invent one. Until `measure_speed` ships, use LM Studio's own stats line under the message, which shows the real tokens per second.
- **Do not use lmstudio-community models on LM Studio 0.4.30 (Build 1) Stable.** On the reference PC, every crashing model — Qwen3.5-9B, Gemma-4-E4B-it, Qwen3.8-27B — came from that publisher, while the same models from other publishers loaded fine, with file hashes verified intact. Use bartowski, Unsloth, ISTA-DASLab, HauhauCS, whitight, or another publisher instead.

### Quantisation speed, slowest to fastest

Smaller is faster, but lower quality. The big jump is not in this list — it is whether the model fits fully on the GPU.

```text
F32 → F16 → Q8_0 → Q5_1 → Q5_0 → Q4_K_M → Q4_0 → Q4_1 →
IQ4_NL → Q3_K_M → IQ3_XXS → Q2_K → IQ2_XXS
slowest ───────────────────────────────────────► fastest
```

---

## Troubleshooting

> **Start here if setup is not working.** The [Summary](#summary) at the top covers what this MCP does, what needs to be installed, and the setup. The short version: (1) both `.py` files together in LM Studio's own folder, (2) the `model-tools` entry in `mcp.json` with the path in forward slashes, (3) fully quit and relaunch LM Studio — and relaunch again after replacing `model-tools-mcp.py` itself. Most failures are one of those three. The table below covers each symptom with its exact fix.

| Symptom | Cause | Fix |
|---|---|---|
| Model shows only profile B (the recommended one) | The ask said "best settings", so the model picked B and reported only that | Ask for all three profiles in full: "Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: <path>". The server description also requires all three. |
| Model reformats the profiles — emojis gone, columns lost, hard to read | v1.4 gave the model Markdown tables to rewrite, and it rewrote them | Update `gguf-preflight.py` to v1.6, which returns the whole report as one pre-formatted block the model copies verbatim. Check the file on disk is v1.6 (29,536 bytes) — an older file still in place is the usual cause. |
| Model shows only the profiles, not the rest of the report | v1.5 shipped the profiles as one block, and the model copied the block but dropped the file check, integrity, model details, VRAM math, KV table, and warnings around it | Update `gguf-preflight.py` to v1.6, which puts the entire report in one block. Check the file on disk is v1.6 (29,536 bytes). |
| The check returns a single "RECOMMENDED SETTINGS" block, no A / B / C | An old `gguf-preflight.py` is still in `.lmstudio` | Replace it with v1.6 and re-run. Verify by size: v1.1 = 16,412 bytes, v1.2 = 21,745, v1.3 = 27,044, v1.4 = 28,529, v1.5 = 29,076, **v1.6 = 29,536**. No LM Studio restart is needed for the script — the server reads it fresh on each call. |
| Model says the file was not found, but the path looks right | The `\.` in `.lmstudio` lost its backslash when the path was pasted into chat, so it arrived as `C:\Users\Arin-Mn.lmstudio\...` | Give the model the path with **forward slashes**: `C:/Users/Arin-Mn/.lmstudio/models/...` |
| Model says the tool is not found, or the call errors "not found" | `gguf-preflight.py` is missing from the server's folder | Put both `.py` files together (on the reference PC: `C:\Users\Arin-Mn\.lmstudio\`). No LM Studio restart is needed for a replaced script — the server reads it fresh on each call. |
| `measure_speed` tool not found / model says it does not exist | This release is pre-flight only — `measure_speed` and `tok-speed.py` are not included | Nothing to fix. `measure_speed` is in testing and will be added in a later release once verified in a live chat. Use `gguf_preflight` for the load check and LM Studio's own stats line for speed until then. |
| MCP error -32001 (tool call timed out) | The measured generation ran longer than LM Studio's MCP timeout | Applies once `measure_speed` ships: update `tok-speed.py` to v1.1, which caps the generation at 150 tokens. Check the file in place is the capped version. |
| `mcp.json` will not parse — "bad escaped character" | A backslash path left `\.` in the JSON | Rewrite the model-tools path with forward slashes: `C:/Users/Arin-Mn/.lmstudio/model-tools-mcp.py` |
| LM Studio cannot start the server, but PowerShell runs Python fine | Bare `python` is not visible in LM Studio's environment | Use the full Python path as the `command` in `mcp.json`, the same pattern as a full-path `uvx.exe` entry. |
| `measure_speed`: "cannot reach LM Studio" | Applies once `measure_speed` ships. LM Studio is closed, or its local server is not running | Open LM Studio and start the local server (Developer tab → Start Server). |
| `measure_speed`: "no model is loaded" | Applies once `measure_speed` ships. The server is up, but nothing is loaded | Load a model first, then ask again. Pre-flight is the tool that works with nothing loaded. |
| `gguf_preflight`: Integrity FAIL | The file is not a GGUF, is truncated, or is corrupt | Do not load it. Re-download it, ideally from a different publisher, and check the new file before loading. |
| Load fails: "unable to allocate CUDA0 buffer" | Offload set higher than VRAM allows at that context / KV type | Lower the offload, or shrink the context and KV type to the pre-flight recommendation, with KV offload OFF. |
| Load fails: "failed to allocate buffer for kv cache" | Context carried over from the previous model is too large for this one | Check and set the context before loading — use the pre-flight figure. |

---

## Fix history

| Date | What happened | Result |
|---|---|---|
| 2026-12-03 | MCP server built — pure stdlib, stdio, two tools. Tested end-to-end over stdio: initialise, `tools/list`, both tools. | Server v1.0 working |
| 2026-12-03 | Model guessed its speed instead of reading the tool output | **v1.1.0:** `measure_speed` returns the RESULT block only, with "report exactly" in both tool descriptions |
| 2026-12-03 evening | Tool "broken": the model could not find it, and every call errored | Root cause: `gguf-preflight.py` and `tok-speed.py` were missing from `.lmstudio` (only `model-tools-mcp.py`, 9,135 bytes = v1.1.0, was present) and from the old tools folder. Both scripts re-delivered and verified in place: `gguf-preflight.py` 16,412 bytes, `model-tools-mcp.py` 9,135 bytes, `tok-speed.py` 6,169 bytes (v1.0 file, as delivered that night) |
| 2026-12-03 23:42 | Tool found and called, but the call timed out (-32001) with a model already loaded | Root cause: the ~400-token measurement outlasted the MCP timeout. **tok-speed v1.1:** 150-token cap, verified against a mock LM Studio server (request carries `max_tokens=150`, RESULT prints, exit 0) |
| 2026-12-03 | All three files moved to their permanent home | Directly in `C:\Users\Arin-Mn\.lmstudio\`, out of `C:\AI-Workspace\Tools\`, with the `mcp.json` entry rewritten in forward slashes |
| 2026-12-04 | LM Studio "Rehydrated" error after a PC crash — a separate incident, recorded here so it is not blamed on this tool | 12 NUL-corrupted JSON files were renamed (not deleted) and LM Studio rebuilt them: one test conversation (`1796370662161.conversation.json`, 3,059 bytes, 100% NUL) plus 11 files in `.lmstudio\.internal\`. This tool writes nothing to disk — it only talks to LM Studio over the local API — so it cannot corrupt those files; the crash did. |
| 2026-12-04 | Pre-flight used hardcoded RTX 3070 8 GB / 32 GB numbers — wrong on any other machine | **gguf-preflight v1.2:** detects GPU VRAM via `nvidia-smi` and system RAM via `ctypes` `GlobalMemoryStatusEx` (Windows) / `/proc/meminfo` (Linux), with `--vram-mb` / `--ram-mb` overrides and a printed fallback (8,192 / 32,768). Confirmed live on the reference PC: VRAM 8,192 MB detected via nvidia-smi, System RAM 32,705 MB detected via GlobalMemoryStatusEx. |
| 2026-12-04 | One "RECOMMENDED SETTINGS" block hid the trade-off | **gguf-preflight v1.3:** every check returns three profiles — A Safe, B Optimal (recommended), C Max — with an explicit black-screen warning on C. Live test: the model condensed the output and reported only B when asked for "the best settings". Fix: ask for all three in full. |
| 2026-12-04 | v1.3 profiles were plain text; the model could collapse them | **gguf-preflight v1.4 + MCP server v1.1.1:** separate 🟢 / 🟡 / 🔴 sections, Markdown tables, emojis, a ⚠️ warning inside Max, and a final 🚫 "WHAT HAPPENS IF YOU GO ABOVE MAX" section. Live result: the model showed all three but reformatted them — dropped the emojis, turned tables into plain code, dropped the final section. Superseded the same night by v1.5. |
| 2026-12-04 | v1.4's Markdown tables were rewritten by the model | **gguf-preflight v1.5 + MCP server v1.1.2:** the profiles ship as ONE pre-formatted code block (aligned columns, emojis inside, zero Markdown table syntax) with a "reproduce exactly" instruction, and the server description requires the whole block verbatim. A row-variable shadowing bug (`TypeError: 'str' object is not callable`) was found and fixed during v1.5 testing. Live chat test **passed 2026-12-04 01:30 PST** — the model reproduced the block verbatim — but it showed only the block and dropped the rest of the report. |
| 2026-12-04 | v1.5's block was copied verbatim, but the model dropped everything around it | **gguf-preflight v1.6 + MCP server v1.1.3:** the ENTIRE report (header, integrity, model details, VRAM math, KV table as aligned columns with zero `|` characters, profiles, warnings, footer) ships as ONE pre-formatted block, with a "show the entire report" instruction and a server description that says "Do NOT show only the profiles." Live chat test **passed 2026-12-04 01:42 PST** — the model showed the full report, nothing dropped. |
| 2026-12-04 | GitHub release is pre-flight only | **MCP server v1.2.0:** registers `gguf_preflight` only. `measure_speed` and `tok-speed.py` are held back — a live-chat test could not reach the LM Studio local API, so the measurement was never confirmed end to end. They will be added in a later release once verified in a live chat. |

A diagnostic lesson from that last incident, worth keeping with this project: a recursive `**/*.json` glob in Python never descends into hidden folders such as `.internal`, so a scan written that way reports "clean" while the corruption sits exactly where it cannot see. Name the `.internal` paths explicitly, and flag empty files as well as NUL-filled ones — an empty file breaks JSON parsing too.

---

## Posting this to GitHub

This file is the repository README. Drop it in as `README.md` at the root of a new repo, alongside the two scripts:

```text
pre-flight-ai-model-check/
├── README.md               ← this file
├── model-tools-mcp.py      ← MCP server v1.2.0 (pre-flight only)
└── gguf-preflight.py       ← pre-flight check v1.6 (hardware-detecting, three profiles)
```

Checklist before pushing:

1. Copy the two `.py` files in unchanged — they are the verified versions, byte for byte.
2. Rename this file to `README.md` in the repo if it arrives under another name. GitHub renders the Mermaid diagrams, tables, and callouts in this file natively.
3. **Publish only the `model-tools` entry from `mcp.json`.** A full working `mcp.json` contains other servers and, in at least one case on the reference PC, an authorisation token in a header. Never commit a full `mcp.json`, a token, or any other credential.
4. Replace the example user path (`Arin-Mn`) in the install section with your own Windows user folder if you are not Arin — or keep it as the worked example and add your own path alongside.
5. Re-run the pre-flight tool once from the repo copies before announcing the repo: one pre-flight on any `.gguf` you have. If it returns the full report, the repo copy is good. (`measure_speed` is not in this release, so there is no speed test to re-run yet.)

Suggested repo description:

```text
LM Studio MCP tool: check a GGUF before loading it (integrity + three load profiles — Safe / Optimal / Max — on your detected GPU and RAM). Pure Python stdlib, no installs.
```

Suggested topics: `lm-studio`, `mcp`, `model-context-protocol`, `gguf`, `llama-cpp`, `local-llm`, `rtx-3070`

---

## Limitations

- **Tested on one hardware profile.** Pre-flight detects your GPU VRAM and system RAM (v1.2+), so the numbers are calculated for your machine — but the only hardware verified end to end is the reference PC (RTX 3070 8 GB, 32 GB RAM). The CUDA (400 MB) and compute (500 MB) reserves are fixed constants; on a very different card they may not be the right reserves.
- **Windows + LM Studio first.** Paths, `mcp.json` behaviour, and the timeout figures come from a Windows LM Studio setup. The scripts themselves are plain stdlib Python and use OS-agnostic path handling where the original code does, but that combination is what was verified.
- **The profiles are a safe floor and a ceiling, not a tuning service.** A is calculated to guarantee a load; C is the edge, with the warning attached. Proven hand-tuned configurations on the reference PC have run between them (for example offload 30 on the 27B Q4_K_M, which sits between A and B for that model). If a profile works and you want to push, change one setting at a time and re-measure.
- **Speed depends on the whole configuration.** Context, KV type, offload, MTP, reasoning level, and the system prompt all move the number. Record the settings with every measurement, or the number cannot be compared later.
- **No licence file is included with the original scripts.** Their headers carry no licence statement. Add one to the GitHub repo before inviting reuse, and choose it deliberately rather than assuming one applies.

---

*Built 2026-12-03 for a single RTX 3070 workstation running LM Studio, after one too many blind loads and invented speed numbers. Now at pre-flight v1.6 / MCP server v1.2.0 (pre-flight only): it detects your GPU and RAM and gives you three load profiles to choose from. Check first, load once.*
