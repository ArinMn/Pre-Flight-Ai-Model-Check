# 📊 Measured results

[← Back to README](../README.md)

Live pre-flight profiles from the reference PC — RTX 3070 8 GB, 32 GB RAM. These are the tool's own outputs, not estimates.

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

[← Back to README](../README.md)
