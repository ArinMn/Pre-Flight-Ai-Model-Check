# 🕘 Fix history

[← Back to README](../README.md)

What broke, what changed, and why the output looks the way it does — v1.1 → v1.6.

**On this page:**

- [Why the output looks the way it does](#why-the-output-looks-the-way-it-does)
  - [v1.3 — three profiles instead of one recommendation](#v13--three-profiles-instead-of-one-recommendation)
  - [v1.4 — separate visual sections (and what the model did to them)](#v14--separate-visual-sections-and-what-the-model-did-to-them)
  - [v1.5 — one pre-formatted block, copied verbatim](#v15--one-pre-formatted-block-copied-verbatim)
  - [v1.6 — the whole report is one block](#v16--the-whole-report-is-one-block)
- [Fix history](#fix-history)
---

## Why the output looks the way it does

Four design fixes, all learned from real failures — all four concern the pre-flight report.

### v1.3 — three profiles instead of one recommendation

The first pre-flight returned a single "RECOMMENDED SETTINGS" block. That is one answer to a question with three honest answers: the setting that always loads, the setting that is fastest without risk, and the setting at the edge. v1.3 returns all three — A Safe, B Optimal, C Max — with the black-screen warning on C, so the choice is the user's, not a guess baked into the tool.

### v1.4 — separate visual sections (and what the model did to them)

v1.4 gave each profile its own section — 🟢 Safe / 🟡 Optimal / 🔴 Max headers, Markdown tables, emojis, a ⚠️ warning inside Max, and a final 🚫 "WHAT HAPPENS IF YOU GO ABOVE MAX" section. Live result: the model showed all three profiles, but **reformatted them** — it dropped the emojis, turned the tables into plain code, and dropped the final section. The content survived; the readability did not. v1.4 was superseded the same night.

### v1.5 — one pre-formatted block, copied verbatim

The model rewrites Markdown tables, so v1.5 stops giving it Markdown to rewrite. The profiles now ship as **one code-fenced block** with plain-text aligned columns, the emojis inside it, and zero Markdown table syntax — plus an instruction line telling the model to reproduce the block exactly as printed, character for character. The server description (v1.1.2) says the same thing: reproduce the whole block, do not reformat it into headers, tables, or lists, do not show only the recommended profile.

Live result, 2026-12-04 01:30 PST: the model reproduced the block verbatim — emojis, aligned columns, warning, 🚫 section, all three profiles. The block worked. But the model showed **only the block** and dropped everything the tool prints around it: the file and hardware header, the integrity check, the model details, the VRAM math, the KV table, and the final warnings. The profiles read right; the pre-flight check around them was gone.

Real text color is not possible in LM Studio chat, so there is no colored text to lose: the 🟢🟡🔴 emojis are the color system, and they survive because they sit inside the block the model copies.

### v1.6 — the whole report is one block

v1.6 extends the block to the **entire report**. The header, integrity, model details, VRAM math, KV table, all three profiles, warnings, and footer ship as one code-fenced block, with an instruction line telling the model to reproduce the whole report exactly as printed, from the header to the footer, and not to show only the profiles. The KV table was converted from Markdown pipe syntax to plain-text aligned columns, so there are zero `|` characters anywhere in the report — nothing left for the model to rewrite. The server description (v1.1.3) says the same thing: reproduce the WHOLE block, do not show only the profiles.

Live result, 2026-12-04 01:42 PST: the model showed the full report, nothing dropped. See [Example output](example-output.md).

---

## Fix history

| Date | What happened | Result |
|---|---|---|
| 2026-12-03 | MCP server built — pure stdlib, stdio, pre-flight tool. Tested end-to-end over stdio: initialize, `tools/list`, the tool. | Server v1.0 working |
| 2026-12-03 evening | Tool "broken": the model could not find it, and every call errored | Root cause: `gguf-preflight.py` was missing from `.lmstudio` (only `model-tools-mcp.py`, 9,135 bytes = v1.1.0, was present) and from the old tools folder. The script was re-delivered and verified in place: `gguf-preflight.py` 16,412 bytes, `model-tools-mcp.py` 9,135 bytes |
| 2026-12-03 | Both files moved to their permanent home | Directly in `C:\Users\<you>\.lmstudio\`, out of `C:\AI-Workspace\Tools\`, with the `mcp.json` entry rewritten in forward slashes |
| 2026-12-04 | LM Studio "Rehydrated" error after a PC crash — a separate incident, recorded here so it is not blamed on this tool | 12 NUL-corrupted JSON files were renamed (not deleted) and LM Studio rebuilt them: one test conversation (`1796370662161.conversation.json`, 3,059 bytes, 100% NUL) plus 11 files in `.lmstudio\.internal\`. This tool reads GGUF files and writes nothing to disk, so it cannot corrupt those files; the crash did. |
| 2026-12-04 | Pre-flight used hardcoded RTX 3070 8 GB / 32 GB numbers — wrong on any other machine | **gguf-preflight v1.2:** detects GPU VRAM via `nvidia-smi` and system RAM via `ctypes` `GlobalMemoryStatusEx` (Windows) / `/proc/meminfo` (Linux), with `--vram-mb` / `--ram-mb` overrides and a printed fallback (8,192 / 32,768). Confirmed live on the reference PC: VRAM 8,192 MB detected via nvidia-smi, System RAM 32,705 MB detected via GlobalMemoryStatusEx. |
| 2026-12-04 | One "RECOMMENDED SETTINGS" block hid the trade-off | **gguf-preflight v1.3:** every check returns three profiles — A Safe, B Optimal (recommended), C Max — with an explicit black-screen warning on C. Live test: the model condensed the output and reported only B when asked for "the best settings". Fix: ask for all three in full. |
| 2026-12-04 | v1.3 profiles were plain text; the model could collapse them | **gguf-preflight v1.4 + MCP server v1.1.1:** separate 🟢 / 🟡 / 🔴 sections, Markdown tables, emojis, a ⚠️ warning inside Max, and a final 🚫 "WHAT HAPPENS IF YOU GO ABOVE MAX" section. Live result: the model showed all three but reformatted them — dropped the emojis, turned tables into plain code, dropped the final section. Superseded the same night by v1.5. |
| 2026-12-04 | v1.4's Markdown tables were rewritten by the model | **gguf-preflight v1.5 + MCP server v1.1.2:** the profiles ship as ONE pre-formatted code block (aligned columns, emojis inside, zero Markdown table syntax) with a "reproduce exactly" instruction, and the server description requires the whole block verbatim. A row-variable shadowing bug (`TypeError: 'str' object is not callable`) was found and fixed during v1.5 testing. Live chat test **passed 2026-12-04 01:30 PST** — the model reproduced the block verbatim — but it showed only the block and dropped the rest of the report. |
| 2026-12-04 | v1.5's block was copied verbatim, but the model dropped everything around it | **gguf-preflight v1.6 + MCP server v1.1.3:** the ENTIRE report (header, integrity, model details, VRAM math, KV table as aligned columns with zero `|` characters, profiles, warnings, footer) ships as ONE pre-formatted block, with a "show the entire report" instruction and a server description that says "Do NOT show only the profiles." Live chat test **passed 2026-12-04 01:42 PST** — the model showed the full report, nothing dropped. |
| 2026-12-04 | GitHub release | **MCP server v1.2.0:** registers `gguf_preflight` only. |

A diagnostic lesson from that last incident, worth keeping with this project: a recursive `**/*.json` glob in Python never descends into hidden folders such as `.internal`, so a scan written that way reports "clean" while the corruption sits exactly where it cannot see. Name the `.internal` paths explicitly, and flag empty files as well as NUL-filled ones — an empty file breaks JSON parsing too.

---

---

[← Back to README](../README.md) · [Next: Posting →](posting.md)
