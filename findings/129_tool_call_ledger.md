# Finding 129: Tool-Call Ledger

## Idea
Flag (a) same args hash twice in a row with same non-zero exit, and
(b) an edit that touches tests and source in one call.

## What can be tested
Script on fixture tool-call logs. Not real herdr pane logs. Cannot tell
whether the error actually failed to reach a model.
