#!/usr/bin/env python3
"""Prompt-Cache Pause Audit: analyze cache hit rate and cache-break waste
from Claude Code/Codex session JSON output."""

import json
import sys
import os

def audit_session(session_path: str) -> dict:
    with open(session_path) as f:
        data = json.load(f)
    
    usage = data.get("usage", {})
    iterations = usage.get("iterations", [])
    model_usage = data.get("modelUsage", {})
    
    total_input = usage.get("input_tokens", 0)
    total_cache_read = usage.get("cache_read_input_tokens", 0)
    total_cache_create = usage.get("cache_creation_input_tokens", 0)
    total_output = usage.get("output_tokens", 0)
    
    total_prompt_tokens = total_input + total_cache_read + total_cache_create
    cache_hit_rate = total_cache_read / total_prompt_tokens if total_prompt_tokens > 0 else 0
    
    cache_create_pct = total_cache_create / total_prompt_tokens if total_prompt_tokens > 0 else 0
    
    cache_break_waste = 0
    if len(iterations) > 1:
        for i, it in enumerate(iterations[1:], 1):
            it_cache_create = it.get("cache_creation_input_tokens", 0)
            it_cache_read = it.get("cache_read_input_tokens", 0)
            if it_cache_create > it_cache_read * 0.5:
                cache_break_waste += it_cache_create
    
    waste_pct = cache_break_waste / total_prompt_tokens if total_prompt_tokens > 0 else 0
    
    per_iteration = []
    for i, it in enumerate(iterations):
        it_input = it.get("input_tokens", 0)
        it_cache_read = it.get("cache_read_input_tokens", 0)
        it_cache_create = it.get("cache_creation_input_tokens", 0)
        it_total = it_input + it_cache_read + it_cache_create
        it_hit_rate = it_cache_read / it_total if it_total > 0 else 0
        per_iteration.append({
            "iteration": i,
            "input_tokens": it_input,
            "cache_read_tokens": it_cache_read,
            "cache_create_tokens": it_cache_create,
            "total_prompt_tokens": it_total,
            "cache_hit_rate": round(it_hit_rate, 4),
            "cache_break": it_cache_create > it_cache_read * 0.5 if i > 0 else False,
        })
    
    return {
        "session_id": data.get("session_id", "?"),
        "num_turns": data.get("num_turns", "?"),
        "total_cost_usd": data.get("total_cost_usd", "?"),
        "total_input_tokens": total_input,
        "total_cache_read_tokens": total_cache_read,
        "total_cache_create_tokens": total_cache_create,
        "total_output_tokens": total_output,
        "total_prompt_tokens": total_prompt_tokens,
        "cache_hit_rate": round(cache_hit_rate, 4),
        "cache_creation_pct": round(cache_create_pct, 4),
        "cache_break_waste_tokens": cache_break_waste,
        "cache_break_waste_pct": round(waste_pct, 4),
        "iterations": per_iteration,
        "models": list(model_usage.keys()),
    }

def audit_directory(dir_path: str) -> list:
    results = []
    for f in sorted(os.listdir(dir_path)):
        if f.endswith(".json"):
            try:
                result = audit_session(os.path.join(dir_path, f))
                result["file"] = f
                results.append(result)
            except (json.JSONDecodeError, KeyError) as e:
                results.append({"file": f, "error": str(e)})
    return results

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: cache_auditor.py <session.json|directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    if os.path.isdir(target):
        results = audit_directory(target)
        print(json.dumps(results, indent=2))
    else:
        result = audit_session(target)
        print(json.dumps(result, indent=2))
