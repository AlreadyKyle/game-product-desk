---
name: change-check
description: Check a live game change before players see it, and judge it after. Use when someone wants change ideas from a game's daily numbers, wants a change (a payout cut, a price, a sink, a VIP perk) checked by economy, VIP, player-group, test-design and live-ops reviewers, wants a Ship, Test or Drop call with dates and a test plan, wants a shipped change read against the plan they approved, or wants to see which changes were tried before on a line and how they read.
---

# Change Check

The same steps as the Change Check web tool (clayhouse.studio/forbigviking/change-check/), in Claude: pick a change, get it marked up, decide, approve, then read the result on the date set before launch.

**Every number comes from `scripts/check.py`.** Agents and you only word what it returns. Never estimate a size, a date, a keep bar or a verdict yourself. If the script stops, say what it said and what would fix it.

Run it as `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" <command> ...`. It needs Python 3.9 or newer and nothing else.

## Data

A folder of daily totals, no player rows:

| File | Columns | Needed |
|---|---|---|
| `economy.csv` | `date,entry,kind,value,unit` (kind: source, sink, value or price) | yes |
| `entries.csv` | `entry,also_called` (the names your team uses, so "Insurgency" finds the pirate base line) | no |
| `groups.csv` | `date,group,metric,value` (a group named VIP gets a guardrail) | no |
| `calendar.csv` | `date,end,what,kind` (events, sales, patches, holidays) | no |

Look for `./change-check-data/` in the project first. If there is none, use the bundled sample, `${CLAUDE_PLUGIN_ROOT}/skills/change-check/sample/eve/`, and say once: "Using the EVE Online sample (CCP's public Monthly Economic Report). Fan-made, not affiliated with CCP. Put your own daily totals in change-check-data/ to use your game."

`--as-of DAY` hides every row after that day. Use it to replay a past change as the team saw it.

## The four steps

1. **Pick** (`/change-check:pick [--focus AREA]`): `check.py lines` shows what moved, what swings and what is coming on the calendar. Offer up to 6 changes, each tied to a line that moved. Each one shows its **goal** (what it is for, 60 characters at most) and its **target** from `check.py target --find LINE --pct N --goal TEXT`: the line, which way, about how much a day from step 1, and the read window with its keep bar. To suggest more in one area only, `lines --focus` keeps the lines for economy, vip, players, ops or test. Then help fill the six-line sheet: what, size, where, when, why, players told.
2. **Review** (`/change-check:review`): the five agents mark the sheet against `references/playbook.md`. Each mark is block, fix or note, names its rule, and quotes the script's numbers. The person answers accept or reject, with an optional why of up to 200 characters. A rejected block stays open.
3. **Decide** (`/change-check:decide`): `check.py decide` gives Ship, Test or Drop, the dates, the steps, the test plan, the stop lines, the flags and the four outcomes. Write the seven lines (Do, Why, When, Tell, Watch, Read, Open), the group strip with VIP first, and a player post. Approve only when a named person says yes: `check.py approve --by NAME`. A Drop can be recorded too, and is never read.
4. **Read** (`/change-check:read C-001`): `check.py read` checks the record's code, refuses to read before the read date, and gives Keep, Undo, Run longer or Can't tell, with the numbers behind it.

**History** (`/change-check:history [--line WORDS]`): `check.py history` lists every check in `change-check.md`, newest first: code, title, call, launch and read dates, the last read verdict, and whether the record still verifies. `--line` keeps only checks on the line those words find (the same matching as `lines --find`, `entries.csv` names included). Pick shows it as "Tried before" for the line a new change moves; decide names the newest one on the same line in one line ("Like C-002, Sep 22: Keep"). The verdict is read from the data as it is now, with the same rules as `read`; `--as-of` hides checks approved later.

## The sheet the script reads

```json
{"what": "Cut ISK payouts for two Insurgency site types", "goal": "Slow the ISK flowing in from pirate bases", "entry": "Insurgency", "kind": "source",
 "steps": [-20], "size_is_guess": true, "scope_pct": 100, "where": "all", "why": "...", "told": "patch notes",
 "undo_at_restart": true, "undo": "Set the payouts back at the next restart", "refund": false,
 "launch": "2026-09-22", "launch_fixed": true, "same_patch": ["Bigger Insurgency win payouts"], "today": "2026-09-21"}
```

- `goal` (optional): what the change is for, 60 characters at most, as pick showed it.
- `kind`: source, sink, value, rule, premium (VIP players buy it), real_money_price or bought_item.
- `steps`: percent per step, minus for a cut. A cut to what players earn over 10% is split into announced steps of 10% (rule E5), and the test is sized on step 1. Leave it empty when there is no size at all: the call is then Test, and the sheet says why. Set `size_is_guess: true` when the size is the team's guess.
- `scope_pct`: the share of the line the change touches (default 100).
- `undo_at_restart` must be stated. If it is missing, the script treats the change as one that can't be undone. `undo` says how.
- `launch_fixed: true` keeps a date that is already set (a patch day) and lists the rules it breaks instead of moving it.
- `same_patch`: other changes landing the same day. The read can't tell them apart on the same line.
- A block the person rejects with a reason is "overruled": it goes on the record with the reason and does not stop the change. A block rejected with no reason stays open, and the call is Drop.
- Write sheets to `.change-check/` in the project, never into `change-check.md`.

## Rules for every answer

- Plain words. Short lines. No em dashes. Say "after", never "because", about anything the data shows.
- Name a number's source: the script's field, or the line in the data.
- Never say a line will rise or fall without naming it and giving its number from the script. No number, no claim. `check.py decide` drops agent marks that do (`dropped_marks`).
- Every plan names the change's own line first, which way and about how much a day (decide's `expect`). The premium price and VIP lines are guardrails beside it, never the only thing watched.
- The test is labelled the way the script labels it, for example "Staged launch, before vs after, no control group". Never call it an A/B test.
- VIP players come first in every group strip, and hear first, through their host.
- Never edit `change-check.md`. A changed plan is a new record. A hook stops edits. If someone edits it by hand anyway, that record gets no verdict.
- The plugin reads daily totals and writes plans and records. It never changes the game.
- "Test" means the change ships to everyone and is judged before against after, against a keep bar set now. There is no test group. Say so the first time.
- When the data can't answer something (top spenders' spend, players leaving), say so, and name the daily line that would show it (for example a VIP line in groups.csv).
