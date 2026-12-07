# Finding 111: Cut What Gets Sent on Every Call

## Idea
HarnessTax: switching harnesses barely changed success but changed cost a
lot; Claude Code cost 2.1x as much as Pi (4 tools). Much of the extra is
system prompt + tool lists resent every call. Limiting to only the MCP
servers a job names saved ~5k tokens/call. ETH Zurich: /init-generated
CLAUDE.md lowered solve rates ~3%, raised cost >20%; hand-written files
helped only when cut to: build/lint/test commands, paths never to touch,
prod gotchas, and the done-check.

## What can be tested
Fixture payloads: bloated vs trimmed tool lists + rules files. Token
counts (tiktoken). KEEP/CUT classification vs 4-essentials. Builds on
experiments 103 and 106. No Claude Code, MCP servers, or those studies.
