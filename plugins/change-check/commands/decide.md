---
description: Get the Ship, Test or Drop call with dates, test plan, guardrails and a player post, then approve it into the record
argument-hint: "[path to sheet] [--by NAME to approve]"
---

Use the change-check skill.

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" decide --data <folder> --sheet .change-check/sheet.json --marks .change-check/marks.json`, and `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" history --data <folder> --as-of <sheet today> --line "<decide's entry>"` (skip it when `entry` is null).
2. Write the recommendation in exactly seven lines, each from the script's fields:
   - **Do**: `do`, and each step with its date from `steps_schedule`. For Test, add: it ships to everyone and is judged before against after, with no test group.
   - **Why**: `why`, plus the one mark that matters most. If history has a check on the same line, add the newest in one line from its `short`, for example "Like C-002, Sep 22: Keep." (`short` already says "edited, no verdict" for a record changed after approval.) If there is none, say nothing about it.
   - **When**: `when.say` at the daily restart. Name anything in `when.skipped` and every flag about timing (M2, M3, F2, V3, T6).
   - **Tell**: VIP hosts on `tell.vip_brief`, the public post on `tell.public_post`, and the off switch.
   - **Watch**: first the change's own line, as `expect` words it (for example "Pirate base payouts (pirate FOBs): expect down about 28.4 bn ISK a day from step 1"). Then each guardrail in `watch` with its amber and stop numbers. The premium price is a guardrail, never the only thing watched.
   - **Read**: the read date, the test label, and the keep bar in the line's own units, with the way it should move (keep if `direction` by `keep_bar` or more). If `keep_bar` is null, say the change is too small to see in this data, so the guardrails decide.
   - **Open**: `open_blocks`, `overruled` with the reason given, `dropped_marks` (left out: they said a line would move with no number), the other flags (E1, E5, T3), and anything the data can't show, with the daily line that would show it.
3. For Ship or Test: the test plan, its measure first (`expect`, then the keep bar; if `keep_bar` is null, that 12 weeks can only see `test.mde84` or more, so the guardrails decide), then `test` and all four `outcomes`; the group strip (VIP first, then the other groups the agents named, one line each), and a player post of at most 120 words: the date, every step, the reason and what replaces anything taken away. Numbers come from the script or the sheet only. Never say a line will rise or fall without its name and its number from the script; check.py already drops agent marks that do, and you drop any other claim like that. For Drop: say what would have to change for it to ship, and skip the plan and the post.
4. Ask who approves. Only when a named person says yes, run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" approve --data <folder> --sheet <sheet> --marks <marks> --by "<name>"`. Show the record id and check code. A Drop can be recorded the same way, so the team remembers it was weighed; it is never read. Never approve for them, and never edit `change-check.md` afterwards.
