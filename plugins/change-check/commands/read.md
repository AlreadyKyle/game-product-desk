---
description: Read an approved change on its read date and get Keep, Undo, Run longer or Can't tell
argument-hint: "C-001 [--days N: a longer read, whole weeks up to 84]"
---

Use the change-check skill.

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" read <id> --data <folder> [--days N]`. The data folder must hold the days after launch.
2. If the outcome is STOPPED or Not yet, say exactly why in one line and what would fix it. Give no verdict and no "early look".
3. Otherwise lead with the outcome (Keep, Undo, Run longer or Can't tell), then: the change per day against the keep bar, the before and after windows, any stop or amber line, what crossed the window, and last year's same weeks. Use the script's numbers only.
4. For Run longer, give `next_read` and say each extra look is a new read of the same test, not a fresh one. Longer reads come 2 weeks at a time (day 42, 56, 70, 84), each only after the one before said Run longer. The first verdict that isn't Run longer stands. At 84 days there is no longer read. If the record has more steps, the next step starts only after a Keep.
5. Never edit `change-check.md`. If the person wants a different plan, it is a new record.
