# 🚀 Posting

[← Back to README](../README.md)

Repo layout and pre-push checklist for this project.

**On this page:**

- [Repo layout](#repo-layout)
- [Checklist before pushing](#checklist-before-pushing)
- [Limitations](#limitations)
---

## Repo layout

```text
pre-flight-ai-model-check/
├── README.md               ← this repo's front page (short, visual)
├── model-tools-mcp.py      ← MCP server v1.2.0 (pre-flight only)
├── gguf-preflight.py       ← pre-flight check v1.6 (hardware-detecting, three profiles)
└── docs/
    ├── install.md          ← full setup, mcp.json, restart rules, command-line use
    ├── architecture.md     ← how it works, the algorithm, hardware detection, rules
    ├── example-output.md   ← the full TwIL-8B pre-flight report
    ├── measured-results.md ← live profiles on the reference PC
    ├── troubleshooting.md  ← every common failure and its exact fix
    ├── fix-history.md      ← v1.1 → v1.6, what broke and why
    └── posting.md          ← this page
```

GitHub renders the Mermaid diagrams, tables, and callouts in these files natively.

---

## Checklist before pushing

1. Copy the two `.py` files in unchanged — they are the verified versions, byte for byte (`gguf-preflight.py` 29,536 bytes, `model-tools-mcp.py` 8,266 bytes).
2. Keep the README short — the detail lives in `docs/`, linked from the README. Do not paste the full report or the full troubleshooting table back into the README.
3. **Publish only the `model-tools` entry from `mcp.json`.** A full working `mcp.json` contains other servers and, in at least one case on the reference PC, an authorization token in a header. Never commit a full `mcp.json`, a token, or any other credential.
4. Replace the example user path (`<you>`) in the install docs with your own Windows user folder if you are not the reference user — or keep it as the worked example and add your own path alongside.
5. Re-run the pre-flight tool once from the repo copies before announcing the repo: one pre-flight on any `.gguf` you have. If it returns the full report, the repo copy is good.

Suggested repo description:

```text
MCP tool: check a GGUF before loading it (integrity + three load profiles — Safe / Optimal / Max — on your detected GPU and RAM). Works with any MCP host — LM Studio, Bionic, DSH, OpenCode, Claude Desktop. Pure Python stdlib, no installs.
```

Suggested topics: `lm-studio`, `mcp`, `model-context-protocol`, `gguf`, `llama-cpp`, `local-llm`, `rtx-3070`

---

## Limitations

- **Tested on one hardware profile.** Pre-flight detects your GPU VRAM and system RAM (v1.2+), so the numbers are calculated for your machine — but the only hardware verified end to end is the reference PC (RTX 3070 8 GB, 32 GB RAM). The CUDA (400 MB) and compute (500 MB) reserves are fixed constants; on a very different card they may not be the right reserves.
- **Windows + LM Studio first.** Paths, `mcp.json` behavior, and the timeout figures come from a Windows LM Studio setup. The scripts themselves are plain stdlib Python and use OS-agnostic path handling where the original code does, but that combination is what was verified.
- **The profiles are a safe floor and a ceiling, not a tuning service.** A is calculated to guarantee a load; C is the edge, with the warning attached. Proven hand-tuned configurations on the reference PC have run between them (for example offload 30 on the 27B Q4_K_M, which sits between A and B for that model). If a profile works and you want to push, change one setting at a time and re-check.
- **No license file is included with the original scripts.** Their headers carry no license statement. Add one to the GitHub repo before inviting reuse, and choose it deliberately rather than assuming one applies.

---

---

[← Back to README](../README.md)
