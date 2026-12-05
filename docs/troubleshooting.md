# 🛠️ Troubleshooting

[← Back to README](../README.md)

Every common failure and its exact fix.

**On this page:**

---

> **Warning:** **Never download models from LM Studio Community.** Those downloads get corrupted with LM Studio and crash the system on load. Always download the same model from Hugging Face directly from the publisher.

> **Start here if setup is not working.** The short version of the setup: (1) both `.py` files together in LM Studio's own folder, (2) the `model-tools` entry in `mcp.json` with the path in forward slashes, (3) fully quit and relaunch LM Studio — and relaunch again after replacing `model-tools-mcp.py` itself. Most failures are one of those three. The table below covers each symptom with its exact fix. Full install steps: [Install](install.md).

| Symptom | Cause | Fix |
|---|---|---|
| Model shows only profile B (the recommended one) | The ask said "best settings", so the model picked B and reported only that | Ask for all three profiles in full: "Show me all three load profiles in full — A Safe, B Optimal, and C Max — don't pick just one: <path>". The server description also requires all three. |
| Model reformats the profiles — emojis gone, columns lost, hard to read | v1.4 gave the model Markdown tables to rewrite, and it rewrote them | Update `gguf-preflight.py` to v1.6, which returns the whole report as one pre-formatted block the model copies verbatim. Check the file on disk is v1.6 (29,536 bytes) — an older file still in place is the usual cause. |
| Model shows only the profiles, not the rest of the report | v1.5 shipped the profiles as one block, and the model copied the block but dropped the file check, integrity, model details, VRAM math, KV table, and warnings around it | Update `gguf-preflight.py` to v1.6, which puts the entire report in one block. Check the file on disk is v1.6 (29,536 bytes). |
| The check returns a single "RECOMMENDED SETTINGS" block, no A / B / C | An old `gguf-preflight.py` is still in `.lmstudio` | Replace it with v1.6 and re-run. Verify by size: v1.1 = 16,412 bytes, v1.2 = 21,745, v1.3 = 27,044, v1.4 = 28,529, v1.5 = 29,076, **v1.6 = 29,536**. No LM Studio restart is needed for the script — the server reads it fresh on each call. |
| Model says the file was not found, but the path looks right | The `\.` in `.lmstudio` lost its backslash when the path was pasted into chat, so it arrived as `C:\Users\<you>.lmstudio\...` | Give the model the path with **forward slashes**: `C:/Users/<you>/.lmstudio/models/...` |
| Model says the tool is not found, or the call errors "not found" | `gguf-preflight.py` is missing from the server's folder | Put both `.py` files together (on the reference PC: `C:\Users\<you>\.lmstudio\`). No LM Studio restart is needed for a replaced script — the server reads it fresh on each call. |
| `mcp.json` will not parse — "bad escaped character" | A backslash path left `\.` in the JSON | Rewrite the model-tools path with forward slashes: `C:/Users/<you>/.lmstudio/model-tools-mcp.py` |
| LM Studio cannot start the server, but PowerShell runs Python fine | Bare `python` is not visible in LM Studio's environment | Use the full Python path as the `command` in `mcp.json`, the same pattern as a full-path `uvx.exe` entry. |
| `gguf_preflight`: Integrity FAIL | The file is not a GGUF, is truncated, or is corrupt | Do not load it. Re-download it, ideally from a different publisher, and check the new file before loading. |
| Load fails: "unable to allocate CUDA0 buffer" | Offload set higher than VRAM allows at that context / KV type | Lower the offload, or shrink the context and KV type to the pre-flight recommendation, with KV offload OFF. |
| Load fails: "failed to allocate buffer for kv cache" | Context carried over from the previous model is too large for this one | Check and set the context before loading — use the pre-flight figure. |
| Bionic says "No MCP server named 'model-tools'" and the model loops retrying | Bionic had not reloaded `ng-mcp.json` — the file was replaced while Bionic was still running, or Bionic was not fully quit | Stop the looping chat (start a fresh one). Fully quit Bionic (close the window **and** check Task Manager for a running Bionic process), relaunch, and check the server is listed and enabled in Bionic's MCP settings before retrying. Bionic only reads `ng-mcp.json` at startup. |
| Model crashes on load, or the whole system crashes (black screen / freeze) right after loading a model | The model was downloaded from **LM Studio Community** — those downloads get corrupted with LM Studio (LM Studio 0.4.30 Build 1 has a bug with lmstudio-community models) and crash the system on load | Do not try to fix the load settings — the file is the problem. Re-download the **same model from Hugging Face directly from the publisher** (bartowski, Unsloth, ISTA-DASLab, HauhauCS, whitight, webAI-Official, etc.). Never use LM Studio Community for downloads. |

---

---

[← Back to README](../README.md) · [Next: Fix history →](fix-history.md)
