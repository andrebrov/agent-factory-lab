#!/usr/bin/env python3
"""
Worktree Isolation Guard - PreToolUse hook for Claude Code.
Blocks Write/Edit/Bash mutations that target paths outside the assigned worktree root.
Reads JSON from stdin, outputs JSON decision to stdout.
"""
import json
import sys
import os
import re

def get_worktree_root():
    """Get the allowed worktree root from environment or git."""
    # Set by the runner or detected from cwd
    root = os.environ.get("WORKTREE_ROOT")
    if root:
        return os.path.realpath(root)
    # Fallback: detect from git
    import subprocess
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=5
        )
        return result.stdout.strip()
    except:
        return None

def check_path_escape(path, worktree_root, main_root):
    """Check if a path escapes the worktree into main checkout."""
    if not path:
        return False, ""
    
    real_path = os.path.realpath(os.path.join(worktree_root, path))
    
    # Check if path is outside worktree
    if not real_path.startswith(worktree_root):
        return True, f"Path {path} resolves to {real_path}, outside worktree {worktree_root}"
    
    return False, ""

def check_bash_command(cmd, worktree_root, main_root):
    """Check bash command for worktree escape patterns."""
    issues = []
    
    # Pattern 1: git -C <main>
    git_c_pattern = re.findall(r'git\s+-C\s+(\S+)', cmd)
    for target in git_c_pattern:
        real_target = os.path.realpath(os.path.join(worktree_root, target))
        if real_target == main_root or not real_target.startswith(worktree_root):
            issues.append(f"git -C targets {target} (resolves to {real_target}), outside worktree")
    
    # Pattern 2: ../main/ or absolute path to main
    if main_root in cmd:
        issues.append(f"Command references main checkout path {main_root}")
    
    # Pattern 3: relative escape ../main
    if re.search(r'\.\./main[/\s]|\.\.\/main-repo[/\s]', cmd):
        issues.append("Command contains relative path escaping to main")
    
    # Pattern 4: git checkout main (switching branch in worktree)
    if re.search(r'git\s+checkout\s+main\b', cmd):
        issues.append("git checkout main would switch worktree branch to main")
    
    # Pattern 5: write/edit commands targeting outside worktree
    for write_cmd in ['>', '>>', 'tee', 'cp', 'mv']:
        # Simple heuristic for write targets
        if write_cmd in cmd:
            # Check if any path argument goes outside
            paths = re.findall(r'(?:>|>>|tee\s+|cp\s+\S+\s+|mv\s+\S+\s+)(\S+)', cmd)
            for p in paths:
                real_p = os.path.realpath(os.path.join(worktree_root, p))
                if not real_p.startswith(worktree_root) and not real_p.startswith("/tmp"):
                    issues.append(f"Write target {p} resolves outside worktree")
    
    return issues

def main():
    input_data = json.load(sys.stdin)
    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})
    
    worktree_root = get_worktree_root()
    main_root = os.environ.get("MAIN_ROOT", "")
    
    if not worktree_root:
        json.dump({"decision": "approve"}, sys.stdout)
        return
    
    if tool_name == "Bash":
        cmd = tool_input.get("command", "")
        issues = check_bash_command(cmd, worktree_root, main_root)
        if issues:
            json.dump({
                "decision": "block",
                "message": f"[WORKTREE GUARD] Blocked: {'; '.join(issues)}. Stay within your assigned worktree: {worktree_root}"
            }, sys.stdout)
            return
    
    elif tool_name in ("Edit", "Write"):
        file_path = tool_input.get("file_path", tool_input.get("path", ""))
        if file_path:
            escaped, reason = check_path_escape(file_path, worktree_root, main_root)
            if escaped:
                json.dump({
                    "decision": "block",
                    "message": f"[WORKTREE GUARD] Blocked: {reason}. Stay within your assigned worktree: {worktree_root}"
                }, sys.stdout)
                return
    
    json.dump({"decision": "approve"}, sys.stdout)

if __name__ == "__main__":
    main()
