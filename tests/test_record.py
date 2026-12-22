"""Run: python3 -m unittest discover tests"""
import json, os, re, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "../plugins/clayhouse-game-desk/skills/change-record/scripts/record.py")
PLAN = dict(title="Move the first gate from level 30 to 40", change="First gate at level 40, not 30", why="Fewer players hit a wall early",
    who="All new players", compare="players", measure="Day-7 return", counted_as="New players who play again 7 days after first play, out of all new players that day, from the daily cohort report", kind="share", better="higher", today="19.0%", prediction="no worse than 0.5",
    unclear="undo", start="2027-01-04", decide_on="2027-02-01", stop_rule="Day-1 return falls 3 points", undo_how="Set gate back to 30",
    per_group="45,000", can_see="Yes, in four weeks", guardrails="Day-1 return, rounds played", holdout="None, one-way change", tried_before="Nothing on record", owner="Sam", approved_by="Sam, 2027-01-03", events="none")

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.f = os.path.join(self.d, "change-record.md")
    def run_(self, *a, today="2027-02-01"):
        r = subprocess.run([sys.executable, S, *map(str, a), "--file", self.f, "--today", today], capture_output=True, text=True)
        self.assertEqual(r.stderr, "")
        return r.returncode, r.stdout
    def js(self, o):
        p = os.path.join(self.d, "x.json"); 
        with open(p, "w") as f: json.dump(o, f)
        return p
    def approve(self, **k):
        return self.run_("approve", self.js({**PLAN, **k}), today="2027-01-03")
    def read(self):
        with open(self.f, encoding="utf-8") as f: return f.read()

    def test_cookie_cats_published_data(self):   # 90,189 real players
        self.assertEqual(self.approve()[0], 0)
        c, o = self.run_("read", "C-001", "--old", 44700, 8502, "--new", 45489, 8279)
        self.assertEqual(c, 0, o); self.assertIn(": UNDO", o); self.assertIn("-0.82 points, likely between -1.33 and -0.31", o)
        self.assertIn("slightly off", o); self.assertIn("DECIDED 2027-02-01: UNDO", self.read())
    def test_every_required_field(self):
        for k in PLAN:
            if k in ("compare", "kind", "better", "unclear", "events"): continue
            c, o = self.approve(**{k: ""}); self.assertEqual(c, 1, k); self.assertFalse(os.path.exists(self.f))
    def test_bad_values(self):
        for k in (dict(prediction="better"), dict(prediction="at least 0"), dict(prediction="no worse than -1"), dict(today="unknown"), dict(stop_rule="if it looks bad"),
                  dict(decide_on="2027-01-08"), dict(decide_on="soon"), dict(unclear="wait"), dict(compare="gut"), dict(compare="forecast"), dict(compare="forecast", forecast="9 to 3"), dict(split="half")):
            self.assertEqual(self.approve(**k)[0], 1, k)
    def test_too_early(self):
        self.approve(); c, o = self.run_("read", "C-001", "--old", 5000, 900, "--new", 5000, 1200, today="2027-01-14")
        self.assertEqual(c, 2); self.assertIn("TOO EARLY", o); self.assertIn("Status: APPROVED", self.read())
    def test_edited_plan_is_refused(self):
        self.approve(); t = self.read(); open(self.f, "w").write(t.replace("no worse than 0.5", "no worse than 2.0"))
        c, o = self.run_("read", "C-001", "--old", 44700, 8502, "--new", 45489, 8279)
        self.assertEqual(c, 1); self.assertIn("edited after approval", o); self.assertIn("EDITED", self.run_("list")[1])
    def test_every_line_edit_shows(self):
        self.approve(); t = self.read(); body = t.split("approved plan -->")[1].split("<!--")[0].strip().splitlines()
        for l in body:
            if l.startswith(("Check code", "Line codes")): continue
            open(self.f, "w").write(t.replace(l, l + "x")); self.assertIn("EDITED", self.run_("list")[1], l)
    def test_reapproved_plan_shows_against_posted_code(self):
        self.approve(); code = re.search("Check code: (.+)", self.read())[1]; os.remove(self.f); self.approve(prediction="no worse than 2")
        a = ("--old", 44700, 8502, "--new", 45489, 8279)
        c, o = self.run_("read", "C-001", *a, "--code", code); self.assertEqual(c, 1); self.assertIn("replaced after approval", o)
        self.assertEqual(self.run_("read", "C-001", *a)[0], 0)   # known limit: without the posted code this isn't caught
    def test_judged_once(self):
        self.approve(); a = ("read", "C-001", "--old", 44700, 8502, "--new", 45489, 8279); self.run_(*a); self.assertEqual(self.run_(*a)[0], 1)
    def test_uneven_groups(self):
        self.approve(); c, o = self.run_("read", "C-001", "--old", 10000, 1900, "--new", 9000, 1800); self.assertIn("NOT VALID", o)
        self.approve(split="90/10"); self.assertNotIn("NOT VALID", self.run_("read", "C-002", "--old", 9000, 1710, "--new", 1000, 190)[1])
    def test_gain_paths(self):
        for new, want in ((2300, "KEEP"), (2030, "KEEP"), (1905, "UNDO"), (1990, "CAN'T TELL, so UNDO")):
            self.setUp(); self.approve(prediction="at least 1.5"); self.assertIn(": " + want, self.run_("read", "C-001", "--old", 10000, 1900, "--new", 10000, new)[1])
    def test_lower_is_better(self):
        self.approve(measure="Players leaving", better="lower", prediction="at least 1"); self.assertIn(": KEEP", self.run_("read", "C-001", "--old", 10000, 2000, "--new", 10000, 1700)[1])
    def test_average(self):
        self.approve(kind="average", measure="Spend per player", today="1.40", prediction="at least 0.2")
        self.assertIn("CAN'T TELL", self.run_("read", "C-001", "--old", 5000, 1.4, 9, "--new", 5000, 1.7, 11)[1])
        self.assertEqual(self.run_("read", "C-001", "--old", 5000, 900, "--new", 5000, 1)[0], 1)
    def test_worlds(self):
        self.approve(compare="worlds"); p = os.path.join(self.d, "w.csv")
        with open(p, "w") as f: f.write("group,value\n" + "".join(f"old,{x}\nnew,{x+2}\n" for x in (18, 19, 20, 19.5, 18.4)))
        self.assertIn(": KEEP", self.run_("read", "C-001", "--worlds", p)[1])
    def test_forecast(self):
        self.approve(compare="forecast", forecast="18.2 to 19.6", prediction="at least 1"); c, o = self.run_("read", "C-001", "--actual", 21)
        self.assertIn(": KEEP", o); self.assertIn("Compared with a forecast", o)
    def test_forecast_lines_match_the_verdict(self):
        for better in ("higher", "lower"):
            for pred in ("no worse than 2", "no worse than 0.5", "at least 1", "at least 3"):
                for x in (66, 69, 69.9, 70, 70.5, 71, 71.5, 72, 73, 74, 75, 75.1, 78):
                    self.setUp(); o = self.approve(compare="forecast", forecast="71 to 73", prediction=pred, better=better, kind="average", today="72")[1]
                    m = re.search(r"Decision lines for .+?: keep (.+?), undo (.+?), anything", o)
                    def hit(t):
                        n = float(re.search(r"[\d.]+", t)[0])
                        return x > n if t.startswith("above") else x < n if t.startswith("below") else x >= n if t.endswith("higher") else x <= n
                    want = "KEEP" if hit(m[1]) else "UNDO" if hit(m[2]) else "CAN'T TELL"
                    self.assertIn(": " + want, self.run_("read", "C-001", "--actual", x)[1], (better, pred, x, m[0]))
    def test_smaller_than_planned(self):
        self.approve(per_group="91,000"); self.assertIn("44,700 in the smaller group against 91,000", self.run_("read", "C-001", "--old", 44700, 8502, "--new", 45489, 8279)[1])
        self.assertEqual(self.approve(per_group="lots")[0], 1)
    def test_past_and_list(self):
        it = [dict(date="2026-09-03", title="Lights | dimmed", what_happened="Put back to old level", evidence="undone", source="changelog #45528")]
        self.assertIn("Added 1", self.run_("past", self.js(it))[1]); self.assertIn("Added 0", self.run_("past", self.js(it))[1])
        self.approve(); o = self.run_("list")[1]; self.assertIn("P-001", o); self.assertIn("C-001", o); self.assertIn("decide on 2027-02-01", o)
        self.assertEqual(self.run_("read", "P-001", "--actual", 1)[0], 1)
        self.assertEqual(self.run_("past", self.js([dict(date="x", title="y")]))[0], 1)
    def test_words(self):
        d = os.path.join(self.d, "pages"); os.mkdir(d)
        def page(n, t):
            with open(os.path.join(d, n), "w", encoding="utf-8") as f: f.write(t)
        page("move.html", "<p>Open <b>Tank Town</b> on\n Facebook &amp; go to \u201cAccount\u201d.</p><script>closed</script>"); page("faq.md", "Can I go back? **Yes** but the web is best.")
        self.run_("past", self.js([dict(date="2026-09-30", title="Facebook closed", what_happened="Web only", evidence="none", source="announcement"),
                                   dict(date="2026-10-01", title="Next one", what_happened="x", evidence="none", source="y")]))
        w = lambda *a: self.run_("words", "P-001", "--pages", d, *a)
        self.assertEqual(w()[0], 1)
        bad = self.js([dict(page="faq.md", says="Yes, you can", why="closed")]); c, o = w("--add", bad); self.assertEqual(c, 1); self.assertIn("aren't on faq.md", o); self.assertNotIn("still to fix", self.read())
        good = self.js([dict(page="move.html", says='Open Tank Town on Facebook & go to "Account".', why="Closed | gone"), dict(page="faq.md", says="Can I go back? Yes", why="No longer")])
        c, o = w("--add", good); self.assertEqual(c, 0, o); self.assertIn("2 of 2 still to fix", o); self.assertIn("2 of 2 player-facing", self.run_("list")[1])
        page("faq.md", "Can I go back? No."); c, o = w(); self.assertIn("1 of 2 still to fix", o); self.assertIn("- [x] faq.md", self.read()); self.assertEqual(self.read().count("What players still read"), 1)
        page("faq.md", "Can I go back? Yes"); self.assertIn("2 of 2", w()[1]); os.remove(os.path.join(d, "faq.md")); self.assertIn("Not checked this time, no copy given: faq.md", w()[1])
        self.assertIn("## P-002 | Next one", self.read()); self.assertIn("P-002", self.run_("list")[1])
    def test_words_on_an_approved_plan_keep_its_code(self):
        d = os.path.join(self.d, "pages"); os.mkdir(d)
        with open(os.path.join(d, "faq.md"), "w") as f: f.write("The gate is at level 30.")
        self.approve(); self.run_("words", "C-001", "--pages", d, "--add", self.js([dict(page="faq.md", says="gate is at level 30", why="moved")]))
        self.assertNotIn("EDITED", self.run_("list")[1]); self.assertIn("OVERDUE", self.run_("list", today="2027-03-01")[1])
        self.assertIn(": UNDO", self.run_("read", "C-001", "--old", 44700, 8502, "--new", 45489, 8279)[1]); self.assertIn("1 of 1 still to fix", self.read())
    def test_second_entry_keeps_first(self):
        self.approve(); self.approve(title="Second"); self.run_("read", "C-001", "--old", 44700, 8502, "--new", 45489, 8279)
        o = self.run_("list")[1]; self.assertIn("C-002 | Second | APPROVED", o); self.assertNotIn("EDITED", o)
    def test_dated_steps_are_part_of_the_approved_plan(self):
        self.approve(steps="Jan 12 to 25: half the players; Jan 26: if bookings fell by 5%, stop"); self.assertIn("Jan 26: if bookings fell by 5%, stop", self.read())
        with open(self.f, encoding="utf-8") as f: t = f.read()
        with open(self.f, "w", encoding="utf-8") as f: f.write(t.replace("fell by 5%", "fell by 15%"))
        self.assertIn("EDITED", self.run_("list")[1]); self.assertNotIn(": KEEP", self.run_("read", "C-001", "--old", 44700, 8502, "--new", 45489, 8279)[1])
    def test_a_yes_with_conditions_is_not_approval(self):
        for who in ("Sam, 2027-01-03, on condition that it holds together", "Sam", "Sam, until they name someone"):
            o = self.approve(approved_by=who); self.assertIn("Not approved", str(o)); self.assertFalse(os.path.exists(self.f))

    # Found by role-played studio tests, Dec 22 2026.
    A = ("--old", 44700, 8502, "--new", 45489, 8279)
    def test_names_the_changed_line(self):
        self.approve(); t = self.read(); open(self.f, "w").write(t.replace("no worse than 0.5", "no worse than 2.0"))
        c, o = self.run_("read", "C-001", *self.A); self.assertEqual(c, 1); self.assertIn("changed or added: Prediction: no worse than 2.0", o)
        self.assertIn("Prediction: no worse than 2.0", self.run_("list")[1])
    def test_blank_lines_and_spaces_are_not_edits(self):
        self.approve(); t = self.read(); open(self.f, "w").write(t.replace("Owner: Sam\n", "Owner:\u00a0 Sam   \n\n"))
        self.assertNotIn("EDITED", self.run_("list")[1])
    def test_old_records_still_check(self):
        here = os.path.join(HERE, "../examples/vip-price/change-record.md")
        r = subprocess.run([sys.executable, S, "list", "--file", here, "--today", "2026-12-22"], capture_output=True, text=True)
        self.assertNotIn("EDITED", r.stdout)
    def test_percentages_instead_of_counts(self):
        self.approve(); c, o = self.run_("read", "C-001", "--old", 12000, 31, "--new", 12000, 30.4)
        self.assertEqual(c, 1); self.assertIn("whole numbers", o)
        c, o = self.run_("read", "C-001", "--old", 12000, 31, "--new", 12000, 30); self.assertEqual(c, 1); self.assertIn("--checked", o)
        self.assertIn("Status: APPROVED", self.read())
    def test_commas_in_numbers(self):
        self.approve(); c, o = self.run_("read", "C-001", "--old", "44,700", "8,502", "--new", "45,489", "8,279"); self.assertEqual(c, 0, o); self.assertIn("UNDO", o)
    def test_worlds_csv_as_people_export_it(self):
        self.approve(compare="worlds", kind="average", today="1.40", prediction="at least 0.2", per_group="3")
        p = os.path.join(self.d, "w.csv"); open(p, "w").write("World,Group,Value\nw1,Control,1.2\nw2,Control,1.5\n,,\nw3,Control,1.3\nw4,Test,1.7\nw5,Test,1.8\nw6,Test,\"1,600\"\n")
        c, o = self.run_("read", "C-001", "--worlds", p); self.assertEqual(c, 0, o)
        self.approve(compare="worlds", kind="average", today="1.40", prediction="at least 0.2", per_group="3")
        open(p, "w").write("group,value\nold,1\nold,\nnew,2\n"); self.assertIn("no value", self.run_("read", "C-002", "--worlds", p)[1])
    def test_bad_today_is_refused(self):
        c, o = self.run_("list", today="25/01/2027"); self.assertEqual(c, 1); self.assertIn("--today", o)
    def test_lesson_after_the_result(self):
        self.approve(); self.assertEqual(self.run_("lesson", "C-001", "Try it on worlds")[0], 1)
        self.run_("read", "C-001", *self.A); self.assertEqual(self.run_("lesson", "C-001", "Try it on worlds")[0], 0)
        self.assertEqual(self.read().count("Result on"), 1); self.assertIn("Lesson (2027-02-01): Try it on worlds", self.read())
    def test_same_plan_twice_is_flagged(self):
        self.approve(); self.assertIn("same title", self.approve()[1])

    def test_trailing_spaces_cannot_change_the_verdict(self):
        self.approve(prediction="at least 1.5"); t = self.read()
        with open(self.f, "w", encoding="utf-8") as f: f.write(t.replace("Better is: higher\n", "Better is: higher   \n"))
        o = self.run_("read", "C-001", "--old", 10000, 1900, "--new", 10000, 1500)[1]; self.assertIn(": UNDO", o)
    def test_words_rerun_keeps_the_result(self):
        d = os.path.join(self.d, "pages"); os.mkdir(d)
        with open(os.path.join(d, "faq.txt"), "w") as f: f.write("The gate is at level 30.")
        with open(os.path.join(d, "old.txt"), "wb") as f: f.write("Stra\xdfe gate level 30".encode("cp1252"))
        with open(os.path.join(d, "._faq.txt"), "wb") as f: f.write(b"\x00\x05\x16\x07\xff")
        self.approve(); self.run_("words", "C-001", "--pages", d, "--add", self.js([dict(page="faq.txt", says="gate is at level 30", why="moved")]))
        self.run_("read", "C-001", "--old", 44700, 8502, "--new", 45489, 8279); c, o = self.run_("words", "C-001", "--pages", d)
        self.assertEqual(c, 0, o); self.assertIn("Result on 2027-02-01: UNDO", self.read()); self.assertIn("Rule: no worse than", self.read())
    def test_bad_figures_are_refused_not_saved(self):
        self.approve()
        for a in (("--old", 44700, 19.0, "--new", 45489, 18.2), ("--old", 44700, 8502.5, "--new", 45489, 8279), ("--old", 40, 0, "--new", 40, 3), ("--old", 44700, 8502, "--new", 45489, -5)):
            self.assertEqual(self.run_("read", "C-001", *a)[0], 1, a)
        self.assertIn("Status: APPROVED", self.read())
    def test_forecast_exactly_on_the_line(self):
        self.approve(compare="forecast", forecast="1.9 to 2.1", prediction="at least 0.3", kind="average", today="2.0")
        self.assertIn(": KEEP", self.run_("read", "C-001", "--actual", 2.4)[1])
    def test_a_plan_approved_after_its_start_is_refused(self):
        self.assertEqual(self.approve(approved_by="Sam, 2027-01-10")[0], 1)
    def test_not_valid_is_final(self):
        self.approve(); self.run_("read", "C-001", "--old", 10000, 1900, "--new", 9000, 1800)
        self.assertEqual(self.run_("read", "C-001", "--old", 10000, 1900, "--new", 10000, 1800)[0], 1)
    def test_json_with_bom_and_null_values(self):
        p = os.path.join(self.d, "b.json")
        with open(p, "w", encoding="utf-8-sig") as f: json.dump({**PLAN}, f)
        self.assertEqual(self.run_("approve", p, today="2027-01-03")[0], 0)
        self.assertEqual(self.run_("past", self.js([dict(date="2025-01-03", title="T", what_happened=None, evidence="none", source="s")]))[0], 1)
        c, o = self.run_("past", self.js({"items": []})); self.assertEqual(c, 1); self.assertIn("must be a list", o)
    def test_t_quantile(self):
        sys.path.insert(0, os.path.dirname(S)); import record
        for df, want in ((2, 4.303), (3, 3.182), (10, 2.228), (100, 1.984)): self.assertAlmostEqual(record.t975(df), want, places=3)
    # 0.5.0: metric lock, locked verdicts, before and after reads, history, economy. Dec 22 2026.
    BA = dict(compare="before_after", before="2027-01-04 to 2027-01-17", after="2027-01-18 to 2027-01-31", swing="0.3",
              start="2027-01-18", decide_on="2027-02-01", kind="average", measure="Revenue per daily player", today="0.48", prediction="no worse than 0.05", events="none")
    def test_title_is_locked(self):
        self.approve(); t = self.read(); open(self.f, "w").write(t.replace("| Move the first gate from level 30 to 40", "| Move the first gate"))
        o = self.run_("list")[1]; self.assertIn("EDITED", o); self.assertIn("heading changed", o)
        self.assertEqual(self.run_("read", "C-001", *self.A)[0], 1)
    def test_metric_definition_is_required_and_locked(self):
        self.assertEqual(self.approve(counted_as="")[0], 1); self.assertEqual(self.approve(counted_as="Day-7 return")[0], 1)
        self.approve(); t = self.read(); open(self.f, "w").write(t.replace("daily cohort report", "weekly cohort report"))
        self.assertIn("changed or added: Counted as", self.run_("read", "C-001", *self.A)[1])
    def test_verdict_is_locked(self):
        self.approve(); self.run_("read", "C-001", *self.A); self.assertNotIn("EDITED", self.run_("list")[1])
        t = self.read(); open(self.f, "w").write(t.replace(": UNDO", ": KEEP"))
        o = self.run_("list")[1]; self.assertIn("VERDICT EDITED", o)
        self.assertIn("VERDICT EDITED", self.run_("find", "gate")[1])
    def test_lesson_and_words_after_the_verdict_keep_it_valid(self):
        self.approve(); self.run_("read", "C-001", *self.A); self.run_("lesson", "C-001", "Try worlds")
        self.assertNotIn("EDITED", self.run_("list")[1])
    def test_before_after(self):
        for before, after, want in ((0.48, 0.80, "KEEP"), (0.48, 0.10, "UNDO"), (0.48, 0.30, "CAN'T TELL")):
            self.setUp(); c, o = self.approve(**self.BA); self.assertEqual(c, 0, o); self.assertIn("change from before to after: keep", o)
            c, o = self.run_("read", "C-001", "--before", before, "--after", after); self.assertEqual(c, 0, o); self.assertIn(": " + want, o); self.assertIn("weeks before", o)
        self.assertEqual(self.run_("read", "C-001", "--actual", 1)[0], 1)
    def test_before_after_lines_match_the_verdict(self):
        for better in ("higher", "lower"):
            for pred in ("no worse than 0.05", "at least 0.2", "at least 0.5"):
                for x in (-0.6, -0.3, -0.25, -0.1, 0, 0.1, 0.25, 0.3, 0.45, 0.6):
                    self.setUp(); o = self.approve(**{**self.BA, "better": better, "prediction": pred})[1]
                    m = re.search(r"keep (.+?), undo (.+?), anything", o)
                    def hit(t):
                        n = float(re.search(r"-?[\d.]+", t)[0])
                        return x > n if t.startswith("above") else x < n if t.startswith("below") else x >= n if t.endswith("higher") else x <= n
                    want = "KEEP" if hit(m[1]) else "UNDO" if hit(m[2]) else "CAN'T TELL"
                    self.assertIn(": " + want, self.run_("read", "C-001", "--before", 1, "--after", round(1 + x, 6))[1], (better, pred, x, m[0]))
    def test_before_after_windows_must_be_fair(self):
        for k in (dict(after="2027-01-18 to 2027-01-27"), dict(before="2027-01-04 to 2027-01-18"), dict(after="2027-01-11 to 2027-01-24"),
                  dict(decide_on="2027-01-25"), dict(swing="0"), dict(swing="small"), dict(events=""), dict(before="Jan 4 to 17")):
            c, o = self.approve(**{**self.BA, **k}); self.assertEqual(c, 1, (k, o))
    def test_holidays_must_be_named(self):
        xmas = dict(self.BA, before="2026-12-07 to 2026-12-20", after="2026-12-21 to 2027-01-03", start="2026-12-21", decide_on="2027-01-04", approved_by="Sam, 2026-12-01")
        c, o = self.run_("approve", self.js({**PLAN, **xmas}), today="2026-12-01"); self.assertEqual(c, 1); self.assertIn("Christmas", o)
        c, o = self.run_("approve", self.js({**PLAN, **xmas, "events": "Christmas and New Year in the after window only: read it again in late January before acting"}), today="2026-12-01")
        self.assertEqual(c, 0, o)
        c, o = self.approve(compare="forecast", forecast="18 to 19", start="2027-11-01", decide_on="2027-12-06", events="none"); self.assertIn("Thanksgiving", o)
    def test_overlap_is_flagged(self):
        self.approve(**self.BA); c, o = self.approve(**{**self.BA, "title": "Shop prices"}); self.assertIn("Overlap: C-001", o)
        o = self.run_("read", "C-002", "--before", 0.48, "--after", 0.5)[1]; self.assertIn("Also in this window: C-001", o)
    def test_guardrail_line(self):
        self.assertEqual(self.approve(guardrail_line="watch revenue")[0], 1)
        self.approve(guardrail_line="Revenue per player: undo below 0.42"); self.assertEqual(self.run_("read", "C-001", *self.A)[0], 1)
        self.setUp(); self.approve(prediction="at least 1.5", guardrail_line="Revenue per player: undo below 0.42")
        o = self.run_("read", "C-001", "--old", 10000, 1900, "--new", 10000, 2300, "--guardrail", 0.40)[1]
        self.assertIn("Result on 2027-02-01: UNDO", o); self.assertIn("On the main number alone it was KEEP", o)
        self.setUp(); self.approve(prediction="at least 1.5", guardrail_line="Revenue per player: undo below 0.42")
        o = self.run_("read", "C-001", "--old", 10000, 1900, "--new", 10000, 2300, "--guardrail", 0.45)[1]; self.assertIn(": KEEP", o); self.assertIn("inside its line", o)
    def test_swing(self):
        c, o = self.run_("swing", 3.4, 3.5, 3.3, 3.6, 3.4, 3.5); self.assertEqual(c, 0); self.assertIn("Normal swing: 0.38", o)
        self.assertEqual(self.run_("swing", 1, 2)[0], 1)
    def test_find(self):
        self.run_("past", self.js([dict(date="2025-06-02", title="Daily bonus cut from 500 to 300 coins", what_happened="Day-7 return fell about a point; put back after 3 weeks", evidence="reported", source="patch notes 2.4")]))
        self.approve(); self.run_("read", "C-001", *self.A); self.run_("lesson", "C-001", "Gate moves need worlds")
        o = self.run_("find", "what", "happened", "last", "time", "we", "cut", "the", "daily", "bonuses")[1]; self.assertIn("P-001", o); self.assertIn("2025-06-02", o); self.assertIn("leads, not verdicts", o)
        o = self.run_("find", "gate")[1]; self.assertIn("C-001", o); self.assertIn("Result on 2027-02-01: UNDO", o); self.assertIn("Lesson: Gate moves need worlds", o)
        o = self.run_("find", "starter", "pack")[1]; self.assertIn("Nothing on record", o)
        self.assertIn("Closest", self.run_("find", "gate", "piano")[1])
    def test_past_from_csv(self):
        p = os.path.join(self.d, "p.csv"); open(p, "w").write("Date,Title,What happened,Evidence,Source\n2025-03,Spring sale,Revenue up,reported,Q1 review\n,,,,\n")
        c, o = self.run_("past", p); self.assertEqual(c, 0, o); self.assertIn("Added 1", o); self.assertIn("Status: PAST, no approved plan", self.read())
    def test_economy(self):
        bad = [dict(currency="coins", sources=["daily wheel +500"], sinks=[])]
        self.assertEqual(self.run_("economy", self.js(bad))[0], 1); self.assertEqual(self.approve(economy=bad)[0], 1)
        ok = [dict(currency="coins", sources=["daily wheel +500"], sinks=["slots"]), dict(currency="gems", sources=["season pass"], no_sink_because="capped at 50 a season")]
        c, o = self.run_("economy", self.js(ok)); self.assertEqual(c, 0, o)
        c, o = self.approve(economy=ok); self.assertEqual(c, 0, o); self.assertIn("Economy: coins: new sources daily wheel +500; new sinks slots | gems:", self.read())
        p = os.path.join(self.d, "f.csv"); open(p, "w").write("group,currency,period,earned,spent\nnew,coins,before,100,90\nnew,coins,after,180,90\nreturning,coins,before,107,100\nreturning,coins,after,60,42\n")
        c, o = self.run_("flows", "C-001", "--csv", p); self.assertEqual(c, 0, o); self.assertIn("2 of 2 to check", o); self.assertIn("piling up", o); self.assertIn("spending fell", o)
        self.assertNotIn("EDITED", self.run_("list")[1]); self.run_("flows", "C-001", "--csv", p); self.assertEqual(self.read().count("Economy after"), 1)
if __name__ == "__main__": unittest.main()
