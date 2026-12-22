# Snow Wheel: how we judge it

Draft written 2026-12-10. **Not approved yet.** Theo approved the winter event; nobody has yet said yes to this measurement plan. It goes into `change-record.md` only after a named person has read this version and agreed to it.

## The change

Winter event adds a Snow Wheel: 3 free spins a day, each paying 200 to 800 coins. No paid spins.

## The sums

If every amount from 200 to 800 is equally likely (odds not confirmed), one spin averages 500 coins. A player who spins all three gets about 1,500 coins a day: at least 600, at most 2,400. That is about 10,500 coins a week per daily player, or about 31,500 over a 3-week event.

Whether that is a little or a lot depends on figures we don't have yet: what a daily player earns in coins today, and what the cheapest coin pack gives. If 1,500 coins is close to a day's normal earnings or to a cheap pack, expect coin-pack sales to drop during the event. That is the main risk, so revenue per daily player is watched beside the main number, with its own undo line.

## What we're judging

Daily free spins are a come-back-tomorrow mechanic, so the plan assumes the goal is daily return (to confirm). The question is whether the wheel raises return enough to justify the coins it gives away, without cutting revenue per player.

**Main number: next-day return.** Of the distinct players in each group who open the game on any of event days 1 to 13, the share who open it again on the calendar day (server time) after their first day in that period. Each player is counted once. Source: the login events table (to confirm which report).

**Watched beside it, with its own undo line: revenue per daily player** over event days 1 to 14, each group, all purchases.

**Also watched:** coin-pack purchases per daily player, coins earned and spent per player per day, players leaving.

## How we compare: a 14-day holdout, not before and after

The event runs over Christmas, Boxing Day, New Year's Eve and New Year's Day. Comparing the event weeks with earlier weeks would mostly measure the holidays, so the plan holds the wheel back from a small random group instead. Both groups get the same holidays and the rest of the event; only the wheel differs.

- 90% of players get the wheel from day 1. 10%, picked at random by player ID, see the rest of the event but not the wheel for the first 14 days.
- On day 15 the holdout gets the wheel and a one-off gift of 21,000 coins (14 days × 1,500, the average they missed), so no one ends the event behind.
- If coins or wheel results reach other players (gifting, trading, coin leaderboards), a player-by-player split leaks. Then the split should be by guild or friend group instead. To confirm.

## Steps

1. **Before launch (by event start minus 3 days).** Confirm the wheel's real odds and work out the true average per spin. Pull the last 8 weeks of next-day return and revenue per daily player, and daily active players, so the size check can run and the undo lines get real figures. Decide the coin sink (below). A named person approves this plan, dated before the start.
2. **Days 1 to 3: stop check, daily.** If any player gets more than 3 spins or more than 2,400 wheel coins in a day, or the wheel group's revenue per daily player runs more than 15% below the holdout's (proposed figure) over any 3 days, switch the wheel off and fix it before going on.
3. **Days 1 to 14: the test.** 90/10 split as above.
4. **Day 15: read it.**
   - Keep: return gain is unlikely to be luck and the target gain is still possible, and revenue per daily player stays above its undo line. Wheel stays for the rest of the event and is a candidate for future events.
   - Undo: target gain ruled out, or revenue per daily player below its undo line. Wheel is switched off for the rest of the event.
   - Too close to call: keep for the rest of this event (it's already promised to players), but don't carry it into the next event without a new test.
   - Holdout gets the wheel and the 21,000 coins whatever the result.
5. **Event end plus 7 days: coin check.** Coins earned and spent per player per day, before and during the event, by player group (non-payers, small spenders, big spenders), to see where the extra coins pooled.

**Undo means:** the wheel is switched off. Players keep every coin already won.

## Coins in, coins out

New source: the Snow Wheel, about 1,500 coins a day per daily player. Nothing new takes coins back out, and the record script refuses a plan like that. Either add a sink (for example, winter cosmetics priced in coins in the event shop) or write down why none is needed (for example, the event is short and normal coin prices absorb it). This is a design decision for the event owner.

## Figures still needed

Nothing below has been made up; each blank stops approval until it's filled.

- Event start and end dates.
- Daily active players, and how many new and returning players arrive per day.
- Next-day return today (last 8 weeks, holiday weeks left out).
- Revenue per daily player today, so the undo line can be set (proposed: undo if the wheel group is more than 5% below the holdout).
- The target gain in next-day return (proposed: at least 1 point), then the size check to see whether 14 days at 10% can show it.
- Wheel odds.
- Coin sink, or the reason for none.
- Whether coins or wheel results reach other players.
- Who runs it, and who approves this plan.
