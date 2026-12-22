"""Run: python3 -m unittest discover tests"""
import json, os, re, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "../plugins/clayhouse-game-desk/skills/next-platform")
S = os.path.join(D, "scripts/platforms.py")
with open(os.path.join(D, "references/rules.json"), encoding="utf-8") as f:
    PACK = json.load(f)
FACTS = dict(game="Test game", sells=True, outside_checkout=True, random_paid=True, slots=True, own_login=True, guest_play=False, own_server=True, chat=None,
             player_content=True, own_ads=None, links_out=None, on_phones=None, first_load_mb=None, total_mb=None, other_web_sites=True, was_facebook_game=True, company_country="Canada")
BARE = {**{k["key"]: False for k in PACK["facts"] if k["key"] != "audience"}, "guest_play": True, "on_phones": True, "first_load_mb": 3, "total_mb": 7, "company_country": "US"}

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.f = os.path.join(self.d, "platform-plan.md")
    def run_(self, *a, today="2026-12-22"):
        r = subprocess.run([sys.executable, S, *map(str, a), "--file", self.f, "--today", today], capture_output=True, text=True)
        self.assertEqual(r.stderr, "", r.stderr); return r.returncode, r.stdout
    def check(self, facts, **k):
        p = os.path.join(self.d, "facts.json")
        with open(p, "w") as f: json.dump({**facts, **k}, f)
        return self.run_("check", p)
    def order(self, o): return re.findall(r"^\d\. (.+?): (.+?)\. Open", o, re.M)
    def text(self):
        with open(self.f, encoding="utf-8") as f: return f.read()

    def test_pack_is_complete(self):
        ids, facts = [], {f["key"] for f in PACK["facts"]}
        for p in PACK["platforms"]:
            for r in p["rules"]:
                ids.append(r["id"]); self.assertTrue(r["url"].startswith("https://"), r["id"]); self.assertTrue(r["do"].endswith("."), r["id"])
                self.assertLessEqual(set(r["when"]), facts, r["id"]); self.assertIn(r["effect"], ("cut", "change", "ask", "step", "info")); self.assertLess(len(r["quote"].split()), 26, r["id"])
                if not r["quote"]: self.assertFalse(r["sure"], r["id"])
                self.assertNotIn("\u2014", r["do"])
        self.assertEqual(len(ids), len(set(ids))); self.assertEqual(len(PACK["platforms"]), 8)
    def test_same_facts_same_answer(self):
        cut = lambda o: re.sub(r"Saved to .*", "", o); a = self.check(FACTS)[1]; self.setUp(); self.assertEqual(cut(a), cut(self.check(dict(reversed(FACTS.items())))[1]))
        self.assertIn("LEAST TO CHANGE: Microsoft Store.", a); self.assertIn("APPLY EARLY, approval takes time: Facebook Instant Games (one to four weeks)", a)
    def test_must_keep_moves_the_answer(self):
        v = dict(self.order(self.check(FACTS)[1])); self.assertTrue(v["Poki"].startswith("NO")); self.assertTrue(v["YouTube Playables"].startswith("NO")); self.assertEqual(v["Discord Activities"], "ONLY IF YOU CUT the slots")
        v = dict(self.order(self.check(FACTS, must_keep=["sells", "slots"])[1])); self.assertEqual(v["Discord Activities"], "NO. It would mean giving up the slots")
    def test_a_simple_free_game_fits_everywhere(self):
        o = self.check(BARE)[1]; self.assertTrue(all(v == "YES, AFTER CHANGES" for _, v in self.order(o)), o); self.assertNotIn("Not known", o); self.assertNotIn("Give up", o)
    def test_unknowns_are_said_not_assumed(self):
        o = self.check({"game": "X"})[1]; self.assertIn("Not known", o); self.assertNotIn("Give up", o)
    def test_country(self):
        for c, want in (("Canada", False), ("United States", True), ("Ireland", True), ("U.K.", True)):
            self.assertEqual("Also sell through Discord" in self.check(FACTS, company_country=c)[1], want, c)
    def test_sizes(self):
        self.assertIn("first download to 50 MB", self.check(FACTS, first_load_mb=51)[1]); self.assertNotIn("first download to 50 MB", self.check(FACTS, first_load_mb=50)[1]); self.assertIn("under 30 MB", self.check(FACTS, first_load_mb=30)[1])
    def test_bad_facts(self):
        for k in (dict(sells="yes"), dict(first_load_mb="big"), dict(first_load_mb=True), dict(nonsense=True), dict(must_keep=["fun"])):
            self.assertEqual(self.check(FACTS, **k)[0], 1, k); self.assertFalse(os.path.exists(self.f))
    def test_to_do_list(self):
        self.assertEqual(self.run_("start", "steam")[0], 1); self.check(FACTS); self.assertEqual(self.run_("start", "xbox")[0], 1)
        c, o = self.run_("start", "Microsoft Store"); self.assertEqual(c, 0, o); self.assertIn("- [ ] 1. Check Microsoft Store's rules again", o); n = o.count("- [ ]")
        self.run_("owner", 2, "Lee", "Chan"); o = self.run_("done", 2, "--note", "sent", today="2027-01-05")[1]; self.assertIn(f"{n-1} of {n} left", o); self.assertIn("who: Lee Chan | rule: ", self.text()); self.assertIn("done 2027-01-05, sent", self.text())
        self.assertEqual(self.run_("done", 99)[0], 1); self.assertEqual(self.run_("start", "microsoft-store")[0], 1)
        self.run_("start", "steam"); self.assertEqual(len(set(re.findall(r"^- \[.\] (\d+)\.", self.text(), re.M))), len(re.findall(r"^- \[.\] (\d+)\.", self.text(), re.M)))
        self.check(FACTS, on_phones=False); self.assertIn("done 2027-01-05, sent", self.text()); self.assertEqual(self.text().count("## To do: "), 2)
    def test_recheck(self):
        self.check(FACTS); self.run_("start", "poki"); p = os.path.join(self.d, "page.txt")
        with open(p, "w") as f: f.write("## Rules\n**In-app purchases** are not [available](x). &quot;Cheating, gambling, alcohol, tobacco, or other offensive material&quot;")
        o = self.run_("recheck", "poki", p, today="2027-02-01")[1]; self.assertIn("SAME       poki-sell", o); self.assertIn("SAME       poki-slots", o); self.assertIn("NOT FOUND  poki-login", o); self.assertNotIn("poki-chat-", o)
        t = self.text(); self.assertIn("- 2027-02-01 | Poki | same: poki-sell, poki-slots", t); self.assertLess(t.index("## Rules checked again"), t.index("## To do: Poki"))
        self.run_("recheck", "poki", p, today="2027-02-02"); self.assertEqual(self.text().count("## Rules checked again"), 1); self.assertIn("2 rule(s) still", o)
    def test_old_rules_are_flagged(self):
        p = os.path.join(self.d, "f.json")
        with open(p, "w") as f: json.dump(FACTS, f)
        self.assertIn("Over 30 days old", self.run_("check", p, today="2027-03-01")[1])
    def test_pick_follows_the_people_they_want(self):
        o = self.check(FACTS)[1]; self.assertIn("isn't known", o); self.assertNotIn("PICK FOR", o)
        o = self.check(FACTS, audience=["women", "45_plus"])[1]; self.assertIn("PICK FOR REACHING women and people 45 and over: Google Play.", o); self.assertIn("LEAST TO CHANGE: Microsoft Store.", o); self.assertIn("## The pick", self.text())
        o = self.check(FACTS, audience=["men", "under_25"])[1]; self.assertIn("under 25s: Steam.", o)
        self.assertEqual(self.check(FACTS, audience=["whales"])[0], 1); self.assertEqual(self.check(FACTS, audience="women")[0], 1)
    def test_grid(self):
        o = self.check(FACTS)[1]; g = {m[0]: m[1] for m in re.findall(r"^\| \*\*(.+?)\*\* \| (.+) \|$", o, re.M)}; self.assertEqual(len(g), 8)
        self.assertEqual(g["Microsoft Store"], "Switch to Microsoft's | Stays | Show odds | No rule found | Yes, after changes"); self.assertEqual(g["Poki"].split(" | ")[:4], ["Must go"] * 4); self.assertIn("Yours can stay", g["Discord Activities"]); self.assertIn("Add Discord's", self.check(FACTS, company_country="US")[1])
        self.assertIn("Switch to Google's", self.check(FACTS, outside_checkout=False)[1]); self.assertNotIn("Slots |", self.check(FACTS, slots=False)[1]); self.assertNotIn("GRID", self.check(BARE)[1]); self.assertIn("**Discord Activities** | Not known yet |", self.check(FACTS, company_country=None)[1]); self.assertIn("## At a glance", self.text() if 0 else (self.check(FACTS), self.text())[1])
    def test_players_are_sourced(self):
        for p in PACK["platforms"]:
            self.assertTrue(p["players"]["url"].startswith("https://")); self.assertTrue(p["players"]["say"] and p["players"]["source"]); self.assertLessEqual(set(p["players"]["match"]), {"women", "men", "under_25", "25_44", "45_plus"})
            if not p["players"]["match"]: self.assertIn("No published figure", p["players"]["say"])
    def test_first_steps_come_first(self):
        self.check(FACTS); o = self.run_("start", "microsoft-store")[1].splitlines(); self.assertIn("company developer account", " ".join(o[2:4])); self.assertLess(o.index(next(l for l in o if "Before the big build" in l)), o.index(next(l for l in o if "own checkout inside" in l)))
    def test_every_rule_has_a_date_and_says_it(self):
        import datetime
        for p in PACK["platforms"]:
            for r in p["rules"]: datetime.date.fromisoformat(r["checked"])
        o = self.check(FACTS)[1]; self.assertEqual(o.count("Rules last checked 2026-12-22"), 8); self.assertIn("stored copy of the page made in October 2026", o)
        lines = [l for l in self.text().splitlines() if "[Rule](" in l]; self.assertTrue(lines and all(re.search(r"\(checked 2026-12-22\)$", l) for l in lines))
        self.assertIn("Last checked 2026-12-22.", self.run_("show", "steam")[1])
    def test_recheck_moves_the_date_of_the_rules_it_found(self):
        self.check(FACTS); self.run_("start", "poki"); p = os.path.join(self.d, "page.txt")
        with open(p, "w") as f: f.write("In-app purchases are not available.")
        o = self.run_("recheck", "poki", p, today="2027-02-01")[1]; self.assertIn("Poki's rules last checked between 2026-12-22 and 2027-02-01", o)
        self.assertEqual(self.text().count("(checked 2027-02-01)"), 1); self.assertIn("between 2026-12-22 and 2027-02-01", self.run_("todo")[1])
        self.run_("check", os.path.join(self.d, "facts.json"), today="2027-02-02"); self.assertEqual(self.text().count("(checked 2027-02-01)"), 1); self.assertEqual(self.text().count("## Rules checked again"), 1); self.assertEqual(self.text().count("## To do: "), 1)
    def test_add_your_own_step(self):
        self.check(FACTS); self.assertEqual(self.run_("add", "x")[0], 1); self.run_("start", "steam"); n = self.text().count("- [ ]")
        self.assertEqual(self.run_("add", "a | b")[0], 1); c, o = self.run_("add", "Test with 20 players by January 15", "--who", "Lee"); self.assertEqual(c, 0); self.assertIn(f"Added {n+1}.", o)
        o = self.run_("done", n + 1, "--note", "18 of 20 finished")[1]; self.assertIn(f"DONE {n+1}. Test with 20 players by January 15 (who: Lee, done 2026-12-22, 18 of 20 finished)", o); self.assertIn(f"{n} of {n+1} left", o)
if __name__ == "__main__": unittest.main()
