#!/usr/bin/env python3
"""
Adapter: convert Claude Code --output-format stream-json to the JSONL
format expected by novelty_monitor.py.

Extracts tool_use calls from assistant messages and maps them to
(tool, target, args_hash) signatures.
"""
import json
import hashlib
import sys
from pathlib import Path


def extract_tool_calls(stream_json_path):
    """Parse stream-json and extract tool call signatures."""
    tool_calls = []
    step = 0

    with open(stream_json_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue

            if d.get("type") == "assistant" and "message" in d:
                msg = d["message"]
                if isinstance(msg, dict):
                    for block in msg.get("content", []):
                        if isinstance(block, dict) and block.get("type") == "tool_use":
                            step += 1
                            name = block.get("name", "Unknown")
                            inp = block.get("input", {})
                            target = ""
                            if "command" in inp:
                                target = inp["command"][:80]
                            elif "file_path" in inp:
                                target = inp["file_path"]
                            elif "path" in inp:
                                target = inp["path"]

                            args_str = json.dumps(inp, sort_keys=True)
                            args_hash = hashlib.md5(args_str.encode()).hexdigest()[:8]

                            tool_calls.append({
                                "type": "tool_call",
                                "tool": name,
                                "target": target,
                                "args_hash": args_hash,
                                "step": step,
                            })

    return tool_calls


def main():
    if len(sys.argv) < 2:
        print("Usage: stream_json_adapter.py <stream.jsonl> [output.jsonl]")
        sys.exit(1)

    inpath = sys.argv[1]
    calls = extract_tool_calls(inpath)

    if len(sys.argv) >= 3:
        outpath = sys.argv[2]
        with open(outpath, "w") as f:
            for c in calls:
                f.write(json.dumps(c) + "\n")
        print(f"Extracted {len(calls)} tool calls to {outpath}")
    else:
        for c in calls:
            print(json.dumps(c))


if __name__ == "__main__":
    main()
