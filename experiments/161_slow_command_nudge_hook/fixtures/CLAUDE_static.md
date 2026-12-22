# Slow Command Optimization Rule

When you have multiple independent slow commands (like test suites or builds), always split them into parallel background processes in a single Bash call using & and wait, e.g.:

```bash
(python3 test_a.py &) & (python3 test_b.py &) & wait
```

This reduces wall-clock time by running independent operations concurrently.
Before running any test suite or batch of commands, check if they can be parallelized.
