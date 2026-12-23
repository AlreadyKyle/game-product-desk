---
description: Suggest up to 6 changes from your game's daily numbers, each with its goal and target result, or take your own, and fill the six-line sheet
argument-hint: "[your change in a sentence] [--focus economy|vip|players|ops|test] [--as-of YYYY-MM-DD]"
---

Use the change-check skill. Find the data folder as the skill says.

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" lines --data <folder> [--as-of DAY] [--focus AREA]`. If the person typed a change, also run it with `--find "<their words>"` to find the line it moves.
2. If they typed nothing, offer up to 6 changes. Each one is tied to a line in `moved_most` or a big share of sources. With `--focus`, suggest only in that area, from the lines and groups in `focus`: economy (payout and fee lines), vip (the premium price and VIP lines), players (player groups in groups.csv), ops (the calendar ahead and the lines that moved most) or test (lines where a small change can be read in 28 days, smallest `readable_pct_28d` first). If `focus` has `say`, say it in one line. If the person asks for more ideas, offer the five areas by name and suggest again in the one they pick, never a general list again.
3. For each suggestion, run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" target --data <folder> [--as-of DAY] --find "<line>" --pct <percent per step, minus for a cut> --goal "<goal>"` and show three lines:
   - the change, and the number in `lines` that points to it;
   - **Goal**: what it is for, 60 characters at most (for example "Slow the ISK flowing in from pirate bases"). The script refuses a longer one;
   - **Target**: `target` as the script words it: the line, which way, about how much a day from step 1, and the read window, with the keep bar or "too small to see". Never a number the script didn't give.
   A change aimed at a player group still names the economy line it moves; if no line fits, say the target can't be set from this data. Number them and let the person pick one.
4. If they typed several changes, take them one at a time: one sheet per change. Say which you are doing first, and list the others in that sheet's `same_patch` if they ship the same day. If `--find` returns `no_match`, say no line in the data shows that change.
5. Once you know the line the change moves, run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" history --data <folder> --line "<entry>" [--as-of DAY]` and show **Tried before** above the sheet: up to 3 checks, newest first, each as its `short` and `title` (for example "C-001, Sep 22: Keep. Cut ISK payouts for two Insurgency site types"). Flag any that were edited after approval (`verifies` false): they have no verdict. If `checks` is empty, write "Tried before: nothing on record for this line."
6. Fill the six-line sheet and show it:
   - **What**: the change in one sentence, with its goal.
   - **Size**: percent per step, and the line it moves (the `entry` from `lines`). If no line fits, say so and leave the size empty.
   - **Where**: all players, or which part of the game.
   - **When**: a date, or "first clear day". Say if the date is already fixed (a patch day).
   - **Why**: the reason players will read.
   - **Players told**: how and when.
7. Also ask, if the person hasn't said: can it be undone at the next daily restart, and how? Does it cut the value of anything players bought, and is there a refund? Is the size measured or a guess? Does it touch the whole line or only part of it, and what share (`scope_pct`)? Is the date already fixed?
8. Ask only for what is missing, one question at a time.
9. Save the sheet as JSON (fields in the skill) to `.change-check/sheet.json` with `today` set to the as-of day or today and `goal` set to the goal, and say: next, `/change-check:review`.
