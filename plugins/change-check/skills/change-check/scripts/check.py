#!/usr/bin/env python3
"""Change Check: the numbers behind every step, so the model only words them.

Python 3.9+, standard library only. Same rules and maths as the Change Check web tool
(clayhouse.studio/forbigviking/change-check/). Every number the agents may quote comes from here.

  check.py lines   --data DIR [--as-of DAY] [--find WORDS] [--focus AREA]   what the data holds, what moved, what swings
  check.py target  --data DIR --find WORDS --pct N [--scope N] [--goal TEXT]  a suggested change's target result
  check.py size    --data DIR --sheet FILE                   effect, smallest change a test can see, keep bar
  check.py when    --data DIR --from DAY [--notice N]        first clear Tuesday to Thursday, N days or more after DAY
  check.py decide  --data DIR --sheet FILE [--marks FILE]    Ship, Test or Drop and the seven lines' numbers
  check.py approve --data DIR --sheet FILE --by NAME [--record FILE] [--marks FILE]
  check.py read    ID --data DIR [--record FILE]             Keep, Undo, Run longer or Can't tell
  check.py verify  ID [--record FILE]                        does the record still match its check code
  check.py history --data DIR [--line WORDS] [--record FILE] past checks, newest first, with the last read verdict

Data folder: economy.csv (date,entry,kind,value,unit), optional groups.csv (date,group,metric,value)
and calendar.csv (date,end,what,kind). Daily totals only, never player rows.
"""
import argparse, csv, datetime as dt, hashlib, json, math, os, re, sys

Z_ALPHA = 1.959964                 # the keep bar: 5% two-sided
Z_ALPHA_BETA = Z_ALPHA + 0.841621  # the smallest effect a test is sized to see: keep bar plus 80% power
LENGTH_MARGIN = 1.25               # a length is long enough only when the expected move is a quarter above what it can see
MAX_STEP = 10                      # percent, rule E5: big income cuts come in steps
CUT_NOTICE, PRICE_NOTICE = 7, 30   # days of public notice (rule F2; V3 for a real-money price)
VIP_LEAD = 2                       # VIP hosts brief top spenders this many days before the public post (V6)
BUFFER = 2                         # days a launch keeps clear of a holiday, sale or event (M3)
WINDOW = 91                        # days of history the spread is measured on
RESTART = "the daily restart"
HOLIDAYS = [("12-24", "12-26", "Christmas"), ("12-31", "01-01", "New Year"), ("11-25", "11-29", "US Thanksgiving week")]
KINDS = {"source", "sink", "value", "price"}
SHEET_KINDS = {"source", "sink", "value", "rule", "premium", "real_money_price", "bought_item"}
RECORD = "change-check.md"
STOP = set("""a an and are as at be become becomes by cost costs for from get gets in into is it its more of on or our pay
the their they this to we will with""".split())
LOCKED = ["what", "entry", "kind", "steps", "steps_schedule", "where", "launch", "launch_fixed", "why", "told", "undo", "size_is_guess",
          "do", "expected_per_day", "length", "keep_bar", "min_effect", "before", "after", "read_date", "stops", "outcomes", "flags", "overruled",
          "approved_by", "approved_on", "data_through"]


def die(msg, code=2):
    print(f"Stopped: {msg}", file=sys.stderr)
    sys.exit(code)


def day(s):
    try:
        return dt.date.fromisoformat(str(s).strip()[:10])
    except ValueError:
        return None


def iso(d):
    return d.isoformat()


def say(d):
    return f"{d.strftime('%a %b')} {d.day}, {d.year}"


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def rnd(x, n=1):
    return None if x is None else round(x, n)


def mean(a):
    return sum(a) / len(a) if a else None


def sd(a):
    m = mean(a)
    return math.sqrt(sum((x - m) ** 2 for x in a) / (len(a) - 1)) if len(a) > 1 else None


def corr(a, b):
    ma, mb = mean(a), mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else 0.0


def quantile(a, q):
    s = sorted(a)
    if not s:
        return None
    i = (len(s) - 1) * q
    lo, hi = math.floor(i), math.ceil(i)
    return s[lo] + (s[hi] - s[lo]) * (i - lo)


# ---------- data ----------
class Data:
    def __init__(self, folder, as_of=None):
        self.folder, self.as_of = folder, day(as_of) if as_of else None
        self.series, self.kind, self.unit = {}, {}, {}
        path = os.path.join(folder, "economy.csv")
        if not os.path.exists(path):
            die(f"no economy.csv in {folder}. Needs your data: daily totals as date,entry,kind,value,unit.")
        with open(path, newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            need = {"date", "entry", "kind", "value"}
            if not need <= set(r.fieldnames or []):
                die(f"economy.csv needs the columns {', '.join(sorted(need))} (unit is optional).")
            for row in r:
                d, e = day(row["date"]), (row["entry"] or "").strip()
                if not d or not e or (self.as_of and d > self.as_of):
                    continue   # no peeking: rows after --as-of are never read
                try:
                    v = float(str(row["value"]).replace(",", ""))
                except ValueError:
                    continue
                k = (row.get("kind") or "").strip().lower()
                if k not in KINDS:
                    die(f"economy.csv row {row['date']} {e}: kind must be one of {', '.join(sorted(KINDS))}.")
                self.series.setdefault(e, {})[d] = self.series.get(e, {}).get(d, 0.0) + v
                self.kind[e], self.unit[e] = k, (row.get("unit") or "").strip()
        self.aliases = {}
        apath = os.path.join(folder, "entries.csv")
        if os.path.exists(apath):
            with open(apath, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    self.aliases[(row.get("entry") or "").strip()] = (row.get("also_called") or "").strip()
        self.groups = {}
        gpath = os.path.join(folder, "groups.csv")
        if os.path.exists(gpath):
            with open(gpath, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    d = day(row.get("date"))
                    try:
                        v = float(str(row.get("value")).replace(",", ""))
                    except (TypeError, ValueError):
                        continue
                    if d:
                        self.groups.setdefault((row["group"].strip(), row["metric"].strip()), {})[d] = v
        self.calendar = []
        cpath = os.path.join(folder, "calendar.csv")
        if os.path.exists(cpath):
            with open(cpath, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    s = day(row.get("date"))
                    if s:
                        self.calendar.append({"start": s, "end": day(row.get("end")) or s, "what": (row.get("what") or "").strip(), "kind": (row.get("kind") or "event").strip()})
        last = max((max(v) for v in self.series.values()), default=None)
        self.last = min(last, self.as_of) if (last and self.as_of) else last

    def entry(self, name):
        if name in self.series:
            return name
        hits = [e for e in self.series if name.lower() in (e + " " + self.aliases.get(e, "")).lower()]
        if len(hits) == 1:
            return hits[0]
        die(f"no single entry matches '{name}'. Entries: {'; '.join(sorted(self.series))}.")

    def days(self, entry, start, end):
        s = self.series[entry]
        out, d = [], start
        while d <= end:
            if d in s:
                out.append(s[d])
            d += dt.timedelta(days=1)
        return out

    def recent(self, entry, n=WINDOW, through=None):
        end = through or self.last
        return self.days(entry, end - dt.timedelta(days=n - 1), end)


def spread(values):
    if len(values) < 30:
        return None
    return {"n": len(values), "mean": mean(values), "sd": sd(values), "carry": corr(values[:-1], values[1:])}


def mde(sp, days):
    if not sp or days <= 0:
        return None
    r = max(0.0, min(0.95, sp["carry"]))
    return Z_ALPHA_BETA * sp["sd"] * math.sqrt(2 / days) * math.sqrt((1 + r) / (1 - r))


def calendar_hits(d, cal):
    hits = [c for c in cal if c["start"] <= d <= c["end"]]
    md = d.strftime("%m-%d")
    for a, b, what in HOLIDAYS:
        inside = (a <= md <= b) if a <= b else (md >= a or md <= b)
        if inside:
            hits.append({"start": d, "end": d, "what": what, "kind": "holiday"})
    return hits


def first_clear(start, cal, buffer=BUFFER, max_days=120):
    skipped = []
    for i in range(max_days + 1):
        d = start + dt.timedelta(days=i)
        near = [h for k in range(-(buffer - 1), buffer) for h in calendar_hits(d + dt.timedelta(days=k), cal)] if buffer > 1 else calendar_hits(d, cal)
        near += calendar_hits(d, cal)
        if near:
            for h in near:
                if h["what"] not in skipped:
                    skipped.append(h["what"])
            continue
        if d.weekday() in (1, 2, 3):
            return d, skipped
    return None, skipped


def guardrails(data, through):
    """Daily guardrails with amber and stop lines from the data's own past moves: last 7 days against the 7 before."""
    out = []
    series = [(e, data.series[e], data.unit.get(e, "")) for e in data.series if data.kind[e] == "price"]
    series += [(f"{g} {m}", s, "") for (g, m), s in data.groups.items() if g.upper() == "VIP"]
    for name, s, unit in series:
        days = sorted(d for d in s if d <= through)[-400:]
        a = [s[d] for d in days]
        if len(a) < 60:
            continue
        moves = [(mean(a[i - 6:i + 1]) / mean(a[i - 13:i - 6]) - 1) * 100 for i in range(13, len(a))]
        ab = [abs(x) for x in moves]
        out.append({"line": name, "amber": rnd(quantile(ab, 0.95), 1), "stop": rnd(quantile(ab, 0.99), 1), "now": rnd(moves[-1], 1),
                    "rule": "E4" if "price" in name.lower() else "V5", "text": f"{name}, last 7 days against the 7 before"})
    return out


def seven_day_moves(s, start, end):
    days = sorted(d for d in s if d <= end)
    a = {d: s[d] for d in days}
    out, d = [], start
    while d <= end:
        last7 = [a[d - dt.timedelta(days=k)] for k in range(7) if d - dt.timedelta(days=k) in a]
        prev7 = [a[d - dt.timedelta(days=k)] for k in range(7, 14) if d - dt.timedelta(days=k) in a]
        if len(last7) >= 5 and len(prev7) >= 5:
            out.append((d, (mean(last7) / mean(prev7) - 1) * 100))
        d += dt.timedelta(days=1)
    return out


# ---------- sheet ----------
def read_sheet(path):
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        die(f"can't read the sheet {path}: {e}")
    for k in ("what", "kind", "today"):
        if not s.get(k):
            die(f"the sheet needs '{k}'.")
    if s["kind"] not in SHEET_KINDS:
        die(f"sheet kind must be one of {', '.join(sorted(SHEET_KINDS))}.")
    if not day(s["today"]):
        die("sheet 'today' must be a date, YYYY-MM-DD.")
    s.setdefault("steps", [s["pct"]] if s.get("pct") is not None else [])
    s.setdefault("where", "all")
    s.setdefault("scope_pct", 100)
    return s


def effect(data, sheet):
    if not sheet.get("entry") or not sheet["steps"]:
        return None
    e = data.entry(sheet["entry"])
    base = mean(data.recent(e, 28, day(sheet["today"])))
    if base is None:
        return None
    sp = spread(data.recent(e, WINDOW, day(sheet["today"])))
    first = base * sheet["scope_pct"] / 100 * abs(sheet["steps"][0]) / 100
    return {"entry": e, "unit": data.unit.get(e, ""), "base28": base, "first": first, "spread": sp,
            "direction": "down" if sheet["steps"][0] < 0 else "up"}


def sizing(data, sheet):
    eff = effect(data, sheet)
    if not eff or not eff["spread"]:
        return eff, None
    sp, first = eff["spread"], eff["first"]
    m = {n: mde(sp, n) for n in (14, 28, 84)}
    length = next((n for n in (14, 28) if m[n] * LENGTH_MARGIN <= first), 28)
    min_effect = mde(sp, length)
    return eff, {"length": length, "min_effect": min_effect, "keep_bar": min_effect * Z_ALPHA / Z_ALPHA_BETA,
                 "mde14": m[14], "mde28": m[28], "mde84": m[84], "can_see_28": first >= m[28], "can_see_12wk": first >= m[84],
                 "mean": sp["mean"], "sd": sp["sd"], "carry": sp["carry"], "weekly_swing_pct": weekly_swing(data, eff["entry"], day(sheet["today"])),
                 "first_step_per_day": first, "first_step_per_month": first * 30}


def weekly_swing(data, entry, through):
    a = data.recent(entry, 364, through)
    weeks = [sum(a[i:i + 7]) for i in range(0, len(a) - 6, 7)]
    if len(weeks) < 8:
        return None
    ch = [abs(weeks[i] / weeks[i - 1] - 1) * 100 for i in range(1, len(weeks)) if weeks[i - 1]]
    return rnd(mean(ch), 1)


def plan_steps(sheet, marks=None):
    """Rule E5: a cut to what players earn (a source cut, a sink raise) over 10% comes in announced steps of 10% at most."""
    steps = list(sheet.get("steps") or [])
    kind = sheet["kind"]
    takes = bool(steps) and ((kind == "source" and steps[0] < 0) or (kind == "sink" and steps[0] > 0))
    overruled_e5 = any(m.get("rule") == "E5" and m.get("answer") == "reject" and str(m.get("why") or "").strip() for m in (marks or []))
    if not takes or overruled_e5 or all(abs(x) <= MAX_STEP for x in steps):
        return steps, False
    sign = 1 if steps[0] > 0 else -1
    total, out = abs(sum(steps)), []
    while total > 1e-9:
        x = min(MAX_STEP, total)
        out.append(sign * (int(x) if float(x).is_integer() else round(x, 2)))
        total = round(total - MAX_STEP, 6)
    return out, True


# A claim that a line will move with no number behind it ("minerals will fall"). Such a mark is dropped, as in the web tool.
BARE_MOVE = re.compile(r"\b(will|would|could|may|might|should|to)\s+(fall|drop|rise|climb|go up|go down|crash|spike|jump|shrink|grow|increase|decrease)\b", re.I)


def bare_move(m):
    """True for a mark whose claim says a line will rise or fall with no number in it, and that asks for no data file."""
    claim = str(m.get("claim") or "")
    asks = ".csv" in " ".join(str(m.get(k) or "") for k in ("claim", "numbers", "edit"))   # a request for studio data stays
    return bool(BARE_MOVE.search(claim)) and not re.search(r"\d", claim) and not asks


def small(x):
    return f"{x:,.1f}" if abs(x) >= 1 else f"{x:.2g}"


def expect_words(eff, data):
    """The change's own line, which way and about how much from step 1, in the web tool's words. A flow is per day; a price or level is not."""
    if not eff or eff.get("first") is None:
        return None
    per = " a day" if data.kind.get(eff["entry"]) in ("source", "sink") else ""
    return f"{eff['entry']}: expect {eff['direction']} about {small(eff['first'])} {eff['unit']}{per} from step 1".replace("  ", " ")


def decide(data, sheet, marks=None):
    today = day(sheet["today"])
    marks = marks or []
    dropped = [m for m in marks if bare_move(m)]
    marks = [m for m in marks if not bare_move(m)]
    kind, refund = sheet["kind"], sheet.get("refund") is True
    steps, split = plan_steps(sheet, marks)
    eff, sz = sizing(data, dict(sheet, steps=steps))
    first = eff["first"] if eff else None
    unit = eff["unit"] if eff else ""
    blocks = [m for m in marks if m.get("severity") == "block" and m.get("answer") != "accept"]
    overruled = [m for m in blocks if str(m.get("why") or "").strip()]   # rejected with a reason: on the record, not open
    open_blocks = [m for m in blocks if not str(m.get("why") or "").strip()]
    flags = []
    if split:
        flags.append({"rule": "E5", "text": f"A cut of {abs(sum(sheet['steps'])):g}% comes in {len(steps)} announced steps: "
                      f"{', '.join(f'{x:g}%' for x in steps)}. Each next step starts only after the read before it says Keep."})
    if sheet.get("size_is_guess"):
        flags.append({"rule": "E1", "text": "The size is the team's guess, not a measure. The read shows how far off it was."})
    if open_blocks:
        claim = str(open_blocks[0].get("claim") or open_blocks[0].get("rule") or "a rule failed").rstrip(". ")
        do, why = "Drop", f"A block is open: {claim}. Accept its edit, or reject it with a reason."
    elif kind == "bought_item" and not refund:
        do, why = "Drop", "It cuts the value of something players bought, with no refund or conversion. That cannot be undone."
    elif sz and sz["can_see_28"]:
        do, why = "Test", (f"Step 1 moves {first:,.1f} {unit} a day, enough for a {sz['length']}-day read to see. "
                           "It ships to everyone and is judged before against after, with no test group.")
        if first < LENGTH_MARGIN * sz["mde28"]:
            flags.append({"rule": "T3", "text": f"Step 1 ({first:,.1f} {unit} a day) is close to the smallest change 28 days can see "
                          f"({sz['mde28']:,.1f}), so the read may say Run longer."})
    elif kind in ("premium", "real_money_price", "bought_item"):
        do, why = "Test", "VIP players (top spenders) buy this, and their response is not known from the data. Test before it ships."
    elif not sz and kind not in ("rule", "value"):
        do, why = "Test", "Its effect cannot be estimated from the data, so test it against a rule fixed before launch."
    elif sheet.get("undo_at_restart") is True and kind != "real_money_price":
        if sz:
            do, why = "Ship", (f"No test could see this within 12 weeks (step 1 moves {first:,.1f} {unit} a day), so guardrails decide."
                               if not sz["can_see_12wk"] else f"A 28-day test could not see step 1 ({first:,.1f} {unit} a day), so guardrails decide.")
        else:
            do, why = "Ship", "There is no daily number to test against, and it can be undone at the next restart, so guardrails decide."
    else:
        do, why = "Drop", ("It cannot be undone at the next restart, or the sheet does not say it can, and no test could see it. "
                           "Simulate it first, or confirm it can be undone.")
    notice = PRICE_NOTICE if kind == "real_money_price" else CUT_NOTICE
    wanted = day(sheet.get("launch")) if sheet.get("launch") else None
    if wanted and sheet.get("launch_fixed"):
        # The date is already set (a patch day): keep it and say what it breaks, never move it silently.
        launch, skipped = wanted, []
        clash = [h["what"] for k in range(-(BUFFER - 1), BUFFER) for h in calendar_hits(wanted + dt.timedelta(days=k), data.calendar)
                 if not (h["start"] == wanted and h["kind"] in ("expansion", "update"))]   # the patch it ships in is the change itself
        if wanted.weekday() not in (1, 2, 3):
            flags.append({"rule": "M3", "text": f"{say(wanted)} is not a Tuesday to Thursday."})
        if clash:
            flags.append({"rule": "M2", "text": f"{say(wanted)} is within {BUFFER} days of {', '.join(dict.fromkeys(clash))}."})
        if (wanted - today).days < notice + VIP_LEAD:
            flags.append({"rule": "V3" if kind == "real_money_price" else "F2",
                          "text": f"{plural((wanted - today).days, 'day')} from today to launch: the rule is {notice} days of public notice, plus {VIP_LEAD} for VIP hosts first. Post today."})
    else:
        # VIP hosts brief top spenders VIP_LEAD days before the public post, so the earliest launch leaves room for both.
        start = max(d for d in (wanted, today + dt.timedelta(days=notice + VIP_LEAD)) if d)
        launch, skipped = first_clear(start, data.calendar)
    same = [str(x) for x in (sheet.get("same_patch") or []) if str(x).strip()]
    if same:
        flags.append({"rule": "T6", "text": f"{plural(len(same), 'other change')} ship the same day ({'; '.join(same)}). "
                      f"If they move {eff['entry'] if eff else 'the same line'}, the read can't tell them apart."})
    length = sz["length"] if sz else 28
    read_date = launch + dt.timedelta(days=length) if launch else None
    crosses = []
    if launch:
        d = launch
        while d < read_date:
            for h in calendar_hits(d, data.calendar):
                if h["start"] == launch and h["kind"] in ("expansion", "update"):
                    continue   # the patch the change ships in is the change itself
                if h["what"] not in crosses:
                    crosses.append(h["what"])
            d += dt.timedelta(days=1)
    tell = None
    if launch:
        post = max(today, launch - dt.timedelta(days=notice))
        vip = max(today, post - dt.timedelta(days=VIP_LEAD))
        tell = {"vip_brief": iso(vip), "public_post": iso(post), "notice_days": notice, "notice_given": (launch - post).days,
                "off_switch": "undo at the next daily restart" if sheet.get("undo_at_restart") is True else "not stated: say how it is undone"}
        if vip >= post:
            flags.append({"rule": "V6", "text": f"No room for VIP hosts to brief top spenders before the public post. Brief them first thing on {say(vip)}."})
    stops = guardrails(data, today)
    keep_bar = sz["keep_bar"] if sz and sz["can_see_12wk"] else None
    way = eff["direction"] if eff else None
    if keep_bar is not None:
        outcomes = {"Keep": f"{eff['entry']} {way} {keep_bar:,.1f} {unit} a day or more at day {length} (after against before), and no stop fired.",
                    "Undo": "A stop fired, or it moved the wrong way by the keep bar or more. Undo at the next daily restart.",
                    "Run longer": f"It moved, but less than {keep_bar:,.1f} {unit} a day. Read again 2 weeks later, up to 12 weeks.",
                    "Can't tell": "An event crossed the window and last year's same weeks moved as much, or 12 weeks went by short of the bar."}
    else:
        outcomes = {"Keep": f"Every guardrail held for {length} days. Step 1 is too small to see on its own line, so the guardrails decide.",
                    "Undo": "A stop fired. Undo at the next daily restart.",
                    "Run longer": "A guardrail went amber. Hold the next step and read again 2 weeks later, up to 12 weeks.",
                    "Can't tell": "A guardrail is still amber at 12 weeks."}
    schedule = [{"step": i + 1, "pct": x, "from": iso(launch + dt.timedelta(days=i * length))} for i, x in enumerate(steps)] if launch else []
    return {
        "do": do, "why": why, "entry": eff["entry"] if eff else None, "unit": unit, "direction": way,
        "expect": expect_words(eff, data),
        "first_step_per_day": rnd(first, 1), "first_step_per_month": rnd(first * 30, 0) if first is not None else None, "base_per_day": rnd(eff["base28"], 1) if eff else None, "steps": steps, "steps_schedule": schedule,
        "test": ({"type": "time", "label": "Staged launch, before vs after, no control group" if len(steps) > 1 else "One step, before vs after, no control group",
                  "length": length, "min_effect": rnd(sz["min_effect"], 1), "keep_bar": rnd(keep_bar, 1) if keep_bar is not None else None,
                  "mde14": rnd(sz["mde14"], 1), "mde28": rnd(sz["mde28"], 1), "mde84": rnd(sz["mde84"], 1), "daily_sd": rnd(sz["sd"], 1),
                  "carry": rnd(sz["carry"], 2), "weekly_swing_pct": sz["weekly_swing_pct"], "can_see_28": sz["can_see_28"], "can_see_12wk": sz["can_see_12wk"],
                  "measured_on": f"{WINDOW} days to {iso(today)}"} if sz else None),
        "when": ({"launch": iso(launch), "say": say(launch), "at": RESTART, "skipped": skipped, "fixed": bool(sheet.get("launch_fixed")),
                  "moved_from": sheet.get("launch") if wanted and launch != wanted else None} if launch else None),
        "tell": tell, "flags": flags, "watch": stops, "read": {"date": iso(read_date) if read_date else None, "day": length, "crosses": crosses},
        "keep_bar": rnd(keep_bar, 1) if keep_bar is not None else None, "outcomes": outcomes,
        "open_blocks": [{"rule": m.get("rule"), "claim": m.get("claim")} for m in open_blocks],
        "dropped_marks": [{"agent": m.get("agent"), "rule": m.get("rule"), "claim": m.get("claim"), "reason": "says a line will move with no number"} for m in dropped],
        "overruled": [{"rule": m.get("rule"), "claim": m.get("claim"), "why": str(m.get("why"))[:200]} for m in overruled],
        "before": [iso(launch - dt.timedelta(days=length)), iso(launch - dt.timedelta(days=1))] if launch else None,
        "after": [iso(launch), iso(read_date - dt.timedelta(days=1))] if launch else None,
        "data_through": iso(data.last) if data.last else None,
    }


# ---------- record ----------
def canon(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def code_of(locked):
    return hashlib.sha256(canon({k: locked.get(k) for k in LOCKED}).encode()).hexdigest()[:12]


def line_codes(locked):
    return {k: hashlib.sha256(canon(locked.get(k)).encode()).hexdigest()[:6] for k in LOCKED}


BLOCK = re.compile(r"^## (C-\d{3})[^\n]*\n(.*?)(?=^## C-\d{3}|\Z)", re.S | re.M)
JSON_IN = re.compile(r"```json\n(.*?)\n```", re.S)


def records(path):
    if not os.path.exists(path):
        return {}
    text = open(path, encoding="utf-8").read()
    out = {}
    for rid, body in BLOCK.findall(text):
        m = JSON_IN.search(body)
        code = re.search(r"Check code: `([0-9a-f]{12})`", body)
        lines = re.search(r"Line codes: `([^`]*)`", body)
        out[rid] = {"locked": json.loads(m.group(1)) if m else None, "code": code.group(1) if code else None,
                    "lines": dict(x.split("=") for x in lines.group(1).split(" ")) if lines else {}, "body": body}
    return out


def approve(data, sheet, by, record, marks=None):
    if not by or not by.strip():
        die("a named person approves. Pass --by with their name.")
    d = decide(data, sheet, marks)
    locked = {"what": sheet["what"], "entry": d["entry"], "kind": sheet["kind"], "steps": d["steps"], "steps_schedule": d["steps_schedule"],
              "where": sheet["where"], "launch": d["when"]["launch"] if d["when"] else None, "launch_fixed": bool(sheet.get("launch_fixed")),
              "why": sheet.get("why"), "told": sheet.get("told"), "undo": sheet.get("undo"), "size_is_guess": bool(sheet.get("size_is_guess")),
              "do": d["do"], "expected_per_day": d["first_step_per_day"], "flags": [f["rule"] + ": " + f["text"] for f in d["flags"]], "overruled": d["overruled"],
              "length": d["read"]["day"], "keep_bar": d["keep_bar"], "min_effect": d["test"]["min_effect"] if d["test"] else None,
              "before": d["before"], "after": d["after"], "read_date": d["read"]["date"],
              "stops": [{"line": w["line"], "amber": w["amber"], "stop": w["stop"]} for w in d["watch"]],
              "outcomes": d["outcomes"], "approved_by": by.strip(), "approved_on": sheet["today"], "data_through": d["data_through"]}
    have = records(record)
    rid = f"C-{len(have) + 1:03d}"
    code, lc = code_of(locked), line_codes(locked)
    title = sheet["what"] if len(sheet["what"]) <= 90 else sheet["what"][:90].rsplit(" ", 1)[0] + "..."
    lines = [f"## {rid} · {title}", "",
             f"**Call:** {d['do']}. {d['why']}  ",
             f"**Launch:** {d['when']['say'] if d['when'] else 'no date'}, at {RESTART}. **Read:** {say(day(d['read']['date'])) if d['read']['date'] else 'not set'} (day {d['read']['day']}).  ",
             f"**Keep bar:** {('%s %s a day' % (format(d['keep_bar'], ',.1f'), d['unit'])) if d['keep_bar'] is not None else 'none: too small to see, guardrails decide'}.  ",
             *([f"**Overruled:** {o['rule']}: {o['why']}  " for o in d["overruled"]]),
             *(["**Size:** the team's guess.  "] if sheet.get("size_is_guess") else []),
             f"**Approved by:** {by.strip()} on {sheet['today']}.", "",
             f"Check code: `{code}`  ", f"Line codes: `{' '.join(f'{k}={v}' for k, v in lc.items())}`", "",
             "Anyone can edit this file, but an edited plan no longer matches its code and gets no verdict.", "",
             "```json", json.dumps(locked, indent=1, ensure_ascii=False), "```", ""]
    head = "" if os.path.exists(record) else "# Change Check record\n\nEach change approved with Change Check. Read with `/change-check:read C-00N`.\n\n"
    with open(record, "a", encoding="utf-8") as f:
        f.write(head + "\n".join(lines) + "\n")
    return rid, code, locked


def verify(rid, record):
    recs = records(record)
    if rid not in recs:
        die(f"{rid} is not in {record}.")
    r = recs[rid]
    if not r["locked"] or not r["code"]:
        return False, ["the record has no locked plan or no check code"]
    if code_of(r["locked"]) == r["code"]:
        return True, []
    now = line_codes(r["locked"])
    changed = [k for k in LOCKED if r["lines"].get(k) and r["lines"][k] != now[k]] or ["the code line itself"]
    return False, changed


def read(data, rid, record, days=None):
    ok, changed = verify(rid, record)
    if not ok:
        return {"outcome": "STOPPED", "why": f"{rid} was edited after approval ({', '.join(changed)}). No verdict: approve the new plan as a new record, or restore the old one."}
    L = dict(records(record)[rid]["locked"])
    if L.get("do") == "Drop":
        return {"outcome": "STOPPED", "why": f"{rid} was a Drop: nothing shipped, so there is nothing to read."}
    if not L.get("after"):
        return {"outcome": "STOPPED", "why": "the record has no launch date."}
    length0 = L["length"]
    ladder = sorted(set(list(range(length0, 85, 14)) + [84]))
    noise_bar = L["min_effect"] * Z_ALPHA / Z_ALPHA_BETA if L.get("min_effect") else None
    longer = bool(days) and days != length0
    if longer:
        # A longer read comes only after Run longer, 2 weeks at a time, up to 12 weeks. The first verdict that isn't
        # Run longer stands. The before window stays the locked one; the bars come from the locked numbers only.
        if days not in ladder or days < length0:
            return {"outcome": "STOPPED", "why": f"longer reads are at day {', '.join(str(x) for x in ladder[1:])}."}
        for k in [x for x in ladder if x < days]:
            prev = read(data, rid, record, None if k == length0 else k)
            if prev["outcome"] != "Run longer":
                return {"outcome": "STOPPED", "why": f"the day-{k} read said {prev['outcome']}, and that verdict stands. No longer read."}
        launch = day(L["after"][0])
        scale = math.sqrt((1 + length0 / days) / 2)
        if L.get("keep_bar") is not None:
            L["keep_bar"] = round(L["keep_bar"] * scale, 1)
        if noise_bar:
            noise_bar *= scale
        L["after"] = [iso(launch), iso(launch + dt.timedelta(days=days - 1))]
        L["read_date"], L["length"] = iso(launch + dt.timedelta(days=days)), days
    b0, b1 = day(L["before"][0]), day(L["before"][1])
    a0, a1 = day(L["after"][0]), day(L["after"][1])
    if data.last is None or data.last < a1:
        return {"outcome": "Not yet", "why": f"the read is on {say(day(L['read_date']))}; the data runs to {iso(data.last) if data.last else 'nothing'}. No peeking."}
    res = {"record": rid, "read_date": L["read_date"], "day": L["length"], "keep_bar": L.get("keep_bar"), "before": L["before"], "after": L["after"]}
    fired, amber = [], []
    for st in L["stops"]:
        s = data.series.get(st["line"]) or next((v for (g, m), v in data.groups.items() if f"{g} {m}" == st["line"]), None)
        if not s:
            continue
        mv = seven_day_moves(s, a0, a1)
        worst = max(mv, key=lambda x: abs(x[1])) if mv else None
        recent = [x for x in mv if not longer or x[0] > a1 - dt.timedelta(days=14)]   # a longer read asks: still amber in the last 2 weeks?
        worst_recent = max(recent, key=lambda x: abs(x[1])) if recent else None
        if worst and st["stop"] is not None and abs(worst[1]) > st["stop"]:
            fired.append(f"{st['line']} moved {worst[1]:+.1f}% in 7 days on {say(worst[0])} (stop {st['stop']}%)")
        elif worst_recent and st["amber"] is not None and abs(worst_recent[1]) > st["amber"]:
            amber.append(f"{st['line']} moved {worst_recent[1]:+.1f}% in 7 days on {say(worst_recent[0])} (amber {st['amber']}%)")
    res["stops_fired"], res["amber"] = fired, amber
    diff, unit = None, ""
    if L.get("entry"):
        e = data.entry(L["entry"])
        unit = data.unit.get(e, "")
        before, after = data.days(e, b0, b1), data.days(e, a0, a1)
        if len(before) < 0.8 * length0 or len(after) < 0.8 * L["length"]:
            return {"outcome": "STOPPED", "why": f"too many missing days ({len(before)} of {length0} before, {len(after)} of {L['length']} after)."}
        diff = mean(after) - mean(before)
        lyb = data.days(e, b0 - dt.timedelta(days=364), b1 - dt.timedelta(days=364))
        lya = data.days(e, a0 - dt.timedelta(days=364), a1 - dt.timedelta(days=364))
        ly_diff = mean(lya) - mean(lyb) if lyb and lya else None
        res.update({"entry": e, "unit": unit, "before_per_day": rnd(mean(before)), "after_per_day": rnd(mean(after)), "change_per_day": rnd(diff),
                    "change_pct": rnd(diff / mean(before) * 100) if mean(before) else None, "last_year_same_weeks_change": rnd(ly_diff)})
    crossed = []
    d = a0
    while d <= a1:
        for h in calendar_hits(d, data.calendar):
            if h["what"] not in crossed and not (h["start"] == a0 and h["kind"] in ("expansion", "update")):
                crossed.append(h["what"])
        d += dt.timedelta(days=1)
    res["crossed"] = crossed
    bar = L.get("keep_bar")
    expect = -1 if L["steps"] and L["steps"][0] < 0 else 1
    at_max = L["length"] >= 84
    nxt = next((x for x in ladder if x > L["length"]), 84)
    later = f" Read again at day {nxt} ({say(a0 + dt.timedelta(days=nxt))}) with --days {nxt}."
    ev = f" The window crossed {', '.join(crossed)}." if crossed else ""
    ly = res.get("last_year_same_weeks_change")
    if fired:
        out, why = "Undo", "A stop fired: " + "; ".join(fired) + "."
    elif bar is None and diff is not None and noise_bar and diff * expect < 0 and abs(diff) >= noise_bar:
        out, why = "Undo", f"It moved the wrong way: {diff:+,.1f} {unit} a day, more than the normal swing of {noise_bar:,.1f} allows."
    elif bar is None:
        if amber:
            out = "Can't tell" if at_max else "Run longer"
            why = "A guardrail went amber: " + "; ".join(amber) + "." + ev + (" 12 weeks is the longest read." if at_max else " Hold the next step." + later)
        else:
            moved = (f" {res['entry']} moved {diff:+,.1f} {unit} a day; the plan expected about {expect * (L.get('expected_per_day') or 0):+,.1f}, which this data can't tell from the normal swing."
                     if diff is not None and L.get("expected_per_day") else "")
            out, why = "Keep", f"Every guardrail held for {L['length']} days, and step 1 was too small to see on its own line, so the guardrails decide.{moved}{ev}"
    elif diff is not None and diff * expect < 0 and abs(diff) >= bar:
        out, why = "Undo", f"It moved the wrong way: {diff:+,.1f} {unit} a day against a keep bar of {bar:,.1f}."
    elif diff is not None and crossed and ly is not None and abs(ly) >= bar:
        out, why = "Can't tell", f"The window crossed {', '.join(crossed[:2])}, and last year's same weeks moved {ly:+,.1f} {unit} a day too."
    elif diff is not None and diff * expect > 0 and abs(diff) >= bar:
        out, why = "Keep", f"It moved {diff:+,.1f} {unit} a day, past the keep bar of {bar:,.1f}, and no stop fired.{ev}"
    elif at_max:
        out, why = "Can't tell", f"After 12 weeks it moved {diff:+,.1f} {unit} a day, short of the keep bar of {bar:,.1f}. This data can't separate it from the normal swing."
    else:
        out, why = "Run longer", f"It moved {diff:+,.1f} {unit} a day, short of the keep bar of {bar:,.1f}.{later}"
    if bar is not None:
        res["smallest_visible"] = f"{bar * Z_ALPHA_BETA / Z_ALPHA:,.1f} {unit} a day at this length"
    if L.get("size_is_guess"):
        res["note"] = "The size was the team's guess at approval."
    if out == "Run longer":
        res["next_read"] = {"days": nxt, "date": iso(a0 + dt.timedelta(days=nxt))}
        if len(L.get("steps_schedule") or []) > 1:
            res["note"] = (res.get("note", "") + " Step 2 waits: it starts only after a Keep.").strip()
    res["outcome"], res["why"] = out, why
    return res


def best_match(find, names):
    """The names (entry -> also_called) that match the most words in find, small words left out. The same for lines --find and history --line."""
    words = [w.lower() for w in re.findall(r"\w+", find or "") if len(w) > 1 and w.lower() not in STOP]
    score = {n: sum(w.rstrip("s") in (n + " " + (a or "")).lower() for w in words) for n, a in names.items()}
    best = max(score.values(), default=0)
    return [n for n in names if best and score[n] == best]


def last_read(data, rid, record):
    """The read a person would have by now: day 1 of the ladder, then each longer read only while the one before said Run longer."""
    r = read(data, rid, record)
    while r.get("outcome") == "Run longer" and r.get("next_read"):
        nxt = read(data, rid, record, r["next_read"]["days"])
        if nxt.get("outcome") not in ("Keep", "Undo", "Run longer", "Can't tell"):
            break   # not yet, or stopped: the last verdict stands
        r = nxt
    return r


def history(data, record, line=None):
    """Every check in the record, newest first: code, title, call, dates, the last read verdict and whether it still verifies."""
    recs = records(record)
    text = open(record, encoding="utf-8").read() if os.path.exists(record) else ""
    titles = dict(re.findall(r"^## (C-\d{3}) \u00b7 ([^\n]*)$", text, re.M))
    out = {"record_file": record, "data_through": iso(data.last) if data.last else None, "line": line}
    if line:
        names = {e: data.aliases.get(e, "") for e in data.series}
        for r in recs.values():
            e = (r["locked"] or {}).get("entry")
            if e and e not in names:
                names[e] = ""   # a line this data folder no longer holds is still matched by its name
        out["matched_lines"] = [line] if line in names else best_match(line, names)   # decide passes the full line name
    out["checks"] = []
    for rid in sorted(recs, key=lambda x: int(x[2:]), reverse=True):
        L = recs[rid]["locked"] or {}
        if line and L.get("entry") not in out["matched_lines"]:
            continue
        if data.as_of and (day(L.get("approved_on")) or data.as_of) > data.as_of:
            continue   # no peeking: a check approved after --as-of was not on record yet
        ok, changed = verify(rid, record)
        c = {"code": rid, "title": L.get("what") or titles.get(rid, ""), "line": L.get("entry"), "call": L.get("do"),
             "launch": L.get("launch"), "read_date": L.get("read_date"), "approved_by": L.get("approved_by"), "approved_on": L.get("approved_on"),
             "verifies": ok, "changed": changed, "verdict": None, "verdict_day": None}
        r = last_read(data, rid, record) if ok and L.get("do") != "Drop" else None
        if not ok:
            c["read_status"] = "Edited after approval: no verdict."
        elif L.get("do") == "Drop":
            c["read_status"], c["launch"], c["read_date"] = "Dropped: never shipped, never read.", None, None
        elif r["outcome"] in ("Keep", "Undo", "Run longer", "Can't tell"):
            c["verdict"], c["verdict_day"], c["read_status"] = r["outcome"], r["day"], f"Read at day {r['day']}: {r['outcome']}."
            c["change_per_day"], c["unit"] = r.get("change_per_day"), r.get("unit")
        else:
            c["read_status"] = r["outcome"] + ": " + r["why"]
        when = (day(c["approved_on"]) if c["call"] == "Drop" else day(c["launch"])) or day(c["approved_on"])   # a Drop never launched: the day it was weighed
        stamp = f"{when.strftime('%b')} {when.day}" if when else "no date"
        c["short"] = f"{rid}, {stamp}: " + (c["verdict"] or ("edited, no verdict" if not ok else "Drop" if c["call"] == "Drop" else f"{c['call']}, not read yet"))
        out["checks"].append(c)
    if not out["checks"]:
        out["say"] = (f"Nothing tried before on {' or '.join(out['matched_lines'])}." if line and out.get("matched_lines")
                      else f"No line in the data matches '{line}', and no check names it." if line
                      else f"No checks on record yet. {record} is written when someone approves a change with /change-check:decide.")
    return out


def lines(data, as_of=None, find=None, focus=None):
    through = day(as_of) if as_of else data.last
    rows = []
    for e in sorted(data.series):
        a = data.recent(e, 28, through)
        prev = data.recent(e, 28, through - dt.timedelta(days=28))
        ly = data.recent(e, 28, through - dt.timedelta(days=364))
        if not a:
            continue
        rows.append({"entry": e, "also_called": data.aliases.get(e, ""), "kind": data.kind[e], "unit": data.unit.get(e, ""), "per_day_28d": rnd(mean(a)),
                     "vs_28d_before_pct": rnd((mean(a) / mean(prev) - 1) * 100) if prev and mean(prev) else None,
                     "vs_last_year_pct": rnd((mean(a) / mean(ly) - 1) * 100) if ly and mean(ly) else None,
                     "weekly_swing_pct": weekly_swing(data, e, through), "readable_pct_28d": readable_pct(data, e, through)})
    src = sum(r["per_day_28d"] for r in rows if r["kind"] == "source")
    for r in rows:
        if r["kind"] == "source" and src:
            r["share_of_sources_pct"] = rnd(r["per_day_28d"] / src * 100)
    moved = sorted([r for r in rows if r["vs_28d_before_pct"] is not None], key=lambda r: -abs(r["vs_28d_before_pct"]))[:3]
    if find:
        keep = set(best_match(find, {r["entry"]: r["also_called"] for r in rows}))
        rows = [r for r in rows if r["entry"] in keep]
    out = {"through": iso(through), "entries": rows, "moved_most": [r["entry"] for r in moved],
           "no_match": bool(find) and not rows,
           "calendar_next_90_days": [{"date": iso(c["start"]), "what": c["what"]} for c in sorted(data.calendar, key=lambda c: c["start"]) if through <= c["start"] <= through + dt.timedelta(days=90)]}
    if focus:
        out["focus"] = focus_rows(data, out, focus, through)
    return out


FOCUS = {
    "economy": "coins in and out: the payout and fee lines",
    "vip": "VIP players: the premium price and the VIP lines in groups.csv",
    "players": "player groups: the groups in groups.csv",
    "ops": "timing: the calendar ahead and the lines that moved most",
    "test": "lines a 28-day before and after read can see a small change on",
}
GOAL_MAX = 60


def readable_pct(data, e, through):
    """The smallest move, as a percent of the line, that a 28-day before and after read can see."""
    a = data.recent(e, 28, through)
    m = mde(spread(data.recent(e, WINDOW, through)), 28)
    return rnd(m / abs(mean(a)) * 100, 1) if a and m and mean(a) else None


def focus_rows(data, out, focus, through):
    """Keep only the lines and groups one area can suggest changes on, so pick suggests more in that area alone."""
    rows = out["entries"]
    groups = sorted({g for (g, _m) in data.groups}, key=lambda g: (g.upper() != "VIP", g))
    res = {"area": focus, "covers": FOCUS[focus]}
    if focus == "economy":
        keep = [r for r in rows if r["kind"] in ("source", "sink")]
        keep.sort(key=lambda r: -(r.get("share_of_sources_pct") or 0))
    elif focus == "vip":
        keep = [r for r in rows if r["kind"] == "price" or re.search(r"premium|vip|plex", r["entry"] + " " + r["also_called"], re.I)]
        res["groups"] = [{"group": g, "metric": m} for (g, m) in sorted(data.groups) if g.upper() == "VIP"]
    elif focus == "players":
        keep = []
        res["groups"] = [{"group": g, "metric": m} for (g, m) in sorted(data.groups, key=lambda x: (x[0].upper() != "VIP", x))]
    elif focus == "ops":
        keep = [r for r in rows if r["entry"] in out["moved_most"]]
        res["calendar_next_90_days"] = out["calendar_next_90_days"]
    else:
        keep = sorted([r for r in rows if r.get("readable_pct_28d") is not None], key=lambda r: r["readable_pct_28d"])[:5]
    out["entries"] = keep
    if focus in ("vip", "players") and not res.get("groups"):
        res["say"] = ("No VIP lines in groups.csv, so VIP ideas can use only the premium price." if focus == "vip" and keep else
                      "No groups.csv in the data, so no change here can be tied to a player group's number. Add groups.csv (date,group,metric,value) to use this area.")
    if not keep and not res.get("groups") and not res.get("calendar_next_90_days"):
        res.setdefault("say", f"No line in the data fits {focus}.")
    return res


def target(data, find, pct, scope=100, goal=None):
    """A suggested change's target result: its line, which way, about how much a day from step 1, and the read window, from the data."""
    if goal is not None and len(goal.strip()) > GOAL_MAX:
        die(f"the goal is {len(goal.strip())} characters. Keep it to {GOAL_MAX} or fewer.")
    names = {e: data.aliases.get(e, "") for e in data.series}
    hits = [find] if find in names else best_match(find, names)
    if len(hits) != 1:
        die(f"no line matches '{find}'." if not hits else f"'{find}' matches {len(hits)} lines: {'; '.join(hits)}. Use more words.")
    e, through = hits[0], data.last
    k = data.kind[e]
    sheet = {"entry": e, "kind": k if k in SHEET_KINDS else "value", "steps": [pct], "scope_pct": scope, "today": iso(through)}
    steps, split = plan_steps(sheet)
    eff, sz = sizing(data, dict(sheet, steps=steps))
    if not eff:
        die(f"no daily numbers for {e} in the 28 days to {iso(through)}.")
    first, unit, way = eff["first"], eff["unit"], eff["direction"]
    per = " a day" if k in ("source", "sink") else ""
    window = sz["length"] if sz else 28
    keep_bar = sz["keep_bar"] if sz and sz["can_see_12wk"] else None
    words = f"{e}: {way} about {small(first)} {unit}{per} from step 1, read {window} days after launch".replace("  ", " ")
    words += (f", keep if {way} {small(keep_bar)} {unit}{per} or more" if keep_bar is not None
              else ", too small to see in 12 weeks of this data, so the guardrails decide").replace("  ", " ")
    return {"goal": goal.strip() if goal else None, "line": e, "unit": unit, "direction": way, "steps": steps, "split_e5": split,
            "step1": rnd(first, 2 if abs(first) < 1 else 1), "base": rnd(eff["base28"], 1), "per_day": bool(per),
            "window_days": window, "keep_bar": rnd(keep_bar, 1) if keep_bar is not None else None,
            "data_through": iso(through), "target": words}


def main(argv=None):
    p = argparse.ArgumentParser(prog="check.py", description="Change Check numbers")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("lines", "size", "when", "decide", "approve", "read", "verify", "history", "target"):
        s = sub.add_parser(name)
        if name in ("read", "verify"):
            s.add_argument("id")
        if name != "verify":
            s.add_argument("--data", required=True)
        s.add_argument("--as-of")
        s.add_argument("--find")
        s.add_argument("--line", help="history: only checks on the line these words find, as lines --find does")
        s.add_argument("--focus", choices=sorted(FOCUS), help="lines: only the lines and groups one area (economy, vip, players, ops, test) can suggest changes on")
        s.add_argument("--pct", type=float, help="target: percent per step, minus for a cut")
        s.add_argument("--scope", type=float, default=100, help="target: share of the line the change touches")
        s.add_argument("--goal", help="target: what the change is for, 60 characters at most")
        s.add_argument("--sheet")
        s.add_argument("--marks")
        s.add_argument("--by")
        s.add_argument("--from", dest="start")
        s.add_argument("--notice", type=int, default=0)
        s.add_argument("--days", type=int, help="read: a longer read, whole weeks up to 84")
        s.add_argument("--record", default=RECORD)
    a = p.parse_args(argv)
    if a.cmd == "verify":
        ok, changed = verify(a.id, a.record)
        print(json.dumps({"record": a.id, "matches": ok, "changed": changed}, indent=1))
        return 0 if ok else 1
    marks = json.load(open(a.marks, encoding="utf-8")) if a.marks else []
    sheet = read_sheet(a.sheet) if a.sheet else None
    as_of = a.as_of or (sheet["today"] if sheet else None)
    data = Data(a.data, as_of)
    if a.cmd == "lines":
        out = lines(data, as_of, a.find, a.focus)
    elif a.cmd == "target":
        if not a.find or not a.pct:
            die("target needs --find WORDS and --pct N, a percent per step that is not 0 (minus for a cut).")
        out = target(data, a.find, int(a.pct) if a.pct.is_integer() else a.pct, a.scope, a.goal)
    elif a.cmd == "history":
        out = history(data, a.record, a.line)
    elif a.cmd == "when":
        start = day(a.start) or die("--from needs a date")
        d, skipped = first_clear(start + dt.timedelta(days=a.notice), data.calendar)
        out = {"launch": iso(d) if d else None, "say": say(d) if d else None, "skipped": skipped}
    elif a.cmd in ("size", "decide", "approve"):
        if not sheet:
            die("--sheet is needed.")
        if a.cmd == "size":
            steps, _ = plan_steps(sheet, marks)
            eff, sz = sizing(data, dict(sheet, steps=steps))
            if sz and not sz["can_see_12wk"]:
                sz["keep_bar"] = None   # too small to see in 12 weeks: guardrails decide, as in decide
            out = {"steps": steps, "effect": {k: (rnd(v) if isinstance(v, float) else v) for k, v in (eff or {}).items() if k != "spread"}, "test": {k: (rnd(v, 2 if k == "carry" else 1) if isinstance(v, float) else v) for k, v in (sz or {}).items()}}
        elif a.cmd == "decide":
            out = decide(data, sheet, marks)
        else:
            rid, code, locked = approve(data, sheet, a.by, a.record, marks)
            out = {"record": rid, "check_code": code, "file": a.record, "do": locked["do"], "read_date": locked["read_date"]}
    else:
        out = read(data, a.id, a.record, a.days)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
