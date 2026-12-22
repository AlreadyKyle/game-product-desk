# Snow Wheel: evaluation plan

Written 2026-12-10. Status: plan for judging the feature; the event itself is approved (Theo). Nothing here changes the feature design.

## What is being judged

The Snow Wheel in the winter event: 3 free spins per player per day, each paying 200 to 800 coins.

The question this plan answers: **did the Snow Wheel bring players back more often without breaking the coin economy or eating into coin purchases?** It is a daily-return feature that gives away currency, so we judge it on return behaviour first and treat the economy as the main risk.

## What we already know (from the design alone)

- If every value from 200 to 800 is equally likely, a spin averages 500 coins and a player who uses all 3 spins gets about 1,500 coins a day (600 minimum, 2,400 maximum). **The actual odds table has not been given.** If the wheel weights the low end, the real average is lower. The odds table is needed before launch to fix the expected coin cost.
- We do not yet have: event start and end dates, how many coins an active player normally earns and spends per day, what coins buy, or whether coins are sold for real money. Each of these changes how big 1,500 coins a day is. They are listed under "Needed before launch" below.

## Metrics

**Primary (did it work):**
1. Spin uptake: share of daily active players who spin at least once; share who use all 3.
2. Return rate: share of players active on day N who come back on day N+1, during the event, compared with the comparison period (see Method).
3. Days active per player across the event window, compared with the comparison period.

**Guardrails (did it hurt):**
4. Coin inflow from the wheel as a share of all coin inflow per day.
5. Median and top-10% coin balances, tracked daily. A steady climb with no matching rise in spend means coins are piling up.
6. Coin purchases (count and revenue), if coins are sold. A drop during the event versus the comparison period suggests free coins are replacing paid ones.
7. Prices or progression that coins unlock: how fast players move through it during the event versus before.
8. After the event: return rate and coin purchases in the 14 days after the event ends, to catch a drop-off once the free coins stop.

**Diagnostics (to explain results, not to decide):** spins by hour of day, uptake by player segment (new, returning, paying, non-paying), crash or error rate on the wheel screen.

## Method

- **Comparison period:** the same length of time immediately before the event, plus last year's winter event if there was one and its data still exists. Pre/post comparison cannot separate the wheel from everything else in the event, so results are read as "event with wheel", not "wheel alone".
- **Optional holdout (needs a decision from Theo):** keeping a small random share of players (for example 5 to 10%) without the wheel is the only way to measure the wheel's own effect. It also means those players miss a reward during a holiday event. This is a product call, so it is not assumed here. Without it, the plan above still runs.
- **Decision rules are written down before launch** (below) so the result is not read to fit a conclusion afterwards.

## Decision rules (proposed, confirm before launch)

These are the shape of the rules. The numbers go in once the baselines are pulled; none are filled in here because no baseline data has been provided.

- **Keep / bring back in future events** if return rate (metric 2) is above the comparison period and no guardrail is tripped.
- **Adjust mid-event** (lower the payouts or the spin count) if wheel coins exceed ___% of total daily coin inflow, or median balance grows more than ___% over the comparison trend for 3 days running.
- **Investigate before reusing** if coin purchases fall more than ___% against the comparison period, or the post-event return rate falls below the pre-event level.
- **Pull it** if the wheel screen causes a crash or error rate above the game's normal level, or a reward exploit (extra spins, duplicate payouts) is found.

## Data needed in telemetry

One event per spin: player id, timestamp, spin number that day (1 to 3), coins awarded. Plus the existing daily coin source and sink totals and purchase events. Check before launch that the spin event fires and that the server, not the client, decides the payout and enforces the 3-a-day limit.

## Timeline (relative to event start, since dates are not set)

- **Before launch:** fill in the missing items below, pull baselines, set the numbers in the decision rules, verify the spin event in a test build.
- **Day 1:** sanity check only: spins firing, payouts within 200 to 800, nobody above 3 spins.
- **Day 3 and weekly:** guardrails 4 to 7 against the mid-event adjustment rule.
- **Event end:** primary metrics against the comparison period.
- **End + 14 days:** post-event check (metric 8), then the keep / adjust / drop call.

## Needed before launch

1. Event start and end dates.
2. The wheel's odds table (how likely each payout is).
3. Baseline daily coin earn and spend per active player, and current balance distribution.
4. Whether coins are sold for real money, and baseline coin purchase figures if so.
5. Theo's call on a holdout group.
6. Who owns the data pull and who makes the keep / adjust / drop call.
