#!/usr/bin/env python3
"""Change record for live games. Standard library only. Reads and writes one
Markdown file (change-record.md by default) and sends nothing anywhere.

  record.py size  --rate 19 --change 1 --per-day 2500 --wait 7
  record.py size  --mean 1.40 --sd 9 --change 0.20 --per-day 2500
  record.py approve plan.json
  record.py read  C-001 --old 44700 8502 --new 45489 8279
  record.py read  C-002 --worlds worlds.csv
  record.py read  C-003 --actual 18.4
  record.py read  C-004 --before 3.41 --after 3.12 --guardrail 0.44
  record.py swing 3.4 3.5 3.3 3.6 3.4 3.5
  record.py find  daily bonus
  record.py economy econ.json
  record.py flows C-004 --csv flows.csv
  record.py past  past.json
  record.py words P-001 --pages folder --add words.json
  record.py words P-001 --pages folder
  record.py lesson C-001 "..."
  record.py list
"""
import argparse, csv, datetime as dt, hashlib, html, json, math, os, re, sys
from statistics import NormalDist, mean, stdev

START, END = "<!-- approved plan -->", "<!-- end of approved plan -->"
TITLE = "# Change record\n\nWhat we changed, what we said it would do, and what it did. An approved plan is not edited. To change one, approve a new plan.\n"
COMPARES = {
    "players": "players split at random",
    "worlds": "whole worlds split at random",
    "forecast": "everyone, against a forecast written beforehand",
    "before_after": "everyone, the weeks after against the same weeks before",
}
RANGED = (COMPARES["forecast"], COMPARES["before_after"])
FIELDS = [  # key in plan.json, label in the record, required
    ("title", "Title", True), ("change", "Change", True), ("why", "Why", True), ("who", "Who sees it", True),
    ("compare", "Compared by", True), ("split", "Split", False),
    ("measure", "Main number", True), ("counted_as", "Counted as", True), ("kind", "Kind", True), ("better", "Better is", True),
    ("today", "Today", True), ("prediction", "Prediction", True),
    ("forecast", "Forecast without the change", False),
    ("before", "Before window", False), ("after", "After window", False), ("swing", "Normal swing", False),
    ("events", "Holidays and events in the window", False),
    ("per_group", "Planned per group", False), ("can_see", "Can we see it", True),
    ("lines", "Decision lines", False),
    ("steps", "Steps and dates", False),
    ("unclear", "If we can't tell", True),
    ("start", "Start", True), ("decide_on", "Decide on", True),
    ("stop_rule", "Stop rule", True), ("undo_how", "How we put it back", True),
    ("guardrails", "Guardrails (can't win it)", True), ("guardrail_line", "Guardrail line", False),
    ("economy", "Economy", False), ("holdout", "Holdout", True),
    ("tried_before", "Tried before", True), ("owner", "Owner", True), ("approved_by", "Approved by", True),
]
GOAL = re.compile(r"^(at least|no worse than) ([+-]?\d+(?:\.\d+)?)$")
RANGE = re.compile(r"^(-?\d+(?:\.\d+)?) to (-?\d+(?:\.\d+)?)$")
WINDOW = re.compile(r"^(\d{4}-\d\d-\d\d) to (\d{4}-\d\d-\d\d)$")
GUARD = re.compile(r"^(.+?): undo (below|above) ([+-]?\d+(?:\.\d+)?)$")
RSTART, REND = "<!-- result -->", "<!-- end of result -->"
Z = NormalDist().inv_cdf(0.975)


def stop(msg):
    print("STOPPED: " + msg)
    sys.exit(1)


def load(path):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def read_json(path, what):
    """A JSON file as saved by any editor: UTF-8 with or without a BOM, or UTF-16."""
    try:
        raw = open(path, "rb").read()
    except OSError:
        stop(f"Can't open {path}.")
    for enc in ("utf-8-sig", "utf-16"):
        try:
            return json.loads(raw.decode(enc))
        except (UnicodeDecodeError, ValueError):
            continue
    stop(f"{path} isn't valid JSON. It should be {what}. Check the brackets, quotes and commas, and save it as UTF-8.")


def read_page(path):
    """A page saved by any editor. Returns None if it can't be read as text."""
    raw = open(path, "rb").read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        encs = ("utf-16",)
    else:
        encs = ("utf-8-sig", "cp1252")
    for enc in encs:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


def save(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def one_line(v):
    if v is None or v is False:
        return ""
    if isinstance(v, (list, tuple)):
        v = "; ".join(one_line(x) for x in v if one_line(x))
    return " ".join(str(v).split())


SKIP = ("Check code:", "Line codes:")


def plan_lines(body):
    """The plan's lines as they count for the check code: blank lines and extra spaces don't count."""
    return [" ".join(l.split()) for l in body.strip().splitlines() if l.strip() and not l.startswith(SKIP)]


def code_of(body):
    return hashlib.sha256("\n".join(plan_lines(body)).encode("utf-8")).hexdigest()[:12]


def result_code(check, status, lines):
    """Ties a verdict to its plan: the plan's code, the status line and the result lines."""
    norm = [" ".join(l.split()) for l in lines if l.strip()]
    return hashlib.sha256("\n".join([check, " ".join(status.split())] + norm).encode("utf-8")).hexdigest()[:12]


def line_code(line):
    return hashlib.sha256(line.encode("utf-8")).hexdigest()[:6]


def what_changed(e):
    """Lines of an edited plan that don't match what was approved, when the record kept line codes."""
    out0 = []
    if e["plan"].get("Title") and e["plan"]["Title"] != e["title"]:
        out0.append(f"heading changed: it says '{e['title']}', the approved title is '{e['plan']['Title']}'")
    codes = e["plan"].get("Line codes", "").split()
    if not codes:
        return out0
    now = plan_lines(e["body"])
    out = [f"changed or added: {l}" for l in now if line_code(l) not in codes]
    have = {line_code(l) for l in now}
    gone = sum(c not in have for c in codes) - len(out)
    if gone > 0:
        out.append(f"{gone} approved line(s) removed")
    return out0 + out


def entries(text):
    """Every change in the file, oldest first."""
    out = []
    parts = list(re.finditer(r"^## ((?:C|P)-[0-9]{3,}) \| (.+)$", text, re.M))
    for i, m in enumerate(parts):
        end = parts[i + 1].start() if i + 1 < len(parts) else len(text)
        block = text[m.start():end]
        e = {"id": m[1], "title": m[2].strip(), "block": block, "span": (m.start(), end)}
        s = re.search(r"^Status: (.+)$", block, re.M)
        e["status"] = s[1].strip() if s else ""
        if START in block and END in block:
            body = block.split(START, 1)[1].split(END, 1)[0]
            e["plan"] = {k.strip(): one_line(v) for k, v in re.findall(r"^([^:\n]+): (.*)$", body, re.M)}
            e["body"] = body
            e["unchanged"] = e["plan"].get("Check code") == code_of(body) and e["plan"].get("Title", e["title"]) == e["title"]
            if RSTART in block and REND in block:
                res = block.split(RSTART, 1)[1].split(REND, 1)[0]
                lines = [l for l in res.strip().splitlines() if l.strip() and not l.startswith("Result code:")]
                got = re.search(r"^Result code: (\S+)$", res, re.M)
                e["result_ok"] = bool(got) and got[1] == result_code(e["plan"].get("Check code", ""), e["status"], lines)
        elif START in block or END in block or e["status"].startswith("APPROVED"):
            e["damaged"] = True  # an approved plan whose markers were removed
        out.append(e)
    return out


def next_id(text, letter):
    nums = [int(e["id"][2:]) for e in entries(text) if e["id"][0] == letter]
    return f"{letter}-{max(nums, default=0) + 1:03d}"


def day(s, what):
    try:
        return dt.date.fromisoformat(str(s))
    except ValueError:
        stop(f"{what} must be a date like 2027-01-12, not '{s}'.")


def num(s):
    """A number as people type it: 12,000 or 31% or 1.40."""
    try:
        return float(str(s).replace(",", "").replace("$", "").strip().rstrip("%"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{s}' isn't a number")


def fmt(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def fine(x):
    """A number with as many decimals as it needs, up to four: 0.031, 12.5, 1,200."""
    return f"{x:,.4f}".rstrip("0").rstrip(".")


def signed(x):
    return ("+" if x >= 0 else "") + f"{x:.2f}"


# ---------- size ----------
def cmd_size(a):
    if a.rate is not None:
        p = a.rate / 100
        if not 0 < p < 1:
            stop("--rate is a percentage between 0 and 100.")
        var, unit, scale = p * (1 - p), " points", 100
    elif a.mean is not None and a.sd:
        var, unit, scale = a.sd ** 2, "", 1
    else:
        stop("Give --rate (a percentage), or --mean and --sd for an average.")
    if not a.change and not (a.per_day and a.weeks):
        stop("Give --change (the change to look for), or --per-day and --weeks (to see what a test that long can show).")
    if a.per_day is not None and a.per_day <= 0:
        stop("--per-day must be above zero.")
    if a.change:
        n = math.ceil(16 * var / (abs(a.change) / scale) ** 2)
        print(f"To see a change of {fmt(abs(a.change))}{unit}: about {n:,} different players per group, {2 * n:,} in all.")
        if a.per_day:
            weeks = max(math.ceil(2 * n / a.per_day / 7), 1)
            print(f"At {fmt(a.per_day)} new entrants a day: {weeks} whole week(s) to fill the groups"
                  + (f", then {a.wait} more day{'s' if a.wait != 1 else ''} before the last ones can be counted." if a.wait else "."))
            if weeks > 8:
                print("That is longer than 8 weeks. Pick a bigger change, a number that moves sooner, or a forecast.")
    if a.per_day and a.weeks:
        n = a.per_day * 7 * a.weeks / 2
        print(f"In {a.weeks} week(s) with {n:,.0f} players per group, the smallest change you would reliably see is about {fmt(4 * math.sqrt(var / n) * scale)}{unit}.")
    print("Rule used: 16 x variance / change squared (80% chance of seeing it, 5% false alarms).")


def window(v, what):
    m = WINDOW.match(one_line(v))
    if not m:
        stop(f"'{what}' must be a window such as '2027-01-04 to 2027-01-17'.")
    lo, hi = day(m[1], what), day(m[2], what)
    if hi < lo:
        stop(f"'{what}' ends before it starts.")
    return lo, hi


def period(e):
    """The days a recorded change was live or being measured, if the record says."""
    k = e.get("plan", {})
    if WINDOW.match(k.get("After window", "")):
        m = WINDOW.match(k["After window"])
        return dt.date.fromisoformat(m[1]), dt.date.fromisoformat(m[2])
    try:
        if k.get("Start") and k.get("Decide on"):
            return dt.date.fromisoformat(k["Start"]), dt.date.fromisoformat(k["Decide on"])
        d = re.search(r"^Date: (\d{4}-\d\d-\d\d)$", e["block"], re.M)
        return (dt.date.fromisoformat(d[1]),) * 2 if d else None
    except ValueError:
        return None


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    return dt.date(y, mo, (h + l - 7 * m + 114) % 31 + 1)


def holidays(lo, hi):
    """Dates most game numbers move on (North America and Europe), inside lo..hi."""
    out = []
    for y in range(lo.year, hi.year + 1):
        nov1, oct1 = dt.date(y, 11, 1), dt.date(y, 10, 1)
        thanks = nov1 + dt.timedelta((3 - nov1.weekday()) % 7 + 21)
        ca = oct1 + dt.timedelta((0 - oct1.weekday()) % 7 + 7)
        e = easter(y)
        for d, name, keys in ((dt.date(y, 1, 1), "New Year's Day", ("new year",)), (dt.date(y, 2, 14), "Valentine's Day", ("valentine",)),
                              (e - dt.timedelta(2), "Good Friday", ("easter", "good friday")), (e, "Easter", ("easter",)),
                              (ca, "Thanksgiving in Canada", ("thanksgiving",)), (dt.date(y, 10, 31), "Halloween", ("halloween",)),
                              (thanks, "US Thanksgiving", ("thanksgiving",)), (thanks + dt.timedelta(1), "Black Friday", ("black friday", "thanksgiving")),
                              (thanks + dt.timedelta(4), "Cyber Monday", ("cyber monday", "black friday")),
                              (dt.date(y, 12, 24), "Christmas Eve", ("christmas", "holiday")), (dt.date(y, 12, 25), "Christmas", ("christmas", "holiday")),
                              (dt.date(y, 12, 26), "Boxing Day", ("christmas", "boxing", "holiday")), (dt.date(y, 12, 31), "New Year's Eve", ("new year",))):
            if lo <= d <= hi:
                out.append((d, name, keys))
    return out


def as_list(v):
    if isinstance(v, (list, tuple)):
        return [one_line(x) for x in v if one_line(x)]
    return [x.strip() for x in re.split(r"[;,]", one_line(v)) if x.strip()]


def economy_line(items):
    """New ways to earn and spend each currency, as one line. A new source with nothing to take it back out stops."""
    if isinstance(items, dict):
        items = [items]
    out = []
    for it in items:
        if not isinstance(it, dict) or not one_line(it.get("currency", "")):
            stop("Each economy item needs a currency, with its new sources and new sinks: {\"currency\": \"coins\", \"sources\": [...], \"sinks\": [...]}.")
        cur, src, snk, why = one_line(it["currency"]), as_list(it.get("sources", [])), as_list(it.get("sinks", [])), one_line(it.get("no_sink_because", ""))
        if not src and not snk:
            stop(f"{cur}: list the new sources (ways players get it) or new sinks (ways it leaves). If the change adds neither, leave {cur} out.")
        if src and not snk and not why:
            stop(f"{cur} gets new sources ({'; '.join(src)}) and nothing new that takes it back out. Add a sink, or say why none is needed in no_sink_because.")
        out.append(f"{cur}: new sources {'; '.join(src) or 'none'}; new sinks {'; '.join(snk) or 'none'}" + (f" (no sink because {why})" if why else ""))
    return " | ".join(out)


def cmd_economy(a):
    items = read_json(a.items, "a list of currencies, each with currency, sources and sinks")
    print("Economy check: " + economy_line(items).replace(" | ", "\n  "))
    print("Put the same list in the plan's 'economy' so it is saved with the approved plan, then check it per player group afterwards with `flows`.")


def cmd_swing(a):
    v = a.values
    if len(v) < 6:
        stop("Give at least 6 past windows, oldest first, each the same length as the plan's windows and with no change in them.")
    diffs = [y - x for x, y in zip(v, v[1:])]
    s = Z * math.sqrt(sum(d * d for d in diffs) / len(diffs))
    print(f"Normal swing: {fmt(s)}. Between back-to-back windows with no change, this number moved by {signed(min(diffs))} to {signed(max(diffs))}; about 95 in 100 land within ±{fmt(s)}.")
    print("Use it as 'swing'. Leave out windows with a holiday, a sale or another change in them.")


# ---------- approve ----------
def forecast_lines(p, lo, hi):
    """The same rule cmd_read uses for a forecast (or a before and after change), written as plain numbers."""
    kind, size = GOAL.match(one_line(p["prediction"])).groups()
    size, mid, up = float(size), (lo + hi) / 2, p["better"] == "higher"
    s, near, far = (1, lo, hi) if up else (-1, hi, lo)  # near = bad end of the forecast, far = good end
    above, below = ("above", "below") if up else ("below", "above")
    if kind == "no worse than":
        keep = f"keep {above} {fmt(far - s * size)}"
        a, b = mid - s * size, near
        undo = f"undo {below} {fmt(b)}" if (b - a) * s <= 0 else f"undo at {fmt(a)} or {'lower' if up else 'higher'}"
    else:
        a = mid + s * size
        keep = f"keep {above} {fmt(far)}" if (far - a) * s >= 0 else f"keep at {fmt(a)} or {'higher' if up else 'lower'}"
        undo = f"undo {below} {fmt(near + s * size)}"
    return f"{keep}, {undo}, anything between is too close to call, so {p['unclear']}"


def cmd_approve(a):
    plan = read_json(a.plan, "one plan: an object with the fields in plan-fields.md")
    if not isinstance(plan, dict):
        stop("plan.json must hold one plan: an object with the fields in plan-fields.md.")
    title = one_line(plan.get("title", ""))
    if isinstance(plan.get("economy"), (list, dict)):
        plan["economy"] = economy_line(plan["economy"])
    missing = [label for key, label, need in FIELDS if need and not one_line(plan.get(key, ""))]
    if missing:
        stop("Not approved. Still needed: " + ", ".join(missing) + ".")
    for key, label, _ in FIELDS:
        v = one_line(plan.get(key, ""))
        if any(m in v for m in (START, END, RSTART, REND, "Check code:", "Result code:")):
            stop(f"{label} contains the record's own marker text. Reword it.")
    for k in ("compare", "kind", "better", "unclear"):
        plan[k] = one_line(plan.get(k, "")).lower()
    if plan["compare"] not in COMPARES:
        stop("compare must be players, worlds, forecast or before_after.")
    if one_line(plan["counted_as"]).lower() == one_line(plan["measure"]).lower():
        stop("Not approved. 'counted_as' must say exactly how the main number is counted: which players, which event, over what time, from which report. Repeating its name isn't enough.")
    if plan["kind"] not in ("share", "average"):
        stop("kind must be share (a percentage of players) or average (an amount per player).")
    if plan["better"] not in ("higher", "lower"):
        stop("better must be higher or lower.")
    if plan["unclear"] not in ("keep", "undo"):
        stop("unclear must be keep or undo. Decide now what happens if the result is too close to call.")
    if not re.match(r"^[^,]+, \d{4}-\d\d-\d\d$", one_line(plan["approved_by"])):
        stop("Not approved. approved_by must be a name and a date, such as 'Sam, 2027-01-03', from someone who has seen this plan. A yes with conditions, or given before the plan existed, doesn't count.")
    yes = day(one_line(plan["approved_by"]).rsplit(", ", 1)[1], "The date in approved_by")
    if yes > day(a.today, "today"):
        stop(f"approved_by is dated {yes}, after today ({a.today}). Approve it when the yes has been given.")
    g = GOAL.match(one_line(plan["prediction"]))
    if not g:
        stop("prediction must read 'at least 1.0' (a gain) or 'no worse than 0.5' (allowed harm), in points for a share.")
    if g[1] == "at least" and float(g[2]) <= 0:
        stop("'at least' needs a number above zero.")
    if float(g[2]) < 0:
        stop("Write the allowed harm as a positive number, such as 'no worse than 0.5'.")
    if not re.search(r"\d", str(plan["today"])):
        stop("Not approved. 'today' needs the current figure. Without it nobody can judge the result.")
    if not re.search(r"\d", str(plan["stop_rule"])):
        stop("Not approved. 'stop_rule' needs a number, so nobody has to argue on the day.")
    start, end = day(plan["start"], "start"), day(plan["decide_on"], "decide_on")
    if yes > start:
        stop(f"The yes ({yes}) came after the start ({start}). A plan approved once the change was running can't be the rule it's judged by. Approve a new plan with a new start date.")
    if (end - start).days < 7:
        stop("Decide at least one whole week after the start. Weekdays and weekends play differently.")
    spans = [("change", start, end)]
    if plan["compare"] == "forecast":
        r = RANGE.match(one_line(plan.get("forecast", "")))
        if not r or float(r[1]) > float(r[2]):
            stop("A forecast plan needs 'forecast' as a range, such as '18.2 to 19.6': where the number would land with no change.")
    if plan["compare"] == "before_after":
        b, af = window(plan.get("before"), "before"), window(plan.get("after"), "after")
        n = (b[1] - b[0]).days + 1
        if n != (af[1] - af[0]).days + 1 or n % 7:
            stop("before and after must be the same number of whole weeks, such as '2027-01-04 to 2027-01-17' and '2027-01-18 to 2027-01-31'. Weekdays and weekends play differently.")
        if b[1] >= start:
            stop("The before window must end before the change starts.")
        if af[0] < start:
            stop("The after window can't begin before the change starts.")
        if end < af[1]:
            stop("decide_on must be on or after the last day of the after window.")
        try:
            sw = num(plan.get("swing", ""))
        except argparse.ArgumentTypeError:
            sw = 0
        if sw <= 0:
            stop("Not approved. 'swing' needs a number above zero: how far this number moves between two back-to-back windows of this length when nothing changed. Work it out from past windows with `swing`.")
        plan["swing"] = fmt(sw)
        spans = [("before", *b), ("after", *af)]
    else:
        for k in ("before", "after", "swing"):
            plan.pop(k, None)
    if plan["compare"] in ("forecast", "before_after"):
        ev = one_line(plan.get("events", ""))
        if not ev:
            stop("Not approved. A plan judged against time needs 'events': the holidays, sales and game events inside its window and how each is handled, or 'none'.")
        for which, lo_d, hi_d in spans:
            for d, name, keys in holidays(lo_d, hi_d):
                if not any(x in ev.lower() for x in keys):
                    stop(f"Not approved. {name} ({d}) falls inside the {which} window and 'events' doesn't mention it. Say how it's handled, or move the windows.")
    if one_line(plan.get("guardrail_line", "")) and not GUARD.match(one_line(plan["guardrail_line"])):
        stop("guardrail_line must read like 'Revenue per player: undo below 0.42', one number with its own undo line.")
    plan["compare"] = COMPARES[plan["compare"]]
    plan.pop("lines", None)
    if plan["compare"] == COMPARES["forecast"]:
        plan["lines"] = forecast_lines(plan, *(float(x) for x in RANGE.match(one_line(plan["forecast"])).groups()))
        plan.pop("per_group", None)
    elif plan["compare"] == COMPARES["before_after"]:
        plan["lines"] = "change from before to after: " + forecast_lines(plan, -sw, sw)
        plan.pop("per_group", None)
    else:
        if not re.match(r"^[1-9]\d*$", one_line(plan.get("per_group", "")).replace(",", "")):
            stop("Not approved. 'per_group' needs a whole number: how many players (or worlds) you expect in the smaller group.")
        plan["split"] = one_line(plan.get("split") or "50/50")
        if not re.match(r"^\d+/\d+$", plan["split"]):
            stop("split must look like 50/50 or 90/10, old version first.")
    text = load(a.file) or TITLE
    cid = next_id(text, "C")
    body = "\n".join(f"{label}: {one_line(plan[key])}" for key, label, _ in FIELDS if one_line(plan.get(key, "")))
    code = code_of(body)
    same = [e["id"] for e in entries(text) if e["title"].lower() == title.lower() and e["status"].startswith("APPROVED")]
    lines = " ".join(line_code(l) for l in plan_lines(body))
    save(a.file, text.rstrip() + f"\n\n## {cid} | {title}\nStatus: APPROVED {a.today}\n{START}\n{body}\nLine codes: {lines}\nCheck code: {code}\n{END}\n")
    print(f"APPROVED {cid} in {a.file}. Check code {code}. Decide on {end}.")
    if same:
        print(f"Note: {', '.join(same)} has the same title and is still open. If this plan replaces it, say so to the team and judge only {cid}.")
    if "lines" in plan:
        print(f"Decision lines for {one_line(plan['measure'])}: {plan['lines']}")
    if plan["compare"] in RANGED:
        lo_d, hi_d = spans[-1][1:]
        for x in entries(text):
            p = period(x)
            if x["status"].startswith("APPROVED") and p and p[0] <= hi_d and lo_d <= p[1]:
                print(f"Overlap: {x['id']} ({x['title']}) runs {p[0]} to {p[1]}, inside this window. If both reach the same players, neither read is clean. Keep them apart or say in the plan how they'll be told apart.")
    print("Post the check code somewhere the team can see. If the plan or its verdict is edited later, the codes no longer match.")


# ---------- read ----------
def _betacf(a, b, x):
    c, d = 1.0, 1 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 300):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 + num * d
            d = 1 / (d if abs(d) > 1e-300 else 1e-300)
            c = 1 + num / c if abs(1 + num / c) > 1e-300 else 1e-300
            h *= d * c
        if abs(d * c - 1) < 1e-14:
            break
    return h


def t_cdf(t, df):
    x = df / (df + t * t)
    lb = math.lgamma(df / 2 + 0.5) - math.lgamma(df / 2) - math.lgamma(0.5) + (df / 2) * math.log(x) + 0.5 * math.log(1 - x)
    ib = math.exp(lb) * _betacf(df / 2, 0.5, x) / (df / 2)  # regularized I_x(df/2, 1/2)
    return 1 - ib / 2 if t > 0 else ib / 2


def t975(df):
    lo, hi = Z, 20.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < 0.975 else (lo, mid)
    return (lo + hi) / 2


def uneven(n1, n2, split):
    w1, w2 = (int(x) for x in split.split("/"))
    e1 = (n1 + n2) * w1 / (w1 + w2)
    e2 = n1 + n2 - e1
    chi = (n1 - e1) ** 2 / e1 + (n2 - e2) ** 2 / e2
    return 2 * (1 - NormalDist().cdf(math.sqrt(chi)))


OLD_NAMES, NEW_NAMES = {"old", "control", "a", "before"}, {"new", "test", "treatment", "variant", "b", "after"}


def worlds_rows(path):
    if not os.path.isfile(path):
        stop(f"Can't open {path}.")
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        cols = {c.strip().lower(): c for c in (r.fieldnames or [])}
        if "group" not in cols or "value" not in cols:
            stop(f"{path} needs a 'group' column (old or new) and a 'value' column. It has: {', '.join(r.fieldnames or []) or 'no header'}.")
        rows, odd, skipped = [], set(), []
        pl = cols.get("players")
        for n, row in enumerate(r, 2):
            g, v = (row.get(cols["group"]) or "").strip().lower(), (row.get(cols["value"]) or "").strip()
            if not g and not v:
                continue
            if not v:
                stop(f"Row {n} of {path} has no value. Fill it in or take the world out, and say why.")
            if pl is not None and (row.get(pl) or "").strip().replace(",", "") in ("0", "0.0"):
                skipped.append(f"row {n}")
                continue
            try:
                v = float(v.replace(",", "").rstrip("%"))
            except ValueError:
                stop(f"Row {n} of {path}: '{v}' isn't a number.")
            if g in OLD_NAMES:
                rows.append(("old", v))
            elif g in NEW_NAMES:
                rows.append(("new", v))
            else:
                odd.add(g)
        if odd:
            stop(f"{path} has groups called {', '.join(sorted(odd))}. Use old (no change) and new (the change).")
    return rows, skipped


def cmd_read(a):
    text = load(a.file)
    e = next((x for x in entries(text) if x["id"] == a.id.upper()), None)
    if not e:
        stop(f"No {a.id} in {a.file}.")
    if e.get("damaged"):
        stop(f"{e['id']} was approved, but the markers around its plan are gone, so the plan was edited. Find the approved version before judging it.")
    if "plan" not in e:
        stop(f"{e['id']} has no approved plan, so there is no rule to judge it by. Treat any result as a lead and plan a test.")
    k = e["plan"]
    if not e["unchanged"]:
        found = what_changed(e)
        stop(f"The plan in {e['id']} was edited after approval (its check code doesn't match). Find out what changed and who agreed before judging it."
             + ("".join(f"\n  {x}" for x in found) if found else "\n  This record has no line codes, so the script can't say which line."))
    if a.code and a.code.strip().lower() != k["Check code"].lower():
        other = next((x["id"] for x in entries(text) if x.get("plan", {}).get("Check code", "").lower() == a.code.strip().lower()), None)
        stop(f"The check code you gave ({a.code.strip()}) doesn't match the one in the record ({k['Check code']})."
             + (f" It belongs to {other}." if other else " Check it was copied right. If it was, the plan was replaced after approval."))
    if e["status"].startswith(("DECIDED", "NOT VALID")) or re.search(r"^Result on ", e["block"], re.M):
        stop(f"{e['id']} was already read: {e['status']}. A second look needs a new plan.")
    due, today = day(k["Decide on"], "Decide on"), day(a.today, "today")
    if today < due:
        print(f"TOO EARLY. {e['id']} is judged on {due}, {(due - today).days} day(s) from now.")
        print(f"Until then only the stop line counts: {k['Stop rule']}")
        sys.exit(2)
    guard = GUARD.match(k.get("Guardrail line", ""))
    if guard and a.guardrail is None:
        stop(f"This plan has a guardrail line ({k['Guardrail line']}). Give --guardrail with that number for the same period.")

    share, notes, worse_split = k["Kind"] == "share", [], None
    unit = " points" if share else ""
    if k["Compared by"] == COMPARES["forecast"]:
        if a.actual is None:
            stop("This plan is judged against its forecast. Give --actual.")
        lo_f, hi_f = (float(x) for x in RANGE.match(k["Forecast without the change"]).groups())
        d, lo, hi = a.actual - (lo_f + hi_f) / 2, a.actual - hi_f, a.actual - lo_f
        seen = f"actual {fmt(a.actual)}, forecast {fmt(lo_f)} to {fmt(hi_f)}"
        notes.append("Compared with a forecast, not a second group, so something else that happened at the same time could be the cause.")
    elif k["Compared by"] == COMPARES["before_after"]:
        if a.before is None or a.after is None:
            stop(f"This plan compares the weeks after with the weeks before. Give --before and --after, each counted as the plan says ({k['Counted as']}), over before {k['Before window']} and after {k['After window']}.")
        sw = float(k["Normal swing"])
        d = a.after - a.before
        lo, hi = d - sw, d + sw
        seen = f"before {fmt(a.before)} ({k['Before window']}), after {fmt(a.after)} ({k['After window']}), normal swing {fmt(sw)}"
        notes.append("Compared with the weeks before, not a second group at the same time, so anything else that changed between the two windows could be the cause.")
    elif k["Compared by"] == COMPARES["worlds"]:
        if not a.worlds:
            stop("This plan split whole worlds. Give --worlds with columns group (old or new) and value, one row per world.")
        rows, skipped = worlds_rows(a.worlds)
        old, new = [v for g, v in rows if g == "old"], [v for g, v in rows if g == "new"]
        if skipped:
            notes.append(f"Left out, no players: {', '.join(skipped)}.")
        if share and old + new and max(abs(v) for v in old + new) <= 1:
            stop("Every world's value is 1 or less. For a share, give each world's percentage (38 for 38%), not a fraction.")
        if min(len(old), len(new)) < 3:
            stop("Fewer than 3 worlds in a group. That can't separate the change from ordinary differences between worlds.")
        v1, v2 = stdev(old) ** 2 / len(old), stdev(new) ** 2 / len(new)
        if v1 + v2 == 0:
            stop("Every world has the same value. Check the export.")
        df = (v1 + v2) ** 2 / (v1**2 / (len(old) - 1) + v2**2 / (len(new) - 1))
        d = mean(new) - mean(old)
        half = t975(df) * math.sqrt(v1 + v2)
        lo, hi = d - half, d + half
        seen = f"old {fmt(mean(old))} across {len(old)} worlds, new {fmt(mean(new))} across {len(new)} worlds"
    else:
        if not a.old or not a.new:
            stop("Give --old and --new: players and how many did it for a share, or players, average and spread for an average.")
        want = 2 if share else 3
        if len(a.old) != want or len(a.new) != want:
            stop(f"This number is a{' share: give players and how many did it' if share else 'n average: give players, average and spread (standard deviation)'}.")
        n1, n2 = a.old[0], a.new[0]
        if min(n1, n2) < 1:
            stop("A group has no players.")
        if n1 != int(n1) or n2 != int(n2):
            stop("Players must be whole numbers.")
        if not share and min(a.old[2], a.new[2]) <= 0:
            stop("The spread (standard deviation) must be above zero. Take it from the per-player figures.")
        worse_split = uneven(n1, n2, k["Split"])
        if share:
            if any(x < 0 or x != int(x) for x in a.old + a.new):
                stop("For a share give whole numbers: players in each group, then how many of them did it. If you only have percentages, work out the counts first (12,000 players at 31% is 3,720).")
            if a.old[1] > n1 or a.new[1] > n2:
                stop("More players did it than were in the group. Check the export.")
            base = re.search(r"\d+(?:\.\d+)?", k["Today"].replace(",", ""))
            rate = a.old[1] / n1 * 100
            if base and float(base[0]) > 0 and not a.checked and not (float(base[0]) / 5 <= rate <= float(base[0]) * 5):
                stop(f"The old group came out at {rate:.2f}%, but the plan says today is {k['Today']}. Check the figures are players and how many did it, not percentages. If they're right, run it again with --checked.")
            if min(a.old[1], a.new[1], n1 - a.old[1], n2 - a.new[1]) < 5:
                stop("Fewer than 5 players did it (or didn't) in a group. That's too few for a fair range, so nothing was judged or saved. Wait for more players, or plan around a number that happens more often.")
            p1, p2 = a.old[1] / n1, a.new[1] / n2
            half = Z * math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2) * 100
            d, seen = (p2 - p1) * 100, f"old {p1:.2%} of {n1:,.0f}, new {p2:.2%} of {n2:,.0f}"
        else:
            half = Z * math.sqrt(a.old[2] ** 2 / n1 + a.new[2] ** 2 / n2)
            d, seen = a.new[1] - a.old[1], f"old {fmt(a.old[1])} over {n1:,.0f}, new {fmt(a.new[1])} over {n2:,.0f}"
        lo, hi = d - half, d + half

    d, lo, hi = round(d, 9), round(lo, 9), round(hi, 9)
    kind, size = GOAL.match(k["Prediction"]).groups()
    size = float(size)
    gd, glo, ghi = (d, lo, hi) if k["Better is"] == "higher" else (-d, -hi, -lo)
    if worse_split is not None and worse_split < 0.001:
        verdict, why = "NOT VALID", f"the groups came out uneven against the planned {k['Split']} split (chance of that: under 1 in 1,000). Something is sorting players, so the comparison can't be trusted. Fix the split and run it again."
    elif kind == "at least":
        if glo > 0 and gd >= size:
            verdict, why = "KEEP", "it reached the goal, and the gain is unlikely to be luck."
        elif glo > 0 and ghi >= size and k["Compared by"] not in RANGED:
            verdict, why = "KEEP", "the gain is unlikely to be luck, and a gain as big as the goal is still possible."
        elif ghi < size:
            verdict, why = "UNDO", "a gain as big as the goal is ruled out."
        else:
            verdict, why = "CAN'T TELL", "the gain could still be luck, and the goal isn't ruled out."
    else:
        if glo > -size:
            verdict, why = "KEEP", "harm bigger than the limit is ruled out."
        elif gd <= -size and ghi < 0:
            verdict, why = "UNDO", "it is worse, by more than the limit."
        else:
            verdict, why = "CAN'T TELL", "harm bigger than the limit is neither shown nor ruled out."
    alone = None
    if guard and verdict != "NOT VALID":
        line = float(guard[3])
        if (a.guardrail < line) if guard[2] == "below" else (a.guardrail > line):
            alone, verdict = verdict, "UNDO"
        else:
            notes.append(f"Guardrail {guard[1]}: {fine(a.guardrail)}, inside its line ({guard[2]} {fine(line)}).")
    if k["Compared by"] in RANGED and k.get("Start"):
        here = period(e)
        for x in entries(text):
            p = period(x)
            if x["id"] != e["id"] and p and here and p[0] <= here[1] and here[0] <= p[1]:
                notes.append(f"Also in this window: {x['id']} ({x['title']}, {p[0]}" + (f" to {p[1]})" if p[1] != p[0] else ")") + ". If it reached the same players, it could explain part of the result.")
    planned = k.get("Planned per group", "").replace(",", "")
    if planned:
        got = min(len(old), len(new)) if k["Compared by"] == COMPARES["worlds"] else min(n1, n2)
        if got < 0.8 * int(planned):
            notes.append(f"Smaller than planned: {got:,.0f} in the smaller group against {int(planned):,} planned. Find out who is missing.")
    if worse_split is not None and 0.001 <= worse_split < 0.01:
        notes.append(f"The group sizes are slightly off the planned {k['Split']} (about a {worse_split:.1%} chance by luck). Worth checking how players were assigned.")
    clock = dt.date.today()
    if today != clock:
        notes.append(f"Read with the date set to {today}. The computer's clock said {clock}.")
    act = verdict
    if verdict == "CAN'T TELL":
        act = f"CAN'T TELL, so {k['If we can' + chr(39) + 't tell'].upper()} as agreed"
    result = [f"Result on {today}: {act}", f"Seen: {seen}",
              f"Difference: {signed(d)}{unit}, likely between {signed(lo)} and {signed(hi)}",
              f"Rule: {k['Prediction']}{unit[:-1] if share and size == 1 else unit}, so {why}"]
    if alone:
        result.append(f"Guardrail: {guard[1]} came in at {fine(a.guardrail)}, past its line ({guard[2]} {fine(float(guard[3]))}), so UNDO. On the main number alone it was {alone}.")
    result += [f"Note: {n}" for n in notes]
    if a.lesson:
        result.append(f"Lesson: {one_line(a.lesson)}")
    print("\n".join(result))
    if verdict == "NOT VALID":
        status = f"NOT VALID {today}"
    else:
        status = f"DECIDED {today}: {act}"
    block = re.sub(r"^Status: .+$", lambda _: f"Status: {status}", e["block"], count=1, flags=re.M).rstrip()
    s, t = e["span"]
    rc = result_code(k["Check code"], status, result)
    save(a.file, (text[:s] + block + f"\n\n{RSTART}\n" + "\n".join(result) + f"\nResult code: {rc}\n{REND}\n\n" + text[t:]).rstrip() + "\n")
    print(f"Saved to {a.file}.")


# ---------- past ----------
def cmd_past(a):
    if a.items.lower().endswith(".csv"):
        if not os.path.isfile(a.items):
            stop(f"Can't open {a.items}.")
        with open(a.items, newline="", encoding="utf-8-sig") as f:
            items = [{(k or "").strip().lower().replace(" ", "_"): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]
        items = [it for it in items if any(it.values())]
    else:
        items = read_json(a.items, "a list of changes, each with date, title, what_happened, evidence and source")
    if not isinstance(items, list) or not all(isinstance(it, dict) for it in items):
        stop("past.json must be a list of changes, each with date, title, what_happened, evidence and source. Nothing was saved.")
    if not items:
        stop("past.json is empty. Nothing was saved.")
    text = load(a.file) or TITLE
    known = {(re.search(r"^Date: (.+)$", e["block"], re.M) or [0, ""])[1] + e["title"].lower() for e in entries(text) if e["id"][0] == "P"}
    added = 0
    extra = set()
    for i, it in enumerate(items, 1):
        name = f"Item {i} ('{one_line(it.get('title')) or 'no title'}')"
        lack = [x for x in ("date", "title", "what_happened", "evidence", "source") if not one_line(it.get(x, ""))]
        if lack:
            stop(f"{name} is missing: {', '.join(lack)}. Nothing was saved.")
        it["evidence"] = one_line(it["evidence"]).lower()
        if it["evidence"] not in ("measured", "reported", "undone", "none"):
            stop(f"{name}: evidence must be measured, reported, undone or none. Nothing was saved.")
        if not re.match(r"^\d{4}-\d\d(-\d\d)?$", one_line(it["date"])):
            stop(f"{name}: date must look like 2025-03-14, or 2025-03 if only the month is known. Nothing was saved.")
        extra |= set(it) - {"date", "title", "what_happened", "evidence", "source"}
        key = one_line(it["date"]) + one_line(it["title"]).lower()
        if key in known:
            continue
        known.add(key)
        text = text.rstrip() + (f"\n\n## {next_id(text, 'P')} | {one_line(it['title'])}\nStatus: PAST, no approved plan\n"
            f"Date: {one_line(it['date'])}\nWhat happened: {one_line(it['what_happened'])}\nEvidence: {it['evidence']}\nSource: {one_line(it['source'])}\n")
        added += 1
    save(a.file, text)
    print(f"Added {added} past change(s) to {a.file}. {len(items) - added} already there.")
    if extra:
        print(f"Not saved, because past entries keep only date, title, what_happened, evidence and source: {', '.join(sorted(extra))}. Put any result in what_happened.")


# ---------- words ----------
WORDS = "What players still read"
ITEM = re.compile(r'^- \[( |x)\] (.+?) \| "(.*)" \| (.+)$', re.M)


def plain(t):
    """Text as a reader sees it: no tags, no markup, straight quotes, single spaces."""
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
    t = re.sub(r"(?i)</?(p|div|li|ul|ol|tr|td|th|br|h[1-6]|title|section|article|header|footer|table|dt|dd)\b[^>]*>", " ", t)
    t = html.unescape(re.sub(r"</?[a-zA-Z!][^>]*>", "", t))
    t = t.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0xA0: " ", 0x2013: "-", 0x2014: "-",
                     0xAD: None, 0x200B: None, 0x200C: None, 0x200D: None, 0xFEFF: None})
    return " ".join(re.sub(r"[*_`#]", "", t).split()).lower()


def pages(folder):
    if not os.path.isdir(folder):
        stop(f"{folder} isn't a folder. Give the folder that holds the saved pages.")
    out, bad, other = {}, [], []
    for root, _, files in os.walk(folder):
        for n in sorted(files):
            full = os.path.join(root, n)
            if n.startswith("._") or n == "change-record.md":
                continue
            if n.lower().endswith((".txt", ".md", ".html", ".htm", ".csv")):
                t = read_page(full)
                if t is None:
                    bad.append(os.path.relpath(full, folder))
                else:
                    out[os.path.relpath(full, folder)] = plain(t)
            else:
                other.append(os.path.relpath(full, folder))
    if bad:
        print("Couldn't read as text, re-save as UTF-8: " + ", ".join(bad))
    if other:
        print("Skipped, not .txt, .md, .html or .csv: " + ", ".join(other))
    if not out:
        stop(f"No page text found in {folder}. Save each page as .txt, .md or .html first.")
    return out


def cmd_words(a):
    text = load(a.file)
    e = next((x for x in entries(text) if x["id"] == a.id.upper()), None)
    if not e:
        stop(f"No {a.id} in {a.file}. Record the change first: an approved plan, or `past` with evidence none for a change that is already live.")
    have, got = pages(a.pages), [list(m) for m in ITEM.findall(e["block"])]
    if a.add:
        new = read_json(a.add, "a list of lines, each with page, says and why")
        if not isinstance(new, list) or not all(isinstance(it, dict) for it in new):
            stop("The --add file must be a list of lines, each with page, says and why. Nothing was saved.")
        for it in new:
            lack = [x for x in ("page", "says", "why") if not one_line(it.get(x, ""))]
            if lack:
                stop(f"An item is missing: {', '.join(lack)}. Nothing was saved.")
            if it["page"] not in have:
                stop(f"There's no page called {it['page']}. Pages read: {', '.join(have)}. Nothing was saved.")
            if plain(it["says"]) not in have[it["page"]]:
                stop(f"These words aren't on {it['page']}: \"{one_line(it['says'])}\". Copy them exactly. Nothing was saved.")
            row = [" ", it["page"], one_line(it["says"]), one_line(it["why"]).replace("|", "/")]
            if not any(g[1:3] == row[1:3] for g in got):
                got.append(row)
    if not got:
        stop(f"{e['id']} has no list yet. Give --add with a list of page, says and why.")
    unread = set()
    for g in got:
        if g[1] in have:
            g[0] = " " if plain(g[2]) in have[g[1]] else "x"
        else:
            unread.add(g[1])
    left = sum(g[0] == " " for g in got)
    lines = [f'- [{g[0]}] {g[1]} | "{g[2]}" | {g[3]}' for g in got]
    head = f"{WORDS} (checked {a.today}): {left} of {len(got)} still to fix"
    block = re.sub(rf"\n+{re.escape(WORDS)} \(checked [^\n]*(?:\n- \[[ x]\] [^\n]*)*", "", e["block"].rstrip())
    s, t = e["span"]
    save(a.file, (text[:s] + block + "\n\n" + head + "\n" + "\n".join(lines) + "\n\n" + text[t:]).rstrip() + "\n")
    print(head + "\n" + "\n".join(lines))
    print("[ ] means the words are still on the page. [x] means they are gone, not that the new words are right.")
    if unread:
        print("Not checked this time, no copy given: " + ", ".join(sorted(unread)))
    print(f"Saved to {a.file}.")


def cmd_lesson(a):
    text = load(a.file)
    e = next((x for x in entries(text) if x["id"] == a.id.upper()), None)
    if not e:
        stop(f"No {a.id} in {a.file}.")
    if not e["status"].startswith(("DECIDED", "NOT VALID", "PAST")):
        stop(f"{e['id']} hasn't been judged yet. Save the lesson once there's a result.")
    block = e["block"].rstrip() + f"\nLesson ({a.today}): {one_line(a.text)}"
    s, t = e["span"]
    save(a.file, (text[:s] + block + "\n\n" + text[t:]).rstrip() + "\n")
    print(f"Lesson saved under {e['id']} in {a.file}.")


STOPWORDS = set("a an the of to in on for and or we did do was were is it our what when how last time times ever before tried try trying happened happen".split())


def cmd_find(a):
    """What happened last time: entries that mention every word asked about, with dates and results."""
    words = [w for w in re.findall(r"[a-z0-9$%.]+", " ".join(a.words).lower()) if w not in STOPWORDS]
    es = entries(load(a.file))
    if not words:
        stop("Give the words to look for, such as: find daily bonus")
    def stem(w):
        return w[:-1] if len(w) > 3 and w.endswith("s") else w
    def hits(e):
        t = e["block"].lower()
        return sum(stem(w) in t for w in words)
    full = [e for e in es if hits(e) == len(words)]
    part = sorted((e for e in es if len(words) <= 2 * hits(e) < 2 * len(words)), key=hits, reverse=True)[:5]
    if not full and not part:
        print(f"Nothing on record about '{' '.join(words)}' in {a.file} ({len(es)} entries). That means nothing was written down here, not that it was never tried. Ask who was there, and record what they say with `past`.")
        return
    if not full:
        print(f"No entry mentions all of '{' '.join(words)}'. Closest:")
    for e in full or part:
        when = period(e)
        line = re.search(r"^Result on [^\n]+", e["block"], re.M) or re.search(r"^What happened: [^\n]+", e["block"], re.M)
        lessons = re.findall(r"^Lesson[^:]*: ([^\n]+)", e["block"], re.M)
        print(f"{e['id']} | {e['title']} | {when[0] if when else 'no date'} | {e['status']}"
              + (f"\n  {line[0]}" if line else "") + "".join(f"\n  Lesson: {l}" for l in lessons)
              + ("\n  ** PLAN EDITED AFTER APPROVAL **" if not e.get("unchanged", True) else "")
              + ("\n  ** VERDICT EDITED AFTER READING **" if e.get("result_ok") is False else ""))
    if any(e["status"].startswith("PAST") for e in full or part):
        print("PAST entries had no approved plan: their results are leads, not verdicts.")


FLOWS = "Economy after"


def cmd_flows(a):
    """Earned and spent per player, per group and currency, before against after."""
    text = load(a.file)
    e = next((x for x in entries(text) if x["id"] == a.id.upper()), None)
    if not e:
        stop(f"No {a.id} in {a.file}.")
    if not os.path.isfile(a.csv):
        stop(f"Can't open {a.csv}.")
    with open(a.csv, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        cols = {c.strip().lower(): c for c in (r.fieldnames or [])}
        need = ("group", "currency", "period", "earned", "spent")
        if any(c not in cols for c in need):
            stop(f"{a.csv} needs columns group, currency, period (before or after), earned and spent (per player per day). It has: {', '.join(r.fieldnames or [])}.")
        got = {}
        for n, row in enumerate(r, 2):
            v = {c: (row.get(cols[c]) or "").strip() for c in need}
            if not any(v.values()):
                continue
            per = v["period"].lower()
            if per not in ("before", "after"):
                stop(f"Row {n}: period must be before or after.")
            try:
                got[(v["group"], v["currency"], per)] = (num(v["earned"]), num(v["spent"]))
            except argparse.ArgumentTypeError:
                stop(f"Row {n}: earned and spent must be numbers.")
    lines, flags = [], 0
    for g, c in sorted({(g, c) for g, c, _ in got}):
        if (g, c, "before") not in got or (g, c, "after") not in got:
            stop(f"{g}, {c}: needs a before row and an after row.")
        (e1, s1), (e2, s2) = got[(g, c, "before")], got[(g, c, "after")]
        n1, n2 = e1 - s1, e2 - s2
        why = []
        if n1 * n2 < 0:
            why.append("net flow changed direction")
        elif n2 > 0 and n2 > 1.5 * max(n1, 0) + 1e-9 and n1 >= 0:
            why.append("piling up faster")
        if s1 > 0 and s2 < 0.7 * s1:
            why.append("spending fell by more than 30%")
        flags += bool(why)
        lines.append(f"- {g}, {c}: earned {fmt(e1)} to {fmt(e2)}, spent {fmt(s1)} to {fmt(s2)}, net {signed(n1)} to {signed(n2)} a day" + (f" | CHECK: {', '.join(why)}" if why else ""))
    head = f"{FLOWS} (checked {a.today}): {flags} of {len(lines)} to check"
    plan_note = e.get("plan", {}).get("Economy")
    block = re.sub(rf"\n+{re.escape(FLOWS)} \(checked [^\n]*(?:\n- [^\n]*)*", "", e["block"].rstrip())
    s, t = e["span"]
    save(a.file, (text[:s] + block + "\n\n" + head + "\n" + "\n".join(lines) + "\n\n" + text[t:]).rstrip() + "\n")
    print(head + "\n" + "\n".join(lines))
    if plan_note:
        print(f"The plan said: {plan_note}")
    print("These are averages per player per day from your own export. A flag is a place to look, not a verdict.")
    print(f"Saved to {a.file}.")


def cmd_list(a):
    es = entries(load(a.file))
    if not es:
        print(f"No changes recorded in {a.file} yet.")
    ids = [e["id"] for e in es]
    for e in es:
        flag = "" if e.get("unchanged", True) and not e.get("damaged") else "  ** PLAN EDITED AFTER APPROVAL **" + ("".join(f"\n    {x}" for x in what_changed(e)) if "plan" in e else "")
        if e.get("result_ok") is False:
            flag += "  ** VERDICT EDITED AFTER READING **"
        if ids.count(e["id"]) > 1:
            flag += "  ** SAME ID USED TWICE **"
        due = f" | decide on {e['plan']['Decide on']}" if e["status"].startswith("APPROVED") and "plan" in e else ""
        when = re.search(r"^Date: (.+)$", e["block"], re.M)
        w = re.search(rf"^{re.escape(WORDS)} \(checked (.+?)\): (\d+ of \d+) still to fix", e["block"], re.M)
        words = f" | {w[2]} player-facing lines still to fix ({w[1]})" if w and not w[2].startswith("0 ") else ""
        late = " | RESULT OVERDUE" if due and re.match(r"\d{4}-\d\d-\d\d$", e["plan"]["Decide on"]) and e["plan"]["Decide on"] < a.today else ""
        print(f"{e['id']} | {e['title']} | {e['status']}{' | ' + when[1] if when else ''}{due}{late}{words}{flag}")


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--file", default="change-record.md")
    common.add_argument("--today", default=dt.date.today().isoformat(), help="the date to use instead of the computer's clock, such as 2027-02-08")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("size", parents=[common]); s.set_defaults(fn=cmd_size)
    for f in ("--rate", "--mean", "--sd", "--change"):
        s.add_argument(f, type=num)
    s.add_argument("--per-day", type=num)
    for f in ("--weeks", "--wait"):
        s.add_argument(f, type=int)
    s = sub.add_parser("approve", parents=[common]); s.set_defaults(fn=cmd_approve); s.add_argument("plan")
    s = sub.add_parser("read", parents=[common]); s.set_defaults(fn=cmd_read); s.add_argument("id")
    s.add_argument("--old", nargs="+", type=num); s.add_argument("--new", nargs="+", type=num)
    s.add_argument("--worlds"); s.add_argument("--actual", type=num); s.add_argument("--lesson"); s.add_argument("--code")
    for f in ("--before", "--after", "--guardrail"):
        s.add_argument(f, type=num)
    s.add_argument("--checked", action="store_true", help="the figures were checked and are right, though far from the plan's today figure")
    s = sub.add_parser("past", parents=[common]); s.set_defaults(fn=cmd_past); s.add_argument("items")
    s = sub.add_parser("words", parents=[common]); s.set_defaults(fn=cmd_words); s.add_argument("id")
    s.add_argument("--pages", required=True); s.add_argument("--add")
    s = sub.add_parser("lesson", parents=[common]); s.set_defaults(fn=cmd_lesson); s.add_argument("id"); s.add_argument("text")
    s = sub.add_parser("list", parents=[common]); s.set_defaults(fn=cmd_list)
    s = sub.add_parser("find", parents=[common]); s.set_defaults(fn=cmd_find); s.add_argument("words", nargs="+")
    s = sub.add_parser("swing", parents=[common]); s.set_defaults(fn=cmd_swing); s.add_argument("values", nargs="+", type=num)
    s = sub.add_parser("economy", parents=[common]); s.set_defaults(fn=cmd_economy); s.add_argument("items")
    s = sub.add_parser("flows", parents=[common]); s.set_defaults(fn=cmd_flows); s.add_argument("id"); s.add_argument("--csv", required=True)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = p.parse_args()
    a.today = day(a.today, "--today").isoformat()
    a.fn(a)


if __name__ == "__main__":
    main()
