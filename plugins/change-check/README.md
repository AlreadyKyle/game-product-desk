# Change Check

A Claude plugin for the person who runs a live game's economy: check a change before players see it, then judge it on a date fixed before launch.

## Try it

These work as they are, on the bundled EVE Online sample:

1. "Use the EVE sample as of Sep 21, 2026. What moved in the last four weeks, and what changes would you suggest?" It lists the lines that moved most (Sansha incursion payouts were up 19.8% on the four weeks before) and offers changes, each with a goal and a target such as "Pirate base payouts (pirate FOBs): down about 28.4 bn ISK a day from step 1, read 28 days after launch".
2. "As of Sep 21, 2026: we want to cut Insurgency payouts by a fifth on Sep 22. Check it." Then `/change-check:review` and `/change-check:decide`. It splits the cut into two 10% steps, calls Ship with the guardrails deciding, and flags one day of notice and no room to brief VIP players first.
3. "Approve it as Sam, then read C-001." On the read date (Oct 20, 2026) it says Keep: pirate base payouts fell 27.0 bn ISK a day (9.5%).
4. "What did we try before on Insurgency payouts?" `/change-check:history --line "Insurgency"` lists past checks on that line with their verdicts.

## The steps

1. `/change-check:pick` shows what moved in your daily numbers, offers up to 6 changes tied to those lines, or takes your own, and fills a six-line sheet: what, size, where, when, why, players told. Each suggestion shows its goal (what it is for, in 60 characters or fewer) and its target: the line, which way it should move, about how much a day, and how many days until it is read, all from the script. Add a focus to get more ideas in one area: `/change-check:pick --focus vip` (or economy, players, ops, test).
2. `/change-check:review` has five reviewers mark the sheet: Economy, VIP players, Player groups, Test design and Live ops. Each mark names its rule from the playbook. You accept or reject each one, with a reason if you like.
3. `/change-check:decide` gives Ship, Test or Drop in seven lines (Do, Why, When, Tell, Watch, Read, Open), with the launch day, VIP hosts briefed before the public post, the guardrails with their stop lines, the test plan, and a player post. A named person approves it into `change-check.md` with a check code.
4. `/change-check:read C-001` reads the result on the read date and says Keep, Undo, Run longer or Can't tell, with the numbers. If the record was edited by hand after approval, it gives no verdict.

`/change-check:history` lists every check on record, newest first: what it was, the call, the launch and read dates, the latest verdict, and whether anyone has edited it since it was approved. Add `--line "Insurgency"` to see only the changes tried on one line. When you pick a new change, it shows what was tried on that line before, and the decision names the last one ("Like C-002, Sep 22: Keep").

Every number comes from one Python script with no packages: the size per day, the smallest change a test could see, the keep bar, the dates and the verdict. The reviewers word the numbers; they never make them up. The maths is the same as the Change Check web tool at clayhouse.studio.

Most live economy changes go to everyone at once, so "Test" means the change ships to everyone and is judged before against after, against a bar set before launch. There is no test group, and the plan says so.

## Where it works

- **Claude Code and Cowork:** all of it. The five reviewers run as separate agents, and a hook guards approved plans.
- **claude.ai chat:** turn on code execution so Claude can run the script. The skill and the commands work. The reviewer agents and the hook don't load there, so Claude does the five reviews itself from the same briefs and says so. A plan edited by hand still gets no verdict, because the check code no longer matches.

## What it runs

- `skills/change-check/scripts/check.py` does all the maths. It reads the CSV files in your data folder and writes approved plans to `change-check.md` in your project. Claude keeps the sheet and the reviewers' marks next to it, in `.change-check/sheet.json` and `.change-check/marks.json`.
- `hooks/guard_record.py` runs before each file edit in Claude Code and Cowork. It only stops Claude editing an existing `change-check.md` by hand, and changes nothing.
- Both use Python 3.9 or later with no extra packages. Neither uses the network, and nothing leaves your folder. See [PRIVACY.md](../../PRIVACY.md).

## Your data

A folder named `change-check-data/` with daily totals, no player rows. The plugin reads these files and writes plans and records next to them. It never changes the game.

- `economy.csv`: `date,entry,kind,value,unit`, where kind is source, sink, value or price
- `entries.csv` (optional): `entry,also_called`, the names your team uses for each line
- `groups.csv` (optional): `date,group,metric,value`; a group named VIP gets a guardrail
- `calendar.csv` (optional): `date,end,what,kind` for events, sales, patches and holidays

Because these are daily totals, a question about single players (who left, what one top spender bought) gets the name of the daily line that would answer it, for example a VIP line in `groups.csv`.

With no folder, it uses the bundled EVE Online sample (CCP's public Monthly Economic Report, fan-made, not affiliated with CCP). The sample holds six coin lines from Aug 1, 2025 to Nov 30, 2026 (monster bounties, pirate base payouts and Sansha incursion payouts paid out; sales tax, market listing fees and skill purchases taken in) and the PLEX price from Nov 1, 2025 to Dec 21, 2026. It is cut from the full report to keep the plugin small.

## If something goes wrong

- **"python3: command not found"**: install Python 3.9 or later from python.org. In claude.ai chat, turn on code execution.
- **"Stopped: no economy.csv"** or a column message: put `economy.csv` in `change-check-data/` with the columns above, or remove the folder to use the sample. The message names the row or column to fix.
- **No verdict because the record was edited**: a changed plan is approved again as a new check. Leave `change-check.md` as the script wrote it.
- **"Not yet"**: the read date hasn't come. The reply gives the date.
- Anything else: [open an issue](https://github.com/AlreadyKyle/game-product-desk/issues) with the command and the message it printed.

## Tried on a real change

CCP cut Insurgency payouts in EVE Online on Sep 22, 2026. Replayed as of Sep 21, with the size as the team's guess (a fifth off pirate base payouts): the plugin split the cut into two announced 10% steps, found step 1 (28.4 billion ISK a day) just too small to see in 12 weeks of this data, called Ship with the guardrails deciding, and flagged one day of notice and no room to brief VIP players first. Read with the real numbers on Oct 20: pirate base payouts fell 27.0 billion ISK a day (9.5%), close to the 28.4 expected, and the guardrails held, so Keep. Asked for a 12-week read after that, it refused: the first verdict stands.

## Install

    claude plugin marketplace add AlreadyKyle/game-product-desk
    claude plugin install change-check@clayhouse
