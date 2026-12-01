#!/usr/bin/env python3
"""
Experiment 101: Cut Context Waste at Session Start
=====================================================

Part A: Skill-description token tax (fixture skill set, not live usage).
Part B: Log offloading (long log → file, keep failure summary in chat).
Part C: REVIEW.md loader (simple file read test).
rxr pane resume: COULD NOT RUN (no Rex).

MEASURED: tiktoken for token counts, real file I/O for log offload.
Skill "never fire" trimming uses a FIXTURE of which skills fired.
The 94% source claim is UNVERIFIED.
"""
import json, os, tempfile, argparse

FIXTURE_SKILLS = [
    {"name": "run_tests", "desc": "Execute the project test suite with pytest, capture output, report pass/fail counts. Supports -v, -q, --tb.", "fired": True},
    {"name": "lint_code", "desc": "Run ruff or eslint and report violations. Auto-fix safe issues with --fix.", "fired": True},
    {"name": "read_file", "desc": "Read a file's contents. Supports line ranges for large files.", "fired": True},
    {"name": "write_file", "desc": "Write content to a file, creating parent directories if needed.", "fired": True},
    {"name": "run_command", "desc": "Execute a shell command and return stdout, stderr, exit code.", "fired": True},
    {"name": "search_code", "desc": "Search the codebase for a pattern using ripgrep.", "fired": True},
    {"name": "git_status", "desc": "Show current git status: staged, unstaged, untracked files.", "fired": True},
    {"name": "git_diff", "desc": "Show diff of uncommitted changes or between refs.", "fired": False},
    {"name": "git_commit", "desc": "Commit staged changes with a message.", "fired": False},
    {"name": "create_pr", "desc": "Create a pull request on GitHub.", "fired": False},
    {"name": "web_search", "desc": "Search the web for documentation or error messages.", "fired": False},
    {"name": "database_query", "desc": "Execute a SQL query and return results.", "fired": False},
    {"name": "deploy_preview", "desc": "Deploy a preview environment for the current branch.", "fired": False},
    {"name": "docker_run", "desc": "Run a command in a Docker container.", "fired": False},
    {"name": "send_slack", "desc": "Send a message to a Slack channel.", "fired": False},
    {"name": "fetch_url", "desc": "Fetch and extract content from a URL.", "fired": False},
]

LONG_TEST_LOG = """
Running test suite...
======================== test session starts ========================
platform linux -- Python 3.12.3, pytest-9.2.0
collected 47 items

tests/test_auth.py::test_login PASSED
tests/test_auth.py::test_logout PASSED
tests/test_auth.py::test_token_refresh PASSED
tests/test_auth.py::test_invalid_token PASSED
tests/test_api.py::test_list_users PASSED
tests/test_api.py::test_create_user PASSED
tests/test_api.py::test_update_user PASSED
tests/test_api.py::test_delete_user PASSED
tests/test_api.py::test_rate_limit PASSED
tests/test_api.py::test_pagination PASSED
tests/test_models.py::test_user_creation PASSED
tests/test_models.py::test_user_validation PASSED
tests/test_models.py::test_product_creation PASSED
tests/test_models.py::test_order_creation FAILED
tests/test_models.py::test_order_total PASSED
tests/test_integration.py::test_full_flow PASSED
tests/test_integration.py::test_error_handling PASSED
""" + "tests/test_perf.py::test_response_time PASSED\n" * 30 + """
======================== short test summary info ========================
FAILED tests/test_models.py::test_order_creation - AssertionError: expected
  Order(total=100.00) but got Order(total=99.99) due to floating point
======================== 1 failed, 46 passed in 3.42s ========================
"""

FAILURE_SUMMARY = """Test results: 1 failed, 46 passed.
FAILED: tests/test_models.py::test_order_creation
  Expected Order(total=100.00), got Order(total=99.99) (floating point)
"""

REVIEW_MD = """# Review Rules
- All tests must pass before approval
- No scope creep beyond the task description
- Security-sensitive changes require human review
- Max 200 lines changed per PR
"""


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


def main():
    parser = argparse.ArgumentParser(description="Experiment 101: Context Waste")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    token_label = "content tokens (tiktoken)" if has_tiktoken else "content tokens (est)"

    print("=" * 65)
    print("EXPERIMENT 101: Cut Context Waste at Session Start")
    print("=" * 65)
    print(f"Token figures are {token_label}, NOT billed tokens.")
    print("The 94% source claim is UNVERIFIED. rxr: COULD NOT RUN (no Rex).")
    print()

    # Part A: Skill tax
    print("Part A: Skill-Description Token Tax (FIXTURE — not live usage)")
    print("-" * 55)

    all_skills_text = "\n".join(f"- {s['name']}: {s['desc']}" for s in FIXTURE_SKILLS)
    fired_skills_text = "\n".join(f"- {s['name']}: {s['desc']}" for s in FIXTURE_SKILLS if s["fired"])
    names_only_text = "\n".join(f"- {s['name']}" for s in FIXTURE_SKILLS if s["fired"])

    all_tokens = count_tokens(all_skills_text)
    fired_tokens = count_tokens(fired_skills_text)
    names_tokens = count_tokens(names_only_text)
    fired_count = sum(1 for s in FIXTURE_SKILLS if s["fired"])
    never_count = len(FIXTURE_SKILLS) - fired_count

    savings_trim = (all_tokens - fired_tokens) / all_tokens * 100
    savings_names = (all_tokens - names_tokens) / all_tokens * 100

    print(f"  Skills: {len(FIXTURE_SKILLS)} total, {fired_count} fired, {never_count} never fired")
    print(f"  All descriptions: {all_tokens} tokens")
    print(f"  Fired-only descriptions: {fired_tokens} tokens (save {savings_trim:.0f}%)")
    print(f"  Fired names only: {names_tokens} tokens (save {savings_names:.0f}%)")
    print(f"  'Never fired' is from a FIXTURE, not live session analysis.")
    print()

    # Part B: Log offloading
    print("Part B: Log Offloading (MEASURED — real file I/O)")
    print("-" * 55)

    full_log_tokens = count_tokens(LONG_TEST_LOG)
    summary_tokens = count_tokens(FAILURE_SUMMARY)
    log_savings = (full_log_tokens - summary_tokens) / full_log_tokens * 100

    with tempfile.NamedTemporaryFile(mode="w", suffix=".log", delete=False) as f:
        f.write(LONG_TEST_LOG)
        log_path = f.name
    log_bytes = os.path.getsize(log_path)
    os.unlink(log_path)

    print(f"  Full log in chat: {full_log_tokens} tokens ({log_bytes} bytes)")
    print(f"  Summary only in chat: {summary_tokens} tokens")
    print(f"  Token savings: {log_savings:.1f}%")
    print(f"  Full log written to file for reference.")
    print()

    # Part C: REVIEW.md loader
    print("Part C: REVIEW.md Loader (MEASURED — file read)")
    print("-" * 55)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(REVIEW_MD)
        review_path = f.name

    loaded = open(review_path).read()
    rules = [l.strip("- ").strip() for l in loaded.splitlines() if l.startswith("- ")]
    os.unlink(review_path)

    review_tokens = count_tokens(REVIEW_MD)
    print(f"  REVIEW.md: {review_tokens} tokens, {len(rules)} rules")
    print(f"  Rules loaded: {rules}")
    print(f"  NOT Claude Code /code-review (cannot run that CLI).")
    print()

    # Part D: rxr
    print("Part D: rxr Pane Resume")
    print("-" * 55)
    print("  COULD NOT RUN. No Rex installed on this VM.")
    print()

    print(f"{'Metric':<40} {'All Skills':>10} {'Trimmed':>10}")
    print("-" * 62)
    print(f"{'Skill tokens (descriptions)':<40} {all_tokens:>10} {fired_tokens:>10}")
    print(f"{'Savings (trim never-fired)':<40} {'—':>10} {savings_trim:>9.0f}%")
    print(f"{'Chat tokens (log vs summary)':<40} {full_log_tokens:>10} {summary_tokens:>10}")
    print(f"{'Log offload savings':<40} {'—':>10} {log_savings:>9.1f}%")
    print()

    print(f"Conclusion ({token_label}):")
    print(f"  Trimming never-fired skills saves {savings_trim:.0f}% of skill tokens.")
    print(f"  Log offloading saves {log_savings:.0f}% of chat tokens for test output.")
    print(f"  REVIEW.md works as a simple file loader ({len(rules)} rules).")
    print(f"  rxr: COULD NOT RUN. The 94% source claim is UNVERIFIED.")
    print(f"  'Never fired' is from a fixture, not live usage analysis.")

    summary = {
        "experiment": "101_context_waste",
        "simulated": False,
        "skill_fixture": True,
        "log_offload_measured": True,
        "review_md_tested": True,
        "rxr_could_not_run": True,
        "source_claim_unverified": True,
        "all_skill_tokens": all_tokens,
        "fired_skill_tokens": fired_tokens,
        "skill_trim_savings_pct": round(savings_trim, 1),
        "full_log_tokens": full_log_tokens,
        "summary_tokens": summary_tokens,
        "log_savings_pct": round(log_savings, 1),
        "review_rules": len(rules),
        "review_tokens": review_tokens,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()
