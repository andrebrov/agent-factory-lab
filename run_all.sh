#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=============================================="
echo "Agent Factory Lab — Running All Experiments"
echo "=============================================="
echo ""

# Refuse before any experiment or installation if this interpreter lacks pytest.
python3 -c "import pytest" 2>/dev/null || {
    echo "pytest is required. Install it with: python3 -m pip install pytest" >&2
    exit 1
}

# Install tiktoken if not already available
python3 -c "import tiktoken" 2>/dev/null || {
    echo "Installing tiktoken..."
    pip3 install --quiet tiktoken
}

# Verify sample codebase tests fail (they should — bugs are seeded)
echo "── Verifying sample codebase (expect 10 failures) ──"
cd experiments/sample_codebase
python3 -m pytest test_mathlib.py -v --tb=line 2>&1 | tail -15 || true
echo ""

# Verify fixed version passes
echo "── Verifying fixed codebase (expect 10 passes) ──"
cp mathlib_fixed.py mathlib_fixed_check.py
python3 -c "
import importlib.util, sys
spec = importlib.util.spec_from_file_location('mathlib', 'mathlib_fixed.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
assert mod.factorial(5) == 120
assert mod.fibonacci(10) == 55
assert mod.is_prime(7) == True
assert mod.clamp(-5, 0, 10) == 0
print('All spot-checks pass on fixed version.')
"
rm -f mathlib_fixed_check.py
cd ../..
echo ""

echo "── Experiment 1: Writer/Reviewer Pipeline ──"
python3 experiments/01_writer_reviewer/run.py
echo ""

echo "── Experiment 2: Model Routing Cost ──"
python3 experiments/02_model_routing/run.py
echo ""

echo "── Experiment 3: Batched Tool Calls ──"
python3 experiments/03_batched_tool_calls/run.py
echo ""

echo "── Experiment 4: Prompt Caching ──"
python3 experiments/04_prompt_caching/run.py
echo ""

echo "── Experiment 5: Session Layer & Pane Control ──"
python3 experiments/05_session_layer/run.py
echo ""

echo "── Experiment 6: SuperPlane State Machine ──"
python3 experiments/06_superplane/run.py
echo ""

echo "── Experiment 7: Review Round Cap ──"
python3 experiments/07_review_round_cap/run.py
echo ""

echo "── Experiment 8: Bug Priority Gate ──"
python3 experiments/08_bug_priority_gate/run.py
echo ""

echo "── Experiment 9: Reviewer Scoring ──"
python3 experiments/09_reviewer_scoring/run.py
echo ""

echo "── Experiment 10: Stop Hook ──"
python3 experiments/10_stop_hook/run.py
echo ""

echo "── Experiment 11: Mutation Check ──"
python3 experiments/11_mutation_check/run.py
echo ""

echo "── Experiment 12: HANDOFF.md Context ──"
python3 experiments/12_handoff_context/run.py
echo ""

echo "── Experiment 13: Correction → Skill ──"
python3 experiments/13_correction_to_skill/run.py
echo ""

echo "── Experiment 14: AGENTS.md Pattern ──"
python3 experiments/14_agents_md_pattern/run.py
echo ""

echo "── Experiment 15: Stop on Verification ──"
python3 experiments/15_stop_on_verification/run.py
echo ""

echo "── Experiment 16: Agent Races ──"
python3 experiments/16_agent_races/run.py
echo ""

echo "── Experiment 17: Remote VM Sessions ──"
python3 experiments/17_remote_vm_sessions/run.py
echo ""

echo "── Experiment 18: Firecracker microVM Cost ──"
python3 experiments/18_firecracker_microvm/run.py
echo ""

echo "── Experiment 19: Host-Held Secrets ──"
python3 experiments/19_agents_sandbox/run.py
echo ""

echo "── Experiment 20: Isolation Tiers (Bubblewrap) ──"
python3 experiments/20_isolation_tiers/run.py
echo ""

echo "── Experiment 21: Booby-Trap Scanner ──"
python3 experiments/21_booby_trap_scanner/run.py
echo ""

echo "── Experiment 22: Lizard microVM Cost ──"
python3 experiments/22_lizard_microvm/run.py
echo ""

echo "── Experiment 23: Snapshot/Restore ──"
python3 experiments/23_snapshot_restore/run.py
echo ""

echo "── Experiment 24: forgerun Architecture ──"
python3 experiments/24_forgerun_local/run.py
echo ""

echo "── Experiment 25: Durable Harness ──"
python3 experiments/25_durable_harness/run.py
echo ""

echo "── Experiment 26: Risk-Routed Sandbox ──"
python3 experiments/26_risk_routed_sandbox/run.py
echo ""

echo "── Experiment 27: TokenEconomizer ──"
python3 experiments/27_token_economizer/run.py
echo ""

echo "── Experiment 28: Message Threads ──"
python3 experiments/28_message_threads/run.py
echo ""

echo "── Experiment 29: AGENTS.md Check ──"
python3 experiments/29_agents_md_check/run.py
echo ""

echo "── Experiment 30: Verifier-Only Lane ──"
python3 experiments/30_verifier_only_lane/run.py
echo ""

echo "── Experiment 31: Repo Map ──"
python3 experiments/31_repo_map/run.py
echo ""

echo "── Experiment 32: Handoff Accept ──"
python3 experiments/32_handoff_accept/run.py
echo ""

echo "── Experiment 33: Write/Review Router ──"
python3 experiments/33_write_review_router/run.py
echo ""

echo "── Experiment 34: Cache-Monotonic Prefix ──"
python3 experiments/34_cache_monotonic/run.py
echo ""

echo "── Experiment 35: Status Notes ──"
python3 experiments/35_status_notes/run.py
echo ""

echo "── Experiment 36: Session Migrate ──"
python3 experiments/36_session_migrate/run.py
echo ""

echo "── Experiment 37: Fresh Reviewer ──"
python3 experiments/37_fresh_reviewer/run.py
echo ""

echo "── Experiment 38: Generated Handoff ──"
python3 experiments/38_generated_handoff/run.py
echo ""

echo "── Experiment 39: Fold-and-Restore ──"
python3 experiments/39_fold_restore/run.py
echo ""

echo "── Experiment 40: Superagent Eval Gate ──"
python3 experiments/40_superagent_eval_gate/run.py
echo ""

echo "── Experiment 41: Subagent Spawn ──"
python3 experiments/41_subagent_spawn/run.py
echo ""

echo "── Experiment 42: Tokens per Task ──"
python3 experiments/42_tokens_per_task/run.py
echo ""

echo "── Experiment 43: Mailbox Review ──"
python3 experiments/43_mailbox_review/run.py
echo ""

echo "── Experiment 44: Pane Guard ──"
python3 experiments/44_pane_guard/run.py
echo ""

echo "── Experiment 45: Blocking Reviewer ──"
python3 experiments/45_blocking_reviewer/run.py
echo ""

echo "── Experiment 46: Discovery Tokens ──"
python3 experiments/46_discovery_tokens/run.py
echo ""

echo "── Experiment 47: Combined Changes Gate ──"
python3 experiments/47_combined_changes/run.py
echo ""

echo "── Experiment 48: Stale Instruction Guard ──"
python3 experiments/48_stale_instruction/run.py
echo ""

echo "── Experiment 49: MCP Tool Audit ──"
python3 experiments/49_mcp_tool_audit/run.py
echo ""

echo "── Experiment 50: Needs Human Queue ──"
python3 experiments/50_needs_human/run.py
echo ""

echo "── Experiment 51: Compact Dashboard ──"
python3 experiments/51_compact_dashboard/run.py
echo ""

echo "── Experiment 52: Proof of Done ──"
python3 experiments/52_proof_of_done/run.py
echo ""

echo "── Experiment 53: Cross-Agent Review ──"
python3 experiments/53_cross_agent_review/run.py
echo ""

echo "── Experiment 54: Resume After Restart ──"
python3 experiments/54_resume_after_restart/run.py
echo ""

echo "── Experiment 55: Mistake-to-Rule ──"
python3 experiments/55_mistake_to_rule/run.py
echo ""

echo "── Experiment 56: Harden the Judge ──"
python3 experiments/56_harden_judge/run.py
echo ""

echo "── Experiment 57: Token Controller ──"
python3 experiments/57_token_controller/run.py
echo ""

echo "── Experiment 58: Ownership Cards ──"
python3 experiments/58_ownership_cards/run.py
echo ""

echo "── Experiment 59: Handoff vs Compact ──"
python3 experiments/59_handoff_vs_compact/run.py
echo ""

echo "── Experiment 60: Watcher Gate ──"
python3 experiments/60_watcher_gate/run.py
echo ""

echo "── Experiment 61: Plan Gate ──"
python3 experiments/61_plan_gate/run.py
echo ""

echo "── Experiment 62: Untrusted Repo Gate ──"
python3 experiments/62_untrusted_repo_gate/run.py
echo ""

echo "── Experiment 63: Cache-Hit Tracking ──"
python3 experiments/63_cache_hit_tracking/run.py
echo ""

echo "── Experiment 64: Needs You View ──"
python3 experiments/64_needs_you_view/run.py
echo ""

echo "── Experiment 65: Agent Inbox ──"
python3 experiments/65_agent_inbox/run.py
echo ""

echo "── Experiment 66: Token Budget ──"
python3 experiments/66_token_budget/run.py
echo ""

echo "── Experiment 67: Branch Review ──"
python3 experiments/67_branch_review/run.py
echo ""

echo "── Experiment 68: Token Policy ──"
python3 experiments/68_token_policy/run.py
echo ""

echo "── Experiment 69: Done Test Count ──"
python3 experiments/69_done_test_count/run.py
echo ""

echo "── Experiment 70: Shared Repo Map ──"
python3 experiments/70_shared_repo_map/run.py
echo ""

echo "── Experiment 71: No Nested Waits ──"
python3 experiments/71_no_nested_waits/run.py
echo ""

echo "── Experiment 72: Role Tool Budget ──"
python3 experiments/72_role_tool_budget/run.py
echo ""

echo "── Experiment 73: Map + Who's Working ──"
python3 experiments/73_map_whos_working/run.py
echo ""

echo "── Experiment 74: Regression Gate ──"
python3 experiments/74_regression_gate/run.py
echo ""

echo "── Experiment 75: Cache Hygiene ──"
python3 experiments/75_cache_hygiene/run.py
echo ""

echo "── Experiment 76: Lane Safety ──"
python3 experiments/76_lane_safety/run.py
echo ""

echo "── Experiment 77: Lead Helpers ──"
python3 experiments/77_lead_helpers/run.py
echo ""

echo "── Experiment 78: Cost per PR ──"
python3 experiments/78_cost_per_pr/run.py
echo ""

echo "── Experiment 79: Harness A/B ──"
python3 experiments/79_harness_ab/run.py
echo ""

echo "── Experiment 80: Tests Must Fail ──"
python3 experiments/80_tests_must_fail/run.py
echo ""

echo "── Experiment 81: Repo Map Large ──"
python3 experiments/81_repo_map_large/run.py
echo ""

echo "── Experiment 82: Clean Untrusted ──"
python3 experiments/82_clean_untrusted/run.py
echo ""

echo "── Experiment 83: Rex Restart ──"
python3 experiments/83_rex_restart/run.py
echo ""

echo "── Experiment 84: Cache Policy ──"
python3 experiments/84_cache_policy/run.py
echo ""

echo "── Experiment 85: Modern Web Guidance ──"
python3 experiments/85_modern_web_guidance/run.py
echo ""

echo "── Experiment 86: Docs vs Code ──"
python3 experiments/86_docs_vs_code/run.py
echo ""

echo "── Experiment 87: Pane Notes ──"
python3 experiments/87_pane_notes/run.py
echo ""

echo "── Experiment 88: Different Reviewer ──"
python3 experiments/88_different_reviewer/run.py
echo ""

echo "── Experiment 89: CoW Worktrees ──"
python3 experiments/89_cow_worktrees/run.py
echo ""

echo "── Experiment 90: Locked Tests ──"
python3 experiments/90_locked_tests/run.py
echo ""

echo "── Experiment 91: Instruction Checklist ──"
python3 experiments/91_instruction_checklist/run.py
echo ""

echo "── Experiment 92: Measure Before Trim ──"
python3 experiments/92_measure_before_trim/run.py
echo ""

echo "── Experiment 93: Second Model Reviewer ──"
python3 experiments/93_second_model_reviewer/run.py
echo ""

echo "── Experiment 94: Map-First Reading ──"
python3 experiments/94_map_first_reading/run.py
echo ""

echo "── Experiment 95: Pinned Skills ──"
python3 experiments/95_pinned_skills/run.py
echo ""

echo "── Experiment 96: Resource Limit ──"
python3 experiments/96_resource_limit/run.py
echo ""

echo "── Experiment 97: Large File Hook ──"
python3 experiments/97_large_file_hook/run.py
echo ""

echo "── Experiment 98: Overhead Audit ──"
python3 experiments/98_overhead_audit/run.py
echo ""

echo "── Experiment 99: Block Test Tamper ──"
python3 experiments/99_block_test_tamper/run.py
echo ""

echo "── Experiment 100: File Overlap ──"
python3 experiments/100_file_overlap/run.py
echo ""

echo "── Experiment 101: Context Waste ──"
python3 experiments/101_context_waste/run.py
echo ""

echo "── Experiment 102: Rex-Pack Delegation ──"
python3 experiments/102_rex_pack/run.py
echo ""

echo "── Experiment 103: KEEP/MOVE/CUT Audit ──"
python3 experiments/103_keep_move_cut/run.py
echo ""

echo "── Experiment 104: Try Several, Keep Winner ──"
python3 experiments/104_try_several/run.py
echo ""

echo "── Experiment 105: Rex Phone + One Pane ──"
python3 experiments/105_rex_phone_pane/run.py
echo ""

echo "── Experiment 106: Survive Compaction + PR Cost ──"
python3 experiments/106_survive_compaction/run.py
echo ""

echo "── Experiment 107: Review Gate + Hook Re-Check ──"
python3 experiments/107_review_gate_handoff/run.py
echo ""

echo "── Experiment 108: Cap Tool Output ──"
python3 experiments/108_cap_tool_output/run.py
echo ""

echo "── Experiment 109: Restore Sessions ──"
python3 experiments/109_restore_sessions/run.py
echo ""

echo "── Experiment 110: Fresh-Context Review ──"
python3 experiments/110_fresh_context_review/run.py
echo ""

echo "── Experiment 111: Cut Per-Call Payload ──"
python3 experiments/111_cut_per_call/run.py
echo ""

echo "── Experiment 112: Save Session IDs ──"
python3 experiments/112_save_session_ids/run.py
echo ""

echo "── Experiment 113: Veto Gate + Compaction ──"
python3 experiments/113_veto_and_compact/run.py
echo ""

echo "── Experiment 114: Trusted Resume Records ──"
python3 experiments/114_trusted_resume/run.py
echo ""

echo "── Experiment 115: Cache Hit-Rate + Worker Offload ──"
python3 experiments/115_cache_hit_rate/run.py
echo ""

echo "── Experiment 116: Repo Harness Audit ──"
python3 experiments/116_repo_harness_audit/run.py
echo ""

echo "── Experiment 117: Harness Tax ──"
python3 experiments/117_harness_tax/run.py
echo ""

echo "── Experiment 118: Stale Docs + Done-Check ──"
python3 experiments/118_stale_docs/run.py
echo ""

echo "── Experiment 119: Idle Parent ──"
python3 experiments/119_idle_parent/run.py
echo ""

echo "── Experiment 120: Shared Quota ──"
python3 experiments/120_shared_quota/run.py
echo ""

echo "── Experiment 121: Rulebook Growth ──"
python3 experiments/121_rulebook_growth/run.py
echo ""

echo "── Experiment 122: Regression Watcher ──"
python3 experiments/122_regression_watcher/run.py
echo ""

echo "── Experiment 123: Ticket Budget ──"
python3 experiments/123_ticket_budget/run.py
echo ""

echo "── Experiment 124: Bulky Output + Hygiene ──"
python3 experiments/124_bulky_output/run.py
echo ""

echo "── Experiment 125: Review Triage ──"
python3 experiments/125_review_triage/run.py
echo ""

echo "── Experiment 126: Usage Alert + Handoff ──"
python3 experiments/126_usage_alert_handoff/run.py
echo ""

echo "── Experiment 127: Worktree Isolation ──"
python3 experiments/127_worktree_isolation/run.py
echo ""

echo "── Experiment 128: Path Validator ──"
python3 experiments/128_path_validator/run.py
echo ""

echo "── Experiment 129: Tool-Call Ledger ──"
python3 experiments/129_tool_call_ledger/run.py
echo ""

echo "── Experiment 130: Merge Lane + Tripwire ──"
python3 experiments/130_merge_lane/run.py
echo ""

echo "── Experiment 131: Nested AGENTS.md ──"
python3 experiments/131_nested_agents/run.py
echo ""

echo "── Experiment 132: Path Leases + Resume ──"
python3 experiments/132_path_leases/run.py
echo ""

echo "── Experiment 133: Idle/Loop Token Guard ──"
python3 experiments/133_idle_loop_guard/run.py
echo ""

echo "── Experiment 134: Hook/Instruction Check ──"
python3 experiments/134_hook_check/run.py
echo ""

echo "── Experiment 135: Workspace Setup ──"
python3 experiments/135_workspace_setup/run.py
echo ""

echo "── Experiment 136: Review Evals ──"
python3 experiments/136_review_evals/run.py
echo ""

echo "── Experiment 137: Architecture Tests ──"
python3 experiments/137_arch_tests/run.py
echo ""

echo "=============================================="
echo "All 137 experiments complete. See results.json"
echo "in each experiment directory and REPORT.md"
echo "for the summary."
echo "=============================================="

# Rebuild docs/ from REPORT.md so the site stays in sync
echo ""
echo "Rebuilding docs/ from REPORT.md..."
python3 scripts/build_docs.py
