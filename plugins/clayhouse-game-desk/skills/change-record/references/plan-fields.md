# Fields and commands

## plan.json for `approve`

| Field | What goes in |
|---|---|
| `title` | The change in a few words |
| `change` | Exactly what will be different |
| `why` | The problem it should fix |
| `who` | Which players see it |
| `compare` | `players`, `worlds` or `forecast` |
| `split` | Old version first, such as `50/50` or `90/10`. Leave out for a forecast |
| `measure` | The one main number |
| `kind` | `share` (percentage of players) or `average` (amount per player) |
| `better` | `higher` or `lower` |
| `today` | The current figure |
| `prediction` | `at least 1.0` or `no worse than 0.5`. For a share, the unit is points: 19% to 20% is 1 point |
| `forecast` | Only for `forecast`: where the number would land with no change, such as `18.2 to 19.6`. Base it on past weeks |
| `per_group` | Players (or worlds) you expect in the smaller group. Not for a forecast |
| `can_see` | The answer from `size` in plain words: "Yes, five weeks brings enough" |
| `steps` | Optional. The dated steps, each with its check and what each answer leads to: "Jan 4 to 17, half the players: ...; Jan 18: if ..., then ..." |
| `unclear` | `keep` or `undo` if the result is too close to call |
| `start`, `decide_on` | Dates, `2027-01-12`. Whole weeks. Add the days the number needs: day-7 return needs 7 more after the last player joins |
| `stop_rule` | A number that ends it early |
| `undo_how` | What gets switched back, and what players keep |
| `guardrails` | Numbers to watch that can't win it, including people leaving |
| `holdout` | Size and how long, or why it's skipped |
| `tried_before` | Entry numbers and results, or "Nothing on record" |
| `owner` | Who does the work |
| `approved_by` | Name and date, `Sam, 2027-01-03`. Someone who has seen this plan |

## Commands

```
record.py list
record.py size --rate 19 --change 1 --per-day 2500 --wait 7      share: 19% today, looking for 1 point
record.py size --mean 1.40 --sd 9 --change 0.20 --per-day 2500    average: needs the spread (standard deviation)
record.py size --rate 19 --per-day 300 --weeks 4                  the smallest change 4 weeks can show
record.py approve plan.json
record.py read C-001 --old 44700 8502 --new 45489 8279            share: players, then how many did it
record.py read C-001 --old 5000 1.40 9.1 --new 5000 1.52 9.4      average: players, average, spread
record.py read C-002 --worlds worlds.csv                          columns: group (old or new; control and test also work), value, optional players. One row per world
record.py lesson C-001 "Try it on whole worlds next time"        after the result
record.py read C-003 --actual 18.4                                forecast
record.py past past.json
```

Add `--today 2027-02-08` when the person says what day it is and the computer's clock differs (the script otherwise uses the clock, and before the decide-on date it says too early), `--file path` if the record isn't in the current folder, `--code` to check a posted code, and `--lesson "..."` when reading. For a share, `--old` and `--new` take whole counts, never percentages. If the old group comes out far from the plan's today figure, the script stops; add `--checked` only after the person confirms the figures.

`past.json` is a list of `{"date", "title", "what_happened", "evidence", "source"}`. `date` is `2025-03-14`, or `2025-03` if only the month is known. `evidence` is `measured`, `reported`, `undone` or `none`. Put any figures in `what_happened`: other keys aren't kept. One change is one entry, even when a patch note and a test sheet both mention it: give both sources.

`words.json` for `words --add` is a list of `{"page", "says", "why"}`: `page` is the file's path inside the `--pages` folder, `says` is the wrong line copied exactly as players see it, `why` is what changed. Quote one wrong fact per line, so fixing one doesn't tick off another. To start a list for a change that is already live with no plan, record it with `past` first, evidence `none`.

## How a verdict is reached

The script works out the difference and the range it most likely sits in (95%).
- `at least X`: keep if the gain is unlikely to be luck and X is still possible, so a true gain of X passes about 8 times in 10 at the planned size. Undo if X is ruled out. Otherwise can't tell. Say it that way in the plan: never "keep only if we measure X or more", which would turn down a true gain of X half the time.
- `no worse than X`: keep if harm bigger than X is ruled out. Undo if it is worse by X or more. Otherwise can't tell.
- A forecast is turned into plain decision lines when the plan is approved: keep above this, undo below that. Read them back to the person.
- A group under 80% of its planned size gets a note, not a different verdict.
- Not valid if the groups are far from the planned split. Too early before the decide-on date. A plan is read once: after a verdict or not valid, a second look needs a new plan.
- An edited plan gets no verdict. The script names the lines that no longer match the approved ones. Blank lines and extra spaces don't count as edits.
- Refused without saving: fewer than 5 players doing it (or not doing it) in a group, and a plan whose yes is dated after its start.
- Worlds are compared world by world, so ten worlds count as ten, however many players they hold. Worlds with a `players` column of 0 are left out and named.
