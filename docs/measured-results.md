# 📊 Measured results

[← Back to README](../README.md)

Live pre-flight profiles from the reference PC — RTX 3070 8 GB, 32 GB RAM. These are the tool's own outputs, not estimates.

**On this page:**

- [Pre-flight profiles, live (TwIL-8B, 2026-12-04)](#pre-flight-profiles-live-twil-8b-2026-12-04)
- [Profile C confirmed max-stable — live load, 2026-12-04 ~15:56 PST](#profile-c-confirmed-max-stable--live-load-2026-12-04-1556-pst)
- [gguf_preflight verified in Bionic 1.2.4 build 8 (2026-12-04)](#ggufpreflight-verified-in-bionic-124-build-8-2026-12-04)
  - [Bionic setup](#bionic-setup)
  - [First try failed, then fixed](#first-try-failed-then-fixed)
- [The model](#the-model)
- [Hardware the numbers were measured on](#hardware-the-numbers-were-measured-on)
---

## Pre-flight profiles, live (TwIL-8B, 2026-12-04)

The same run that produced the [full example output](example-output.md) returned these profiles — hardware detection confirmed on the run:

| Profile | Offload | Context | K / V cache |
|---|---|---|---|
| 🟢 A: Safe | 30 of 40 | 8,192 | Q8_0 |
| 🟡 B: Optimal (recommended) | 40 of 40 (whole model on GPU) | 131,072 | F16 |
| 🔴 C: Max | 40 of 40 (whole model on GPU) | 131,072 | IQ4_NL |

All three with KV offload OFF and 8 CPU threads.

🔴 **Profile C confirmed max-stable live** — 2026-12-04 ~15:56 PST, TwIL-8B loaded with the max settings and did not crash. See the confirmed config below.

The v1.5 live chat test passed 2026-12-04 01:30 PST — the model reproduced the pre-formatted profiles block verbatim in LM Studio chat (emojis, aligned columns, warning, 🚫 section). The v1.6 live chat test passed the same night at 01:42 PST — the model showed the full report, nothing dropped.

---

## Profile C confirmed max-stable — live load, 2026-12-04 ~15:56 PST

TwIL-8B loaded with the max settings from Profile C and did NOT crash — the fastest run yet. Exact config:

| Setting | Value |
|---|---|
| GPU offload layers | 40 of 40 (whole model on GPU) |
| Context length | 131,072 |
| K cache type | Q8_0 |
| V cache type | Q8_0 |
| Offload KV Cache to GPU | OFF |
| CPU threads | 8 |
| Flash Attention | ON |
| MTP (speculative decoding) | 3 |
| Keep model loaded | ON |
| mmap | ON |

Measured with `measure_speed`, standard 300-word prompt ("write me a 300 world long paragraph about AI impact in future!"):

| | |
|---|---|
| Tokens per second | **20.45 tok/s** |
| Completion tokens | 150 |
| Prompt tokens | 832 |
| Total time | 7.33 s |
| Time to 1st token | 2.58 s |
| Previous run | 16.02 tok/s (9.36 s total, 2.23 s to 1st token) |
| Change | **+4.43 tok/s (+27.7%) — Faster** |

Run history (TwIL-8B): 17.74 → 18.15 → 16.06 → 16.02 → **20.45 tok/s**.

**Why the max context is safe: Offload KV Cache to GPU OFF is what makes it work.** With KV offload OFF, the KV cache lives in system RAM and VRAM holds model weights only, so the full 40/40 offload plus the max 131,072 context fits without crashing. (Earlier: KV offload ON at context 120,700 with F16 KV crashed the whole system.)

Note: the live test ran Q8_0 KV — higher quality than the IQ4_NL in Profile C, and still within the RAM budget for the KV cache (~10,240 MB at 131,072 context). The profile numbers themselves are unchanged.

---

## gguf_preflight verified in Bionic 1.2.4 build 8 (2026-12-04)

`gguf_preflight` is now confirmed live in Bionic too — not just LM Studio. After a full quit and relaunch of Bionic 1.2.4 build 8, the model called the tool on the same TwIL-8B file and reproduced the **entire** pre-flight report exactly as printed — header, integrity (GGUF v3, 363 tensors), model details, VRAM math, KV cache table, all three profiles, the black-screen warnings, and the footer. Nothing dropped. Same numbers as the LM Studio run (VRAM 8,192 MB, RAM 32,705 MB, Q5_K_S, 40 layers).

### Bionic setup

Bionic's MCP config is `ng-mcp.json` (in `.lmstudio\apps\bionic\.internal\`). It uses a `servers` **array** of objects — a different format from LM Studio's `mcp.json` object. The model-tools entry:

```json
{
  "name": "model-tools",
  "description": "Check a GGUF before loading it and measure real tok/s — pre-flight load profiles and speed measurement for the local model.",
  "enabled": true,
  "connection": {
    "type": "stdio",
    "command": "C:\\Python315\\python.exe",
    "args": ["C:/Users/Arin-Mn/.lmstudio/model-tools-mcp.py"],
    "env": {
      "MODEL_TOOLS_SERVER": "http://localhost:1235"
    }
  },
  "id": "<generate a new UUID>"
}
```

Notes:

- **Use the full Python path as the command** (`C:\Python315\python.exe` on the reference PC) — the same pattern Bionic's other servers use. Bare `python` may not be visible in Bionic's environment.
- **The server path in args uses forward slashes** — `C:/Users/Arin-Mn/.lmstudio/model-tools-mcp.py`.
- **The `id` must be a unique UUID** — generate one (PowerShell: `[guid]::NewGuid()`; Python: `uuid.uuid4()`). Do not copy the id from another install.
- **Bionic only reads `ng-mcp.json` at startup.** After adding the entry, fully quit Bionic (close the window **and** check Task Manager for a running Bionic process) and relaunch it.
- The `env` entry sets the API server to Bionic's `localhost:1235`. It is only used by the companion `measure_speed` tool — `gguf_preflight` needs no API, so it works in Bionic as-is and the pre-flight-only server ignores the `env` value. (The companion `measure_speed` tool needs the API URL set to Bionic's `localhost:1235`; see the [token-per-second repo](https://github.com/ArinMn/token-per-second-model-speed).)

### First try failed, then fixed

The first Bionic test returned **"No MCP server named 'model-tools'"** and the model went into a retry loop — because Bionic had not reloaded `ng-mcp.json` (the file was replaced while Bionic was still running). Fixed by a full quit + relaunch; the retest then worked. If you see that error, stop the looping chat (start a fresh one), fully quit Bionic, relaunch, and check the server is listed and enabled in Bionic's MCP settings before retrying.

---

## The model

TwIL-8B (webAI-Official), the file the profiles above were calculated for:

| | |
|---|---|
| File | `TwIL-8B-Q4_K_M-balanced.gguf` — 4.98 GB |
| Model | Granite8B L2Sv2 S30, architecture `granite` |
| Quantization (as read) | Q5_K_S (the filename says Q4_K_M — most likely a mixed "balanced" quant) |
| Layers / hidden / heads | 40 layers, hidden 4096, 32 attention heads (8 KV heads) |
| FFN / vocab / context | FFN 12800, vocab 100352, native context 131,072 |
| Tensors / metadata | 363 tensors, 37 metadata entries |
| Est. parameters | ~7.7B |

The profiles are calculated from the file's real size and layer count, so they are correct either way; the filename is only a label.

---

## Hardware the numbers were measured on

| | |
|---|---|
| GPU | Gigabyte AORUS RTX 3070 MASTER 8G — 8,192 MB VRAM (detected via `nvidia-smi`) |
| System RAM | 32 GB — 32,705 MB usable (detected via `GlobalMemoryStatusEx`) |
| CPU | Intel Core i9-9900K, 8 cores / 16 threads — 8 CPU threads used |
| App | LM Studio 0.4.30 (Build 1) Stable |

---

---

[← Back to README](../README.md) · [Next: Troubleshooting →](troubleshooting.md)
