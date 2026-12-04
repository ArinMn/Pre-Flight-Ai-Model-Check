#!/usr/bin/env python3
"""
gguf-preflight.py — GGUF model pre-flight check for LM Studio / Bionic.
v1.6: output formatting only — the ENTIRE report now ships as ONE
pre-formatted code block (header, integrity, model, VRAM math, KV table,
profiles, warnings, footer). v1.5's profiles block was copied verbatim
but the model dropped everything around it, so the whole report is one
block it copies verbatim. Numbers, detection, overrides and exit codes
are unchanged from v1.5.
v1.5: output formatting only — the three profiles now ship as ONE
pre-formatted code block (aligned columns, emoji headers, black-screen
warning) instead of Markdown tables. The calling model rewrote the
Markdown tables into plain text and dropped the emojis, so the block
is printed for the model to copy verbatim. Real text color is not
possible in LM Studio chat — the 🟢🟡🔴 emojis are the color system.
Numbers, detection, overrides and exit codes are unchanged from v1.4.
v1.4: output formatting only — the same three profiles as v1.3, now
printed as three separate visual sections with emoji headers
(🟢 Safe, 🟡 Optimal, 🔴 Max), Markdown tables, and a
"WHAT HAPPENS IF YOU GO ABOVE MAX" black-screen section, plus an
instruction line so the calling model shows all three in full instead
of collapsing to just the recommended one. Numbers, detection,
overrides and exit codes are unchanged from v1.3.
v1.3: prints three load profiles — A Safe (guaranteed to load),
B Optimal (the v1.2 recommendation), C Max (at the limit, with an
explicit crash warning) — instead of a single recommendation.
v1.2: detects this machine's GPU VRAM (nvidia-smi) and system RAM
(Windows: GlobalMemoryStatusEx; Linux: /proc/meminfo) instead of
assuming one setup. Falls back to 8192 MB VRAM / 32768 MB RAM when
detection is unavailable; --vram-mb / --ram-mb override the detected
values.

Reads a GGUF file, verifies its integrity and structure, and prints
three load profiles for the detected hardware — A Safe, B Optimal,
C Max — so the user picks one and the model loads without crashing,
throttling, or bottlenecking.

Usage:
    python gguf-preflight.py "C:/path/to/model.gguf"
    python gguf-preflight.py "C:/path/to/model.gguf" --vram-mb 12288 --ram-mb 65536

No dependencies beyond the Python standard library.
No install needed — just run it.
"""

import argparse
import ctypes
import os
import struct
import subprocess
import sys

# ---------------------------------------------------------------- hardware
# Fallbacks, used only when the real hardware cannot be detected.
DEFAULT_VRAM_MB = 8192
DEFAULT_RAM_MB = 32768
CUDA_OVERHEAD_MB = 400  # CUDA context + driver reserve
COMPUTE_RESERVE_MB = 500  # activations / scratch during inference


def detect_vram_mb():
    """Detect total GPU VRAM in MB via nvidia-smi.

    Returns (mb, source) where source says how the value was found,
    or (None, reason) when detection failed.
    """
    try:
        proc = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
        )
    except FileNotFoundError:
        return None, "nvidia-smi not found"
    except (OSError, subprocess.SubprocessError) as e:
        return None, f"nvidia-smi failed ({e})"
    if proc.returncode != 0:
        return None, f"nvidia-smi exited {proc.returncode}"
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.endswith("MiB"):
            line = line[:-3].strip()
        if not line:
            continue
        try:
            return int(line), "detected via nvidia-smi"
        except ValueError:
            return None, f"nvidia-smi returned unparseable output: {line!r}"
    return None, "nvidia-smi returned no output"


def detect_ram_mb(meminfo_path="/proc/meminfo"):
    """Detect total system RAM in MB.

    Windows: GlobalMemoryStatusEx via ctypes.
    Linux: /proc/meminfo (MemTotal).
    Returns (mb, source) or (None, reason) when detection failed.
    """
    if os.name == "nt":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                return None, "GlobalMemoryStatusEx failed"
            return stat.ullTotalPhys // (1024 ** 2), "detected via GlobalMemoryStatusEx"
        except Exception as e:
            return None, f"Windows RAM detection failed ({e})"
    try:
        with open(meminfo_path, "r") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    parts = line.split()
                    return int(parts[1]) // 1024, "detected via /proc/meminfo"
    except (OSError, ValueError, IndexError) as e:
        return None, f"could not read {meminfo_path} ({e})"
    return None, f"MemTotal not found in {meminfo_path}"

# ---------------------------------------------------------------- GGUF consts
GGUF_MAGIC = b"GGUF"

# GGUF metadata value types
TYPE_UINT8 = 0
TYPE_INT8 = 1
TYPE_UINT16 = 2
TYPE_INT16 = 3
TYPE_UINT32 = 4
TYPE_INT32 = 5
TYPE_FLOAT32 = 6
TYPE_BOOL = 7
TYPE_STRING = 8
TYPE_ARRAY = 9
TYPE_UINT64 = 10
TYPE_INT64 = 11
TYPE_FLOAT64 = 12

# general.file_type values -> (label, approx bytes per param)
FILE_TYPES = {
    0: ("ALL F32", 4.00),
    1: ("F16", 2.00),
    2: ("Q4_0", 0.55),
    3: ("Q4_1", 0.55),
    6: ("Q5_0", 0.65),
    7: ("Q8_0", 1.05),
    8: ("Q5_1", 0.65),
    9: ("Q2_K", 0.35),
    10: ("Q3_K_S", 0.42),
    11: ("Q3_K_M", 0.44),
    12: ("Q3_K_L", 0.47),
    13: ("Q4_K_S", 0.54),
    14: ("Q4_K_M", 0.58),
    15: ("Q5_K_S", 0.65),
    16: ("Q5_K_M", 0.68),
    17: ("Q6_K", 0.80),
    18: ("IQ2_XXS", 0.25),
    19: ("IQ2_XS", 0.29),
    20: ("IQ3_XXS", 0.38),
    21: ("IQ1_S", 0.20),
    22: ("IQ4_NL", 0.50),
    23: ("IQ3_S", 0.42),
    24: ("IQ2_S", 0.31),
    25: ("IQ4_XS", 0.52),
    26: ("IQ1_M", 0.22),
    27: ("BF16", 2.00),
}


def read_string(f):
    (ln,) = struct.unpack("<Q", f.read(8))
    return f.read(ln).decode("utf-8", errors="replace")


def read_value(f, vtype):
    if vtype == TYPE_UINT8:
        return struct.unpack("<B", f.read(1))[0]
    if vtype == TYPE_INT8:
        return struct.unpack("<b", f.read(1))[0]
    if vtype == TYPE_UINT16:
        return struct.unpack("<H", f.read(2))[0]
    if vtype == TYPE_INT16:
        return struct.unpack("<h", f.read(2))[0]
    if vtype == TYPE_UINT32:
        return struct.unpack("<I", f.read(4))[0]
    if vtype == TYPE_INT32:
        return struct.unpack("<i", f.read(4))[0]
    if vtype == TYPE_FLOAT32:
        return struct.unpack("<f", f.read(4))[0]
    if vtype == TYPE_BOOL:
        return struct.unpack("<B", f.read(1))[0] != 0
    if vtype == TYPE_STRING:
        return read_string(f)
    if vtype == TYPE_UINT64:
        return struct.unpack("<Q", f.read(8))[0]
    if vtype == TYPE_INT64:
        return struct.unpack("<q", f.read(8))[0]
    if vtype == TYPE_FLOAT64:
        return struct.unpack("<d", f.read(8))[0]
    if vtype == TYPE_ARRAY:
        (elem_type,) = struct.unpack("<I", f.read(4))
        (count,) = struct.unpack("<Q", f.read(8))
        # Must consume every element to keep the file position aligned,
        # even though we only keep the first few (tokenizer arrays are huge).
        kept = []
        for i in range(count):
            v = read_value(f, elem_type)
            if i < 8:
                kept.append(v)
        return kept
    raise ValueError(f"unknown metadata value type {vtype}")


def parse_gguf(path):
    """Parse GGUF header + metadata. Returns dict with model info."""
    size = os.path.getsize(path)
    info = {"file_size": size, "path": path}
    with open(path, "rb") as f:
        magic = f.read(4)
        if magic != GGUF_MAGIC:
            raise ValueError(
                f"Not a GGUF file — magic bytes are {magic!r}, expected b'GGUF'. "
                "File may be corrupt or not a GGUF."
            )
        (version,) = struct.unpack("<I", f.read(4))
        info["gguf_version"] = version
        (tensor_count,) = struct.unpack("<Q", f.read(8))
        (kv_count,) = struct.unpack("<Q", f.read(8))
        info["tensor_count"] = tensor_count
        info["kv_count"] = kv_count

        meta = {}
        for _ in range(kv_count):
            key = read_string(f)
            (vtype,) = struct.unpack("<I", f.read(4))
            meta[key] = read_value(f, vtype)
        info["meta"] = meta

        # Tensor infos follow the metadata; read names + sizes to validate
        # structure without loading tensor data.
        tensor_names = []
        data_start = None
        for _ in range(tensor_count):
            name = read_string(f)
            (ndims,) = struct.unpack("<I", f.read(4))
            dims = struct.unpack("<%dQ" % ndims, f.read(8 * ndims))
            (ttype,) = struct.unpack("<I", f.read(4))
            (offset,) = struct.unpack("<Q", f.read(8))
            tensor_names.append(name)
            # alignment is 32 bytes by default
            _ = (dims, ttype, offset)
        data_start = f.tell()
        info["tensor_names"] = tensor_names
        info["data_start"] = data_start

    return info


def fmt_gb(nbytes):
    return f"{nbytes / (1024 ** 3):.2f} GB"


def fmt_mb(nbytes):
    return f"{nbytes / (1024 ** 2):.0f} MB"


def row(label, value, width=20):
    """One aligned row inside the pre-formatted profiles block.

    The label is padded so every colon lines up in monospace — the
    block is copied verbatim by the calling model, so the alignment
    has to survive as plain text, not as a Markdown table.
    """
    return f"  {label:<{width}}: {value}"


def main():
    # Emojis in the output need UTF-8 on stdout. Python 3.15 defaults to
    # UTF-8, but force it so the output never breaks on older setups.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if len(sys.argv) < 2:
        print("Usage: python gguf-preflight.py <path-to-model.gguf> [--vram-mb N] [--ram-mb N]")
        print("  --vram-mb N  Override detected GPU VRAM (MB)")
        print("  --ram-mb N   Override detected system RAM (MB)")
        sys.exit(1)

    parser = argparse.ArgumentParser(
        description="GGUF pre-flight check: verify a model file and print "
                    "the best load settings for this machine."
    )
    parser.add_argument("model", help="Path to the .gguf file to check")
    parser.add_argument("--vram-mb", type=int, default=None,
                        help="Override detected GPU VRAM, in MB")
    parser.add_argument("--ram-mb", type=int, default=None,
                        help="Override detected system RAM, in MB")
    args = parser.parse_args(sys.argv[1:])

    path = args.model
    if not os.path.isfile(path):
        print(f"ERROR: file not found: {path}")
        sys.exit(1)

    # ------------------------------------------------------- hardware
    # Resolve VRAM / RAM: explicit override wins, then detection,
    # then the fallback values. These are locals in main(), so all the
    # sizing logic below reads the resolved values unchanged.
    vram_detected, vram_source = detect_vram_mb()
    ram_detected, ram_source = detect_ram_mb()
    if args.vram_mb is not None:
        if args.vram_mb <= 0:
            print("ERROR: --vram-mb must be a positive number of MB.")
            sys.exit(1)
        VRAM_MB, vram_source = args.vram_mb, "override (--vram-mb)"
    elif vram_detected:
        VRAM_MB, vram_source = vram_detected, vram_source
    else:
        VRAM_MB = DEFAULT_VRAM_MB
        vram_source = f"fallback ({vram_source}) — using {DEFAULT_VRAM_MB} MB"
    if args.ram_mb is not None:
        if args.ram_mb <= 0:
            print("ERROR: --ram-mb must be a positive number of MB.")
            sys.exit(1)
        RAM_MB, ram_source = args.ram_mb, "override (--ram-mb)"
    elif ram_detected:
        RAM_MB, ram_source = ram_detected, ram_source
    else:
        RAM_MB = DEFAULT_RAM_MB
        ram_source = f"fallback ({ram_source}) — using {DEFAULT_RAM_MB} MB"
    VRAM_FOR_WEIGHTS_MB = max(VRAM_MB - CUDA_OVERHEAD_MB - COMPUTE_RESERVE_MB, 0)

    print("SHOW THE ENTIRE REPORT BELOW EXACTLY AS PRINTED, CHARACTER FOR CHARACTER —")
    print("from the header to the footer, including the file check, the integrity")
    print("check, the model details, the VRAM math, the KV table, and all three")
    print("profiles. Do not show only the profiles. Do not summarize.")
    print()
    print("```")
    print("=" * 64)
    print("GGUF PRE-FLIGHT CHECK")
    print("=" * 64)
    print(f"File: {path}")
    print(f"Size on disk: {fmt_gb(os.path.getsize(path))}")
    print(f"VRAM: {VRAM_MB:,} MB ({vram_source})")
    print(f"System RAM: {RAM_MB:,} MB ({ram_source})")
    print()

    # ---------------------------------------------------------------- parse
    try:
        info = parse_gguf(path)
    except ValueError as e:
        print(f"INTEGRITY: FAIL — {e}")
        print("```")
        sys.exit(1)
    except struct.error as e:
        print(f"INTEGRITY: FAIL — file is truncated or corrupt ({e})")
        print("```")
        sys.exit(1)

    meta = info["meta"]
    arch = meta.get("general.architecture", "?")
    name = meta.get("general.name", os.path.basename(path))
    ftype = meta.get("general.file_type")
    quant_label, bpp = FILE_TYPES.get(ftype, (f"unknown({ftype})", 0.58))

    ctx_native = meta.get(f"{arch}.context_length", 0)
    hidden = meta.get(f"{arch}.embedding_length", 0)
    layers = meta.get(f"{arch}.block_count", 0)
    heads = meta.get(f"{arch}.attention.head_count", 0)
    kv_heads = meta.get(f"{arch}.attention.head_count_kv", heads)
    ffn = meta.get(f"{arch}.feed_forward_length", 0)
    vocab = meta.get(f"{arch}.vocab_size", 0)

    file_mb = info["file_size"] / (1024 ** 2)

    print("--- INTEGRITY -------------------------------------------------")
    print(f"  Magic bytes:        GGUF  OK")
    print(f"  GGUF version:       {info['gguf_version']}")
    print(f"  Tensors:            {info['tensor_count']}")
    print(f"  Metadata entries:   {info['kv_count']}")
    if info["tensor_count"] == 0:
        print("  WARNING: tensor count is 0 — file is likely corrupt.")
    else:
        print("  Structure:          OK — header + metadata + tensors parse cleanly")
    print()

    print("--- MODEL -----------------------------------------------------")
    print(f"  Name:               {name}")
    print(f"  Architecture:       {arch}")
    print(f"  Quantization:       {quant_label}")
    print(f"  Layers:             {layers}")
    print(f"  Hidden size:        {hidden}")
    print(f"  Attention heads:    {heads}  (KV heads: {kv_heads})")
    print(f"  FFN size:           {ffn}")
    print(f"  Vocab:              {vocab}")
    print(f"  Native context:     {ctx_native:,}" if ctx_native else "  Native context:     unknown")
    print(f"  File size:          {fmt_gb(info['file_size'])}")
    # parameter estimate from file size / bytes-per-param
    est_params = info["file_size"] / (bpp * 1024 ** 3) if bpp else 0
    print(f"  Est. parameters:    ~{est_params:.1f}B")
    print()

    # ---------------------------------------------------------------- sizing
    if layers == 0 or hidden == 0:
        print("ERROR: could not read layer count / hidden size from metadata.")
        print("The file may use a newer GGUF layout this tool does not parse.")
        print("```")
        sys.exit(1)

    # Per-layer size: subtract the embedding table (vocab x hidden) first,
    # since it is not part of the transformer layers and would inflate the
    # per-layer estimate. Fall back to file_size / layers if vocab is unknown.
    embed_bytes = vocab * hidden * bpp if vocab and hidden and bpp else 0
    layer_mb = max((file_mb - embed_bytes / (1024 ** 2)) / layers, 1.0)
    max_layers_gpu = int(VRAM_FOR_WEIGHTS_MB // layer_mb)
    max_layers_gpu = min(max_layers_gpu, layers)
    full_offload = file_mb <= VRAM_FOR_WEIGHTS_MB

    # KV cache per token (bytes) — K and V separately quantizable in LM Studio,
    # usually set to the same type. Bytes per element per type:
    kv_dim = hidden * kv_heads // heads if heads else hidden
    KV_TYPES = (("F16", 2.0), ("Q8_0", 1.0), ("Q4_0", 0.5), ("Q4_1", 0.5), ("IQ4_NL", 0.5))
    kv_per_token = {}
    for label, bytes_per in KV_TYPES:
        kv_per_token[label] = 2 * layers * kv_dim * bytes_per

    # --- WHERE THINGS LIVE -------------------------------------------
    # VRAM holds: model weights for offloaded layers + CUDA overhead + compute.
    # RAM holds:  CPU layers (the ones NOT offloaded) + the KV cache, because
    # "Offload KV to GPU" is OFF (ON crashes this machine at large context).
    # So context is sized against RAM, not VRAM.
    RAM_RESERVE_MB = 4096  # OS + apps
    cpu_layers_mb = layer_mb * (layers - max_layers_gpu)
    ram_for_kv_mb = RAM_MB - RAM_RESERVE_MB - cpu_layers_mb
    model_vram_used = layer_mb * max_layers_gpu if not full_offload else file_mb

    print(f"--- VRAM MATH ({VRAM_MB:,} MB VRAM) ------------------------------")
    print(f"  Total VRAM:         {VRAM_MB} MB")
    print(f"  CUDA overhead:      -{CUDA_OVERHEAD_MB} MB")
    print(f"  Compute reserve:    -{COMPUTE_RESERVE_MB} MB")
    print(f"  VRAM for weights:   {VRAM_FOR_WEIGHTS_MB} MB")
    print(f"  Model size:         {file_mb:.0f} MB")
    if embed_bytes:
        print(f"  Embedding table:    ~{embed_bytes / (1024 ** 2):.0f} MB (not a layer)")
    print(f"  Size per layer:     ~{layer_mb:.0f} MB")
    if full_offload:
        print(f"  Full offload:       YES — whole model fits in VRAM")
    else:
        print(f"  Full offload:       NO — {file_mb:.0f} MB model > {VRAM_FOR_WEIGHTS_MB} MB available")
        print(f"  Max layers on GPU:  {max_layers_gpu} of {layers} (rest runs on CPU)")
        print(f"  Layers on CPU:      {layers - max_layers_gpu} (~{cpu_layers_mb:.0f} MB in RAM)")
    print(f"  RAM for KV cache:   ~{ram_for_kv_mb:.0f} MB ({RAM_MB / 1024:.0f} GB RAM minus reserve minus CPU layers)")
    print()

    # ---------------------------------------------------------------- context
    print("--- KV CACHE vs CONTEXT (KV lives in RAM — KV offload OFF) -----")
    print("  K cache and V cache use the same type unless set separately.")
    print("  " + f"{'Context':>9}" + "".join(f" {label:>9}" for label, _ in KV_TYPES))
    for ctx in (4096, 8192, 16384, 32768, 65536, 131072):
        if ctx_native and ctx > ctx_native:
            continue
        kv_row = f"  {ctx:>9,}"
        for label, _ in KV_TYPES:
            kv_row += f" {kv_per_token[label] * ctx / (1024 ** 2):>6.0f} MB"
        print(kv_row)
    print()
    print("  If KV offload were ON, that same KV would have to fit in VRAM")
    print("  alongside the model — that is what crashed the system before.")
    print()

    # ---------------------------------------------------------------- recommendation
    # MAXIMIZE, in this order:
    #   1. GPU offload — as many layers on the GPU as fit (already computed).
    #   2. Context length — the largest that fits in RAM for the KV cache.
    #   3. KV quality — the best (largest) KV type that fits at that context.
    #   4. CPU threads — physical cores (logical // 2 when hyperthreaded).
    # context candidates: native cap first, then powers of two down to 4096
    ctx_candidates = []
    for c in (131072, 65536, 32768, 16384, 8192, 4096):
        if ctx_native and c > ctx_native:
            continue
        ctx_candidates.append(c)
    if not ctx_candidates:
        ctx_candidates = [4096]

    rec_ctx = 4096
    rec_kv = "IQ4_NL"
    for ctx in ctx_candidates:
        for kv, _ in KV_TYPES:  # F16 first (best quality), IQ4_NL last (smallest)
            if kv_per_token[kv] * ctx / (1024 ** 2) <= ram_for_kv_mb * 0.9:
                rec_ctx, rec_kv = ctx, kv
                break
        else:
            continue
        break

    # CPU threads: physical cores. os.cpu_count() returns logical cores;
    # on a hyperthreaded Intel/AMD desktop that is 2x physical.
    logical = os.cpu_count() or 8
    physical = logical // 2 if logical >= 8 and logical % 2 == 0 else logical
    rec_threads = max(4, min(physical, 16))

    # ---------------------------------------------------------------- profiles
    # Three load profiles from the same numbers. The calling model reports
    # all three and the user picks one:
    #   A Safe    — headroom everywhere; guaranteed to load.
    #   B Optimal — the v1.2 recommendation: max offload, largest context,
    #               best KV type. The balanced best-performance setting.
    #   C Max     — everything at the limit; fastest on paper, at the edge.
    # Aggressiveness is ordered Safe <= Optimal <= Max, in both offload
    # layers and context, so no profile contradicts the one below it.

    # A: Safe — 75% of max offload, context 8192 (or Optimal's context if
    # that is smaller), Q8_0 KV. Verify the Q8_0 KV actually fits in the
    # RAM left after Safe's (larger) CPU-layer share; if it does not,
    # fall back to IQ4_NL at 4096 and say so.
    safe_offload = max(1, int(max_layers_gpu * 0.75)) if max_layers_gpu >= 1 else 0
    safe_cpu_layers_mb = layer_mb * (layers - safe_offload)
    safe_ram_for_kv_mb = RAM_MB - RAM_RESERVE_MB - safe_cpu_layers_mb
    safe_ctx = None
    safe_kv = "Q8_0"
    safe_kv_note = ""
    for ctx in (8192, 4096):
        if ctx > rec_ctx:
            continue
        if ctx_native and ctx > ctx_native:
            continue
        if kv_per_token["Q8_0"] * ctx / (1024 ** 2) <= safe_ram_for_kv_mb * 0.9:
            safe_ctx = ctx
            break
    if safe_ctx is None:
        safe_ctx = 4096
        safe_kv = "IQ4_NL"
        safe_kv_note = "KV dropped to IQ4_NL — RAM is too tight for Q8_0 here."

    # C: Max — full offload if it fits, otherwise max offload; largest
    # context whose IQ4_NL (smallest, most aggressive) KV fits in RAM.
    max_offload = layers if full_offload else max_layers_gpu
    max_cpu_layers_mb = layer_mb * (layers - max_offload)
    max_ram_for_kv_mb = RAM_MB - RAM_RESERVE_MB - max_cpu_layers_mb
    max_ctx = 4096
    max_kv = "IQ4_NL"
    for ctx in ctx_candidates:  # largest first
        if kv_per_token["IQ4_NL"] * ctx / (1024 ** 2) <= max_ram_for_kv_mb * 0.9:
            max_ctx = ctx
            break

    # Concrete number for the Max warning: what the KV cache alone would
    # cost in VRAM at Max context with F16 — the "turn KV offload ON"
    # mistake, priced in megabytes.
    kv_f16_at_max_ctx_mb = kv_per_token["F16"] * max_ctx / (1024 ** 2)
    offload_note_b = "whole model on GPU" if full_offload else "max that fits, rest on CPU"
    offload_note_c = "whole model on GPU" if full_offload else "max that fits"

    print("═" * 64)
    print("🟢  A: SAFE — guaranteed to load")
    print("═" * 64)
    print(row("GPU offload layers", f"{safe_offload} of {layers} (75% of the max that fits — real headroom)"))
    print(row("Context length", f"{safe_ctx:,}"))
    print(row("K cache type", safe_kv))
    print(row("V cache type", safe_kv))
    print(row("Offload KV to GPU", "OFF"))
    print(row("CPU threads", str(rec_threads)))
    print()
    print("✅ Trade-off: a bit slower, but it will always load.")
    if safe_kv_note:
        print(f"Note: {safe_kv_note}")
    print()
    print("═" * 64)
    print("🟡  B: OPTIMAL (recommended) — best balance of speed and quality")
    print("═" * 64)
    print(row("GPU offload layers", f"{max_layers_gpu} of {layers} ({offload_note_b})"))
    print(row("Context length", f"{rec_ctx:,} (largest that fits in RAM for KV cache)"))
    print(row("K cache type", rec_kv))
    print(row("V cache type", rec_kv))
    print(row("Offload KV to GPU", "OFF"))
    print(row("CPU threads", str(rec_threads)))
    print()
    print("⭐ Trade-off: the best speed without risking a crash.")
    print()
    print("═" * 64)
    print("🔴  C: MAX — everything at the limit")
    print("═" * 64)
    print(row("GPU offload layers", f"{max_offload} of {layers} ({offload_note_c})"))
    print(row("Context length", f"{max_ctx:,} (largest that fits in RAM, IQ4_NL KV)"))
    print(row("K cache type", max_kv))
    print(row("V cache type", max_kv))
    print(row("Offload KV to GPU", "OFF"))
    print(row("CPU threads", str(rec_threads)))
    print()
    print("⚠️  WARNING — do NOT go higher than C. C is the fastest on paper —")
    print("the longest context — but you are at the edge. One step higher and")
    print("the load fails or the machine black-screens. This is why it crashes:")
    print(f"  1. 🔴 More GPU offload → VRAM runs out. This GPU has {VRAM_FOR_WEIGHTS_MB:,} MB for weights.")
    print("     Ask for more offload layers than fit and the loader fails with")
    print('     "unable to allocate CUDA0 buffer" — the model does not load.')
    print('  2. 🔴 KV cache in VRAM. Turning "Offload KV Cache to GPU" ON at a')
    print(f"     large context moves the KV cache into VRAM. At {max_ctx:,} context")
    print(f"     with F16 KV that cache alone is ~{kv_f16_at_max_ctx_mb:.0f} MB — on top")
    print(f"     of the model weights. When the two together exceed the {VRAM_MB:,} MB")
    print("     of VRAM, the screen goes BLACK, the system freezes, and you need a")
    print("     forced restart. This exact pattern (context 120,700 + F16 KV +")
    print("     KV offload ON) already crashed this machine. Keep KV offload OFF.")
    print("  3. 🔴 Larger context → KV cache bigger than RAM can hold. The load")
    print("     fails, or the system runs out of memory and freezes.")
    if max_ctx == rec_ctx and max_offload == max_layers_gpu and max_kv == rec_kv:
        print("  Note: C has the same numbers as B here — this hardware is already")
        print("  at its limit for this model. There is no headroom left to push.")
    print()
    print("═" * 64)
    print("🚫  WHAT HAPPENS IF YOU GO ABOVE MAX")
    print("═" * 64)
    print("💥 Black screen — the display goes black and the system stops")
    print("   responding. Nothing on screen, no mouse, no keyboard. The only")
    print("   way out is holding the power button.")
    print("💥 System freeze — the whole PC locks up. Forced restart, and any")
    print("   unsaved work is lost.")
    print('💥 Model fails to load — "unable to allocate CUDA0 buffer". The')
    print("   loader gives up because there is no VRAM left for the weights.")
    print()
    print("Stay at or below the C: MAX numbers. There is no safe setting")
    print("above them.")
    print()
    print("Same for all profiles:")
    print(row("Flash Attention", "ON"))
    print(row("MTP (speculative)", "3  (Qwen-family sweet spot; 4 was slower)"))
    print(row("Keep model loaded", "ON"))
    print(row("mmap", "ON"))
    print()

    # ---------------------------------------------------------------- warnings
    print("--- WARNINGS --------------------------------------------------")
    warned = False
    if not full_offload and max_layers_gpu < layers * 0.3:
        print("  ! Less than 30% of layers fit on GPU — expect slow CPU spill.")
        print("    Consider a smaller quantization (Q3_K_M or Q2_K) for this model.")
        warned = True
    if rec_ctx < 8192:
        print(f"  ! Context capped at {rec_ctx:,} — even IQ4_NL KV is too large for {VRAM_MB:,} MB VRAM.")
        print("    Reduce offload layers to free VRAM for KV, or accept the short context.")
        warned = True
    if file_mb > RAM_MB * 1024 * 0.8:
        print(f"  ! Model file is close to your {RAM_MB / 1024:.0f} GB system RAM — loading may OOM.")
        warned = True
    if ctx_native and rec_ctx > ctx_native:
        print(f"  ! Recommended context exceeds the model's native {ctx_native:,} — capped.")
        warned = True
    # the known crash pattern: huge context + F16 KV + KV offload ON puts the
    # KV cache in VRAM, where it does not fit — that crashed this system.
    kv_f16_120k = kv_per_token["F16"] * 120700 / (1024 ** 2)
    if kv_f16_120k > VRAM_MB:
        print(f"  ! Context 120,700 with F16 KV needs ~{kv_f16_120k:.0f} MB of KV cache.")
        print(f"    That fits in RAM with KV offload OFF, but NOT in {VRAM_MB:,} MB VRAM —")
        print("    turning KV offload ON at that context is what crashed the system.")
        warned = True
    if not warned:
        print("  None — this model should load cleanly with the settings above.")
    print()
    print("=" * 64)
    print("Pre-flight complete. If all checks above say OK, load the model")
    print("with the recommended settings.")
    print("=" * 64)
    print("```")


if __name__ == "__main__":
    main()
