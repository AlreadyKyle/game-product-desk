"""Change Check's numbers script. Run: python3 -m unittest discover tests"""
import json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, "../plugins/change-check/skills/change-check")
S = os.path.join(SKILL, "scripts/check.py")
EVE = os.path.join(SKILL, "sample/eve")
# CCP's Sep 22, 2026 Insurgency payout cut, as a team would have typed it the day before. The size is a guess.
C4 = dict(what="Cut ISK payouts for two Insurgency site types", entry="Insurgency", kind="source", steps=[-20], where="all",
          why="Insurgency sites pay out more than intended", told="patch notes", undo_at_restart=True, today="2026-09-21",
          launch="2026-09-22", launch_fixed=True, size_is_guess=True)
BOUNTY = dict(what="Cut monster bounties by 10%", entry="Monster bounties", kind="source", steps=[-10], where="all",
              why="Too many coins coming in", told="news post", undo_at_restart=True, today="2026-09-21")


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.rec = os.path.join(self.d, "change-check.md")

    def sheet(self, base=C4, **k):
        p = os.path.join(self.d, "sheet.json")
        with open(p, "w") as f:
            json.dump({**base, **k}, f)
        return p

    def run_(self, *a, ok=True):
        r = subprocess.run([sys.executable, S, *map(str, a)], capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r.returncode, (json.loads(r.stdout) if r.stdout.strip() else None), r.stderr

    def decide(self, base=C4, **k):
        return self.run_("decide", "--data", EVE, "--sheet", self.sheet(base, **k))[1]

    def approve(self, base=C4, **k):
        return self.run_("approve", "--data", EVE, "--sheet", self.sheet(base, **k), "--by", "Sam", "--record", self.rec)[1]

    def read(self, *extra):
        return self.run_("read", "C-001", "--data", EVE, "--record", self.rec, *extra)[1]

    def test_sizing_matches_the_web_tool(self):
        # change-check.mjs testMaths("fob", {asOf: "2026-09-21"}): mean 257.8, sd 44.3, carry 0.38, mde14 69.9, mde28 49.4
        _, o, _ = self.run_("size", "--data", EVE, "--sheet", self.sheet())
        for k, v in dict(mean=257.8, sd=44.3, carry=0.38, mde14=69.9, mde28=49.4).items():
            self.assertAlmostEqual(o["test"][k], v, delta=0.06, msg=k)   # the web tool rounds half up
        self.assertEqual(o["effect"]["entry"], "Pirate base payouts (pirate FOBs)")   # "Insurgency" found through entries.csv

    def test_no_peeking(self):
        _, o, _ = self.run_("lines", "--data", EVE, "--as-of", "2026-09-21", "--find", "Insurgency payouts")
        self.assertEqual(o["through"], "2026-09-21")
        self.assertEqual([e["entry"] for e in o["entries"]], ["Pirate base payouts (pirate FOBs)"])
        self.assertNotEqual(o, self.run_("lines", "--data", EVE, "--find", "Insurgency payouts")[1])
        self.approve()
        self.assertEqual(self.read("--as-of", "2026-10-01")["outcome"], "Not yet")

    def test_find_ignores_small_words(self):
        _, o, _ = self.run_("lines", "--data", EVE, "--find", "Ansiblex jump bridges get a capacitor and cost more")
        self.assertTrue(o["no_match"]); self.assertEqual(o["entries"], [])

    def test_test_call_dates_vip_first(self):
        o = self.decide(BOUNTY)
        self.assertEqual(o["do"], "Test"); self.assertEqual(o["test"]["length"], 28)
        self.assertEqual(o["when"]["launch"], "2026-09-30")        # 7 days' notice + 2 for VIP hosts, then the first clear Tue to Thu
        self.assertGreaterEqual(o["tell"]["vip_brief"], "2026-09-21")
        self.assertLess(o["tell"]["vip_brief"], o["tell"]["public_post"])
        self.assertEqual(o["watch"][0]["line"], "Premium currency price (PLEX)")

    def test_c4_fixed_patch_day(self):
        o = self.decide()
        self.assertEqual(o["when"]["launch"], "2026-09-22")
        self.assertEqual(o["steps"], [-10, -10])                    # E5: a 20% cut comes in two announced steps
        self.assertEqual(o["steps_schedule"][1]["from"], "2026-10-20")
        rules = {f["rule"] for f in o["flags"]}
        self.assertTrue({"E5", "E1", "F2", "V6"} <= rules)
        self.assertNotIn("M2", rules)                                # the patch it ships in is the change itself
        self.assertEqual(o["do"], "Ship"); self.assertIsNone(o["keep_bar"])   # 28.4 a day: just under what 12 weeks can see

    def test_decide_names_the_line_its_way_and_size(self):
        # the web tool's Watch line: "<line>: expect down about <n> <unit> from step 1"
        o = self.decide()
        self.assertEqual(o["direction"], "down")
        self.assertEqual(o["expect"], "Pirate base payouts (pirate FOBs): expect down about 28.4 bn ISK a day from step 1")
        up = self.decide(BOUNTY, what="Raise market listing fees 10%", entry="broker fees", kind="sink", steps=[10])
        self.assertRegex(up["expect"], r"^Market listing fees taken \(broker fees\): expect up about [\d.,]+ bn ISK a day from step 1$")
        price = self.decide(BOUNTY, kind="real_money_price", entry="PLEX", steps=[5])["expect"]
        self.assertRegex(price, r"^Premium currency price \(PLEX\): expect up about 0\.\d+ M ISK from step 1$")   # a price is a level, not per day
        self.assertIsNone(self.decide(BOUNTY, steps=[])["expect"])

    def test_a_mark_with_a_move_and_no_number_is_dropped(self):
        marks = os.path.join(self.d, "marks.json")
        bare = {"agent": "economy", "severity": "block", "rule": "E2", "claim": "Mineral prices will fall after this cut", "numbers": "", "answer": "reject"}
        with open(marks, "w") as f:
            json.dump([bare], f)
        o = self.run_("decide", "--data", EVE, "--sheet", self.sheet(), "--marks", marks)[1]
        self.assertEqual(o["do"], "Ship"); self.assertEqual(o["open_blocks"], [])          # a guess does not block
        self.assertEqual([m["claim"] for m in o["dropped_marks"]], ["Mineral prices will fall after this cut"])
        sized = dict(bare, claim="Pirate base payouts would fall about 28.4 bn ISK a day, too small to see in 12 weeks")
        asks = dict(bare, rule="V5", claim="Top spenders could drop off after this", edit="Add a VIP spend line to groups.csv")
        with open(marks, "w") as f:
            json.dump([sized, asks], f)
        o = self.run_("decide", "--data", EVE, "--sheet", self.sheet(), "--marks", marks)[1]
        self.assertEqual(o["dropped_marks"], []); self.assertEqual(o["do"], "Drop")      # with a number, or asking for data, it stays
        self.assertEqual(len(o["open_blocks"]), 2)

    def test_agents_need_a_number_for_any_move(self):
        root = os.path.join(HERE, "../plugins/change-check")
        for f in sorted(os.listdir(os.path.join(root, "agents"))):
            self.assertIn("Never say a line will rise or fall unless you name the line", open(os.path.join(root, "agents", f)).read(), f)
        td = open(os.path.join(root, "agents/test-design.md")).read()
        self.assertIn("never the main measure", td)
        dec = open(os.path.join(root, "commands/decide.md")).read()
        self.assertIn("**Watch**: first the change's own line, as `expect` words it", dec)
        self.assertIn("its measure first (`expect`", dec)
        self.assertIn("`dropped_marks`", dec)

    def test_recipe(self):
        self.assertEqual(self.decide(BOUNTY, kind="bought_item", refund=False)["do"], "Drop")
        self.assertEqual(self.decide(BOUNTY, kind="real_money_price", entry="PLEX", steps=[5])["do"], "Test")
        self.assertEqual(self.decide(C4, undo_at_restart=None)["do"], "Drop")     # not said it can be undone
        self.assertEqual(self.decide(C4, entry="Incursions", steps=[-25])["steps"], [-10, -10, -5])

    def test_rejected_block_needs_a_reason(self):
        marks = os.path.join(self.d, "marks.json")
        m = {"severity": "block", "rule": "F2", "claim": "Only 1 day of notice.", "answer": "reject"}
        with open(marks, "w") as f:
            json.dump([m], f)
        o = self.run_("decide", "--data", EVE, "--sheet", self.sheet(), "--marks", marks)[1]
        self.assertEqual(o["do"], "Drop"); self.assertIn("reject it with a reason", o["why"]); self.assertNotIn("..", o["why"])
        with open(marks, "w") as f:
            json.dump([dict(m, why="The patch date is fixed: Sep 22.")], f)
        o = self.run_("decide", "--data", EVE, "--sheet", self.sheet(), "--marks", marks)[1]
        self.assertEqual(o["do"], "Ship"); self.assertEqual(o["overruled"][0]["why"], "The patch date is fixed: Sep 22.")

    def test_c4_read_with_real_numbers(self):
        self.approve()
        r = self.read()
        self.assertEqual(r["outcome"], "Keep")                       # guardrails held for 28 days
        self.assertAlmostEqual(r["change_per_day"], -27.0, delta=0.2)
        self.assertEqual(r["before"], ["2026-08-25", "2026-09-21"])
        r = self.read("--days", 84)
        self.assertEqual(r["outcome"], "STOPPED"); self.assertIn("day-28 read said Keep", r["why"])   # the first verdict stands
        self.assertEqual(self.read("--days", 98)["outcome"], "STOPPED")

    def test_run_longer_then_a_longer_read(self):
        self.approve(BOUNTY, launch="2026-09-22", launch_fixed=True)
        r = self.read()
        self.assertEqual(r["outcome"], "Run longer"); self.assertEqual(r["next_read"]["days"], 42)   # down 57.4, bar 81.4
        r42 = self.read("--days", 42)
        self.assertEqual(r42["before"], ["2026-08-25", "2026-09-21"])   # the locked before window
        self.assertLess(r42["keep_bar"], 81.4)
        self.assertEqual(self.read("--days", 35)["outcome"], "STOPPED")  # only the 2-week steps

    def test_wrong_way_with_no_keep_bar_is_undo(self):
        import csv, shutil
        d = os.path.join(self.d, "data"); shutil.copytree(EVE, d)
        rows = list(csv.DictReader(open(os.path.join(EVE, "economy.csv"))))
        with open(os.path.join(d, "economy.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader()
            for r in rows:
                if r["entry"].startswith("Pirate base") and r["date"] >= "2026-09-22":
                    r["value"] = str(float(r["value"]) * 1.43)
                w.writerow(r)
        self.approve()
        r = self.run_("read", "C-001", "--data", d, "--record", self.rec)[1]
        self.assertEqual(r["outcome"], "Undo")

    def test_edited_record_gets_no_verdict(self):
        self.approve()
        with open(self.rec, encoding="utf-8") as f:
            t = f.read()
        with open(self.rec, "w", encoding="utf-8") as f:
            f.write(t.replace('"approved_by": "Sam"', '"approved_by": "Pat"'))
        c, o, _ = self.run_("verify", "C-001", "--record", self.rec, ok=False)
        self.assertEqual(c, 1); self.assertEqual(o["changed"], ["approved_by"])
        self.assertEqual(self.read()["outcome"], "STOPPED")

    def test_a_drop_is_recorded_not_read(self):
        self.approve(BOUNTY, kind="bought_item", refund=False)
        self.assertEqual(self.read()["outcome"], "STOPPED")

    def test_no_read_before_its_date(self):
        self.approve(launch="2026-12-01", today="2026-11-20")
        self.assertEqual(self.read()["outcome"], "Not yet")

    def test_needs_a_name_to_approve(self):
        c, _, e = self.run_("approve", "--data", EVE, "--sheet", self.sheet(), "--by", " ", "--record", self.rec, ok=False)
        self.assertEqual(c, 2); self.assertIn("named person", e); self.assertFalse(os.path.exists(self.rec))

    def test_bad_data_says_what_to_fix(self):
        c, _, e = self.run_("lines", "--data", self.d, ok=False)
        self.assertEqual(c, 2); self.assertIn("economy.csv", e)

    def history(self, *extra):
        return self.run_("history", "--data", EVE, "--record", self.rec, *extra)[1]

    def three_records(self):
        """C-001 the Insurgency cut (Keep), C-002 a bounty cut (Test), C-003 a Drop weighed on Oct 5. C-002 is then edited by hand."""
        self.approve()
        self.approve(BOUNTY, launch="2026-09-22", launch_fixed=True)
        self.approve(BOUNTY, what="Make old skill books worth less", entry="skill", kind="bought_item", refund=False, today="2026-10-05")
        t = open(self.rec, encoding="utf-8").read()
        i, j = t.index("## C-002"), t.index("## C-003")
        with open(self.rec, "w", encoding="utf-8") as f:
            f.write(t[:i] + t[i:j].replace('"steps": [\n  -10\n ]', '"steps": [\n  -5\n ]') + t[j:])

    def test_history_newest_first_with_verdicts(self):
        self.three_records()
        h = self.history()["checks"]
        self.assertEqual([c["code"] for c in h], ["C-003", "C-002", "C-001"])
        self.assertEqual([c["call"] for c in h], ["Drop", "Test", "Ship"])
        self.assertEqual([c["verifies"] for c in h], [True, False, True])
        self.assertEqual(h[1]["changed"], ["steps"]); self.assertIsNone(h[1]["verdict"])     # edited: no verdict
        self.assertEqual(h[1]["short"], "C-002, Sep 22: edited, no verdict")
        self.assertEqual((h[2]["verdict"], h[2]["verdict_day"]), ("Keep", 28))
        self.assertEqual(h[2]["short"], "C-001, Sep 22: Keep")
        self.assertEqual(h[2]["title"], C4["what"]); self.assertEqual((h[2]["launch"], h[2]["read_date"]), ("2026-09-22", "2026-10-20"))
        self.assertEqual(h[0]["short"], "C-003, Oct 5: Drop"); self.assertIsNone(h[0]["verdict"])   # a Drop is never read
        self.assertEqual((h[0]["launch"], h[0]["read_date"]), (None, None))                         # and never launched

    def test_history_line_filter_uses_the_aliases(self):
        self.three_records()
        h = self.history("--line", "Insurgency payouts")                          # entries.csv: Insurgencies is the pirate base line
        self.assertEqual(h["matched_lines"], ["Pirate base payouts (pirate FOBs)"])
        self.assertEqual([c["code"] for c in h["checks"]], ["C-001"])
        self.assertEqual([c["code"] for c in self.history("--line", "ratting")["checks"]], ["C-002"])
        none = self.history("--line", "PLEX")
        self.assertEqual(none["checks"], []); self.assertEqual(none["say"], "Nothing tried before on Premium currency price (PLEX).")

    def test_history_no_peeking(self):
        self.three_records()
        h = self.history("--as-of", "2026-10-01")["checks"]
        self.assertEqual([c["code"] for c in h], ["C-002", "C-001"])            # C-003 was approved on Oct 5
        self.assertEqual(h[1]["short"], "C-001, Sep 22: Ship, not read yet"); self.assertIsNone(h[1]["verdict"])

    def test_history_run_longer_follows_the_ladder(self):
        self.approve(BOUNTY, launch="2026-09-22", launch_fixed=True)
        c = self.history()["checks"][0]
        self.assertGreater(c["verdict_day"], 28)                                 # day 28 said Run longer, so the longer reads count
        self.assertEqual(c["verdict"], self.read("--days", c["verdict_day"])["outcome"])

    def test_empty_history_says_so(self):
        h = self.history()
        self.assertEqual(h["checks"], [])
        self.assertEqual(h["say"], f"No checks on record yet. {self.rec} is written when someone approves a change with /change-check:decide.")
        self.assertIn("No line in the data matches", self.history("--line", "Ansiblex jump bridges")["say"])

    def test_history_commands(self):
        root = os.path.join(HERE, "../plugins/change-check")
        self.assertIn("check.py\" history", open(os.path.join(root, "commands/history.md")).read())
        self.assertIn("Tried before", open(os.path.join(root, "commands/pick.md")).read())
        self.assertIn("Like C-002, Sep 22: Keep", open(os.path.join(root, "commands/decide.md")).read())
        self.assertEqual(json.load(open(os.path.join(root, ".claude-plugin/plugin.json")))["version"], "0.2.0")

    def test_guard_hook(self):
        hook = os.path.join(HERE, "../plugins/change-check/hooks/guard_record.py")
        self.approve()
        r = subprocess.run([sys.executable, hook], input=json.dumps({"tool_input": {"file_path": self.rec}}), capture_output=True, text=True)
        self.assertEqual(r.returncode, 2); self.assertIn("approved plans", r.stderr)
        r = subprocess.run([sys.executable, hook], input=json.dumps({"tool_input": {"file_path": os.path.join(self.d, "x.md")}}), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
