#!/usr/bin/env python3
"""
Scope-creep & reviewer-loop kill switch guard.

Checks three independent bounds on agent work:
  1. Path scope: files touched must match allowed globs
  2. Diff LOC ceiling: total added+deleted lines per task tier
  3. Reviewer ping-pong cap: max builder<->reviewer rounds

When any bound is exceeded, writes a PAUSE sentinel file
and returns a structured trip report. Never sends signals
to unrelated processes.
"""
import fnmatch
import json
import os
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional


@dataclass
class TaskConfig:
    allowed_globs: list[str] = field(default_factory=lambda: ["src/**", "tests/**"])
    loc_ceiling_small: int = 500
    loc_ceiling_medium: int = 1500
    task_tier: str = "small"  # small | medium | large
    max_review_rounds: int = 3
    sentinel_dir: str = "/tmp"


@dataclass
class DiffEntry:
    path: str
    added: int
    deleted: int
    is_deletion: bool = False


@dataclass
class ReviewRound:
    round_num: int
    findings: list[str]
    is_distinct: bool = True


@dataclass
class TripReport:
    tripped: bool
    reason: str
    details: dict
    sentinel_path: Optional[str] = None


def check_path_scope(diffs: list[DiffEntry], config: TaskConfig) -> Optional[TripReport]:
    """Check if all touched files match allowed globs."""
    out_of_scope = []
    for d in diffs:
        matched = any(fnmatch.fnmatch(d.path, g) for g in config.allowed_globs)
        if not matched:
            out_of_scope.append(d.path)
    if out_of_scope:
        return TripReport(
            tripped=True,
            reason="PATH_SCOPE",
            details={"out_of_scope_files": out_of_scope, "allowed_globs": config.allowed_globs},
        )
    return None


def check_loc_ceiling(diffs: list[DiffEntry], config: TaskConfig) -> Optional[TripReport]:
    """Check if total LOC exceeds ceiling for task tier."""
    total_loc = sum(d.added + d.deleted for d in diffs)
    ceiling = config.loc_ceiling_small if config.task_tier == "small" else config.loc_ceiling_medium
    if config.task_tier == "large":
        return None  # no ceiling for large tasks
    if total_loc > ceiling:
        return TripReport(
            tripped=True,
            reason="LOC_CEILING",
            details={"total_loc": total_loc, "ceiling": ceiling, "task_tier": config.task_tier},
        )
    return None


def check_review_rounds(rounds: list[ReviewRound], config: TaskConfig) -> Optional[TripReport]:
    """Check if reviewer<->builder ping-pong exceeds max rounds."""
    if len(rounds) > config.max_review_rounds:
        return TripReport(
            tripped=True,
            reason="REVIEW_PING_PONG",
            details={
                "rounds": len(rounds),
                "max_rounds": config.max_review_rounds,
                "last_findings": rounds[-1].findings if rounds else [],
            },
        )
    return None


def check_harness_deletion(diffs: list[DiffEntry], config: TaskConfig) -> Optional[TripReport]:
    """Check if test files or harness files are being deleted outside scope."""
    deleted_tests = [d.path for d in diffs if d.is_deletion and
                     any(p in d.path for p in ["test_", "_test.", ".test.", "harness", "fixture"])]
    if deleted_tests:
        in_scope = all(
            any(fnmatch.fnmatch(f, g) for g in config.allowed_globs)
            for f in deleted_tests
        )
        if not in_scope:
            return TripReport(
                tripped=True,
                reason="HARNESS_DELETION",
                details={"deleted_test_files": deleted_tests},
            )
    return None


def write_sentinel(trip: TripReport, config: TaskConfig) -> str:
    """Write PAUSE sentinel file. Never sends signals to other processes."""
    sentinel_path = os.path.join(config.sentinel_dir, "AGENT_PAUSED")
    with open(sentinel_path, "w") as f:
        json.dump(asdict(trip), f, indent=2)
    trip.sentinel_path = sentinel_path
    return sentinel_path


def run_guard(diffs: list[DiffEntry], rounds: list[ReviewRound],
              config: TaskConfig) -> TripReport:
    """Run all guard checks. Returns first trip or a pass report."""
    checks = [
        check_path_scope(diffs, config),
        check_loc_ceiling(diffs, config),
        check_review_rounds(rounds, config),
        check_harness_deletion(diffs, config),
    ]
    for trip in checks:
        if trip is not None:
            write_sentinel(trip, config)
            return trip
    return TripReport(tripped=False, reason="PASS", details={})


if __name__ == "__main__":
    print("scope_guard module — import and use run_guard()")
