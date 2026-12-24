# AGENTS.md — Safe Pane Self-Rename Rule

## Pane Naming

When running inside a tmux/Rex/herdr pane, agents MUST:

1. **Rename their own pane** to `<repo>-<task-summary>` (max 30 chars) on task start
   using `safe_rename_pane.sh` or equivalent guarded helper.
2. **Never rename a pane with a human-set custom title** — the helper detects
   default names (claude, codex, zsh, bash) and skips anything else.
3. **Never rename when running as a subagent** — if `CLAUDE_SUBAGENT=1` or
   `AGENT_DEPTH > 0`, skip renaming entirely.
4. **Never touch the currently focused pane** — always target your own pane ID
   (`$TMUX_PANE` or explicit session/pane reference).
5. **Calls are idempotent** — repeated rename with the same title is a no-op.

### Example

```bash
# In your task startup:
./safe_rename_pane.sh "myrepo-fix-auth" --pane-id "$TMUX_PANE"
```
