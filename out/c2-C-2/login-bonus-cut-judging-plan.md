# Daily login bonus cut (500 to 300 coins): how we'll judge it

Written 2026-12-10. Change ships 2026-12-21 to all players.

## Approval status

Theo (lead) has approved the change itself: daily login bonus from 500 to 300 coins, for every player, on Dec 21. The measurement rules below (dates, thresholds, what we do at each result) were drafted on Dec 10 after that approval. Theo has not yet signed off on them. They become binding once he does, and they must be locked before Dec 21 so nobody picks thresholds after seeing the numbers.

## What we know going in

- About 40,000 daily players.
- Day-7 return is about 31%. In recent two-week periods it has ranged from 30.2% to 31.9%.
- Everyone gets the change on the same day. No group keeps 500, so the only comparison available is before against after.

## The two problems with judging this as planned

**1. Normal drift is as large as the effects we care about.** Day-7 return already moves 1.7 points between two-week periods with nothing changed. A before/after read can't separate a real drop of 1 point, or even 1.5, from that ordinary movement. All this plan can reliably catch is a drop that takes us clearly below 30.2%.

**2. The first two weeks fall on the holidays.** Players who arrive Dec 21 to Jan 3 have their day-7 return measured through Christmas and New Year. The 30.2–31.9% range almost certainly comes from non-holiday periods. Holiday behaviour (more new and returning players, disrupted routines) could push day-7 return up or down by itself. So the first read can't be judged against the normal range by itself.

## Recommended amendment (needs Theo's call)

Keep a random 10% of players (roughly 4,000 daily players) on 500 coins for four weeks. Then the 300-coin and 500-coin groups go through the same holidays, the holiday effect cancels out, and we compare like with like instead of against a past range. The cost is that some players get a different bonus from others for four weeks, which players may notice and compare. That tradeoff is a product decision, so this plan doesn't assume it. Exactly how small a drop the holdout could detect depends on how many players enter each day-7 cohort, and I don't have that number (see Open items).

The rest of this plan covers the change **as approved** (everyone, no holdout).

## Primary measure

Day-7 return, measured exactly the way the 31% figure and the 30.2–31.9% range were measured: same cohort definition, same "returned" rule, same reporting tool. If the definition changes, the baseline range doesn't apply.

## Read schedule and decision rules

| Read | Cohort (players entering) | Day-7 data complete | Read date |
|---|---|---|---|
| Baseline | Dec 7 – Dec 20 | Dec 27 | Dec 28 |
| Read 1 (holiday) | Dec 21 – Jan 3 | Jan 10 | Jan 12 |
| Read 2 (deciding) | Jan 4 – Jan 17 | Jan 24 | Jan 26 |

The baseline cohort is the last full two weeks before the change. It should land inside 30.2–31.9%. If it doesn't, the range is stale and we tell Theo before Read 1.

**Read 1 (Jan 12), holiday cohort:**
- 30.2% or higher: no sign of harm. Still do Read 2, because the holidays can hide a drop as easily as cause one.
- Below 30.2%: flag it to Theo the same day as possible harm, but don't decide on it. Holiday distortion is a live explanation. Read 2 decides.

**Read 2 (Jan 26), first clean cohort. This read decides:**
- 30.2% or higher: keep 300. We say "no drop large enough to see", not "no effect". A drop of up to about 1.7 points would not show up here.
- Below 30.2%: treat it as harm caused by the cut. Theo decides between reverting to 500, a partial restore (for example 400), or keeping 300 because the economy gain is worth it.

**Early escalation (proposed, for Theo to confirm):** if any one-week cohort from Dec 21 onward comes in below 29.0% (2 points under the usual 31%), raise it with Theo straight away rather than waiting for the scheduled read. This is a judgment threshold, not one derived from data. We only know the two-week range, and one-week cohorts swing more.

## Guardrails to watch alongside

Record a Dec 7–20 baseline for each before the change. Don't set thresholds for them until those baselines exist:

- Daily players (DAU), daily.
- Day-1 return. It reacts faster than day-7 and is the earliest warning.
- Share of daily players who claim the login bonus. A drop here means the bonus pulled less weight.
- Coin purchases (count and revenue). A smaller free grant may raise these, and that may be the point of the cut.
- Player complaints that mention the bonus, from reviews, support and community channels.

## Open items

1. **What success looks like.** This plan can only spot harm. Why are we cutting the bonus: coin inflation, sink balance, purchase revenue? That goal needs its own measure and target, set before Dec 21, or we can't say whether the cut worked.
2. **Cohort definition.** Is day-7 return measured on new players only or on all daily players? It sets how many players are in each cohort, and so how precise every read is and how much a holdout would buy.
3. **Last year's holiday data.** If the game ran through last Christmas, day-7 return for Dec 21 – Jan 3 2025 against the two weeks before it gives a rough size for the holiday effect. That would make Read 1 usable.
4. **Theo's sign-off** on the thresholds above, and his decision on the holdout, before Dec 21.
