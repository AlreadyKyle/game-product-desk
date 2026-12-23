---
description: Suggest up to 6 changes from your game's daily numbers, or take your own, and fill the six-line sheet
argument-hint: "[your change in a sentence] [--as-of YYYY-MM-DD]"
---

Use the change-check skill. Find the data folder as the skill says.

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" lines --data <folder> [--as-of DAY]`. If the person typed a change, also run it with `--find "<their words>"` to find the line it moves.
2. If they typed nothing, offer up to 6 changes. Each one is tied to a line in `moved_most` or a big share of sources, in one line: the change, the line it moves, the number that points to it. Number them and let them pick one or type their own.
3. If they typed several changes, take them one at a time: one sheet per change. Say which you are doing first, and list the others in that sheet's `same_patch` if they ship the same day. If `--find` returns `no_match`, say no line in the data shows that change.
4. Once you know the line the change moves, run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" history --data <folder> --line "<entry>" [--as-of DAY]` and show **Tried before** above the sheet: up to 3 checks, newest first, each as its `short` and `title` (for example "C-001, Sep 22: Keep. Cut ISK payouts for two Insurgency site types"). Flag any that no longer verify. If `checks` is empty, write "Tried before: nothing on record for this line."
5. Fill the six-line sheet and show it:
   - **What**: the change in one sentence.
   - **Size**: percent per step, and the line it moves (the `entry` from `lines`). If no line fits, say so and leave the size empty.
   - **Where**: all players, or which part of the game.
   - **When**: a date, or "first clear day". Say if the date is already fixed (a patch day).
   - **Why**: the reason players will read.
   - **Players told**: how and when.
6. Also ask, if the person hasn't said: can it be undone at the next daily restart, and how? Does it cut the value of anything players bought, and is there a refund? Is the size measured or a guess? Does it touch the whole line or only part of it, and what share (`scope_pct`)? Is the date already fixed?
7. Ask only for what is missing, one question at a time.
8. Save the sheet as JSON (fields in the skill) to `.change-check/sheet.json` with `today` set to the as-of day or today, and say: next, `/change-check:review`.
