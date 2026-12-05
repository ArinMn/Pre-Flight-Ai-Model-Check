# 📋 Example output

[← Back to README](../README.md)

The full pre-flight report for TwIL-8B on the reference PC (RTX 3070 8 GB, 32 GB RAM), 2026-12-04 — hardware detection confirmed on this run (`VRAM: 8,192 MB (detected via nvidia-smi)`, `System RAM: 32,705 MB (detected via GlobalMemoryStatusEx)`). The v1.6 live chat test passed: the model showed this full report, nothing dropped.

Since v1.6, the tool prints the **entire report as one pre-formatted block** (inside a code fence) — header, integrity, model details, VRAM math, KV table, all three profiles, and warnings — plus an instruction line telling the calling model to reproduce the whole report exactly as printed. The block is the answer — the model copies it, it does not rewrite it. See [Fix history](fix-history.md) for why it is shaped this way.

**On this page:**

- [Profile C confirmed live](#profile-c-confirmed-live)
---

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

## Profile C confirmed live

The max settings above were loaded live on 2026-12-04 ~15:56 PST and did NOT crash — TwIL-8B at 40 of 40 offload, context 131,072, Q8_0 KV, KV offload OFF, 8 CPU threads, Flash Attention ON, MTP 3, Keep loaded ON, mmap ON. Measured **20.45 tok/s** (150 completion tokens, 832 prompt tokens, 7.33 s total, 2.58 s to first token) — up from 16.02 tok/s (+27.7%), the fastest TwIL-8B run yet. Full config and run history: [measured-results.md](measured-results.md).

---

If **Integrity says FAIL, do not load the model.** The failure gives the reason — not a GGUF, truncated, or corrupt — and that is the answer.

> **Note:** The file above is named `TwIL-8B-Q4_K_M-balanced.gguf`, but its metadata reads **Q5_K_S** — most likely a mixed "balanced" quantization, where the name reflects the dominant type. The profiles are calculated from the file's real size and layer count, so they are correct either way; the name is only a label.

---

---

[← Back to README](../README.md) · [Next: Measured results →](measured-results.md)
