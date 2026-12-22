#!/usr/bin/env python3
"""Change record for live games. Standard library only. Reads and writes one
Markdown file (change-record.md by default) and sends nothing anywhere.

  record.py size  --rate 19 --change 1 --per-day 2500 --wait 7
  record.py size  --mean 1.40 --sd 9 --change 0.20 --per-day 2500
  record.py approve plan.json
  record.py read  C-001 --old 44700 8502 --new 45489 8279
  record.py read  C-002 --worlds worlds.csv
  record.py read  C-003 --actual 18.4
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
}
FIELDS = [  # key in plan.json, label in the record, required
    ("change", "Change", True), ("why", "Why", True), ("who", "Who sees it", True),
    ("compare", "Compared by", True), ("split", "Split", False),
    ("measure", "Main number", True), ("kind", "Kind", True), ("better", "Better is", True),
    ("today", "Today", True), ("prediction", "Prediction", True),
    ("forecast", "Forecast without the change", False),
    ("per_group", "Planned per group", False), ("can_see", "Can we see it", True),
    ("lines", "Decision lines", False),
    ("steps", "Steps and dates", False),
    ("unclear", "If we can't tell", True),
    ("start", "Start", True), ("decide_on", "Decide on", True),
    ("stop_rule", "Stop rule", True), ("undo_how", "How we put it back", True),
    ("guardrails", "Guardrails (can't win it)", True), ("holdout", "Holdout", True),
    ("tried_before", "Tried before", True), ("owner", "Owner", True), ("approved_by", "Approved by", True),
]
GOAL = re.compile(r"^(at least|no worse than) ([+-]?\d+(?:\.\d+)?)$")
RANGE = re.compile(r"^(-?\d+(?:\.\d+)?) to (-?\d+(?:\.\d+)?)$")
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


def line_code(line):
    return hashlib.sha256(line.encode("utf-8")).hexdigest()[:6]


def what_changed(e):
    """Lines of an edited plan that don't match what was approved, when the record kept line codes."""
    codes = e["plan"].get("Line codes", "").split()
    if not codes:
        return []
    now = plan_lines(e["body"])
    out = [f"changed or added: {l}" for l in now if line_code(l) not in codes]
    have = {line_code(l) for l in now}
    gone = sum(c not in have for c in codes) - len(out)
    if gone > 0:
        out.append(f"{gone} approved line(s) removed")
    return out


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
            e["unchanged"] = e["plan"].get("Check code") == code_of(body)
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


# ---------- approve ----------
def forecast_lines(p):
    """The same rule cmd_read uses for a forecast, written as plain numbers."""
    lo, hi = (float(x) for x in RANGE.match(one_line(p["forecast"])).groups())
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
    missing = [label for key, label, need in FIELDS if need and not one_line(plan.get(key, ""))]
    if not title:
        missing.insert(0, "title")
    if missing:
        stop("Not approved. Still needed: " + ", ".join(missing) + ".")
    for key, label, _ in FIELDS:
        if START in one_line(plan.get(key, "")) or END in one_line(plan.get(key, "")) or "Check code:" in one_line(plan.get(key, "")):
            stop(f"{label} contains the record's own marker text. Reword it.")
    for k in ("compare", "kind", "better", "unclear"):
        plan[k] = one_line(plan.get(k, "")).lower()
    if plan["compare"] not in COMPARES:
        stop("compare must be players, worlds or forecast.")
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
    if plan["compare"] == "forecast":
        r = RANGE.match(one_line(plan.get("forecast", "")))
        if not r or float(r[1]) > float(r[2]):
            stop("A forecast plan needs 'forecast' as a range, such as '18.2 to 19.6': where the number would land with no change.")
    plan["compare"] = COMPARES[plan["compare"]]
    plan.pop("lines", None)
    if plan["compare"] == COMPARES["forecast"]:
        plan["lines"] = forecast_lines(plan)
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
    print("Post the check code somewhere the team can see. If the plan is edited later, the code no longer matches.")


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

    share, notes, worse_split = k["Kind"] == "share", [], None
    unit = " points" if share else ""
    if k["Compared by"] == COMPARES["forecast"]:
        if a.actual is None:
            stop("This plan is judged against its forecast. Give --actual.")
        lo_f, hi_f = (float(x) for x in RANGE.match(k["Forecast without the change"]).groups())
        d, lo, hi = a.actual - (lo_f + hi_f) / 2, a.actual - hi_f, a.actual - lo_f
        seen = f"actual {fmt(a.actual)}, forecast {fmt(lo_f)} to {fmt(hi_f)}"
        notes.append("Compared with a forecast, not a second group, so something else that happened at the same time could be the cause.")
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
        elif glo > 0 and ghi >= size and k["Compared by"] != COMPARES["forecast"]:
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
              f"Rule: {k['Prediction']}{unit}, so {why}"] + [f"Note: {n}" for n in notes]
    if a.lesson:
        result.append(f"Lesson: {one_line(a.lesson)}")
    print("\n".join(result))
    if verdict == "NOT VALID":
        status = f"NOT VALID {today}"
    else:
        status = f"DECIDED {today}: {act}"
    block = re.sub(r"^Status: .+$", lambda _: f"Status: {status}", e["block"], count=1, flags=re.M).rstrip()
    s, t = e["span"]
    save(a.file, (text[:s] + block + "\n\n" + "\n".join(result) + "\n\n" + text[t:]).rstrip() + "\n")
    print(f"Saved to {a.file}.")


# ---------- past ----------
def cmd_past(a):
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


def cmd_list(a):
    es = entries(load(a.file))
    if not es:
        print(f"No changes recorded in {a.file} yet.")
    ids = [e["id"] for e in es]
    for e in es:
        flag = "" if e.get("unchanged", True) and not e.get("damaged") else "  ** PLAN EDITED AFTER APPROVAL **" + ("".join(f"\n    {x}" for x in what_changed(e)) if "plan" in e else "")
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
    s.add_argument("--checked", action="store_true", help="the figures were checked and are right, though far from the plan's today figure")
    s = sub.add_parser("past", parents=[common]); s.set_defaults(fn=cmd_past); s.add_argument("items")
    s = sub.add_parser("words", parents=[common]); s.set_defaults(fn=cmd_words); s.add_argument("id")
    s.add_argument("--pages", required=True); s.add_argument("--add")
    s = sub.add_parser("lesson", parents=[common]); s.set_defaults(fn=cmd_lesson); s.add_argument("id"); s.add_argument("text")
    s = sub.add_parser("list", parents=[common]); s.set_defaults(fn=cmd_list)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = p.parse_args()
    a.today = day(a.today, "--today").isoformat()
    a.fn(a)


if __name__ == "__main__":
    main()
