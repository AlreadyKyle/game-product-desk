# Daily login bonus cut (500 → 300 coins): evaluation plan

Written: 2026-12-10
Change goes live: Monday 2026-12-21, for all players
Approval: **NOT YET SIGNED OFF ON THIS TEXT.** Theo's approval was reported before this document existed, so it can't cover this wording. Theo needs to read this version and sign below before Dec 21.

---

## 1. What we are judging

The question this plan answers: **did cutting the daily login bonus from 500 to 300 coins hurt player return, and if so by how much?**

The reason for the cut (coin inflation, more coin purchases, economy rebalance) isn't written down here. That reason is the "did it work" metric, and it has to be added in section 4 before launch. Without it, this plan can only tell us what the cut cost, not whether it was worth it.

## 2. Baseline we have

| Item | Value | Source |
|---|---|---|
| Daily players | about 40,000 | user, 2026-12-10 |
| Day-7 return | 31% | user, 2026-12-10 |
| Recent two-week D7 range | 30.2% to 31.9% (1.7 points wide) | user, 2026-12-10 |

**Still needed before launch** (no values filled in here because we don't have them):
- **Who D7 is measured on.** Is it new installs, or every player active on a given day? This sets the sample size. If it's installs, we need the daily install count.
- The D7 value for each of the last 8 or more two-week periods, so the noise band is written down and not remembered.
- Last year's D7 for the Dec 21 to Jan 10 period, if the game was live then. This is the only way to see the holiday effect without a holdout.

## 3. The two problems with judging this change

**Problem A: there's no comparison group.** Everyone gets 300 on the same day, so the only read we have is before against after. In recent two-week periods D7 already moved by up to 1.7 points with no change at all. A before/after read therefore **cannot pick out an effect smaller than about 1.7 points**, and anything up to that size will look like normal drift.

**Problem B: the timing.** Dec 21 is the start of Christmas week. Cohorts from Dec 21 to Jan 3 have their D7 window over Christmas and New Year. Install mix, play time and return patterns all change in that window whether or not we touch the bonus. Any D7 movement in that period will mix the bonus cut with the holiday, and a before/after read can't separate the two.

Together these mean that, **as currently set up, a D7 drop within the 30.2–31.9 band means "can't tell," not "no harm."** A drop below 30.2 is real but still can't be pinned on the bonus over the holidays.

## 4. Recommended fix: keep a holdout (decision for Theo)

Keep a random **10% of players on 500 coins** for four weeks (Dec 21 to Jan 17), then move them to 300. Both groups live through the same holidays, so the gap between them is the effect of the bonus.

Approximate size needed to detect a given drop in D7 (31% baseline, 80% power, 5% two-sided):

| Drop we want to detect | Players in D7 cohorts needed, 90/10 split | 80/20 split |
|---|---|---|
| 2.0 points | about 47,000 | about 26,000 |
| 1.5 points | about 83,000 | about 47,000 |
| 1.0 point | about 187,000 | about 105,000 |

If D7 is measured on all daily players (about 40,000 a day), a 90/10 holdout reaches the 1.5-point level within the first week of cohorts. If it's measured on new installs, these numbers have to be checked against the install count. A 20% holdout or a longer window may be needed.

Costs of the holdout: 10% of players get 200 more coins a day for four weeks, and the economy runs at two rates for that time. If players can compare daily rewards with each other (guilds, chat, social), some will notice.

**If Theo says no holdout,** the plan still runs as a before/after read, with the limits in section 3 written into the result.

## 5. Metrics

**Main metric:** D7 return, using the same definition as the baseline above.

**Guardrails (watched, not the decision):**
- D1 return, which shows any reaction within days
- Daily players and sessions per daily player
- Daily login rate among existing players (the bonus is what they log in for)
- Coin purchase conversion and revenue per daily player
- Coin balance and coin sinks (did spending drop with income?)
- Store reviews and support tickets that mention the bonus or coins

**Goal metric:** *to be filled in with the reason for the cut (see section 1).*

**Segments, read separately:**
- **Existing players** (installed before Dec 21). They saw 500 drop to 300 and feel it as a loss. Harm is most likely to show up here.
- **New players** (installed Dec 21 or later). They never saw 500.

## 6. Timeline

| Date | Step |
|---|---|
| By Fri Dec 18 | Fill in the section 2 gaps and the goal metric. Theo decides on the holdout and signs this text. If there's a holdout, set up the assignment and log it. |
| Mon Dec 21 | Change goes live. Record the exact release time. |
| Mon Dec 28 | First D7 read (Dec 21 cohort) and D1 for the first week. Stop-loss check only. |
| Sun Jan 10 | D7 complete for the Dec 21 to Jan 3 cohorts. |
| Mon Jan 11 | **Main read.** |
| Sun Jan 17 | If there's a holdout, move it to 300 and confirm it actually switched. |
| Mon Jan 25 | Follow-up read on the first two-week period after the holidays (Jan 4 to 17 cohorts) to see whether the result holds outside the holidays. |

## 7. Decision rules (fixed before launch)

**With a holdout** (gap = holdout D7 minus 300-coin D7, existing and new players read separately and together):
- Gap under 1 point, or not statistically different from zero: **keep 300.** (A 0–1 point gap can't be ruled out at this sample size. Say so in the result.)
- Gap of 1 to 2 points that is statistically clear: **compare it with the goal metric.** This is the trade-off Theo decides on.
- Gap over 2 points that is statistically clear, or D1 down over 3 points in the first week: **roll back to 500, or try a middle amount (e.g. 400).**

**Without a holdout:**
- Two-week D7 between 30.2 and 31.9: **"can't tell."** Report it that way, not as "no harm."
- Two-week D7 below 30.2: outside recent range. Check it against last year's holiday D7 if we have it. If there's no holiday excuse, treat it as harm and go to the rollback discussion.
- Repeat the read on the post-holiday period (Jan 25) before calling anything final.

**Stop-loss at any time:** D1 down more than 3 points against the same weekday the week before, two days running, together with a jump in bonus-related tickets or reviews. In that case, roll back first and investigate after.

## 8. Things that would ruin the read

- Any other economy, event or live-ops change between Dec 21 and Jan 17. Holiday events usually give out coins that cover the cut. List every planned event here, or move them.
- Changing how D7 is defined or computed partway through.
- The release reaching players slowly (app version rollout), so some keep 500 for days without being tracked. Log the bonus amount each player actually got, not just the release date.

---

Sign-off on this text: ______________________ (Theo) Date: __________
