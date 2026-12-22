#!/usr/bin/env python3
"""Checks a web game against each platform's published rules. Standard library
only. Reads references/rules.json, writes one Markdown file (platform-plan.md
by default) and sends nothing anywhere.

  platforms.py questions                          the facts it needs
  platforms.py check facts.json                   every platform, best fit first
  platforms.py show microsoft-store               each rule, in the platform's words
  platforms.py start microsoft-store              turn it into a to-do list
  platforms.py add "Test with 20 players" --who Lee   add your own step
  platforms.py done 2 --by Lee                    tick one off
  platforms.py owner 3 Lee                        say who does it
  platforms.py todo                               what's left
  platforms.py recheck poki page.txt [more.txt]   are the rules still on the page?
"""
import argparse, datetime as dt, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FEATURE = {"sells": "selling for real money", "slots": "the slots", "random_paid": "paid random items", "chat": "chat",
           "own_login": "your own login", "own_server": "your own servers", "own_ads": "your own ads"}
EU = set("austria belgium bulgaria croatia cyprus czechia denmark estonia finland france germany greece hungary ireland italy latvia lithuania luxembourg malta netherlands poland portugal romania slovakia slovenia spain sweden eu".split())
GROUPS = {"women": "women", "men": "men", "under_25": "under 25s", "25_44": "people 25 to 44", "45_plus": "people 45 and over"}
TIERS = ["YES, AFTER CHANGES", "ASK FIRST", "ONLY IF YOU CUT", "NO"]


def stop(msg):
    print("STOPPED: " + msg)
    sys.exit(1)


def read(path):
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            return f.read()
    except OSError:
        stop(f"Can't open {path}.")


def read_json(path, what):
    try:
        return json.loads(read(path))
    except ValueError:
        stop(f"{path} isn't valid JSON. It should be {what}. Check the brackets, quotes and commas.")


def default_keep(facts):
    keep = facts.get("must_keep")
    if keep is None:
        return ["sells"] if facts.get("sells") else []
    return keep


def one_row(*texts):
    if any("|" in t or "\n" in t for t in texts if t):
        stop("Write it on one line, without the | sign.")


def save(path, text):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def pack():
    return json.loads(read(os.path.join(HERE, "..", "references", "rules.json")))


def find(data, name):
    want = re.sub(r"[^a-z]", "", name.lower())
    for p in data["platforms"]:
        if want and want in (re.sub(r"[^a-z]", "", p["key"]), re.sub(r"[^a-z]", "", p["name"].lower())):
            return p
    stop(f"No platform called {name}. Choose from: " + ", ".join(p["key"] for p in data["platforms"]) + ".")


ALIAS = {"czech republic": "czechia", "holland": "netherlands", "deutschland": "germany", "österreich": "austria", "osterreich": "austria",
         "españa": "spain", "espana": "spain", "italia": "italy", "polska": "poland", "sverige": "sweden", "suomi": "finland",
         "danmark": "denmark", "nederland": "netherlands", "belgië": "belgium", "belgique": "belgium", "éire": "ireland", "republic of ireland": "ireland",
         "hellas": "greece", "magyarország": "hungary", "slovak republic": "slovakia", "european union": "eu"}


def country(v):
    if not isinstance(v, str):
        stop("company_country must be a country's name, such as Germany, or null if nobody knows.")
    v = re.sub(r"^the ", "", v.strip().lower().replace(".", ""))
    v = ALIAS.get(v, v)
    if v in ("us", "usa", "united states", "america"):
        return "US"
    if v in ("uk", "gb", "united kingdom", "great britain", "england", "scotland", "wales", "northern ireland"):
        return "UK"
    return "EU" if v in EU else "OTHER"


def test(want, have):
    if isinstance(want, str):  # ">50" or ">=30", in MB
        op, n = re.match(r"(>=?)(\d+)", want).groups()
        return have >= float(n) if op == ">=" else have > float(n)
    return have in want if isinstance(want, list) else have == want


def applies(rule, facts):
    """True, False, or the list of facts still needed."""
    need = []
    for k, want in rule["when"].items():
        have = facts.get(k)
        if have is None:
            need.append(k)
        elif not test(want, have):
            return False
    return need or True


def judge(p, facts, keep):
    hit, need = [], set()
    for r in p["rules"]:
        a = applies(r, facts)
        if a is True:
            hit.append(r)
        elif a and r["effect"] in ("cut", "change", "ask"):
            need.update(a)
    cuts = [r for r in hit if r["effect"] == "cut"]
    lost = list(dict.fromkeys(next(iter(r["when"])) for r in cuts))
    asks = [r for r in hit if r["effect"] == "ask" and not r.get("soft")]
    work = sum(r["size"] for r in hit if r["effect"] in ("change", "cut"))
    tier = 3 if set(lost) & set(keep) else 2 if cuts else 1 if asks else 0
    return dict(p=p, hit=hit, need=sorted(need), lost=lost, asks=len(asks), work=work, tier=tier)


def verdict(j):
    names = " and ".join(FEATURE.get(k, k) for k in j["lost"])
    if j["tier"] == 3:
        return f"NO. It would mean giving up {names}"
    if j["tier"] == 2:
        return f"ONLY IF YOU CUT {names}"
    return TIERS[j["tier"]]


def load_facts(path, data):
    facts = read_json(path, "an object of facts, as questions lists them")
    if not isinstance(facts, dict):
        stop("The facts file must be one object of facts, as questions lists them.")
    known = {f["key"] for f in data["facts"]}
    odd = set(facts) - known - {"game", "must_keep"}
    if odd:
        stop(f"Unknown facts: {', '.join(sorted(odd))}. Run questions to see the list.")
    for k, v in list(facts.items()):
        if v is None or k in ("game", "must_keep"):
            continue
        if k == "audience":
            if not isinstance(v, list) or not v or set(v) - set(GROUPS):
                stop("audience is a list from: " + ", ".join(GROUPS) + ", or null if nobody knows.")
            continue
        if k == "company_country":
            facts[k] = country(v)
        elif k.endswith("_mb"):
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                stop(f"{k} must be a number of MB, or null if nobody knows.")
        elif not isinstance(v, bool):
            stop(f"{k} must be true, false, or null if nobody knows.")
    keep = default_keep(facts)
    if not isinstance(keep, list) or set(keep) - set(FEATURE):
        stop("must_keep can hold: " + ", ".join(FEATURE) + ".")
    return facts, keep


def seen_again(text):
    """Rule id to the latest day its words were found unchanged, from the log in the plan."""
    out = {}
    for day, ids in re.findall(r"^- (\d{4}-\d\d-\d\d) \| [^|]+ \| same: ([^|]*?) \|", text, re.M):
        for i in ids.split(", "):
            out[i] = max(day, out.get(i, ""))
    return out


def checked(p, rules, again):
    """When a set of rules was last checked, in words."""
    days = sorted({max(r["checked"], again.get(r["id"], "")) for r in rules})
    note = f", {p['copy']}" if p.get("copy") and any(not again.get(r["id"]) for r in rules) else ""
    return (days[0] if len(days) == 1 else f"between {days[0]} and {days[-1]}") + note


def cmd_questions(a):
    for f in pack()["facts"]:
        print(f'{f["key"]}: {f["ask"]}')
    print('must_keep: What would you never give up? A list from: ' + ", ".join(FEATURE) + '. Without it, ["sells"] is used if the game sells.')
    print("Use true, false, a number, or null if nobody knows. Never guess.")


def rank(data, facts, keep):
    return sorted((judge(p, facts, keep) for p in data["platforms"]), key=lambda j: (j["tier"], len(j["lost"]), j["asks"], j["work"], j["p"]["name"]))


def reaches(p, want):
    return bool(want) and set(want) <= set(p["players"]["match"])


def pick(js, want):
    """Highest in the rules order that keeps what they must keep and has published figures for the people they want."""
    return next((j for j in js if j["tier"] < 2 and reaches(j["p"], want)), None)


def flips(data, facts, keep):
    """Unknown yes/no facts that would change the pick, tried both ways."""
    now, out = pick(rank(data, facts, keep), facts.get("audience")), []
    for f in data["facts"]:
        k = f["key"]
        if facts.get(k) is not None or k in ("audience", "company_country") or k.endswith("_mb"):
            continue
        for v in (True, False):
            new = pick(rank(data, {**facts, k: v}, keep), facts.get("audience"))
            if new and now and new["p"]["key"] != now["p"]["key"]:
                out.append(f'{f["ask"]} If {"yes" if v else "no"}, the pick becomes {new["p"]["name"]}.')
    return out


GRID = [("Payments", "sells"), ("Login", "own_login"), ("Random paid items", "random_paid"), ("Slots", "slots")]


def grid(js, facts):
    """One short word or two for each platform and each thing the game has."""
    cols = [(t, k) for t, k in GRID if facts.get(k)]
    if not cols:
        return []
    out = ["| | " + " | ".join(t for t, _ in cols) + " | Verdict |", "|---" * (len(cols) + 2) + "|"]
    for j in js:
        gone, row = "sells" in j["lost"], []
        for t, k in cols:
            cell = next((r["cell"] for r in j["hit"] if r["topic"] == t and r.get("cell")), None)
            waits = [r for r in j["p"]["rules"] if r["topic"] == t and r.get("cell") and isinstance(applies(r, facts), list)]
            row.append(cell or ("Must go" if k == "random_paid" and gone else "Not known yet" if waits else "No rule found"))
        out.append(f"| **{j['p']['name']}** | " + " | ".join(row) + f" | {verdict(j).split('.')[0].capitalize()} |")
    return out


LABEL = {"cut": "Give up", "change": "Change", "ask": "Ask them", "step": "To get in", "info": "Good to know"}


def cmd_check(a):
    data = pack()
    facts, keep = load_facts(a.facts, data)
    asks = {f["key"]: f["ask"] for f in data["facts"]}
    js, want = rank(data, facts, keep), facts.get("audience")
    age = (dt.date.fromisoformat(a.today) - dt.date.fromisoformat(data["checked"])).days
    old = read(a.file) if os.path.exists(a.file) else ""
    again = seen_again(old)
    out = [f"# Platform plan{': ' + facts['game'] if facts.get('game') else ''}", "",
           f"Made {a.today}. Rules read on each platform's own pages on {data['checked']} ({max(age, 0)} days before). Check a platform's rules again before anyone builds.",
           "This says what the published rules allow and what's published about who uses each platform. Neither says how many players you'd get.",
           f"Must keep: {', '.join(FEATURE[k] for k in keep)}.",
           "Order: loses nothing you must keep, then least given up, fewest open questions, least work.", "",
           "<!-- facts " + json.dumps(facts, ensure_ascii=False).replace("--", "- -") + " -->", ""]
    print(f"Rules read {data['checked']}, {max(age, 0)} days ago." + (" Over 30 days old: recheck the platform you pick." if age > 30 else ""))
    for n, j in enumerate(js, 1):
        p = j["p"]
        when = checked(p, p["rules"], again)
        out += [f"## {n}. {p['name']}: {verdict(j)}", p["what"] + ".", f"Rules last checked {when}.", "", f"- **Who's there:** {p['players']['say']} [{p['players']['source']}]({p['players']['url']})"]
        for eff in ("cut", "change", "ask", "step", "info"):
            for r in j["hit"]:
                if r["effect"] == eff:
                    doubt = "" if r["sure"] else " (not fully settled on their pages)"
                    out.append(f"- **{LABEL[eff]}, {r['topic'].lower()}:** {r['do']}{doubt} [Rule]({r['url']}) (checked {max(r['checked'], again.get(r['id'], ''))})")
        if j["need"]:
            out.append("- **Not known yet:** " + " ".join(asks[k] for k in j["need"]))
        out.append("")
        print(f"\n{n}. {p['name']}: {verdict(j)}. Open questions {j['asks']}, work {j['work']}. Rules last checked {when}.")
        print(f"   Who's there: {p['players']['say']} {p['players']['url']}" + (" MATCHES who they want." if reaches(p, want) else ""))
        for r in j["hit"]:
            if r["effect"] in ("cut", "change", "ask") or r.get("early"):
                print(f"   {LABEL[r['effect']]}, {r['topic'].lower()}: {r['do']}{'' if r['sure'] else ' (not fully settled on their pages)'} {r['url']}")
        if j["need"]:
            print("   Not known: " + ", ".join(j["need"]))
    best = js[0]
    table = grid(js, facts)
    if table:
        print("\nGRID:\n" + "\n".join(table))
        out += ["## At a glance", ""] + table + [""]
    lines = [f"LEAST TO CHANGE: {best['p']['name']}." if best["tier"] < 3 else "None of them keeps everything you must keep."]
    if want:
        top = pick(js, want)
        who = " and ".join(GROUPS[w] for w in want)
        lines.append(f"PICK FOR REACHING {who}: {top['p']['name']}. It comes highest in the rules order among platforms with published figures for them." if top
                     else f"NO PICK FOR REACHING {who}: no platform both keeps what they must keep and has published figures for them. Say so.")
        lines += ["WOULD CHANGE THE PICK: " + x for x in flips(data, facts, keep)]
    else:
        lines.append("WHO THEY WANT TO REACH isn't known, so this is only the rules order.")
    print("\n" + "\n".join(lines))
    out += ["## The pick", ""] + ["- " + x for x in lines] + [""]
    early = [f"{j['p']['name']} ({r['time']})" for j in js if j["tier"] < 3 and j is not best for r in j["hit"] if r.get("early")]
    if early:
        print(f"APPLY EARLY, approval takes time: {', '.join(early)}.")
    todo = re.search(r"^## (?:Rules checked again|To do: ).*", old, re.M | re.S)
    save(a.file, "\n".join(out).rstrip() + "\n" + ("\n" + todo[0].rstrip() + "\n" if todo else ""))
    print(f"Saved to {a.file}.")


def cmd_show(a):
    p = find(pack(), a.platform)
    print(f"{p['name']}: {p['what']}")
    again = seen_again(read(a.file)) if os.path.exists(a.file) else {}
    print(f"Rules last checked {checked(p, p['rules'], again)}.")
    for r in p["rules"]:
        print(f"\n{r['id']} | {r['topic']} | {r['do']}\n  Their words: " + (f'"{r["quote"]}"' if r["quote"] else "no published rule found") + f"\n  {r['url']}\n  Last checked {max(r['checked'], again.get(r['id'], ''))}." + ("" if r["sure"] else "\n  Not fully settled on their pages."))
        if r.get("also"):
            print(f'  Also: "{r["also"]["quote"]}"\n  {r["also"]["url"]}')


ROW = re.compile(r"^- \[( |x)\] (\d+)\. (.+?) \| who: (.*?) \| rule: (\S+)(?: \| (.*))?$", re.M)


def plan(a):
    if not os.path.exists(a.file):
        stop(f"No {a.file} here. Run check first.")
    return read(a.file)


def cmd_start(a):
    text, data = plan(a), pack()
    p = find(data, a.platform)
    if re.search(rf"^## To do: {re.escape(p['name'])}\b", text, re.M):
        stop(f"There's already a to-do list for {p['name']}. Run todo.")
    m = re.search(r"<!-- facts (.+?) -->", text)
    facts = json.loads(m[1])
    j = judge(p, facts, default_keep(facts))
    order = {"ask": 0, "step": 1, "cut": 2, "change": 3}
    rows = sorted((r for r in j["hit"] if r["effect"] in order), key=lambda r: (not (r.get("early") or r.get("first")), order[r["effect"]]))
    nums = [int(x[1]) for x in ROW.findall(text)]
    n = max(nums, default=0)
    lines = [f"## To do: {p['name']} (started {a.today})"]
    names = {f["key"]: f["ask"] for f in data["facts"]}
    items = [(f"Check {p['name']}'s rules again before building", f"{p['key']}-all")] + [(names[k], f"fact:{k}") for k in j["need"]] + [(r["do"], r["id"]) for r in rows]
    for do, rid in items:
        n += 1
        lines.append(f"- [ ] {n}. {do} | who: nobody yet | rule: {rid}")
    save(a.file, text.rstrip() + "\n\n" + "\n".join(lines) + "\n")
    print("\n".join(lines) + f"\nSaved to {a.file}.")


def change_row(a, fn):
    text, seen = plan(a), []

    def sub(m):
        if int(m[2]) != a.n:
            return m[0]
        seen.append(1)
        return fn(m)
    new = ROW.sub(sub, text)
    if not seen:
        stop(f"There's no item {a.n}. Run todo.")
    save(a.file, new)
    cmd_todo(a)


def cmd_done(a):
    one_row(a.by, a.note)
    change_row(a, lambda m: f"- [x] {m[2]}. {m[3]} | who: {a.by or m[4]} | rule: {m[5]} | done {a.today}" + (f", {a.note}" if a.note else ""))


def cmd_owner(a):
    one_row(" ".join(a.name))
    change_row(a, lambda m: f"- [{m[1]}] {m[2]}. {m[3]} | who: {' '.join(a.name)} | rule: {m[5]}" + (f" | {m[6]}" if m[6] else ""))


def cmd_add(a):
    text = plan(a)
    if "\n## To do: " not in text:
        stop("There's no to-do list yet. Run start with a platform.")
    if "|" in a.text + a.who or "\n" in a.text + a.who:
        stop("Write the step on one line, without the | sign.")
    n = max((int(x[1]) for x in ROW.findall(text)), default=0) + 1
    save(a.file, text.rstrip() + f"\n- [ ] {n}. {a.text} | who: {a.who} | rule: none\n")
    print(f"Added {n}. {a.text} (who: {a.who})")


def cmd_todo(a):
    text = plan(a)
    data, again = pack(), seen_again(text)
    parts = re.split(r"^## To do: ", text, flags=re.M)[1:]
    if not parts:
        print("No to-do list yet. Run start with a platform.")
    for part in parts:
        rows = ROW.findall(part)
        left = [r for r in rows if r[0] == " "]
        print(f"{part.splitlines()[0]}: {len(left)} of {len(rows)} left")
        p = next((x for x in data["platforms"] if part.startswith(x["name"] + " (")), None)
        if p:
            print(f"  {p['name']}'s rules last checked {checked(p, p['rules'], again)}.")
        for r in left:
            print(f"  {r[1]}. {r[2]} (who: {r[3]})")
        for r in rows:
            if r[0] == "x":
                print(f"  DONE {r[1]}. {r[2]} (who: {r[3]}, {r[5]})")


def plain(t):
    t = html.unescape(re.sub(r"</?[a-zA-Z!][^>]*>", "", re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)))
    t = t.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0xA0: " ", 0x2013: "-", 0x2014: "-"})
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    return " ".join(re.sub(r"[*_`#]", "", t).split()).lower()


def cmd_recheck(a):
    p = find(pack(), a.platform)
    text = " ".join(plain(read(f)) for f in a.pages)
    m = re.search(r"<!-- facts (.+?) -->", read(a.file)) if os.path.exists(a.file) else None
    facts = json.loads(m[1]) if m else None
    same, lost = [], []
    for r in p["rules"]:
        if r["quote"] and r["effect"] != "info" and (facts is None or applies(r, facts) is not False):
            (same if plain(r["quote"]) in text else lost).append(r)
    for r in same:
        print(f"SAME       {r['id']}: \"{r['quote']}\"")
    for r in lost:
        print(f"NOT FOUND  {r['id']}: \"{r['quote']}\"\n           Read {r['url']} and say what it says now.")
    print(f"{len(same)} rule(s) still worded the same. {len(lost)} not in the text you gave. That can mean the rule changed, or that the text was only part of the page.")
    if m:
        line = f"- {a.today} | {p['name']} | same: {', '.join(r['id'] for r in same) or 'none'} | not found: {', '.join(r['id'] for r in lost) or 'none'}"
        old = read(a.file)
        head = "## Rules checked again"
        new = old.replace(head, head + "\n" + line, 1) if head in old else re.sub(r"(?=^## To do: )|\Z", lambda _: f"{head}\n{line}\n\n", old.rstrip() + "\n\n", count=1, flags=re.M)
        for r in same:  # the plan's own lines carry the new date
            new = re.sub(re.escape(r["do"]) + r"(.*?\(checked )\d{4}-\d\d-\d\d", lambda m: r["do"] + m[1] + a.today, new)
        name, when = p["name"], checked(p, p["rules"], seen_again(new))
        new = re.sub(rf"(^## \d+\. {re.escape(name)}: .*\n.*\n)Rules last checked .*", lambda m: m[1] + f"Rules last checked {when}.", new, flags=re.M)
        save(a.file, new.rstrip() + "\n")
        print(f"{name}'s rules last checked {when}.\nNoted in {a.file}.")


def main():
    c = argparse.ArgumentParser(add_help=False)
    c.add_argument("--file", default="platform-plan.md")
    c.add_argument("--today", default=dt.date.today().isoformat(), help="the date to use instead of the computer's clock, such as 2027-02-08")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *args):
        s = sub.add_parser(name, parents=[c])
        s.set_defaults(fn=fn)
        for x in args:
            s.add_argument(x)
        return s
    add("questions", cmd_questions)
    add("check", cmd_check, "facts")
    add("show", cmd_show, "platform")
    add("start", cmd_start, "platform")
    add("todo", cmd_todo)
    s = add("add", cmd_add, "text"); s.add_argument("--who", default="nobody yet")
    s = add("done", cmd_done); s.add_argument("n", type=int); s.add_argument("--by"); s.add_argument("--note")
    s = add("owner", cmd_owner); s.add_argument("n", type=int); s.add_argument("name", nargs="+")
    s = add("recheck", cmd_recheck, "platform"); s.add_argument("pages", nargs="+")
    a = ap.parse_args()
    try:
        dt.date.fromisoformat(a.today)
    except ValueError:
        stop(f"--today must be a date like 2027-01-12, not '{a.today}'.")
    a.fn(a)


if __name__ == "__main__":
    main()
