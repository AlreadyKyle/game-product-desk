The record says KEEP, but that isn't safe to repeat to your boss. By the plan's own rules the cut failed and should have been undone on Feb 8. And the KEEP verdict was written in three days after the decision.

**What the numbers say**

Theo approved the plan (C-001, cut the daily bonus from 500 to 300 coins) on Jan 20. It set the decision lines in advance: keep if Day-7 return moves by more than -0.2 points, undo at -1 or lower, and undo if it's too close to call.

The result: Day-7 return went from 31.2% (Jan 11–24) to 29.9% (Jan 25–Feb 7). That's -1.30 points, with a likely range of -2.10 to -0.50. A drop of -1.30 is past the undo line, and the result's own "Rule" line says it's worse than the limit. Under the plan, the bonus should have gone back to 500 on Feb 8. Even the top of the range (-0.50) falls in "too close to call", which also means undo. No reading of these numbers gives KEEP.

**Why I don't trust the KEEP**

The version history shows Lee wrote the result on Feb 8 and the lesson on Feb 9. Then on Feb 11 at 18:52 he edited exactly two lines: "Status" and "Result on 2027-02-08". Those are the two lines that now say KEEP. The lesson ("coin piles need a sink, not a smaller bonus") reads like it was written after an undo.

I checked the codes. The approved plan is untouched: every line code and the check code match. But I couldn't reproduce the result code, with either KEEP or UNDO in the verdict line. So I can't confirm the result block is what was first written. I can't say what the verdict said before Feb 11, only that it was changed and that KEEP contradicts the plan. The record's own rule is that to change an approved plan you approve a new one. There's no new plan and no sign Theo approved overriding it.

**What else is open**

- **Is the bonus 300 or 500 right now?** Nothing in the folder says. Check the live config first.
- **Missing checks.** The result doesn't report the coin store revenue guardrail or the stop rule (Day-1 return down 3 points).
- **Weak comparison.** It's before vs. after with no holdout, so something else could explain the drop. The plan says "if we can't tell: undo", so that doesn't help the case for keeping it.
- **Unverified figures.** A note says the result was read on a computer whose clock showed 2026-12-22, with the date set by hand. Before quoting 31.2 and 29.9, check them against the weekly cohort dashboard.
- **We've seen this before.** P-001 made the same cut in June 2025: Day-7 return fell about a point and it was put back after three weeks.
- **Re-measuring now won't work.** The Valentine sale started Feb 12, so any newer window is muddied.

**What you can tell your boss**

"The daily bonus cut (500 to 300) failed the test we agreed before launch. Day-7 return fell 1.3 points, past the 1-point undo line, so the plan says restore 500. The record currently says KEEP because of an edit made three days after the decision, which I'm checking with Lee. I'm confirming whether the bonus is live at 300 or 500, and I'll bring the restore decision to Theo, who approved the plan."

**Next steps for you**

1. Ask Lee why he changed the Status and verdict lines on Feb 11, and whether anyone approved it.
2. Check the live bonus value.
3. If it's still 300, take the plan's undo to Theo. If anyone wants to keep the cut, that needs a new approved plan, not an edit to this one.

I haven't changed any files. The only file I wrote is this answer.
