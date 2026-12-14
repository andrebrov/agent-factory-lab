#!/usr/bin/env python3
"""
Experiment 133: Idle and Loop Token Guard
===========================================

Modeled token cost comparison for three strategies after a long session:
  (a) resume — cached prefix reused
  (b) /compact — reads whole conversation to write summary
  (c) /clear + handoff file — fresh start with structured handoff

Also: /loop cost (reruns on timer while idle).

Pre-declared assumptions stated. Cache price ~1/8 is an OpenRouter claim.
No Claude Code, /usage, or real cache. All costs MODELED.

MODELED: arithmetic on stated parameters.
"""
import json, os, argparse


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


# ── Pre-declared assumptions ─────────────────────────────────────────
# Stated before calculation.

CONVERSATION_TOKENS = 200_000
SYSTEM_PROMPT_TOKENS = 1_500
COMPACT_SUMMARY_TOKENS = 3_000
HANDOFF_FILE_TOKENS = 200
FOLLOWUP_QUESTIONS = 3
FOLLOWUP_TOKENS_EACH = 500
OUTPUT_TOKENS_PER_TURN = 800

CACHE_FRACTION = 1 / 8  # claim: cached input costs ~1/8 of fresh input
FRESH_INPUT_PRICE_PER_1K = 0.003  # $/1K input (fixture rate, not real)
OUTPUT_PRICE_PER_1K = 0.015

LOOP_INTERVAL_MINUTES = 5
LOOP_IDLE_HOURS = 2
LOOP_CHECK_TOKENS = 300  # small status check per loop


def modeled_cost(fresh_input: int, cached_input: int, output: int) -> float:
    fresh_cost = fresh_input / 1000 * FRESH_INPUT_PRICE_PER_1K
    cached_cost = cached_input / 1000 * FRESH_INPUT_PRICE_PER_1K * CACHE_FRACTION
    output_cost = output / 1000 * OUTPUT_PRICE_PER_1K
    return fresh_cost + cached_cost + output_cost


def main():
    parser = argparse.ArgumentParser(description="Experiment 133")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken" if has_tiktoken else "word-est"

    print("=" * 70)
    print("EXPERIMENT 133: Idle and Loop Token Guard")
    print("=" * 70)
    print("ALL COSTS MODELED. No Claude Code, /usage, or real cache.")
    print(f"Cache fraction: {CACHE_FRACTION:.3f} (OpenRouter claim, not measured).")
    print()

    print("Pre-declared assumptions:")
    print(f"  Conversation: {CONVERSATION_TOKENS:,} tokens")
    print(f"  System prompt: {SYSTEM_PROMPT_TOKENS:,} tokens")
    print(f"  Compact summary: {COMPACT_SUMMARY_TOKENS:,} tokens")
    print(f"  Handoff file: {HANDOFF_FILE_TOKENS:,} tokens")
    print(f"  Follow-up questions: {FOLLOWUP_QUESTIONS} × {FOLLOWUP_TOKENS_EACH} tokens")
    print(f"  Output per turn: {OUTPUT_TOKENS_PER_TURN} tokens")
    print(f"  Fresh input: ${FRESH_INPUT_PRICE_PER_1K}/1K, cache: {CACHE_FRACTION:.3f}× fresh")
    print(f"  Output: ${OUTPUT_PRICE_PER_1K}/1K")
    print()

    # Strategy A: Resume (cache hit on prefix)
    # First follow-up: system + full convo is cached, fresh = new user message
    resume_total_input = 0
    resume_total_cached = 0
    resume_total_output = 0
    for i in range(FOLLOWUP_QUESTIONS):
        fresh = FOLLOWUP_TOKENS_EACH
        cached = SYSTEM_PROMPT_TOKENS + CONVERSATION_TOKENS + (i * (FOLLOWUP_TOKENS_EACH + OUTPUT_TOKENS_PER_TURN))
        resume_total_input += fresh
        resume_total_cached += cached
        resume_total_output += OUTPUT_TOKENS_PER_TURN

    # Strategy B: /compact (reads full conversation, writes summary, then follow-ups)
    compact_read_input = CONVERSATION_TOKENS  # reads full convo
    compact_read_output = COMPACT_SUMMARY_TOKENS
    compact_fu_input = 0
    compact_fu_cached = 0
    compact_fu_output = 0
    for i in range(FOLLOWUP_QUESTIONS):
        fresh = FOLLOWUP_TOKENS_EACH
        cached = SYSTEM_PROMPT_TOKENS + COMPACT_SUMMARY_TOKENS + (i * (FOLLOWUP_TOKENS_EACH + OUTPUT_TOKENS_PER_TURN))
        compact_fu_input += fresh
        compact_fu_cached += cached
        compact_fu_output += OUTPUT_TOKENS_PER_TURN

    # Strategy C: /clear + handoff (fresh start)
    clear_total_input = 0
    clear_total_cached = 0
    clear_total_output = 0
    for i in range(FOLLOWUP_QUESTIONS):
        fresh = FOLLOWUP_TOKENS_EACH
        cached = SYSTEM_PROMPT_TOKENS + HANDOFF_FILE_TOKENS + (i * (FOLLOWUP_TOKENS_EACH + OUTPUT_TOKENS_PER_TURN))
        clear_total_input += fresh
        clear_total_cached += cached
        clear_total_output += OUTPUT_TOKENS_PER_TURN

    # Costs
    resume_cost = modeled_cost(resume_total_input, resume_total_cached, resume_total_output)
    compact_cost = (modeled_cost(compact_read_input, 0, compact_read_output) +
                    modeled_cost(compact_fu_input, compact_fu_cached, compact_fu_output))
    clear_cost = modeled_cost(clear_total_input, clear_total_cached, clear_total_output)

    print("Strategy Comparison (3 follow-up questions after long session):")
    print("-" * 60)
    print(f"  {'Strategy':<25} {'Fresh in':>10} {'Cached in':>10} {'Output':>8} {'Cost':>8}")
    print(f"  {'-' * 55}")
    print(f"  {'Resume (cache hit)':<25} {resume_total_input:>10,} {resume_total_cached:>10,} "
          f"{resume_total_output:>8,} ${resume_cost:>6.4f}")
    print(f"  {'/compact + follow-ups':<25} {compact_read_input + compact_fu_input:>10,} "
          f"{compact_fu_cached:>10,} {compact_read_output + compact_fu_output:>8,} "
          f"${compact_cost:>6.4f}")
    print(f"  {'/clear + handoff':<25} {clear_total_input:>10,} {clear_total_cached:>10,} "
          f"{clear_total_output:>8,} ${clear_cost:>6.4f}")
    print()

    cheapest = min(resume_cost, compact_cost, clear_cost)
    for label, cost in [("Resume", resume_cost), ("/compact", compact_cost), ("/clear+handoff", clear_cost)]:
        vs = "cheapest" if cost == cheapest else f"{cost/cheapest:.1f}× cheapest"
        print(f"  {label}: ${cost:.4f} ({vs})")
    print()

    # /loop cost
    loop_iterations = int(LOOP_IDLE_HOURS * 60 / LOOP_INTERVAL_MINUTES)
    loop_total_fresh = loop_iterations * LOOP_CHECK_TOKENS
    loop_total_cached = 0
    for i in range(loop_iterations):
        loop_total_cached += SYSTEM_PROMPT_TOKENS + (i * (LOOP_CHECK_TOKENS + 100))
    loop_total_output = loop_iterations * 100
    loop_cost = modeled_cost(loop_total_fresh, loop_total_cached, loop_total_output)

    print(f"/loop cost (idle {LOOP_IDLE_HOURS}h, every {LOOP_INTERVAL_MINUTES}min):")
    print(f"  Iterations: {loop_iterations}")
    print(f"  Fresh input: {loop_total_fresh:,} tokens")
    print(f"  Cached input: {loop_total_cached:,} tokens")
    print(f"  Output: {loop_total_output:,} tokens")
    print(f"  MODELED cost: ${loop_cost:.4f}")
    print()

    print("Conclusion (ALL MODELED):")
    print(f"  Resume: ${resume_cost:.4f} (cheapest if cache holds).")
    print(f"  /compact: ${compact_cost:.4f} (reads full convo first).")
    print(f"  /clear+handoff: ${clear_cost:.4f} (small context restart).")
    print(f"  /loop idle 2h: ${loop_cost:.4f}.")
    print(f"  CAVEAT: Modeled with fixture rates and stated cache fraction.")
    print(f"  Cannot measure real Claude plan usage or actual cache behavior.")

    summary = {
        "experiment": "133_idle_loop_guard",
        "simulated": True,
        "all_modeled": True,
        "conversation_tokens": CONVERSATION_TOKENS,
        "resume_cost": round(resume_cost, 6),
        "compact_cost": round(compact_cost, 6),
        "clear_cost": round(clear_cost, 6),
        "loop_cost": round(loop_cost, 6),
        "loop_iterations": loop_iterations,
        "cache_fraction": CACHE_FRACTION,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()
