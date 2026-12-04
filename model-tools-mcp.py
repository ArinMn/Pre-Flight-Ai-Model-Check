#!/usr/bin/env python3
"""
model-tools-mcp.py — MCP server that exposes the pre-flight tool to LM Studio.

Tools:
  - gguf_preflight: check a GGUF before loading (integrity + best settings)

NOTE (GitHub release v1.2.0): measure_speed was removed from this release
pending live verification — a live-chat test could not reach the LM Studio
local API, so the measurement was never confirmed end to end. It will be
added back in a later release once verified in a live chat.

Pure Python standard library — no installs. Speaks MCP over stdio
(newline-delimited JSON-RPC), which is what LM Studio expects.

Setup in LM Studio:
  1. Put this file in C:\\AI-Workspace\\Tools\\ next to gguf-preflight.py
     (or set MODEL_TOOLS_DIR to their folder).
  2. LM Studio -> Settings -> MCP -> Add MCP Server:
       Name:    model-tools
       Command: python
       Args:    C:\\AI-Workspace\\Tools\\model-tools-mcp.py
  3. Restart LM Studio. In chat, ask the model to "check this model"
     and it will call this tool.

Requires Python 3.8+ with "Add to PATH" (python.org installer).
The script it wraps is gguf-preflight.py — if it is missing, the tool
reports that instead of crashing.

v1.2.0: pre-flight only (GitHub release) — measure_speed removed pending
live verification; gguf_preflight unchanged from v1.1.3.
v1.1.3: gguf_preflight description hardened — the tool now returns the
FULL pre-flight report (file check, integrity, model, VRAM math, KV table,
all three profiles) as ONE pre-formatted block; reproduce the WHOLE block
exactly as printed, from the header to the footer; do not show only the
profiles and do not summarize.
v1.1.2: gguf_preflight description hardened — the tool now returns the
three profiles as ONE pre-formatted block; reproduce the whole block
exactly as printed, character for character; do not reformat it into
headers, tables, or lists and do not show only the recommended profile.
v1.1.1: gguf_preflight description hardened — report ALL THREE load
profiles in full, in separate sections, exactly as printed; do not show
only the recommended profile and do not summarize.
"""

import json
import os
import subprocess
import sys

SERVER_NAME = "model-tools"
SERVER_VERSION = "1.2.0"
PROTOCOL_VERSION = "2024-11-05"

# Folder holding gguf-preflight.py.
# 1) MODEL_TOOLS_DIR env var, 2) folder this file lives in,
# 3) C:\AI-Workspace\Tools (the default on Arin's PC).
TOOLS_DIR = (
    os.environ.get("MODEL_TOOLS_DIR")
    or os.path.dirname(os.path.abspath(__file__))
    or r"C:\AI-Workspace\Tools"
)

TOOLS = [
    {
        "name": "gguf_preflight",
        "description": (
            "Check a GGUF model file before loading it in LM Studio. "
            "Verifies the file is a valid, uncorrupted GGUF and returns the "
            "FULL pre-flight report for this machine — file check, integrity "
            "check, model details, VRAM math, KV cache table, and THREE load "
            "profiles — A Safe, B Optimal (recommended), C Max — as ONE "
            "pre-formatted block with emojis, aligned columns, and a "
            "black-screen warning for going above Max. Use whenever the user "
            "asks whether a model will load, crash, or fit, or gives a "
            ".gguf path. "
            "Reproduce the WHOLE block EXACTLY as printed, character for "
            "character, from the header to the footer — including the emojis, "
            "the columns, and the separators. Do NOT show only the profiles. "
            "Do NOT summarize or condense. Do not re-calculate, re-derive, or "
            "second-guess the settings it prints — the numbers in the output "
            "are the answer."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_path": {
                    "type": "string",
                    "description": "Full path to the .gguf file to check, e.g. C:\\Users\\Arin-Mn\\.lmstudio\\models\\unsloth\\Qwen3.8-27B-GGUF\\UD-Q4_K_M.gguf",
                }
            },
            "required": ["model_path"],
        },
    },
]


def find_script(script_name):
    """Find the wrapped script. Tries several layouts so the server works
    whether the script sits next to it or in its own subfolder."""
    subfolder = {
        "gguf-preflight.py": "gguf-preflight",
    }.get(script_name, "")
    candidates = []
    for base in (TOOLS_DIR, os.path.dirname(os.path.abspath(__file__))):
        candidates.append(os.path.join(base, script_name))
        if subfolder:
            candidates.append(os.path.join(base, subfolder, script_name))
    # Last resort: the default tools folder on Arin's PC.
    candidates.append(os.path.join(r"C:\AI-Workspace\Tools", script_name))
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def run_script(script_name, args, timeout=900):
    """Run the wrapped script, return (ok, output)."""
    path = find_script(script_name)
    if not path:
        return False, (
            f"ERROR: {script_name} not found.\n"
            "Looked in: " + TOOLS_DIR + " (and its gguf-preflight subfolder).\n"
            "Put the script in that folder (it is part of the model-tools skill) "
            "and call the tool again."
        )
    try:
        proc = subprocess.run(
            [sys.executable, path] + args,
            capture_output=True, text=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, f"ERROR: {script_name} timed out after {timeout}s."
    except OSError as e:
        return False, f"ERROR: could not run {script_name}: {e}"
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode == 0, out.strip() or "(no output)"


def handle_request(msg):
    """Handle one JSON-RPC request, return the response dict (or None)."""
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "notifications/initialized":
        return None  # notification, no response
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        if name == "gguf_preflight":
            model_path = args.get("model_path", "")
            if not model_path:
                text, is_error = "ERROR: model_path is required.", True
            else:
                ok, text = run_script("gguf-preflight.py", [model_path])
                is_error = not ok
        else:
            text, is_error = f"ERROR: unknown tool '{name}'.", True
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": text}],
                "isError": is_error,
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    # Unknown method: standard JSON-RPC error.
    if req_id is not None:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
    return None


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        try:
            resp = handle_request(msg)
        except Exception as e:  # never die on a bad request
            resp = {
                "jsonrpc": "2.0",
                "id": msg.get("id"),
                "error": {"code": -32603, "message": str(e)},
            } if msg.get("id") is not None else None
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
