---
name: change-record
description: Makes sure a change to a live game is judged by the plan that was approved for it, and not by one that was edited later. Use when someone wants to change, test, add, remove, reprice or bring back something in a live game ("we want to cut the daily freebies", "should we move the paywall"), when results are in ("did it work?", "can we roll it out?"), when someone new takes over a running change or asks what was agreed, when a change has made help pages or store text wrong, when an event or offer adds coins, gems or other currency, or when they ask whether something was tried before ("what happened last time we...").
---

# Change record

The plan someone approved is the plan the result is judged by. `change-record.md` holds each change: what was agreed, when, by whom, and what it did.

You already know how to plan a change to a game. **Do that first, as well as you can, as if this skill weren't here.** What this skill adds is a record that can't quietly shift: a script that does the sums, saves the approved plan with a check code, and refuses to judge a plan that no longer matches its code. Keep that part to a line or two of your reply. The person wants a good plan or a straight answer, not a tour of the record.

The script: `python3 ${CLAUDE_SKILL_DIR}/scripts/record.py`. It needs only Python 3.8 or later (on Windows, `python` or `py -3` if `python3` doesn't run) and sends nothing anywhere. Fields and commands are in `references/plan-fields.md`. Never edit an approved plan or write a verdict the script didn't give. If you can't run it, say so and save nothing.

Start by looking for `change-record.md` in the folder, the project's files or the attachments. Run `list`, and `find` with the change's key words. If something close was tried, say so near the top, with its date and result. If there's no record, just carry on.

Write plain sentences for a busy product lead. Call people by name or "they" unless you've been told otherwise.

## Someone proposes a change

Work out the best plan you'd put your name to, and answer in whatever shape suits it. Good plans here usually do these things:

- Say straight away whether it's worth doing, and what the simple sums show: what it costs, what it must win back, and how many players or sales that takes at their size.
- Deal with what could sink it inside the plan, with a step, a date and an owner, and not as a warning beside it. If something is taken away, say what replaces it and when.
- Use dated steps, each with a check and what each answer leads to. A small or short test before everyone gets it is often better than one long test. Say when a test isn't worth running and what to do instead.
- Watch money per player beside the main number, since one can rise while the other falls.
- Compare fairly. If one player's version reaches another (visits, trading, gifts, rankings), splitting players at random misleads. Compare whole worlds or groups of friends, or everyone against a range written beforehand (`forecast`).
- Give one main number, what counts as success and failure, a date to decide, and what happens if the result is too close to call. `size` says whether their numbers can show it. Count different people, not daily visits.
- Say exactly how the main number is counted (`counted_as`): which players, which event, over what time, from which report. Two people should get the same figure from it.
- Most live changes go to everyone at once. Then compare the weeks after with the same number of weeks before (`before_after`): whole weeks, windows fixed now, and the normal swing between such windows worked out from past weeks with `swing`. Name every holiday, sale and game event inside either window and say how it's handled; the script refuses a window with a holiday it isn't told about. If another change runs in the same weeks, say how the two will be told apart.
- If money per player could fall while the main number rises, give it its own undo line (`guardrail_line`).
- If the change touches a currency at all (a bonus, a reward, a price, a wheel, a shop), list what it adds and takes away in `economy` and run it. A new source with nothing taking it back out needs a sink or a stated reason. A cut to a source (a smaller bonus) is the weaker fix for coins piling up: say what sink would do the same job and whether to try that instead.
- Choose what happens if it's too close to call from the change itself, and say why in one line. Taking something away from players usually means undo when unsure, since the cost is theirs; a fix players asked for usually means keep.
- Say what they need to decide, and mark every figure you assumed.

Don't hide a cost from players, design failure in order to sell a fix, or pick people out because they spend heavily.

Then put the same plan into the script's fields (`references/plan-fields.md`). Dated steps go in `steps`. The words in your reply and the saved plan must agree, above all the lines for keep and undo: `approve` prints those for a forecast.

**Save it only after a named person has seen this plan and said yes to it.** "If it holds together, I approve it" came before the plan existed, so it isn't a yes to what you added. Show the plan, say it's one yes away from being saved, and wait. After `approve`, give the check code in one line and say to post it where the team will see it. Anyone can still edit the file, but an edited plan won't match the code and won't be judged. So never call it locked, and never say it can't be changed: say an edit will show.

## Someone asks where a change stands, or takes it over

Read the whole record and everything else in the folder. Then give them what a good predecessor would: what was agreed and by whom, in plain words, where it stands today, what the plan says happens next and when, and what they can say to their boss as it is.

- Judge only what the plan lets you judge. Before its date, only the stop rule counts. If a figure they give might meet the stop rule, say exactly which figure would settle it and how to pull it today.
- Ask how an early or worrying figure was counted, and say what would make it misleading. Take the worry seriously even so: say what else could explain it, and what they can do now that the plan allows.
- Say what isn't known or was never written down: a check the plan asked for with no result, a decision with no owner. Name who to ask.
- If the plan was wrong, say so. A new plan can replace it, approved by a named person. The old one stays.

## The results are in

Run `read` with the entry's number and the figures, with `--code` if they have the posted code. A before and after plan takes `--before` and `--after`, each counted as `Counted as` says over its window; a plan with a guardrail line also needs `--guardrail`. For a share, give counts: if they gave percentages, work out the counts from the group sizes and say which figures were rounded. If the script says the figures are far from the plan's today figure, ask before using `--checked`. If they say what day it is, pass it as `--today`: the script otherwise goes by the computer's clock.

Give the answer first, in the script's words: keep, undo, can't tell (and what was agreed for that), too early, or not valid. If it isn't what they hoped for, say that first. Then what was seen and how sure it is, in everyday words, what to do today, and a line they can send the team. Pass on every note the script prints about the figures. A guardrail that looks good can't win it: it can be the goal of the next plan. Save one lesson with `lesson <entry> "..."` once you have it.

**The record says a verdict was edited after it was read** (`VERDICT EDITED` in `list` or `find`): treat that result as unknown. Say so, and ask for the original file or who changed it.

**The script says the plan was edited:** give no verdict, and don't say what the result would be under either version unless they ask. Say what it found, including the lines it names as changed, ask who changed it, and ask for the approved version or the code that was posted.

**There's no approved plan:** say there's no rule to judge it by, give what the figures show as a lead, and record it with `past`.

## A change is live and players still read the old words

Ask which help pages, store text and FAQs players read. Save a copy of each as a text file in one folder, read every line, and run `words <entry> --pages <folder> --add words.json` with each line the change made wrong. Reply with the worst one first, then the new wording for each, ready to paste. Later, run it again on fresh copies to see what's still there.

## Things tried in the past

"What happened last time we...": run `find` with the key words and answer from what it prints, with dates, results and lessons. Entries marked PAST had no approved plan, so give their results as leads. If it finds nothing, say nothing is on record, which isn't the same as never tried, and ask who would know.

From patch notes, posts or a spreadsheet, record the changes players would notice with `past past.json` (or a `.csv` with the same columns). "It was put back" isn't proof that it failed. Always give the source.

## After an event that changed a currency

With a per-group export of earned and spent per player per day, before and after, run `flows <entry> --csv flows.csv`. Report the flagged groups first, in plain words, and say a flag is a place to look, not a verdict.

The file stays in the folder they work in. A Claude chat doesn't keep files, so there give them the file to keep and attach next time. Say this once, in one sentence.
