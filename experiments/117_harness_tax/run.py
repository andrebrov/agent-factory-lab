#!/usr/bin/env python3
"""
Experiment 117: Harness Tax — Tool Definitions, MCP Schemas, System Prompt
============================================================================

Token counter over fixture tool-definition catalogs:
  (a) Full set (~23 tools + MCP schemas) — resembles a heavy harness
  (b) Minimal 4-tool set — resembles Pi / bare-minimum
  (c) On-demand trimmed — full set minus rarely-used, with on-demand stubs

Usage log: fixture of which tools get called; share of definition tokens
belonging to never-called tools. This is a FIXTURE share, not the 31%
HarnessTax claim.

External claims (Claude Code 2.1x Pi, 31% from unused tools, 58k→10k)
are cited but NOT measured. No Claude Code, Pi, Codex, or real sessions.

MEASURED: tiktoken counts on fixture definition text.
"""
import json, os, argparse


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


SYSTEM_PROMPT = """You are a software engineering assistant. Follow the project rules.
Use only the tools provided. Report your work clearly.
Do not make changes outside the scope of the assigned task."""

# Full tool catalog (~23 tools) — FIXTURE, not Claude Code's real list
FULL_TOOLS = [
    {"name": "read_file", "desc": "Read a file from the local filesystem.",
     "params": '{"path": {"type": "string", "required": true}}'},
    {"name": "write_file", "desc": "Write content to a file on the local filesystem.",
     "params": '{"path": {"type": "string"}, "content": {"type": "string"}}'},
    {"name": "edit_file", "desc": "Apply a targeted edit to a file using search/replace.",
     "params": '{"path": {"type": "string"}, "old_text": {"type": "string"}, "new_text": {"type": "string"}}'},
    {"name": "run_command", "desc": "Execute a shell command and return stdout/stderr.",
     "params": '{"command": {"type": "string"}, "timeout": {"type": "integer", "default": 30}}'},
    {"name": "search_files", "desc": "Search file contents using regex across the project.",
     "params": '{"pattern": {"type": "string"}, "path": {"type": "string"}, "include": {"type": "string"}}'},
    {"name": "list_directory", "desc": "List files and subdirectories in a directory.",
     "params": '{"path": {"type": "string"}, "recursive": {"type": "boolean", "default": false}}'},
    {"name": "create_pr", "desc": "Create a pull request on the connected GitHub repository.",
     "params": '{"title": {"type": "string"}, "body": {"type": "string"}, "branch": {"type": "string"}, "base": {"type": "string", "default": "main"}}'},
    {"name": "list_prs", "desc": "List open pull requests on the repository.",
     "params": '{"state": {"type": "string", "enum": ["open","closed","all"]}, "limit": {"type": "integer", "default": 20}}'},
    {"name": "get_issue", "desc": "Retrieve a GitHub issue by number, including comments.",
     "params": '{"number": {"type": "integer"}, "include_comments": {"type": "boolean", "default": true}}'},
    {"name": "web_search", "desc": "Search the web for information using a search engine.",
     "params": '{"query": {"type": "string"}, "num_results": {"type": "integer", "default": 5}}'},
    {"name": "web_fetch", "desc": "Fetch a URL and return its text content.",
     "params": '{"url": {"type": "string"}, "max_chars": {"type": "integer", "default": 10000}}'},
    {"name": "slack_send", "desc": "Send a message to a Slack channel.",
     "params": '{"channel": {"type": "string"}, "text": {"type": "string"}, "thread_ts": {"type": "string"}}'},
    {"name": "slack_read", "desc": "Read recent messages from a Slack channel.",
     "params": '{"channel": {"type": "string"}, "limit": {"type": "integer", "default": 10}}'},
    {"name": "linear_create", "desc": "Create a new Linear issue in a project.",
     "params": '{"title": {"type": "string"}, "description": {"type": "string"}, "project": {"type": "string"}, "assignee": {"type": "string"}}'},
    {"name": "linear_list", "desc": "List Linear issues with optional filters.",
     "params": '{"project": {"type": "string"}, "status": {"type": "string"}, "limit": {"type": "integer", "default": 20}}'},
    {"name": "db_query", "desc": "Execute a read-only SQL query against the database.",
     "params": '{"sql": {"type": "string"}, "params": {"type": "array"}}'},
    {"name": "db_migrate", "desc": "Run pending database migrations in the given direction.",
     "params": '{"direction": {"type": "string", "enum": ["up","down"]}, "steps": {"type": "integer", "default": 1}}'},
    {"name": "docker_build", "desc": "Build a Docker image from a Dockerfile.",
     "params": '{"dockerfile": {"type": "string", "default": "Dockerfile"}, "tag": {"type": "string"}, "context": {"type": "string", "default": "."}}'},
    {"name": "docker_run", "desc": "Run a Docker container from an image.",
     "params": '{"image": {"type": "string"}, "command": {"type": "string"}, "ports": {"type": "string"}, "env": {"type": "object"}}'},
    {"name": "k8s_apply", "desc": "Apply a Kubernetes manifest to the cluster.",
     "params": '{"manifest": {"type": "string"}, "namespace": {"type": "string", "default": "default"}}'},
    {"name": "k8s_logs", "desc": "Retrieve logs from a Kubernetes pod.",
     "params": '{"pod": {"type": "string"}, "namespace": {"type": "string"}, "tail": {"type": "integer", "default": 100}}'},
    {"name": "sentry_query", "desc": "Query Sentry for recent error events.",
     "params": '{"project": {"type": "string"}, "query": {"type": "string"}, "limit": {"type": "integer", "default": 10}}'},
    {"name": "datadog_metrics", "desc": "Query Datadog metrics for a time range.",
     "params": '{"query": {"type": "string"}, "from_ts": {"type": "integer"}, "to_ts": {"type": "integer"}}'},
]

# Fixture MCP server schemas (3 servers)
MCP_SCHEMAS = [
    {"server": "github-mcp", "tools": ["search_code", "get_file", "list_repos", "get_pr", "get_commit"],
     "desc": "GitHub MCP server for code search and repository operations."},
    {"server": "postgres-mcp", "tools": ["query", "describe_table", "list_tables"],
     "desc": "PostgreSQL MCP server for database introspection and queries."},
    {"server": "slack-mcp", "tools": ["post_message", "read_channel", "search_messages", "list_channels"],
     "desc": "Slack MCP server for team communication."},
]

MINIMAL_TOOLS = ["read_file", "write_file", "edit_file", "run_command"]

# Pre-declared fixture usage log: which tools actually get called in a
# "fix auth bug" task. Declared BEFORE counting.
FIXTURE_USAGE = {
    "read_file": 8, "write_file": 2, "edit_file": 3, "run_command": 5,
    "search_files": 2, "list_directory": 1,
}


def format_tool_def(tool: dict) -> str:
    return f"Tool: {tool['name']}\nDescription: {tool['desc']}\nParameters: {tool['params']}\n"


def format_mcp_schema(mcp: dict) -> str:
    tools_str = ", ".join(mcp["tools"])
    return f"MCP Server: {mcp['server']}\nDescription: {mcp['desc']}\nTools: {tools_str}\n"


def main():
    parser = argparse.ArgumentParser(description="Experiment 117")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken gpt-4o / o200k_base" if has_tiktoken else "word-est"

    print("=" * 70)
    print("EXPERIMENT 117: Harness Tax — Tool Definitions + MCP Schemas")
    print("=" * 70)
    print("No Claude Code, Pi, Codex, or real sessions.")
    print("External claims (2.1x, 31%, 58k→10k) cited only, NOT measured.")
    print(f"Token counting: {tok_label}")
    print()

    # Build catalog texts
    full_text = SYSTEM_PROMPT + "\n\n"
    for t in FULL_TOOLS:
        full_text += format_tool_def(t) + "\n"
    for m in MCP_SCHEMAS:
        full_text += format_mcp_schema(m) + "\n"

    minimal_text = SYSTEM_PROMPT + "\n\n"
    for t in FULL_TOOLS:
        if t["name"] in MINIMAL_TOOLS:
            minimal_text += format_tool_def(t) + "\n"

    called_names = set(FIXTURE_USAGE.keys())
    ondemand_text = SYSTEM_PROMPT + "\n\n"
    ondemand_stubs = []
    for t in FULL_TOOLS:
        if t["name"] in called_names:
            ondemand_text += format_tool_def(t) + "\n"
        else:
            ondemand_stubs.append(t["name"])
    ondemand_text += f"\n# On-demand tools (not loaded at start): {', '.join(ondemand_stubs)}\n"

    full_tokens = count_tokens(full_text)
    full_bytes = len(full_text.encode())
    minimal_tokens = count_tokens(minimal_text)
    minimal_bytes = len(minimal_text.encode())
    ondemand_tokens = count_tokens(ondemand_text)
    ondemand_bytes = len(ondemand_text.encode())

    print("Part A: Catalog Token Counts (MEASURED — fixture catalogs)")
    print("-" * 60)
    print(f"  {'Catalog':<25} {'Tools':>6} {'MCP':>5} {'Tokens':>8} {'Bytes':>8}")
    print(f"  {'-' * 55}")
    print(f"  {'Full (23 + 3 MCP)':<25} {len(FULL_TOOLS):>6} {len(MCP_SCHEMAS):>5} "
          f"{full_tokens:>8} {full_bytes:>8}")
    print(f"  {'Minimal (4 tools)':<25} {len(MINIMAL_TOOLS):>6} {'0':>5} "
          f"{minimal_tokens:>8} {minimal_bytes:>8}")
    print(f"  {'On-demand trimmed':<25} {len(called_names):>6} {'0':>5} "
          f"{ondemand_tokens:>8} {ondemand_bytes:>8}")
    print()
    print(f"  Full → Minimal savings: {full_tokens - minimal_tokens} tokens "
          f"({(1 - minimal_tokens/full_tokens)*100:.0f}%)")
    print(f"  Full → On-demand savings: {full_tokens - ondemand_tokens} tokens "
          f"({(1 - ondemand_tokens/full_tokens)*100:.0f}%)")
    ratio = full_tokens / minimal_tokens if minimal_tokens else 0
    print(f"  Full / Minimal ratio: {ratio:.1f}x")
    print(f"  (External claim: Claude Code 2.1x Pi; not measured here)")
    print()

    # Part B: Never-called tool share
    print("Part B: Never-Called Tool Share (FIXTURE usage log)")
    print("-" * 60)

    never_called = [t for t in FULL_TOOLS if t["name"] not in called_names]
    never_called_text = "\n".join(format_tool_def(t) for t in never_called)
    never_called_tokens = count_tokens(never_called_text)
    tools_only_text = "\n".join(format_tool_def(t) for t in FULL_TOOLS)
    tools_only_tokens = count_tokens(tools_only_text)
    never_pct = never_called_tokens / tools_only_tokens * 100 if tools_only_tokens else 0

    print(f"  Tools in catalog:     {len(FULL_TOOLS)}")
    print(f"  Tools actually called: {len(called_names)}")
    print(f"  Never called:          {len(never_called)}")
    print(f"  Never-called def tokens: {never_called_tokens} of {tools_only_tokens} "
          f"({never_pct:.0f}%)")
    print(f"  (External claim: 31% from unused definitions; this is a FIXTURE share)")
    print()

    never_names = sorted(t["name"] for t in never_called)
    print(f"  Never-called tools ({len(never_names)}):")
    for n in never_names:
        print(f"    - {n}")
    print()

    # MCP schema overhead
    mcp_text = "\n".join(format_mcp_schema(m) for m in MCP_SCHEMAS)
    mcp_tokens = count_tokens(mcp_text)
    print(f"  MCP schema overhead: {mcp_tokens} tokens ({len(MCP_SCHEMAS)} servers)")
    print(f"  (External claim: ~36k for 6 MCP servers; this is {mcp_tokens} for 3 fixture servers)")
    print()

    # 3-turn modeled cost
    print("Part C: Modeled 3-Turn Session Cost (MODELED)")
    print("-" * 60)
    turns = 3
    for label, tok in [("Full", full_tokens), ("Minimal", minimal_tokens),
                        ("On-demand", ondemand_tokens)]:
        total = tok * turns
        print(f"  {label:<20} {tok:>6} × {turns} turns = {total:>7} tokens")
    print(f"\n  (External claim: 58k→10k per cold turn; not measured here)")
    print()

    print("Conclusion:")
    print(f"  Full catalog: {full_tokens} tokens ({len(FULL_TOOLS)} tools + "
          f"{len(MCP_SCHEMAS)} MCP).")
    print(f"  Minimal: {minimal_tokens} tokens ({(1 - minimal_tokens/full_tokens)*100:.0f}% smaller).")
    print(f"  On-demand: {ondemand_tokens} tokens ({(1 - ondemand_tokens/full_tokens)*100:.0f}% smaller).")
    print(f"  Never-called share: {never_pct:.0f}% of tool definition tokens (FIXTURE).")
    print(f"  CAVEAT: Fixture catalogs, not real Claude Code tool lists.")

    summary = {
        "experiment": "117_harness_tax",
        "simulated": False,
        "external_claims_only": True,
        "full_tools": len(FULL_TOOLS),
        "full_mcp": len(MCP_SCHEMAS),
        "full_tokens": full_tokens,
        "minimal_tokens": minimal_tokens,
        "ondemand_tokens": ondemand_tokens,
        "full_minimal_ratio": round(ratio, 2),
        "never_called_count": len(never_called),
        "never_called_pct": round(never_pct, 1),
        "mcp_tokens": mcp_tokens,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()
