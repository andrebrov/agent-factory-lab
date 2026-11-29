# Finding 94: Map-First File Reading

## Sources
- <https://x.com/lei74557606/status/2126894002519863419>
- <https://x.com/hsianghui/status/2126964663992864846>

## Idea
Build a skeleton map (file list + symbols) first, then targeted search,
instead of reading whole files.

## Experiment
On a real open-source repo (Flask, 24 source files, 6K+ lines), compare
grep-then-read-full vs map-then-targeted-read on 8–10 locate-the-code tasks.
Tokscale could not run (no real agent session files).
