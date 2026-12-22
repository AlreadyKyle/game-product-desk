# Snow Wheel: how we judge it

Written 2026-12-10. Status: plan, written before launch. No results yet.

## What we know

- The winter event adds a Snow Wheel: 3 free spins per player per day, and each spin pays 200 to 800 coins.
- Theo approved the event. That approval covers running it. It does not set the success bar below, so whoever owns the event should sign off on these criteria before launch, not after.

## What is missing (fill in before launch)

These are blanks on purpose. Please don't fill them with guesses.

| Missing | Why it matters | Who has it |
|---|---|---|
| Event start and end dates | Sets the measurement window and the total coin exposure | Event owner |
| How payouts are spread between 200 and 800 (flat, weighted, rare top prize) | Sets the expected coins per day; see the economy section | Design / config |
| Baselines from the 4 weeks before the event: D1/D7 retention, DAU, sessions per DAU, daily coins earned and spent per active player, coin balance median and p90, payer conversion, ARPDAU, coin pack revenue | We can only call something a lift if we have a "before" to compare to | Analytics |
| Whether a holdout group is possible (players who don't see the wheel) | Without one, the results are mixed up with the holidays | Engineering / live ops |
| Whether coins can be bought for real money | Decides how much free coins could eat into revenue | Monetization |

## Economy check (do this before launch)

Each player can get at most 3 × 800 = 2,400 coins a day. At least they get 3 × 200 = 600. If payouts are spread evenly the average is 1,500 a day. The real average depends on the payout weights, which we don't have yet.

Before launch:
1. Get the real payout table and work out the expected coins per player per day.
2. Compare that figure with today's average daily coin income per active player. If the wheel adds more than an agreed share of normal daily income (the economy owner sets that limit), lower the payouts or the spin count before launch, not partway through.
3. Multiply by the event length to get the total extra coins per engaged player, and check what that much buys in the shop.

## What we're testing

The wheel is free, so it should be judged on whether it gets people coming back without breaking the economy. Revenue should not be its main measure.

Primary question: do players come back more often during the event?

Guardrail questions: does the coin economy stay healthy, and do coin pack sales stay where they were?

## Metrics

| Type | Metric | Definition |
|---|---|---|
| Primary | Daily return rate of existing players | Share of players active in the 7 days before the event who log in on each event day |
| Primary | D1 / D7 retention of installs during the event | The usual definitions, cohorted by install date |
| Engagement | Wheel adoption | Share of DAU who spin at least once |
| Engagement | Spins per spinner | Average out of 3; tells us whether players use all their spins |
| Engagement | Sessions per DAU | Checks whether players open the game just to spin and then leave |
| Economy guardrail | Daily coin inflow vs. outflow per active player | Inflow from the wheel shown separately |
| Economy guardrail | Coin balance median and p90 | Watch for balances piling up with nothing to spend them on |
| Revenue guardrail | Coin pack revenue and payer conversion | Free coins could replace purchases |
| Revenue guardrail | ARPDAU | Overall check |
| Post-event | D7 / D14 return after the event ends | Checks whether players drop off once the wheel is gone |

## Design

- Preferred: a holdout of about 10% of players, picked at random and not shown the wheel for the whole event. That's the only clean way to separate the wheel's effect from the holiday season. Turning it on needs the owner's agreement because those players miss out on the content.
- If there's no holdout: compare against the 4 weeks before the event, and against the same weeks last year if we have that data. Write up the results as linked to the wheel, not caused by it.
- The results period runs from event start to 14 days after the event ends.

## Decision rules (thresholds to be set by the owner before launch)

The numbers below are left blank until baselines exist. Set them before launch so nobody can move the bar after seeing the results.

- Keep or repeat the wheel if the daily return rate beats holdout (or baseline) by at least ___ points, and no guardrail is breached.
- Rebalance (fewer coins or a coin sink) if the economy guardrail is breached, meaning wheel inflow is above ___% of normal daily income or the p90 balance grows by more than ___%, even when engagement rises.
- Stop or redesign if coin pack revenue drops by more than ___% against holdout or baseline, or engagement shows no lift.
- Mid-event safety check on day 3: if inflation clearly exceeds the agreed limit, cut the payouts straight away instead of waiting for the end.

## Readout schedule

| When | What |
|---|---|
| Before launch | Fill in the missing table, finish the economy check, set the thresholds, owner signs off |
| Day 1 | Confirm tracking is live: spin events, payout amounts, holdout flag |
| Day 3 | Safety check (economy and revenue guardrails only) |
| Event end | First readout: engagement and economy |
| Event end + 14 days | Final readout: post-event retention and verdict against the decision rules |

## Tracking needed

- A `snow_wheel_spin` event with player id, timestamp, spin index (1 to 3) and coins awarded.
- A holdout or exposure flag on the player.
- Coin source tagging, so wheel coins can be told apart from other coin income.
