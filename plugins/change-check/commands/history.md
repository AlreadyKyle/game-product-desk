---
description: List past checks in change-check.md, newest first, with the call, the dates, the last read verdict and whether each record still matches its check code
argument-hint: "[--line WORDS: only checks on the line these words find] [--as-of YYYY-MM-DD]"
---

Use the change-check skill. Find the data folder as the skill says.

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" history --data <folder> [--line "<words>"] [--as-of DAY]`. `--line` finds the line the way `lines --find` does, names in `entries.csv` included, so "Insurgency" finds the pirate base line.
2. If `checks` is empty, say `say` in one line and stop.
3. Otherwise show one line per check, newest first: `code`, `title`, `call`, launch date and read date (a Drop has none: say "never shipped"), then the verdict (`verdict` at `verdict_day`), or `read_status` when there is none. Give dates as "Sep 22", not ISO.
4. Mark every check where `verifies` is false (edited by hand after it was approved): "edited after approval, no verdict", with the fields in `changed`. Never fix or edit `change-check.md`; a changed plan is a new record.
5. With `--line`, say first which line it matched (`matched_lines`).
6. A verdict here is the read on the data as it is now: day 28 first, then each longer read only while the one before said Run longer. For the full numbers behind one, use `/change-check:read <code>`.
