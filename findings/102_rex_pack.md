# Finding 102: rex-pack-style Delegation and Restart

## Idea
rex-pack: a coordinator starts isolated workers, hands tasks, sequences
them, records outcomes. `systemctl --user restart rex` reportedly
reconnected 2 Pi sessions in ~2s.

## What can be tested
Python/process stand-in coordinator (NOT Rex panes). systemd unit file
validation (systemd-analyze available but systemd bus is not). Real Rex
restart: COULD NOT RUN.
