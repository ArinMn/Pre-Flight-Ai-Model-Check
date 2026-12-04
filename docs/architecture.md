# 🏗️ Architecture

[← Back to README](../README.md)

How the pre-flight tool works: the architecture, the algorithm, hardware detection, and the rules that keep loads from crashing.

---

## Architecture

```mermaid
flowchart TD
    classDef you fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1,font-size:16px,font-weight:bold
    classDef model fill:#fff3e0,stroke:#ef6c00,stroke-width:2px,color:#e65100,font-size:16px,font-weight:bold
    classDef server fill:#ede7f6,stroke:#6a1b9a,stroke-width:2px,color:#4a148c,font-size:16px,font-weight:bold
    classDef script fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20,font-size:16px,font-weight:bold
    classDef file fill:#fce4ec,stroke:#c62828,stroke-width:2px,color:#880e4f,font-size:16px,font-weight:bold

    U(("👤 You<br/>In Your<br/>MCP Host")):::you --> M(("🧠 Model Loaded<br/>In Your<br/>Host")):::model
    M -->|"tools/call<br/>stdio JSON-RPC"| S(("model-tools-mcp.py<br/>MCP Server v1.2.0")):::server
    S -->|"Subprocess"| P(("gguf-preflight.py<br/>v1.6")):::script
    P -->|"Reads File Directly"| G(("📦 model.gguf")):::file
```

The server speaks MCP over **stdio** (newline-delimited JSON-RPC, protocol `2024-11-05`) — exactly what any MCP host expects from an MCP entry. It is pure Python standard library: no packages to install, no API keys, no network calls of its own. It only starts the one script it wraps (`gguf-preflight.py`), in the same folder as itself.

### The tool

The server exposes **one** tool:

| Tool | Call it when | Input | It returns |
|---|---|---|---|
| `gguf_preflight` | Before loading any model, or when asked "will this load / fit / crash?" | `model_path` — full path to a `.gguf` file (required) | The FULL pre-flight report — integrity verdict, model facts, VRAM math, KV-vs-context table, THREE load profiles (A Safe, B Optimal, C Max), warnings — as one pre-formatted block |

The tool description in the server tells the calling model the same thing, in plain terms: **report the tool output as-is — do not estimate, calculate, round, or second-guess it.** For `gguf_preflight` that means reproducing the WHOLE report exactly as printed, character for character, from the header to the footer — emojis, columns, and separators included — and showing the entire report, not only the profiles. That instruction is part of the design, not decoration. See [Fix history](fix-history.md).

---

## The pre-flight algorithm

```mermaid
flowchart TD
    classDef start fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1,font-size:16px,font-weight:bold
    classDef check fill:#fff8e1,stroke:#f9a825,stroke-width:2px,color:#f57f17,font-size:16px,font-weight:bold
    classDef ok fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20,font-size:16px,font-weight:bold
    classDef fail fill:#ffebee,stroke:#c62828,stroke-width:2px,color:#b71c1c,font-size:16px,font-weight:bold
    classDef profile fill:#ede7f6,stroke:#6a1b9a,stroke-width:2px,color:#4a148c,font-size:16px,font-weight:bold
    classDef warn fill:#fce4ec,stroke:#c62828,stroke-width:2px,color:#880e4f,font-size:16px,font-weight:bold

    A(("📂 Read the<br/>.gguf File<br/>Header · Metadata ·<br/>Tensor Table")):::start --> B(("Magic Bytes<br/>= GGUF?<br/>Version +<br/>Tensors Parse?")):::check
    B -- No --> F(("❌ Integrity Fail<br/>Do Not Load —<br/>Re-Download")):::fail
    B -- Yes --> C(("🔍 Detect<br/>Hardware<br/>VRAM via<br/>nvidia-smi<br/>RAM via OS ·<br/>CPU Threads")):::check
    C --> D(("🧮 Compute<br/>the Budget<br/>VRAM − 400 MB<br/>CUDA − 500 MB<br/>Compute<br/>= Weights Budget<br/>KV Budget<br/>from System RAM")):::ok
    D --> E(("📊 Emit<br/>Three Profiles")):::profile
    E --> A1(("🟢 A: Safe<br/>75% of Max<br/>Offload ·<br/>ctx 8192 ·<br/>Q8_0 KV<br/>Guaranteed<br/>to Load")):::ok
    E --> B1(("🟡 B: Optimal<br/>(Recommended)<br/>Max Offload ·<br/>Largest ctx ·<br/>Best KV")):::ok
    E --> C1(("🔴 C: Max<br/>Full Offload<br/>Largest ctx<br/>Most Aggressive KV")):::warn
    C1 --> W(("⚠️ Above C =<br/>Black Screen ·<br/>Freeze · Load Failure<br/>Stay at or Below C —<br/>No Safe Setting<br/>Above It")):::warn
```

### Pre-flight sequence

```mermaid
sequenceDiagram
    participant You
    participant Model as Model in your host
    participant MCP as model-tools MCP
    participant File as .gguf file
    You->>Model: Check this model file before I load it: C:\...\model.gguf
    Model->>MCP: gguf_preflight(model_path)
    MCP->>File: Parse header, metadata, tensor table
    File-->>MCP: Architecture, layers, quant, native context
    MCP-->>Model: Integrity + three load profiles (A / B / C)
    Model-->>You: Reports all three profiles as-is
    Note over You,File: The model being checked stays on disk — a working model must be loaded to power the agent
```

---

## Hardware detection

The pre-flight math is **not** tied to one machine any more. Since v1.2 it detects the hardware it runs on:

| What | How it is found |
|---|---|
| GPU VRAM | `nvidia-smi` — total memory of the first GPU |
| System RAM | `ctypes` `GlobalMemoryStatusEx` on Windows; `MemTotal` from `/proc/meminfo` on Linux |
| CPU threads | Physical cores, detected automatically (logical cores ÷ 2 on a hyper-threaded machine, capped sensibly) |
| Overrides | `--vram-mb N` and `--ram-mb N` on the command line, for testing or for a machine where detection cannot run |

If detection fails (no `nvidia-smi`, no readable memory info), the tool falls back to 8,192 MB VRAM / 32,768 MB RAM and **prints the fallback and why** in the header, so a wrong number is never silent. The output header always shows the values in use and where they came from.

**Confirmed live:** on the reference PC (RTX 3070, 32 GB RAM) the detection returned `VRAM: 8,192 MB (detected via nvidia-smi)` and `System RAM: 32,705 MB (detected via GlobalMemoryStatusEx)` — the RAM figure is the usable total, slightly below the installed 32,768 MB.

### How the VRAM budget is split

For the detected VRAM (the CUDA and compute reserves are fixed; the rest scales with your card):

```text
  GPU VRAM                                       (detected)
  − CUDA context + driver reserve                    400 MB
  − Compute reserve (activations / scratch)          500 MB
  ─────────────────────────────────────────────────────────
  = Available for model weights              VRAM − 900 MB
```

On the reference RTX 3070 that is 8,192 − 900 = **7,292 MB** for weights.

Recommendations are maximized in a fixed order:

1. **GPU offload** — as many layers on the GPU as fit
2. **Context length** — the largest that fits, with the KV cache sized against system RAM
3. **KV quality** — the best cache type that fits at that context (F16 first, then Q8_0, Q4_0, Q4_1, IQ4_NL)
4. **CPU threads** — physical cores

---

## Load profiles (A / B / C)

Since v1.3, every pre-flight check returns **three** load profiles instead of one recommendation, so you pick the trade-off you want instead of guessing it:

| Profile | What it is | When to use it |
|---|---|---|
| 🟢 **A: Safe** | 75% of the max offload layers, context 8,192, Q8_0 KV, KV offload OFF. Real headroom built in. | First load of a model you have never run, or any time you just want it to work. |
| 🟡 **B: Optimal (recommended)** | The max offload that fits, the largest context, the best KV type that fits at that context. The old best setting. | The default. The best balance without risking a crash. |
| 🔴 **C: Max** | Full offload if the model fits, the largest context, the most aggressive KV type that fits. | Only when you want the longest context and accept being at the edge. |

**C carries an explicit warning.** It names, in plain language, why going higher crashes the machine: (1) VRAM exhaustion — more offload layers than fit fails with `"unable to allocate CUDA0 buffer"` and the model does not load; (2) KV cache in VRAM — turning "Offload KV Cache to GPU" ON at a large context moves the KV cache into VRAM, and when model + KV exceed VRAM the whole PC black-screens, freezes, and needs a forced restart (the proven pattern: context 120,700 + F16 KV + KV offload ON already crashed the reference machine); (3) context past the limit — the KV cache grows bigger than RAM can hold, so the load fails or the system freezes. If C ends up with the same numbers as B, the tool says so: the hardware is already at its limit, and there is no higher setting.

A final section, 🚫 **WHAT HAPPENS IF YOU GO ABOVE MAX**, lists the three failures again — black screen, system freeze, model fails to load — and ends with: *stay at or below the C: MAX numbers; there is no safe setting above them.*

---

## Rules that keep loads from crashing

These are not preferences. Each one cost a crash, a failed load, or a wasted download on the reference PC.

- **Pick a profile, don't invent settings.** A is the setting that always loads, B is the fastest without risk, C is the edge with the warning attached. If you change anything from a profile, change one setting at a time and re-check.
- **Ask for all three profiles.** Asking for "the best settings" makes the model report only B. Ask for A Safe, B Optimal, and C Max in full, and it shows all three.
- **Keep "Offload KV Cache to GPU" OFF.** With it OFF, the KV cache lives in system RAM and VRAM holds model weights only — that is why a 120,700 context with F16 KV works at all on an 8 GB card. Turning it ON at that context crashed the whole system. At 120,700 context, F16 KV alone needs more than the card's 8 GB.
- **Check the context before loading a new model.** LM Studio carries the context setting over between models. A huge context left over from the last load fails the next model with "failed to allocate buffer for kv cache".
- **GPU offload is a manual split, not automatic overflow.** Setting offload to maximum tells the loader to put *all* layers on the GPU; if they do not fit, the load fails instead of spilling to RAM. A 7.27 GB IQ2 model at full offload initially failed with "unable to allocate CUDA0 buffer", then loaded cleanly at context 8,192 with Q4 KV. Pick the split *before* loading — that is what pre-flight calculates.
- **Model folders need the model-name subfolder.** The layout LM Studio sees is `models\<publisher>\<model-name>\<file>.gguf`. A GGUF placed directly in the publisher folder is invisible.
- **The mmproj file must sit next to the model GGUF**, in the same folder — not in a separate folder. One mmproj serves all variants of the same base model.
- **Do not use lmstudio-community models on LM Studio 0.4.30 (Build 1) Stable.** On the reference PC, every crashing model — Qwen3.5-9B, Gemma-4-E4B-it, Qwen3.8-27B — came from that publisher, while the same models from other publishers loaded fine, with file hashes verified intact. Use bartowski, Unsloth, ISTA-DASLab, HauhauCS, whitight, or another publisher instead.

### Quantization speed, slowest to fastest

Smaller is faster, but lower quality. The big jump is not in this list — it is whether the model fits fully on the GPU.

```text
F32 → F16 → Q8_0 → Q5_1 → Q5_0 → Q4_K_M → Q4_0 → Q4_1 →
IQ4_NL → Q3_K_M → IQ3_XXS → Q2_K → IQ2_XXS
slowest ───────────────────────────────────────► fastest
```

---

[← Back to README](../README.md)
