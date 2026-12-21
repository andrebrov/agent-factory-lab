#!/usr/bin/env python3
"""Compaction/No-Write Livelock Governor.
Monitors session event streams for consecutive read/compact cycles with
zero file writes and zero novel tool results. Detects livelock patterns."""

import json
import sys
from collections import deque

class LivelockGovernor:
    def __init__(self, window_size: int = 5, max_no_write_streak: int = 8):
        self.window_size = window_size
        self.max_no_write_streak = max_no_write_streak
        self.recent_tools = deque(maxlen=window_size)
        self.seen_signatures = set()
        self.write_count = 0
        self.total_steps = 0
        self.no_write_streak = 0
        self.last_write_step = -1
        self.compaction_count = 0
        self.detection_step = None
        self.detection_reason = None
    
    def process_event(self, event: dict) -> dict:
        self.total_steps += 1
        tool = event.get("tool", "unknown")
        target = event.get("target", "")
        args_hash = event.get("args_summary", "")
        is_write = event.get("is_write", False)
        is_compaction = event.get("is_compaction", False)
        has_novel_result = event.get("has_novel_result", True)
        
        sig = f"{tool}:{target}:{args_hash}"
        is_novel_sig = sig not in self.seen_signatures
        self.seen_signatures.add(sig)
        
        if is_compaction:
            self.compaction_count += 1
        
        if is_write:
            self.write_count += 1
            self.no_write_streak = 0
            self.last_write_step = self.total_steps
        else:
            self.no_write_streak += 1
        
        self.recent_tools.append({
            "step": self.total_steps,
            "sig": sig,
            "is_novel_sig": is_novel_sig,
            "is_write": is_write,
            "is_compaction": is_compaction,
            "has_novel_result": has_novel_result,
        })
        
        livelock = False
        reason = None
        
        if len(self.recent_tools) >= self.window_size:
            recent = list(self.recent_tools)
            all_non_novel = all(not e["is_novel_sig"] for e in recent)
            all_non_write = all(not e["is_write"] for e in recent)
            all_stale_results = all(not e["has_novel_result"] for e in recent)
            has_compaction = any(e["is_compaction"] for e in recent)
            
            if all_non_novel and all_non_write:
                livelock = True
                reason = f"Window of {self.window_size} steps: all repeated signatures, zero writes"
            
            if has_compaction and all_stale_results and all_non_write:
                livelock = True
                reason = f"Compaction-eviction re-read loop: compaction + stale results + no writes in window"
        
        if self.no_write_streak >= self.max_no_write_streak:
            recent = list(self.recent_tools)
            if len(recent) >= 3:
                unique_sigs = len(set(e["sig"] for e in recent))
                if unique_sigs <= 2:
                    livelock = True
                    reason = f"No-write streak of {self.no_write_streak} with only {unique_sigs} unique tool signatures"
        
        if livelock and self.detection_step is None:
            self.detection_step = self.total_steps
            self.detection_reason = reason
        
        return {
            "step": self.total_steps,
            "livelock_detected": livelock,
            "reason": reason,
            "no_write_streak": self.no_write_streak,
            "compaction_count": self.compaction_count,
            "unique_sigs_seen": len(self.seen_signatures),
        }
    
    def get_summary(self) -> dict:
        return {
            "total_steps": self.total_steps,
            "write_count": self.write_count,
            "compaction_count": self.compaction_count,
            "unique_signatures": len(self.seen_signatures),
            "livelock_detected": self.detection_step is not None,
            "detection_step": self.detection_step,
            "detection_reason": self.detection_reason,
            "estimated_tokens_saved": max(0, self.total_steps - (self.detection_step or self.total_steps)) * 2500,
        }

def evaluate_trace(trace_path: str, window_size: int = 5) -> dict:
    with open(trace_path) as f:
        trace = json.load(f)
    
    gov = LivelockGovernor(window_size=window_size)
    events = []
    for event in trace["events"]:
        result = gov.process_event(event)
        events.append(result)
    
    summary = gov.get_summary()
    summary["trace_name"] = trace.get("name", trace_path)
    summary["ground_truth"] = trace.get("ground_truth", "unknown")
    summary["correct"] = (
        (summary["livelock_detected"] and summary["ground_truth"] == "livelock") or
        (not summary["livelock_detected"] and summary["ground_truth"] == "legitimate")
    )
    return summary

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: governor.py <trace.json> [window_size]")
        sys.exit(1)
    
    window = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    result = evaluate_trace(sys.argv[1], window)
    print(json.dumps(result, indent=2))

class LivelockGovernorV2(LivelockGovernor):
    """Enhanced version that also detects repetitive write loops."""
    
    def process_event(self, event: dict) -> dict:
        result = super().process_event(event)
        
        if not result["livelock_detected"] and len(self.recent_tools) >= self.window_size:
            recent = list(self.recent_tools)
            all_non_novel = all(not e["is_novel_sig"] for e in recent)
            all_stale = all(not e["has_novel_result"] for e in recent)
            
            if all_non_novel and all_stale:
                result["livelock_detected"] = True
                result["reason"] = f"All-stale loop: {self.window_size} steps with zero novel signatures AND zero novel results (including writes)"
                if self.detection_step is None:
                    self.detection_step = self.total_steps
                    self.detection_reason = result["reason"]
        
        return result
