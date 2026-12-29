"""Regression tests for the bundled tools. Run from the repo root:

    python -m unittest discover -s tests -v
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "mini_game"
WEB_FIXTURE = REPO / "tests" / "fixtures" / "mini_web"
SYSTEM_MAP = REPO / "skills" / "gd-design-review" / "scripts" / "system_map.py"
DIALOGUE_AUDIT = REPO / "skills" / "gd-narrative-design" / "scripts" / "dialogue_audit.py"
ECONOMY_SIM = REPO / "skills" / "gd-economy-balance" / "scripts" / "economy_sim.py"
INSTALL = REPO / "tools" / "install.py"
VALIDATE = REPO / "tools" / "validate.py"
DOCS_CHECK = REPO / "skills" / "gd-core" / "scripts" / "docs_check.py"
TEMPLATES = REPO / "skills" / "gd-core" / "templates" / "project"
MOVES_LOG = REPO / "skills" / "gd-originality" / "scripts" / "moves_log.py"
ORIG_FIXTURE = REPO / "tests" / "fixtures" / "originality"
SHADER_AUDIT = REPO / "skills" / "gd-shaders" / "scripts" / "shader_audit.py"
SHADER_FIXTURE = REPO / "tests" / "fixtures" / "shaders" / "pixel_game"


def run(*args):
    out = subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True,
                         encoding="utf-8")
    if out.returncode != 0:
        raise AssertionError(f"{args} failed:\n{out.stdout}\n{out.stderr}")
    return out.stdout


def run_rc(*args):
    """(exit code, stdout) without failing on a non-zero exit."""
    out = subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True,
                         encoding="utf-8")
    return out.returncode, out.stdout


def table_row(md, var):
    for line in md.splitlines():
        if line.startswith(f"| {var} ") or line.startswith(f"| {var} ⚠"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            return {"writers": set(filter(None, cells[3].split(", "))) | set(filter(None, cells[4].split(", "))),
                    "direct": set(filter(None, cells[3].split(", "))),
                    "readers": set(filter(None, cells[6].split(", ")))}
    return None


class SystemMapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.md = run(SYSTEM_MAP, FIXTURE)

    def test_direct_and_indirect_writes(self):
        gold = table_row(self.md, "gold")
        self.assertEqual(gold["writers"], {"GameState", "shop", "battle"})   # battle via add_gold()

    def test_dialogue_writes_through_bridge(self):
        self.assertIn("dialogue:ch1", table_row(self.md, "morale")["writers"])
        self.assertIn("dialogue:ch1", table_row(self.md, "story_flags")["writers"])  # index assignment

    def test_instance_fields_and_methods(self):
        self.assertEqual(table_row(self.md, "loyalty")["writers"], {"battle"})
        self.assertIn("battle", table_row(self.md, "hp")["writers"])          # via unit.hurt()

    def test_excludes_save_tests_addons_bulk_and_comments(self):
        everyone = " ".join(self.md.splitlines()[5:])
        for name in ("SaveLoadManager", "test_shop", "fake", "menu"):
            self.assertNotIn(name, everyone)
        self.assertNotIn("battle", table_row(self.md, "morale")["writers"])  # commented-out line

    def test_unused_vars_reported(self):
        self.assertIn("day, unused_counter", self.md)

    def test_impact_and_diff(self):
        self.assertIn("**Writers (3):**", run(SYSTEM_MAP, FIXTURE, "--impact", "gold"))
        self.assertIn("| loyalty |", run(SYSTEM_MAP, FIXTURE, "--impact", "battle"))
        with tempfile.TemporaryDirectory() as d:
            snap = Path(d) / "snap.json"
            run(SYSTEM_MAP, FIXTURE, "--snapshot", snap)
            self.assertIn("## Added (0)", run(SYSTEM_MAP, FIXTURE, "--diff", snap))


class SystemMapZeroConfigTest(unittest.TestCase):
    """A game with no gd.config.json whose autoload holds state in typed containers."""
    FIX = REPO / "tests" / "fixtures" / "container_game"

    @classmethod
    def setUpClass(cls):
        cls.map = json.loads(run(SYSTEM_MAP, cls.FIX, "--json"))
        cls.state = cls.map["state"]

    def test_owners_auto_detected_from_autoload_and_typed_vars(self):
        self.assertEqual(self.map["owners"], {"Game": "core/game.gd", "RunState": "core/run_state.gd"})
        self.assertEqual(len(self.map["notes"]), 3)
        self.assertNotIn("BattleState", self.map["owners"])

    def test_same_name_field_of_another_class_is_excluded_when_typed(self):
        seen = self.state["seen"]
        self.assertTrue(seen["shared_name"])
        self.assertEqual(seen["direct_writers"], ["Bandits", "Run"])   # Battle: b: BattleState, bs := new()
        self.assertEqual(seen["via_calls"], ["screen"])

    def test_direct_and_via_in_markdown(self):
        md = run(SYSTEM_MAP, self.FIX)
        self.assertIn("| seen ≈ | RunState | 2+1 | Bandits, Run | screen |", md)
        self.assertIn("auto-detected", md)

    def test_no_state_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "project.godot").write_bytes(b"config_version=5\n")
            (Path(d) / "main.gd").write_bytes(b"extends Node\nvar x = 1\n")
            self.assertEqual(run_rc(SYSTEM_MAP, d)[0], 2)


class SystemMapTsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = json.loads(run(SYSTEM_MAP, WEB_FIXTURE, "--json"))
        cls.state = cls.map["state"]

    def test_detects_typescript(self):
        self.assertEqual(self.map["language"], "ts")
        self.assertIn("unusedCounter", self.state)              # optional field of the interface

    def test_writes_through_aliases_and_one_hop_calls(self):
        self.assertEqual(self.state["gold"]["writers"], ["battle", "menu", "rules", "shop"])
        self.assertEqual(self.state["gold"]["readers"], ["hud"])  # `as GameState` alias
        self.assertEqual(self.state["gold"]["direct_writers"], ["rules", "shop"])
        self.assertEqual(self.state["gold"]["via_calls"], ["battle", "menu"])
        self.assertFalse(self.state["gold"]["contested"])   # 2 direct writers; UI callers are not owners
        self.assertEqual(self.state["morale"]["writers"], ["rules", "shop"])   # menu is 2 hops away

    def test_nested_index_mutator_and_instance_writes(self):
        self.assertEqual(self.state["walls"]["writers"], ["battle"])
        self.assertEqual(self.state["flags"]["writers"], ["battle", "story"])  # not hud: parts.push( is a method
        self.assertEqual(self.state["log"]["writers"], ["menu", "shop"])   # newGame (bulk) skipped
        self.assertEqual(self.state["loyalty"]["writers"], ["battle"])

    def test_skips_comments_save_tests_and_node_modules(self):
        everyone = set(self.map["systems"])
        for name in ("save", "shop.test", "index"):
            self.assertNotIn(name, everyone)
        self.assertNotIn("battle", self.state["morale"]["writers"])   # commented-out writes

    def test_missing_root_exits_2(self):
        self.assertEqual(run_rc(SYSTEM_MAP, REPO / "no_such_dir")[0], 2)


class SystemMapAnnotationTest(unittest.TestCase):
    """`@gd-writes` / `@gd-reads` comments add edges the regex cannot see (signals, event bus)."""

    def annotated_map(self, fixture, rel, source):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "game"
            shutil.copytree(fixture, root)
            (root / rel).write_bytes(source.encode("utf-8"))
            return json.loads(run(SYSTEM_MAP, root, "--json"))

    def test_gdscript_annotations(self):
        m = self.annotated_map(FIXTURE, "scripts/event_listener.gd",
                               "extends Node\n# @gd-writes: GameState.morale\n"
                               "func _on_battle_won(_x):\n\t# @gd-reads: day, not_a_var\n\tpass\n")
        self.assertIn("event_listener", m["state"]["morale"]["direct_writers"])
        self.assertEqual(m["state"]["day"]["readers"], ["event_listener"])
        self.assertTrue(any("scripts/event_listener.gd:4" in n and "not_a_var" in n for n in m["notes"]), m["notes"])
        plain = json.loads(run(SYSTEM_MAP, FIXTURE, "--json"))
        self.assertNotIn("event_listener", plain["systems"])

    def test_typescript_annotations(self):
        m = self.annotated_map(WEB_FIXTURE, "src/core/bus.ts",
                               "// @gd-writes: GameState.morale\n// @gd-reads: unusedCounter\n"
                               "export function onWin(): void {}\n")
        self.assertIn("bus", m["state"]["morale"]["direct_writers"])
        self.assertEqual(m["state"]["unusedCounter"]["readers"], ["bus"])
        self.assertEqual(m["notes"], [])

    def test_annotation_does_not_count_as_a_skill_name_in_skill_docs(self):
        self.assertIn("@gd-writes", (REPO / "skills" / "gd-design-review" / "references" / "system-map.md")
                      .read_text(encoding="utf-8"))
        self.assertIn("0 errors", run(VALIDATE))


class DialogueAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        code, out = run_rc(DIALOGUE_AUDIT, FIXTURE, "--json")
        cls.code, cls.r = code, json.loads(out)

    def test_broken_jump_fails(self):
        self.assertEqual(self.code, 1)

    def test_flags(self):
        self.assertEqual([f for f, _ in self.r["set_never_read"]], ["ignored_flag"])
        self.assertEqual([f for f, _ in self.r["read_never_set"]], ["never_set"])  # read inside [if …]

    def test_structure(self):
        self.assertEqual(self.r["broken_jumps"], ["nowhere (ch1.dialogue:13)"])
        self.assertEqual(self.r["orphan_titles"], ["orphan (ch1.dialogue:23)"])

    def test_cosmetic_choices(self):
        texts = [c.split("] ", 1)[1] for c in self.r["cosmetic_choices"]]
        self.assertEqual(texts, ["Hesitate", "Look for a secret"])
        help_row = self.r["choice_table"][0]
        self.assertEqual(help_row["effects"], ["change_morale(1)", 'set_flag("helped")'])


class CodeFlagAuditTest(unittest.TestCase):
    def test_flags_in_typescript_without_dialogue_files(self):
        code, out = run_rc(DIALOGUE_AUDIT, WEB_FIXTURE, "--json")
        self.assertEqual(code, 0)                                 # flag problems are warnings
        r = json.loads(out)
        self.assertEqual((r["files"], r["code_files"] > 0), (0, True))
        self.assertEqual([f for f, _ in r["set_never_read"]], ["debts", "helped_widow"])
        self.assertEqual([f for f, _ in r["read_never_set"]], ["knows_tunel"])
        self.assertEqual(run_rc(DIALOGUE_AUDIT, WEB_FIXTURE, "--strict")[0], 1)

    def test_nothing_to_scan_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_rc(DIALOGUE_AUDIT, d)[0], 2)


class EconomySimTest(unittest.TestCase):
    def test_sample_model_runs(self):
        out = run(ECONOMY_SIM, "sim", REPO / "skills/gd-economy-balance/examples/sample_model.json",
                  "--runs", "200")
        self.assertIn("| stage_0 |", out)

    def test_curve_flags_spike(self):
        out = run(ECONOMY_SIM, "curve", "100", "120", "200")
        self.assertIn("×1.20 | ok", out)
        self.assertIn("SPIKE", out)
        self.assertEqual(run_rc(ECONOMY_SIM, "curve", "100", "120", "200", "--strict")[0], 1)
        self.assertEqual(run_rc(ECONOMY_SIM, "curve", "100", "200", "--band", "1.5", "3", "--strict")[0], 0)

    def test_sim_json_and_bad_model(self):
        r = json.loads(run(ECONOMY_SIM, "sim", REPO / "skills/gd-economy-balance/examples/sample_model.json",
                           "--runs", "200", "--json"))
        self.assertEqual(r["stages"][0]["stage"], "stage_0")
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.json"
            bad.write_text('{"stages": [{"name": "s", "sources": {"x": [5, 1]}}]}', encoding="utf-8")
            self.assertEqual(run_rc(ECONOMY_SIM, "sim", bad)[0], 2)

    def test_growth_doubling_and_explosion(self):
        r = json.loads(run(ECONOMY_SIM, "growth", "--base", "10", "--rate", "1.15", "--levels", "50", "--json"))
        self.assertAlmostEqual(r["doubles_every"], 4.96, places=2)
        self.assertEqual(r["flags"], [])
        code, out = run_rc(ECONOMY_SIM, "growth", "--base", "10", "--rate", "1.5", "--levels", "50", "--strict")
        self.assertEqual(code, 1)
        self.assertIn("637,621,500", out)    # last level costs ×1.5^50 the first


class DocsCheckTest(unittest.TestCase):
    def make_design_dir(self, root):
        design = root / "docs" / "design"
        design.mkdir(parents=True)
        for name in ("STATE.md", "DECISIONS.md", "ROADMAP.md"):
            shutil.copy(TEMPLATES / name, design / name)
        return design

    def test_templates_pass_strict(self):
        with tempfile.TemporaryDirectory() as d:
            self.make_design_dir(Path(d))
            code, out = run_rc(DOCS_CHECK, d, "--strict")
            self.assertEqual(code, 0, out)

    def test_state_limits_and_stage_drift(self):
        with tempfile.TemporaryDirectory() as d:
            design = self.make_design_dir(Path(d))
            state = (design / "STATE.md").read_text(encoding="utf-8")
            state = state.replace("**Stage:** <n · name>", "**Stage:** 3 · Validate")
            state = state.replace("## In progress (≤ 2)\n- \n", "## In progress (≤ 2)\n- a\n- b\n- c\n")
            (design / "STATE.md").write_text(state + "x" * 700 + "\n", encoding="utf-8")
            code, out = run_rc(DOCS_CHECK, d)
            self.assertEqual(code, 0, out)                       # warnings only
            self.assertIn("3 items in progress (max 2)", out)
            self.assertIn("line is 700 characters", out)
            self.assertIn("STATE says stage 3, ROADMAP says stage 0", out)
            self.assertEqual(run_rc(DOCS_CHECK, d, "--strict")[0], 1)

    def test_translated_headings_via_config(self):
        with tempfile.TemporaryDirectory() as d:
            design = Path(d)
            (design / "STATE.md").write_text("## Đang làm\n- a\n- b\n- c\n", encoding="utf-8")
            (design / "gd.config.json").write_text('{"docs": {"in_progress_headings": ["Đang làm"]}}',
                                                   encoding="utf-8")
            self.assertIn("3 items in progress", run_rc(DOCS_CHECK, d)[1])

    def test_decision_index_and_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            design = self.make_design_dir(Path(d))
            path = design / "DECISIONS.md"
            entry = "### D-002 · Second · *Active* (2026-01-02)\n- **Decision:** x\n"
            path.write_text(path.read_text(encoding="utf-8") + "\n" + entry, encoding="utf-8")
            run(DOCS_CHECK, d, "--fix")
            text = path.read_text(encoding="utf-8")
            self.assertIn("| D-002 | Second | Active | 2026-01-02 |", text)
            self.assertLess(text.index("<!-- index:end -->"), text.index("### D-001"))
            self.assertEqual(run_rc(DOCS_CHECK, d, "--strict")[0], 0)   # fixed index is current
            path.write_text(text + "\n### D-002 · Again · *Active* (2026-01-03)\n", encoding="utf-8")
            code, out = run_rc(DOCS_CHECK, d)
            self.assertEqual(code, 1)
            self.assertIn("duplicate decision ID D-002", out)
            self.assertIn("decision index is out of date", out)
            report = json.loads(run_rc(DOCS_CHECK, d, "--json")[1])
            self.assertEqual((report["tool"], report["error_count"]), ("docs_check", 2))

    def decision_notes(self, d, body, *extra):
        """docs_check notes for a DECISIONS.md with this body, on a fixed day; notes never fail, even --strict."""
        (Path(d) / "DECISIONS.md").write_text(body, encoding="utf-8")
        (Path(d) / "STATE.md").write_text("# STATE\n", encoding="utf-8")
        code, out = run_rc(DOCS_CHECK, d, "--json", "--strict", "--today", "2026-06-15", *extra)
        self.assertEqual(code, 0, out)
        return [(n["line"], n["message"]) for n in json.loads(out)["notes"]]

    def test_revisit_date_is_reported_only_when_due_and_still_open(self):
        body = ("### D-001 · Due · *Active* (2026-01-01)\n- **Revisit when:** 2026-06-15\n\n"
                "### D-002 · Later · *Active* (2026-01-01)\n- **Revisit when:** 2026-06-16\n\n"
                "### D-003 · Replaced · *Superseded by D-004* (2026-01-01)\n- **Revisit when:** 2026-02-01\n\n"
                "### D-004 · Signal · *Active* (2026-01-01)\n"
                "- **Revisit when:** testers skip the 2026-02-01 build's tutorial\n\n"
                "### D-005 · Date or signal · *Active* (2026-01-01)\n"
                "- **Revisit when:** 2026-03-01, or a second map ships\n\n"
                "### D-006 · Impossible date · *Active* (2026-01-01)\n- **Revisit when:** 2026-02-31\n")
        with tempfile.TemporaryDirectory() as d:
            notes = self.decision_notes(d, body)
        self.assertEqual([line for line, _ in notes], [2, 14, 17])
        self.assertIn("D-001 is due for a second look", notes[0][1])
        self.assertIn("D-005 is due", notes[1][1])
        self.assertIn("not a real date", notes[2][1])

    def test_revisit_line_belongs_to_its_own_entry(self):
        body = ("### D-001 · No revisit line · *Active* (2026-01-01)\n- **Decision:** x\n\n"
                "## Notes\n- **Revisit when:** 2026-01-02\n")
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.decision_notes(d, body), [])

    def test_provisional_decisions_are_listed_for_the_owner(self):
        body = ("### D-001 · Settled · *Active* (2026-01-01)\n\n"
                "### D-002 · Agent's pick · *Provisional* (2026-01-02)\n\n"
                "### D-003 · Another · *Provisional — owner away* (2026-01-03)\n")
        with tempfile.TemporaryDirectory() as d:
            notes = self.decision_notes(d, body)
            self.assertEqual(notes, [(0, "2 provisional decisions wait for the owner: D-002, D-003")])

    def test_translated_revisit_label_and_statuses(self):
        body = ("### D-001 · Một · *Tạm chốt* (2026-01-01)\n- **Xem lại khi:** 2026-06-01\n\n"
                "### D-002 · Hai · *Đã lật* (2026-01-01)\n- **Xem lại khi:** 2026-06-01\n")
        cfg = {"docs": {"revisit_labels": ["Xem lại khi"], "provisional_statuses": ["Tạm chốt"],
                        "closed_statuses": ["Đã lật"]}}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "gd.config.json").write_text(json.dumps(cfg), encoding="utf-8")
            notes = self.decision_notes(d, body)
        self.assertEqual([line for line, _ in notes], [2, 0])
        self.assertIn("D-001", notes[0][1])

    def test_missing_target_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_rc(DOCS_CHECK, d)[0], 2)


class MovesLogTest(unittest.TestCase):
    def check(self, target, move, *extra):
        code, out = run_rc(MOVES_LOG, target, "--json", "check", "--move", move, *extra)
        return code, json.loads(out)

    def copy_fixture(self, d):
        root = Path(d) / "game"
        shutil.copytree(ORIG_FIXTURE, root)
        return root

    def test_list_parses_sections_and_skips_comments_and_bad_lines(self):
        code, out = run_rc(MOVES_LOG, ORIG_FIXTURE, "list", "--json", "--last", "0")
        self.assertEqual(code, 0, out)
        rep = json.loads(out)
        self.assertEqual(rep["tool"], "moves_log")
        self.assertEqual(len(rep["defaults"]), 4)               # "|" separator accepted, comment examples ignored
        self.assertEqual(len(rep["moves"]), 10)
        self.assertEqual(sum(w.startswith(("line 14:", "line 27:")) for w in rep["warnings"]), 2)
        self.assertEqual(rep["tags"]["betrayal"], 3)
        self.assertNotIn("example", rep["tags"])
        self.assertEqual(rep["kinds"]["twist"], 4)

    def test_default_match_by_tag_and_by_words(self):
        code, rep = self.check(ORIG_FIXTURE, "an ally betrays you mid-battle #betrayal")
        self.assertEqual(code, 1)
        self.assertIn("default", [p["type"] for p in rep["problems"]])
        code, rep = self.check(ORIG_FIXTURE, "the old mentor was the villain")   # no tags: words decide
        self.assertEqual(code, 1)
        self.assertEqual(rep["problems"][0]["line"], 10)
        self.assertIn("mentor, villain", rep["problems"][0]["why"])

    def test_recent_repeat_fails_old_repeat_is_a_note(self):
        code, rep = self.check(ORIG_FIXTURE, "the boat crosses at the shallow ford #route")
        self.assertEqual(code, 0, rep)                           # move 1 of 10 is outside the window of 8
        self.assertEqual([n["type"] for n in rep["notes"]], ["old repeat"])
        self.assertEqual(run_rc(MOVES_LOG, ORIG_FIXTURE, "--strict", "check", "--move",
                                "the boat crosses at the shallow ford #route")[0], 1)
        code, rep = self.check(ORIG_FIXTURE, "the enemy opens the gate at night")
        self.assertEqual((code, rep["problems"][0]["type"]), (1, "repeat"))

    def test_no_false_match_on_a_pair_of_common_words(self):
        for move in ("enemy scouts burn the gate bridge", "the harvest festival is a census in disguise #census"):
            code, rep = self.check(ORIG_FIXTURE, move)
            self.assertEqual(code, 0, (move, rep))
        self.assertEqual(self.check(ORIG_FIXTURE, "enemy archers on the gate")[0], 1)    # short: two words match
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "gd.config.json"
            cfg.write_text('{"originality": {"stopwords": ["enemy"]}}', encoding="utf-8")
            self.assertEqual(self.check(ORIG_FIXTURE, "enemy archers on the gate", "--config", cfg)[0], 0)

    def test_translated_headings_file_name_vietnamese_and_cjk(self):
        vi = ORIG_FIXTURE / "vi"
        cases = {"liên hoàn kế thuyền xích lại với nhau": 4,     # syllables, short default inside a longer text
                 "tượng 石獅子 trước cổng": 6,                    # CJK by character pairs
                 "đồng minh đổi cờ giữa trận #trở-cờ": 9}          # tag with diacritics, a recent move
        for move, line in cases.items():
            code, rep = self.check(vi, move)
            self.assertEqual((code, rep["problems"][0]["line"]), (1, line), (move, rep))
        self.assertEqual(self.check(vi, "thương nhân bán muối giá rẻ bất thường")[0], 0)

    def test_add_and_default_write_into_the_right_sections(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.copy_fixture(d)
            log = root / "docs" / "design" / "ORIGINALITY.md"
            before = log.read_text(encoding="utf-8")
            run(MOVES_LOG, root, "add", "--kind", "twist", "--move", "the census is the invasion plan #census",
                "--where", "act 5", "--date", "2026-02-01")
            run(MOVES_LOG, root, "default", "--kind", "enemy", "--move", "skeletons in the crypt #starter-mobs")
            lines = log.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[-1], "- 2026-02-01 · twist · the census is the invasion plan #census · act 5")
            self.assertLess(lines.index("- broken default line without separator"),
                            lines.index("- enemy · skeletons in the crypt #starter-mobs"))
            self.assertLess(lines.index("- enemy · skeletons in the crypt #starter-mobs"), lines.index("## Moves"))
            self.assertEqual(len(lines), len(before.splitlines()) + 2)
            rep = json.loads(run(MOVES_LOG, root, "--json", "list", "--last", "0"))
            self.assertEqual((len(rep["defaults"]), len(rep["moves"])), (5, 11))

    def test_init_creates_from_template_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs" / "design").mkdir(parents=True)
            self.assertEqual(run_rc(MOVES_LOG, root, "list")[0], 2)                        # no log yet
            self.assertIn("created", run(MOVES_LOG, root, "init"))
            self.assertIn("already exists", run(MOVES_LOG, root, "init"))
            log = root / "docs" / "design" / "ORIGINALITY.md"
            self.assertNotIn(b"\r\n", log.read_bytes())
            rep = json.loads(run(MOVES_LOG, root, "--json", "list"))
            self.assertEqual((rep["defaults"], rep["moves"]), ([], []))                    # template examples are comments
            run(MOVES_LOG, root, "add", "--kind", "name", "--move", "towns named after their well #names")
            self.assertEqual(len(json.loads(run(MOVES_LOG, root, "--json", "list"))["moves"]), 1)

    def test_add_creates_missing_section_and_reads_crlf(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "notes.md"
            log.write_bytes("# Log\r\n\r\n## Defaults\r\n- twist · the twin swap #twins\r\n".encode("utf-8"))
            run(MOVES_LOG, log, "add", "--kind", "twist", "--move", "the map is wrong on purpose #false-map")
            rep = json.loads(run(MOVES_LOG, log, "--json", "list"))
            self.assertEqual((len(rep["defaults"]), len(rep["moves"])), (1, 1))
            self.assertIn("## Moves", log.read_text(encoding="utf-8"))

    def test_kind_streak_note(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.copy_fixture(d)
            for i, m in enumerate(("bridge burns #bridge", "rival marries in #marriage", "seal is forged #seal")):
                run(MOVES_LOG, root, "add", "--kind", "twist", "--move", m, "--date", f"2026-03-0{i + 1}")
            code, rep = self.check(root, "the well is poisoned upstream #poison", "--kind", "twist")
            self.assertEqual(code, 0, rep)
            self.assertIn("kind streak", [n["type"] for n in rep["notes"]])

    def test_bad_input_and_missing_target_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.copy_fixture(d)
            self.assertEqual(run_rc(MOVES_LOG, root, "add", "--kind", "twist", "--move", "a · b")[0], 2)
            self.assertEqual(run_rc(MOVES_LOG, root, "add", "--kind", "twist", "--move", "ok move #x",
                                    "--date", "26-1-1")[0], 2)
            self.assertEqual(run_rc(MOVES_LOG, root, "check", "--move", "x")[0], 2)          # too short
            self.assertEqual(run_rc(MOVES_LOG, Path(d) / "nope", "list")[0], 2)

    # ---- regressions found by dogfooding on three games (cozy sim, Edo tactics, Hanoi horror) ----

    def write_log(self, d, body, config=None, name="ORIGINALITY.md", bom=False):
        root = Path(d)
        (root / name).write_bytes((b"\xef\xbb\xbf" if bom else b"") + body.encode("utf-8"))
        if config is not None:
            (root / "gd.config.json").write_bytes(
                (b"\xef\xbb\xbf" if bom else b"") + json.dumps(config, ensure_ascii=False).encode("utf-8"))
        return root

    def test_bad_config_exits_2_never_1(self):
        bad = ['[1, 2]', '{"originality": null}', '{"originality": "x"}', '{"originality": {"threshold": "high"}}',
               '{"originality": {"window": null}}', '{"originality": {"defaults_headings": []}}',
               '{"originality": {"treshold": 0.4}}', '{"originality": {"stopwords": "water"}}',
               '{"originality": {"file": "../escape.md"}}', '{"originality": {"window": true}}']
        for text in bad:
            with tempfile.TemporaryDirectory() as d:
                root = self.write_log(d, "## Defaults\n- twist · a b c #t\n")
                (root / "gd.config.json").write_text(text, encoding="utf-8")
                code, out = run_rc(MOVES_LOG, root, "--json", "check", "--move", "some move here #t")
                self.assertEqual(code, 2, (text, out))
                self.assertIn("error", json.loads(out))
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## Defaults\n- twist · a b c #t\n")
            self.assertEqual(run_rc(MOVES_LOG, root, "check", "--move", "x y z", "--config", root / "nope.json")[0], 2)

    def test_non_utf8_log_and_bom_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "ORIGINALITY.md").write_bytes("## 定番\n- 敵 ・ 忍者が屋根を走る #忍者\n".encode("shift_jis"))
            code, out = run_rc(MOVES_LOG, root, "list")
            self.assertEqual(code, 2, out)
            self.assertIn("UTF-8", out)
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## 定番\n- 敵 · 忍者が屋根を走る #忍者\n## 手\n",
                                  {"originality": {"defaults_headings": ["定番"], "moves_headings": ["手"]}}, bom=True)
            code, rep = self.check(root, "屋根の上の忍者 #忍者")
            self.assertEqual((code, rep["problems"][0]["type"]), (1, "default"), rep)

    def test_headings_match_exactly_and_unknown_headings_are_reported(self):
        cfg = {"originality": {"defaults_headings": ["定番"], "moves_headings": ["定番の手"]}}
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## 定番\n- 敵 · 忍者 #忍者\n\n## 手順メモ\n- 2026-01-01 · x · not a move #x\n\n## 定番の手\n", cfg)
            run(MOVES_LOG, root, "add", "--kind", "敵", "--move", "飛脚が裏切る #裏切り", "--date", "2026-02-02")
            rep = json.loads(run(MOVES_LOG, root, "--json", "list"))
            self.assertEqual((len(rep["defaults"]), len(rep["moves"])), (1, 1))
            lines = (root / "ORIGINALITY.md").read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[-1], "- 2026-02-02 · 敵 · 飛脚が裏切る #裏切り")
        with tempfile.TemporaryDirectory() as d:                  # renamed heading: refuse, say why
            root = self.write_log(d, "## Genre defaults\n- twist · the mentor villain #betrayal\n")
            code, out = run_rc(MOVES_LOG, root, "check", "--move", "mentor is the villain #betrayal")
            self.assertEqual(code, 2, out)
            self.assertIn("Genre defaults", out)

    def test_refuses_to_write_into_a_file_that_is_not_a_log(self):
        with tempfile.TemporaryDirectory() as d:
            proj = Path(d) / "PROJECT.md"
            proj.write_text("# Project\n\n## Pillars\n- calm\n", encoding="utf-8")
            code, _ = run_rc(MOVES_LOG, proj, "add", "--kind", "twist", "--move", "a new move here #x")
            self.assertEqual(code, 2)
            self.assertEqual(proj.read_text(encoding="utf-8"), "# Project\n\n## Pillars\n- calm\n")

    def test_init_on_new_file_path_uses_translated_headings(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "gd.config.json").write_text(
                '{"originality": {"defaults_headings": ["定番"], "moves_headings": ["手"]}}', encoding="utf-8")
            log = root / "独自性ログ.md"
            self.assertIn("created", run(MOVES_LOG, log, "init"))
            text = log.read_text(encoding="utf-8")
            self.assertIn("\n## 定番\n", text)
            self.assertIn("\n## 手\n", text)
            self.assertNotIn("## Defaults", text)
            run(MOVES_LOG, log, "default", "--kind", "敵", "--move", "忍者の暗殺者 #忍者")
            self.assertEqual(text.count("## "), log.read_text(encoding="utf-8").count("## "))   # no extra section

    def test_separator_and_field_validation(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## Defaults\n- 敵 ・ 忍者が屋根を走る #忍者\n- 物 ｜ 富士山の背景 #富士\n## Moves\n")
            self.assertEqual(len(json.loads(run(MOVES_LOG, root, "--json", "list"))["defaults"]), 2)
            for bad in (["--move", "trailing dot ·"], ["--move", "a ｜ b"], ["--kind", "kind ·"]):
                args = {"--kind": "twist", "--move": "fine move text #x"}
                args[bad[0]] = bad[1]
                cmd = ["add"] + [x for kv in args.items() for x in kv]
                self.assertEqual(run_rc(MOVES_LOG, root, *cmd)[0], 2, bad)
            for bad_date in ("2026-13-45", "20260101", "2026-1-5"):
                self.assertEqual(run_rc(MOVES_LOG, root, "add", "--kind", "t", "--move", "ok move #x",
                                        "--date", bad_date)[0], 2, bad_date)
            self.assertEqual(run_rc(MOVES_LOG, root, "default", "--kind", "t", "--move", "🙂")[0], 2)

    def test_crlf_is_kept_and_remove_strikes_one_entry(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "ORIGINALITY.md"
            log.write_bytes(b"## Defaults\r\n- twist \xc2\xb7 the twin swap #twins\r\n- art \xc2\xb7 parchment menus #parchment\r\n## Moves\r\n")
            run(MOVES_LOG, log, "add", "--kind", "twist", "--move", "the map lies on purpose #false-map")
            data = log.read_bytes()
            self.assertEqual(data.count(b"\r\n"), data.count(b"\n"))
            self.assertIn("removed line 3", run(MOVES_LOG, log, "remove", "--line", "3"))
            rep = json.loads(run(MOVES_LOG, log, "--json", "list"))
            self.assertEqual([x["text"] for x in rep["defaults"]], ["the twin swap #twins"])
            self.assertEqual(run_rc(MOVES_LOG, log, "remove", "--line", "1")[0], 2)          # a heading, not an entry

    def test_vietnamese_without_diacritics_and_function_words(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## Defaults\n- vật · đèn pin chạy pin, pin cạn dần, nhặt pin dự phòng #đèn-pin\n"
                                     "- ma · ma nữ áo trắng tóc dài #ma-nữ\n## Moves\n"
                                     "- 2026-01-01 · nơi · tiếng hàng xóm im bặt ở nơi nó đi qua #im-lặng\n")
            code, rep = self.check(root, "den pin, pin can dan, nhat pin du phong")            # typed without diacritics
            self.assertEqual(code, 1, rep)
            self.assertEqual(self.check(root, "căn hộ #im-lang")[0], 1)                         # folded tag
            self.assertEqual(self.check(root, "ma nu ao trang")[0], 1)                          # "ma" (ghost) is not a stopword
            code, rep = self.check(root, "nó là nơi người đi qua từng nhà")                    # only function words
            self.assertNotEqual(code, 1, rep)

    def test_japanese_width_kana_and_mixed_script(self):
        cfg = {"originality": {"defaults_headings": ["定番"], "moves_headings": ["手"], "stopwords": ["敵"]}}
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## 定番\n- 敵 · ニンジャが屋根を駆ける #忍者\n- UI · HPバーとボス戦の演出 #hpバー\n"
                                     "- 敵 · 敵を倒す #討伐\n## 手\n", cfg)
            self.assertEqual(self.check(root, "ﾆﾝｼﾞｬが屋根の上を走る")[0], 1)                # half-width kana
            self.assertEqual(self.check(root, "屋根の上 ＃忍者")[0], 1)                         # full-width hash
            self.assertEqual(self.check(root, "HPバーのボス戦")[0], 1)                          # Latin attached to kana
            self.assertEqual(self.check(root, "の上を走る荷車")[0], 0)                          # particles alone
            self.assertEqual(self.check(root, "敵を倒す荷車")[0], 0)                            # 敵 is a stopword

    def test_layer_theme_new_tags_and_banned(self):
        body = ("## Defaults\n- horror · banned: jump scares behind doors #jump-scare\n## Moves\n" +
                "".join(f"- 2026-01-0{i} · {k} · {t} · x\n" for i, (k, t) in enumerate([
                    ("ui", "date shown as water level on a post #water-state"),
                    ("quest", "deliveries timed by the water tide #tide-timer"),
                    ("item", "seeds that only sprout under water #water-state"),
                    ("name", "villagers named after river bends #place-names")], 1)))
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, body)
            code, rep = self.check(root, "a monster jumps out behind a door #jump-scare")
            self.assertEqual((code, rep["problems"][0]["type"]), (1, "banned"))
            code, rep = self.check(root, "boat race when the water rises #water-state", "--kind", "festival")
            types = [n["type"] for n in rep["notes"]]
            self.assertEqual(code, 0, rep)                                # same tag, other layer: a note
            self.assertIn("other layer", types)
            code, rep = self.check(root, "the water rises in the night #flood-risk")
            types = [n["type"] for n in rep["notes"]]
            self.assertIn("theme streak", types)
            self.assertIn("new tags", types)

    # ---- regressions from the second dogfood (deckbuilder in English, mobile puzzle in Korean) ----

    def test_headings_in_comments_and_code_fences_are_not_sections(self):
        body = ("# Log\n<!--\n## Moves\n- 2026-01-01 · x · comment example #c\n-->\n\n## Defaults\n- deck · strike and defend #starter-deck\n\n"
                "## Moves\n\n```\n## Moves\n- 2026-01-01 · x · fenced example #f\n```\n"
                "<!-- footer\n## Moves\n- example\n\n## Defaults\n-->\n")
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, body)
            run(MOVES_LOG, root, "add", "--kind", "twist", "--move", "the toll keeper's ledger is the clue #ledger-clue",
                "--date", "2026-02-02")
            rep = json.loads(run(MOVES_LOG, root, "--json", "list"))
            self.assertEqual([m["text"] for m in rep["moves"]], ["the toll keeper's ledger is the clue #ledger-clue"])
            text = (root / "ORIGINALITY.md").read_text(encoding="utf-8")
            self.assertTrue(text.rstrip().endswith("#ledger-clue"), text)

    def test_duplicate_sections_and_hand_placed_dates_keep_the_window(self):
        cfg = {"originality": {"window": 1}}
        body = ("## Defaults\n- k · placeholder default text #p\n## Moves\n- 2026-03-01 · k · newest move by date #new\n"
                "## Moves\n- 2026-01-01 · k · oldest move placed last by hand #old\n")
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, body, cfg)
            out = run(MOVES_LOG, root, "list")
            self.assertIn("appears 2 times", out)
            code, rep = self.check(root, "again the newest move by date #new")
            self.assertEqual((code, rep["problems"][0]["type"]), (1, "repeat"), rep)    # window follows dates
            run(MOVES_LOG, root, "add", "--kind", "k", "--move", "tax collector arrives on market day #visit-cycle",
                "--date", "2026-04-01")
            code, rep = self.check(root, "tax collector comes every market day #visit-cycle")
            self.assertEqual((code, rep["problems"][0]["type"]), (1, "repeat"), rep)
            self.assertTrue((root / "ORIGINALITY.md").read_text(encoding="utf-8").rstrip().endswith("#visit-cycle"))

    def test_add_refuses_banned_and_banned_prefix_is_configurable(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## Defaults\n- shop · banned: forced ads to continue #forced-ads\n## Moves\n")
            before = (root / "ORIGINALITY.md").read_bytes()
            code, out = run_rc(MOVES_LOG, root, "add", "--kind", "shop", "--move", "watch forced ads to continue #forced-ads")
            self.assertEqual(code, 1, out)
            self.assertIn("not added", out)
            self.assertEqual((root / "ORIGINALITY.md").read_bytes(), before)
        cfg = {"originality": {"defaults_headings": ["기본값"], "moves_headings": ["수"], "banned_prefixes": ["금지:"]}}
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## 기본값\n- 상점 · 금지: 광고 시청 강제 #광고강제\n## 수\n", cfg)
            code, rep = self.check(root, "광고를 강제로 시청 #광고강제")
            self.assertEqual((code, rep["problems"][0]["type"]), (1, "banned"), rep)

    def test_config_at_game_root_is_used_when_design_dir_has_none(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs" / "design").mkdir(parents=True)
            (root / "gd.config.json").write_text(
                '{"originality": {"defaults_headings": ["기본값"], "moves_headings": ["수"]}}', encoding="utf-8")
            run(MOVES_LOG, root, "init")
            text = (root / "docs" / "design" / "ORIGINALITY.md").read_text(encoding="utf-8")
            self.assertIn("\n## 기본값\n", text)
            self.assertIn("\n## 수\n", text)

    def test_hand_edited_lines(self):
        body = ("## Defaults\n1. enemy · slimes and rats first (see style.md#palette) #starter-mobs\n"
                "## Moves\n- 2026-13-45 · k · a move with a bad date #bad\n- 2026-01-02 · k · a good move here #good\n")
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, body, bom=True)
            rep = json.loads(run(MOVES_LOG, root, "--json", "list"))
            self.assertEqual(len(rep["defaults"]), 1)                              # numbered bullet read
            self.assertEqual(set(rep["tags"]), {"starter-mobs", "good"})          # #palette is a link anchor
            self.assertEqual(len(rep["moves"]), 1)
            self.assertTrue(any("line 4" in w for w in rep["warnings"]), rep["warnings"])
            run(MOVES_LOG, root, "add", "--kind", "k", "--move", "another fine move #fine")
            self.assertTrue((root / "ORIGINALITY.md").read_bytes().startswith(b"\xef\xbb\xbf"))   # BOM kept

    def test_remove_match_guards_shifted_lines_and_messages(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## Defaults\n- k · first default text #a\n- k · second default text #b\n## Moves\n")
            before = (root / "ORIGINALITY.md").read_bytes()
            code, out = run_rc(MOVES_LOG, root, "remove", "--line", "2", "--match", "second default")
            self.assertEqual(code, 2, out)
            self.assertEqual((root / "ORIGINALITY.md").read_bytes(), before)
            self.assertIn("removed line 3", run(MOVES_LOG, root, "remove", "--line", "3", "--match", "SECOND default"))
            out = run(MOVES_LOG, root, "add", "--kind", "k", "--move", "a fresh idea entirely #fresh")
            self.assertNotIn("resembles", out)
            self.assertIn("new tags", out)
            self.assertEqual(run_rc(MOVES_LOG, Path(d) / "log.txt", "init")[0], 2)
            code, out = run_rc(MOVES_LOG, Path(d) / "my game (v2)", "check", "--move", "x y z")
            self.assertEqual(code, 2)

    def test_korean_particles_in_words_and_tags(self):
        cfg = {"originality": {"defaults_headings": ["기본값"], "moves_headings": ["수"]}}
        with tempfile.TemporaryDirectory() as d:
            root = self.write_log(d, "## 기본값\n- 장애물 · 얼음에 갇힌 블록을 깬다 #얼음블록\n- 평가 · 별 세 개 평가 #별점\n"
                                     "- 이야기 · 동료의 배신 #배신\n## 수\n", cfg)
            self.assertEqual(self.check(root, "블록이 얼음에 갇혀")[0], 1)                  # particles stripped
            self.assertEqual(self.check(root, "별 세 개로 평가한다")[0], 1)
            self.assertEqual(self.check(root, "스승이 적이었다 #배신을 ")[0], 1)                  # tag with particle
            self.assertEqual(self.check(root, "color 블록 3-match 퍼즐")[0], 0)                   # one shared word only
            self.assertEqual(self.check(root, "빨래가 칸 두 개를 차지한다 #빨래")[0], 0)


def write_png(path, rows, ctype=6, depth=8, plte=None, trns=None):
    """Tiny PNG encoder for the tests: rows of pixels (tuples of samples, or an int for one-sample types),
    cycling filter types 0-4 by row so the decoder's unfiltering is covered."""
    import struct
    import zlib
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    bpp = max(1, ch * depth // 8)
    raw, prev = bytearray(), None
    for y, row in enumerate(rows):
        samples = [s for px in row for s in (px if isinstance(px, tuple) else (px,))]
        line = bytearray()
        if depth >= 8:
            for s in samples:
                line += s.to_bytes(depth // 8, "big")
        else:
            acc, n = 0, 0
            for s in samples:
                acc, n = (acc << depth) | s, n + depth
                if n == 8:
                    line.append(acc)
                    acc, n = 0, 0
            if n:
                line.append(acc << (8 - n))
        prev = prev or bytearray(len(line))
        ft, out = y % 5, bytearray()
        for x in range(len(line)):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            pred = [0, a, b, (a + b) >> 1, 0][ft]
            if ft == 4:
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                pred = a if pa <= pb and pa <= pc else b if pb <= pc else c
            out.append((line[x] - pred) & 255)
        raw += bytes([ft]) + out
        prev = line

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    w, h = len(rows[0]), len(rows)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, ctype, 0, 0, 0))
    if plte:
        data += chunk(b"PLTE", bytes(v for col in plte for v in col))
    if trns:
        data += chunk(b"tRNS", trns)
    data += chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")
    Path(path).write_bytes(data)


class ShaderAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rc, out = run_rc(SHADER_AUDIT, SHADER_FIXTURE, "--json")
        cls.res = json.loads(out)

    @staticmethod
    def codes_of(res, key="problems", path=None):
        return [(i["code"], i["line"]) for i in res[key] if path is None or i["path"] == path]

    def tmp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        return d

    def copy(self):
        g = self.tmp() / "g"
        shutil.copytree(SHADER_FIXTURE, g)
        return g

    def test_problems_and_notes_in_bad_shader(self):
        self.assertEqual(self.rc, 1)
        self.assertEqual(self.res["tool"], "shader_audit")
        bad = "shaders/bad.gdshader"
        self.assertEqual(self.codes_of(self.res, path=bad),
                         [("lut-filter", 3), ("linear-filter", 4), ("color-equality", 8), ("off-palette", 11)])
        self.assertEqual(self.codes_of(self.res, "notes", bad),
                         [("no-filter-hint", 5), ("key-color", 10), ("blend", 12)])

    def test_good_shader_comments_and_excluded_folders_are_clean(self):
        good = "shaders/good.gdshader"
        self.assertEqual(self.codes_of(self.res, path=good) + self.codes_of(self.res, "notes", good), [])
        self.assertEqual(self.res["shaders"], ["shaders/bad.gdshader", "shaders/good.gdshader"])  # addons skipped
        lines = [ln for _, ln in self.codes_of(self.res, path="shaders/bad.gdshader")]
        self.assertNotIn(1, lines)                                             # line comment
        self.assertNotIn(9, lines)                                             # block comment

    def test_filter_default_problem_then_note_then_clean(self):
        self.assertIn(("filter-default", 0), self.codes_of(self.res))
        g = self.copy()
        (g / "view.gd").write_bytes(b"func _ready():\n\ttexture_filter = CanvasItem.TEXTURE_FILTER_NEAREST\n")
        res = json.loads(run_rc(SHADER_AUDIT, g, "--json")[1])
        self.assertNotIn("filter-default", [i["code"] for i in res["problems"]])
        note = [i for i in res["notes"] if i["code"] == "filter-default"][0]
        self.assertIn("view.gd:2", note["message"])
        with open(g / "project.godot", "a", encoding="utf-8", newline="\n") as f:
            f.write("textures/canvas_textures/default_texture_filter=0\n")
        res = json.loads(run_rc(SHADER_AUDIT, g, "--json")[1])
        self.assertNotIn("filter-default", [i["code"] for i in res["problems"] + res["notes"]])

    def test_smooth_style_without_palette_checks_lookups_and_equality_only(self):
        g = self.copy()
        (g / "docs/design/gd.config.json").write_bytes(b'{"shaders": {"style": "smooth"}}')
        res = json.loads(run_rc(SHADER_AUDIT, g, "--json")[1])
        self.assertEqual(sorted({i["code"] for i in res["problems"]}), ["color-equality", "lut-filter"])
        self.assertEqual(res["notes"], [])
        self.assertIsNone(res["palette_colors"])

    def test_strict_fails_on_notes_only(self):
        g = self.copy()
        (g / "shaders/bad.gdshader").unlink()
        with open(g / "project.godot", "a", encoding="utf-8", newline="\n") as f:
            f.write("textures/canvas_textures/default_texture_filter=0\n")
        (g / "shaders/note.gdshader").write_bytes(b"shader_type canvas_item;\nuniform sampler2D noise;\n")
        self.assertEqual(run_rc(SHADER_AUDIT, g)[0], 0)
        self.assertEqual(run_rc(SHADER_AUDIT, g, "--strict")[0], 1)

    def test_images_against_palette_and_png_decoder(self):
        d = self.tmp()
        ok = [[(0, 0, 0, 255), (255, 255, 255, 255), (9, 9, 9, 0)],
              [(255, 0, 0, 255), (51, 102, 153, 255), (0, 0, 0, 255)]] * 3
        write_png(d / "ok.png", ok)                                            # RGBA 8 bit
        opaque = [[px if px[3] else (0, 0, 0, 255) for px in r] for r in ok]
        write_png(d / "ok16.png", [[tuple(v * 257 for v in px[:3]) for px in r] for r in opaque], ctype=2, depth=16)
        write_png(d / "okp.png", [[0, 1, 2, 3]] * 5, ctype=3, depth=2,
                  plte=[(0, 0, 0), (255, 255, 255), (255, 0, 0), (51, 102, 153)])
        write_png(d / "okg.png", [[0, 1, 1, 0, 1, 0, 0, 1, 1]] * 5, ctype=0, depth=1)
        write_png(d / "bad.png", [[(128, 128, 128, 255), (128, 128, 128, 255), (255, 255, 255, 120)],
                                  [(0, 0, 0, 255)] * 3])
        rc, out = run_rc(SHADER_AUDIT, SHADER_FIXTURE, "--images", d, "--json")
        res = json.loads(out)
        imgs = {Path(i["path"]).name: i for i in res["images"]}
        for name in ("ok.png", "ok16.png", "okp.png", "okg.png"):
            self.assertEqual(imgs[name]["off_palette"], 0, name)
        self.assertEqual(imgs["ok.png"]["pixels"], 15)                         # transparent pixels skipped
        self.assertEqual(imgs["okg.png"]["size"], [9, 5])
        self.assertEqual((imgs["bad.png"]["off_palette"], imgs["bad.png"]["off_colors"],
                          imgs["bad.png"]["partial_alpha"]), (2, 1, 1))
        self.assertTrue(any(i["code"] == "off-palette-pixels" and "#808080" in i["message"] for i in res["problems"]))
        self.assertTrue(any(i["code"] == "partial-alpha" for i in res["notes"]))

    def test_palette_from_png_json_gpl(self):
        d = self.tmp()
        write_png(d / "lut.png", [[(0, 0, 0), (255, 255, 255)], [(255, 0, 0), (51, 102, 153)]], ctype=2)
        (d / "p.json").write_bytes(b'{"colors": ["#000000", "#ffffff", [255, 0, 0], "336699"]}')
        (d / "p.gpl").write_bytes(b"GIMP Palette\nName: t\n#\n  0   0   0 black\n255 255 255\n255 0 0\n 51 102 153\n")
        for pal in ("lut.png", "p.json", "p.gpl"):
            res = json.loads(run_rc(SHADER_AUDIT, SHADER_FIXTURE, "--palette", d / pal, "--json")[1])
            self.assertEqual(res["palette_colors"], 4, pal)
            self.assertIn(("off-palette", 11), self.codes_of(res), pal)

    def test_bad_input_exits_2(self):
        d = self.tmp()
        self.assertEqual(run_rc(SHADER_AUDIT, d / "missing")[0], 2)
        self.assertEqual(run_rc(SHADER_AUDIT, d)[0], 2)                         # no shaders, not Godot
        g = self.copy()
        (g / "docs/design/gd.config.json").write_bytes(b'{"shaders": {"style": "pixel", "colour": 1}}')
        rc, out = run_rc(SHADER_AUDIT, g, "--json")
        self.assertEqual(rc, 2)
        self.assertIn("unknown key", json.loads(out)["error"])
        (g / "docs/design/gd.config.json").write_bytes(b'{"shaders": {"style": "smooth"}}')
        self.assertEqual(run_rc(SHADER_AUDIT, g, "--images", g)[0], 2)          # images need a palette
        (g / "not.png").write_bytes(b"hello")
        self.assertEqual(run_rc(SHADER_AUDIT, g, "--palette", g / "palette.hex", "--images", g / "not.png")[0], 2)


class ShaderAuditEnginesTest(unittest.TestCase):
    UNITY = REPO / "tests" / "fixtures" / "shaders" / "unity_game"
    WEB = REPO / "tests" / "fixtures" / "shaders" / "web_game"

    def audit(self, target, *extra):
        rc, out = run_rc(SHADER_AUDIT, target, "--json", *extra)
        res = json.loads(out)
        return rc, res, [(i["code"], i["path"], i["line"]) for i in res["problems"]], \
            [(i["code"], i["path"], i["line"]) for i in res["notes"]]

    def copy(self, src):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        shutil.copytree(src, d / "g")
        return d / "g"

    def test_unity_texture_import_settings(self):
        rc, _, probs, notes = self.audit(self.UNITY)
        self.assertEqual(rc, 1)
        hero = "Assets/Sprites/hero.png.meta"
        self.assertEqual(probs, [("unity-filter", hero, 12)])                  # tile clean, Library skipped,
        self.assertEqual(notes, [("mipmaps", hero, 8), ("compression", hero, 16)])  # non-texture metas ignored

    def test_unity_smooth_style_only_flags_lookup_textures(self):
        g = self.copy(self.UNITY)
        (g / "docs/design/gd.config.json").write_bytes(b'{"shaders": {"style": "smooth"}}')
        rc, _, probs, notes = self.audit(g)
        self.assertEqual((rc, probs, notes), (0, [], []))
        meta = (g / "Assets/Sprites/hero.png.meta").read_bytes()
        (g / "Assets/Sprites/lut_night.png.meta").write_bytes(meta)
        rc, _, probs, _ = self.audit(g)
        self.assertEqual(probs, [("unity-filter", "Assets/Sprites/lut_night.png.meta", 12)])

    def test_web_filter_and_canvas_smoothing(self):
        rc, _, probs, notes = self.audit(self.WEB)
        self.assertEqual(rc, 1)
        self.assertEqual(probs, [("linear-filter", "render.js", 2)])         # commented call in main.js ignored
        self.assertEqual(notes, [("canvas-smoothing", "main.js", 2), ("canvas-smoothing", "index.html", 3)])
        g = self.copy(self.WEB)
        (g / "render.js").write_bytes((g / "render.js").read_bytes().replace(b"gl.LINEAR", b"gl.NEAREST"))
        (g / "main.js").write_bytes((g / "main.js").read_bytes() + b"ctx.imageSmoothingEnabled = false;\n")
        (g / "style.css").write_bytes(b"canvas { image-rendering: pixelated; }\n")
        rc, _, probs, notes = self.audit(g, "--strict")
        self.assertEqual((rc, probs, notes), (0, [], []))

    def test_web_smooth_style_is_not_checked(self):
        g = self.copy(self.WEB)
        (g / "docs/design/gd.config.json").write_bytes(b'{"shaders": {"style": "smooth"}}')
        rc, _, probs, notes = self.audit(g, "--strict")
        self.assertEqual((rc, probs, notes), (0, [], []))                    # web code alone is a valid target


PIXEL_CHECK = REPO / "skills" / "gd-pixel-art" / "scripts" / "pixel_check.py"
COMPARE_SHEET = REPO / "skills" / "gd-pixel-art" / "scripts" / "compare_sheet.py"
INK = (20, 18, 24, 255)
CLEAR = (0, 0, 0, 0)


def px_sprite(w, h, seed, ncol=14, bg=None):
    """Deterministic pixel-art-like sprite at 1:1: flat-shaded ellipses, a few single highlights, ink outline."""
    import random
    rnd = random.Random(seed)
    pal = [(rnd.randrange(30, 230), rnd.randrange(30, 230), rnd.randrange(30, 230), 255) for _ in range(ncol)]
    rows = [[bg or CLEAR] * w for _ in range(h)]
    for _ in range(9):
        cx, cy = rnd.uniform(w * .25, w * .75), rnd.uniform(h * .2, h * .85)
        rx, ry = rnd.uniform(3, w * .25), rnd.uniform(3, h * .25)
        c = rnd.randrange(ncol - 2)
        for y in range(h):
            for x in range(w):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1:
                    rows[y][x] = pal[c + (1 if (x - cx) + (y - cy) > rx * 0.3 else 0)]
    for _ in range(w * h // 60):
        x, y = rnd.randrange(w), rnd.randrange(h)
        if rows[y][x][3]:
            rows[y][x] = pal[-1]
    out = [r[:] for r in rows]
    for y in range(h):
        for x in range(w):
            if not rows[y][x][3] and any(0 <= x + dx < w and 0 <= y + dy < h and rows[y + dy][x + dx][3]
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = INK
    return out


def px_scale(rows, r):
    """Nearest-neighbour resize by any factor (whole or not)."""
    h, w = len(rows), len(rows[0])
    return [[rows[min(h - 1, int(y / r))][min(w - 1, int(x / r))] for x in range(int(w * r))]
            for y in range(int(h * r))]


def px_ai_like(rows, r, seed):
    """Soft, uneven 'pixels' like an AI image: non-integer upscale, 3x3 box blur, small noise."""
    import random
    rnd = random.Random(seed)
    up = px_scale(rows, r)
    h, w = len(up), len(up[0])
    out = []
    for y in range(h):
        row = []
        for x in range(w):
            acc, n = [0, 0, 0, 0], 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if 0 <= x + dx < w and 0 <= y + dy < h:
                        p = up[y + dy][x + dx]
                        n += 1
                        for i in range(4):
                            acc[i] += p[i]
            row.append(tuple(min(255, max(0, v // n + (rnd.randint(-6, 6) if i < 3 else 0)))
                             for i, v in enumerate(acc)))
        out.append(row)
    return out


def px_colors(rows):
    return len({p[:3] for r in rows for p in r if p[3]})


class PixelCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.dir = Path(cls.tmp.name)
        cls.sprite = px_sprite(48, 48, 1)
        write_png(d / "clean.png", cls.sprite)
        write_png(d / "x3.png", px_scale(cls.sprite, 3))
        write_png(d / "x2_5.png", px_scale(cls.sprite, 2.5))
        write_png(d / "x1_5.png", px_scale(cls.sprite, 1.5))
        write_png(d / "ai.png", px_ai_like(px_sprite(64, 64, 2, bg=(200, 190, 170, 255)), 6.7, 2))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, *args):
        code, out = run_rc(PIXEL_CHECK, *args, "--json")
        return code, json.loads(out)

    def codes(self, report, kind="problems"):
        return [i["code"] for img in report["images"] for i in img[kind]]

    def test_clean_art_at_1x_and_whole_scale(self):
        code, rep = self.check(self.dir / "clean.png")
        self.assertEqual(code, 0, rep)
        self.assertEqual(rep["tool"], "pixel_check")
        self.assertEqual(rep["images"][0]["grid"]["scale"], 1)
        code, rep = self.check(self.dir / "x3.png")
        self.assertEqual(code, 0, rep)
        img = rep["images"][0]
        self.assertEqual(img["grid"]["scale"], 3)
        self.assertEqual(img["grid"]["bad_cells_pct"], 0.0)
        self.assertEqual(img["art_size"], [48, 48])
        self.assertEqual(img["colors"], px_colors(self.sprite))

    def test_non_integer_resizes_are_caught(self):
        for name in ("x2_5.png", "x1_5.png"):
            code, rep = self.check(self.dir / name)
            self.assertEqual(code, 1, name)
            self.assertIn("non-uniform-grid", self.codes(rep), name)

    def test_unfixed_ai_image(self):
        code, rep = self.check(self.dir / "ai.png")
        self.assertEqual(code, 1)
        self.assertIn("non-uniform-grid", self.codes(rep))
        self.assertIn("too-many-colors", self.codes(rep, "notes"))     # no cap set, thousands of colours

    def test_expected_scale_mismatch(self):
        code, rep = self.check(self.dir / "x3.png", "--scale", "2")
        self.assertEqual(code, 1)
        self.assertIn("non-uniform-grid", self.codes(rep))
        self.assertEqual(self.check(self.dir / "x3.png", "--scale", "3")[0], 0)

    def test_smeared_cells_in_a_whole_grid(self):
        rows = [r[:] for r in px_scale(self.sprite, 3)]
        for y in range(0, len(rows), 3):                        # one odd pixel in many 3x3 cells
            for x in range(0, len(rows[0]), 9):
                if rows[y][x][3]:
                    rows[y][x] = (rows[y][x][0] ^ 0x60, rows[y][x][1], rows[y][x][2], 255)
        with tempfile.TemporaryDirectory() as d:
            write_png(Path(d) / "smeared.png", rows)
            code, rep = self.check(Path(d) / "smeared.png", "--scale", "3")
            self.assertEqual(code, 1)
            self.assertIn("non-uniform-grid", self.codes(rep))
            self.assertGreater(rep["images"][0]["grid"]["bad_cells_pct"], 2.0)

    def test_partial_alpha_and_rule_that_allows_it(self):
        rows = [r[:] for r in self.sprite]
        rows[0][0] = (10, 10, 10, 128)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "art" / "shadows").mkdir(parents=True)
            write_png(root / "art" / "shadows" / "soft.png", rows)
            code, rep = self.check(root / "art")
            self.assertEqual(code, 1)
            self.assertEqual(self.codes(rep), ["partial-alpha"])
            (root / "docs" / "design").mkdir(parents=True)
            (root / "docs" / "design" / "gd.config.json").write_text(json.dumps(
                {"pixel_art": {"rules": [{"match": "*shadows/*", "allow_partial_alpha": True}]}}), encoding="utf-8")
            code, rep = self.check(root / "art")
            self.assertEqual(code, 0, rep)
            self.assertTrue(rep["config"].endswith("gd.config.json"))

    def test_colour_cap_per_image_and_per_tile(self):
        code, rep = self.check(self.dir / "clean.png", "--max-colors", "5")
        self.assertEqual(code, 1)
        self.assertIn("too-many-colors", self.codes(rep))
        flat = [[(40, 90, 40, 255)] * 16 for _ in range(16)]
        busy = [[(10 * x, 7 * y, 100, 255) for x in range(16)] for y in range(16)]
        sheet = [flat[y] + busy[y] for y in range(16)]          # tile 0 has 1 colour, tile 1 has 256
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "tiles.png", sheet)
            (root / "gd.config.json").write_text(json.dumps(
                {"pixel_art": {"scale": 1, "rules": [{"match": "tiles*", "max_colors": 12, "tile": 16}]}}),
                encoding="utf-8")
            code, rep = self.check(root / "tiles.png")
            self.assertEqual(code, 1)
            self.assertIn("too-many-colors", self.codes(rep))
            self.assertEqual(rep["images"][0]["tiles_over_cap"], 1)

    def test_orphans_note_fails_only_with_strict(self):
        import random
        rnd = random.Random(5)
        base = [(70 + 9 * i, 120 + 5 * i, 60, 255) for i in range(8)]               # 8 shades at random
        speckled = [[rnd.choice(base) for _ in range(40)] for _ in range(40)]
        with tempfile.TemporaryDirectory() as d:
            write_png(Path(d) / "speckled.png", speckled)
            code, rep = self.check(Path(d) / "speckled.png", "--scale", "1")
            self.assertEqual(code, 0, rep)
            self.assertIn("orphans", self.codes(rep, "notes"))
            self.assertEqual(run_rc(PIXEL_CHECK, Path(d) / "speckled.png", "--scale", "1", "--strict")[0], 1)

    def test_folder_scan_and_text_output(self):
        code, out = run_rc(PIXEL_CHECK, self.dir)
        self.assertEqual(code, 1)
        self.assertIn("[non-uniform-grid]", out)
        self.assertIn("fix:", out)
        self.assertRegex(out, r"\d+ problems · \d+ notes")

    def test_exit_2_cases(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(run_rc(PIXEL_CHECK, root / "missing.png")[0], 2)
            self.assertEqual(run_rc(PIXEL_CHECK, root)[0], 2)                         # no PNG in the folder
            (root / "fake.png").write_bytes(b"not a png")
            code, out = run_rc(PIXEL_CHECK, root / "fake.png", "--json")
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(out)["tool"], "pixel_check")
            (root / "fake.png").unlink()
            write_png(root / "ok.png", self.sprite)
            (root / "gd.config.json").write_text(json.dumps({"pixel_art": {"max_colour": 5}}), encoding="utf-8")
            self.assertEqual(run_rc(PIXEL_CHECK, root / "ok.png")[0], 2)                # unknown key

    def test_misplaced_config_key_is_named_not_ignored(self):
        # A key valid only at the top level, written inside a rule, must stop the run, not vanish.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "ok.png", self.sprite)
            for rule, key in (({"match": "*", "exclude": ["*raw/*"]}, "pixel_art.rules[0].exclude"),
                              ({"match": "*", "rules": []}, "pixel_art.rules[0].rules"),
                              ({"match": "*", "params": {"max_colors": 4}}, "pixel_art.rules[0].params")):
                (root / "gd.config.json").write_text(json.dumps({"pixel_art": {"rules": [rule]}}), encoding="utf-8")
                code, out = run_rc(PIXEL_CHECK, root / "ok.png", "--json")
                self.assertEqual(code, 2, rule)
                self.assertIn(f"unknown key {key}", json.loads(out)["error"], rule)
            (root / "gd.config.json").write_text(json.dumps({"pixel_art": {
                "_note": "kept", "rules": [{"match": "*", "max_colors": 50, "_why": "kept"}]}}), encoding="utf-8")
            self.assertEqual(run_rc(PIXEL_CHECK, root / "ok.png")[0], 0)                # valid config unchanged

    def test_several_targets_give_one_merged_report(self):
        code, rep = self.check(self.dir / "clean.png", self.dir / "x3.png", self.dir / "clean.png")
        self.assertEqual(code, 0, rep)
        self.assertEqual(sorted(i["path"] for i in rep["images"]), ["clean.png", "x3.png"])   # named twice, once
        code, rep = self.check(self.dir / "clean.png", self.dir)                           # file plus its folder
        self.assertEqual(code, 1)
        self.assertEqual(len(rep["images"]), 5)
        self.assertEqual(run_rc(PIXEL_CHECK, self.dir / "clean.png", self.dir / "missing.png")[0], 2)
        code, out = run_rc(PIXEL_CHECK, self.dir / "clean.png", self.dir / "x2_5.png")
        self.assertEqual(code, 1)
        self.assertIn("pixel_check · 2 images", out)
        self.assertIn("x2_5.png [non-uniform-grid]", out)

    def test_ignore_boxes_skip_ui_text_in_a_capture(self):
        cap = px_scale(px_sprite(48, 48, 1, bg=(90, 120, 70, 255)), 3)      # a capture at x3, no transparency
        for y in range(9, 33):                                             # "UI text" drawn at screen resolution
            for x in range(9, 69):
                cap[y][x] = (250, 250, 250, 255) if (x * 7 + y * 3) % 5 < 2 else (10, 10, 10, 255)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "captures").mkdir()
            write_png(root / "captures" / "shot.png", cap)
            shot = root / "captures" / "shot.png"
            code, rep = self.check(shot, "--scale", "3")
            self.assertEqual(code, 1)
            self.assertIn("non-uniform-grid", self.codes(rep))
            code, rep = self.check(shot, "--scale", "3", "--ignore-box", "6,6,71,35")
            self.assertEqual(code, 0, rep)
            self.assertEqual(rep["images"][0]["ignored_pixels"], 66 * 30)
            self.assertEqual(rep["images"][0]["grid"]["bad_cells_pct"], 0.0)
            code, rep = self.check(shot, "--ignore-box", "6,6,71,35")                # the grid is found again
            self.assertEqual((code, rep["images"][0]["grid"]["scale"]), (0, 3))
            (root / "gd.config.json").write_text(json.dumps({"pixel_art": {"rules": [
                {"match": "*captures/*", "scale": 3, "ignore_boxes": [[6, 6, 71, 35], [500, 500, 600, 600]]}]}}),
                encoding="utf-8")
            code, rep = self.check(shot)                                          # a box off the image is fine
            self.assertEqual(code, 0, rep)
            self.assertEqual(rep["images"][0]["rule"], "*captures/*")
            for bad in ("1,2,3", "5,5,4,9", "a,b,c,d", "-1,0,3,3"):
                self.assertEqual(run_rc(PIXEL_CHECK, shot, f"--ignore-box={bad}")[0], 2, bad)
            (root / "gd.config.json").write_text(json.dumps({"pixel_art": {"ignore_boxes": [[1, 2, 3]]}}),
                                                 encoding="utf-8")
            self.assertEqual(run_rc(PIXEL_CHECK, shot)[0], 2)

    def test_match_as_applies_family_rules_to_scratch_variants(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs" / "design").mkdir(parents=True)
            (root / "docs" / "design" / "gd.config.json").write_text(json.dumps(
                {"pixel_art": {"rules": [{"match": "*portraits/*", "max_colors": 5}]}}), encoding="utf-8")
            (root / "scratch").mkdir()
            write_png(root / "scratch" / "face_b.png", self.sprite)               # 14 colours, cap 5 for portraits
            var = root / "scratch" / "face_b.png"
            code, rep = self.check(var)
            self.assertEqual(code, 0, rep)                                        # silently the defaults
            self.assertIsNone(rep["images"][0]["rule"])
            code, out = run_rc(PIXEL_CHECK, var)
            self.assertIn("rule none (defaults)", out)
            for as_path in ("art/portraits/", "art/portraits/face.png", "art\\portraits\\"):
                code, rep = self.check(var, "--match-as", as_path)
                self.assertEqual(code, 1, as_path)
                self.assertEqual(self.codes(rep), ["too-many-colors"])
                self.assertEqual(rep["images"][0]["rule"], "*portraits/*")
                self.assertEqual(rep["images"][0]["path"], "scratch/face_b.png")   # still named where it is
            code, out = run_rc(PIXEL_CHECK, var, "--match-as", "art/portraits/")
            self.assertIn("rule *portraits/*", out)
            self.assertNotIn("hint:", out)

    def test_unmatched_hint_and_match_as_without_a_config(self):
        with tempfile.TemporaryDirectory() as d:
            game, scratch = Path(d) / "game", Path(d) / "scratch"     # a scratch folder outside the game tree
            (game / "docs" / "design").mkdir(parents=True)
            (game / "art" / "portraits").mkdir(parents=True)
            cfg = game / "docs" / "design" / "gd.config.json"
            cfg.write_text(json.dumps({"pixel_art": {"rules": [{"match": "*portraits/*", "max_colors": 5}]}}),
                           encoding="utf-8")
            scratch.mkdir()
            write_png(game / "art" / "portraits" / "face.png", self.sprite)
            write_png(game / "art" / "hut.png", self.sprite)
            write_png(scratch / "face_b.png", self.sprite)
            code, rep = self.check(game / "art")
            self.assertEqual((code, rep["unmatched"]), (1, 1))                 # hut.png matched no rule
            code, out = run_rc(PIXEL_CHECK, game / "art")
            self.assertIn("hint: 1 of 2 images matched no rule", out)
            self.assertIn("--match-as", out)
            code, rep = self.check(scratch / "face_b.png")                     # no config found: no rules, no hint
            self.assertEqual((code, rep["config"], rep["unmatched"]), (0, None, 0))
            code, out = run_rc(PIXEL_CHECK, scratch / "face_b.png", "--match-as", "art/portraits/", "--json")
            self.assertEqual(code, 2)                                          # not silently the defaults
            self.assertIn("--config", json.loads(out)["error"])
            code, rep = self.check(scratch / "face_b.png", "--match-as", "art/portraits/", "--config", cfg)
            self.assertEqual(code, 1)
            self.assertEqual(self.codes(rep), ["too-many-colors"])
            self.assertEqual((rep["images"][0]["rule"], rep["unmatched"]), ("*portraits/*", 0))
            for typo in ("art/portrait/", "art/units/face.png"):                # matches no rule: not the defaults
                code, rep = self.check(scratch / "face_b.png", "--match-as", typo, "--config", cfg)
                self.assertEqual(code, 2, typo)
                self.assertIn("matches no rule", rep["error"])
                self.assertIn("*portraits/*", rep["error"])
            cfg.write_text(json.dumps({"pixel_art": {"max_colors": 5}}), encoding="utf-8")   # a config with no rules
            code, rep = self.check(scratch / "face_b.png", "--match-as", "art/portraits/", "--config", cfg)
            self.assertEqual(code, 2)
            self.assertIn("rule patterns: none", rep["error"])

    def test_exclude_applies_to_files_named_on_the_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs" / "design").mkdir(parents=True)
            (root / "docs" / "design" / "gd.config.json").write_text(json.dumps(
                {"pixel_art": {"max_colors": 20, "exclude": ["*lut*.png"]}}), encoding="utf-8")
            (root / "art").mkdir()
            lut = [[((x * 16) % 256, (y * 16) % 256, (x * y) % 256, 255) for x in range(16)] for y in range(16)]
            write_png(root / "art" / "day_lut.png", lut)                          # 256 colours: not a sprite
            write_png(root / "art" / "hero.png", self.sprite)
            for args in ([root / "art"], [root / "art" / "day_lut.png", root / "art" / "hero.png"]):
                code, rep = self.check(*args)                                     # folder walk and a file list
                self.assertEqual(code, 0, rep)
                self.assertEqual(([i["path"] for i in rep["images"]], rep["excluded"]), (["art/hero.png"], 1))
            code, out = run_rc(PIXEL_CHECK, root / "art" / "day_lut.png", root / "art" / "hero.png")
            self.assertIn("excluded by the config: 1 images", out)
            code, rep = self.check(root / "art" / "day_lut.png")                  # nothing left to check
            self.assertEqual(code, 2)
            self.assertIn("exclude", rep["error"])

    def test_nothing_to_measure_is_a_problem_not_a_pass(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "empty.png", [[(0, 0, 0, 0)] * 16 for _ in range(16)])
            write_png(root / "face.png", self.sprite)
            code, rep = self.check(root / "empty.png")
            self.assertEqual((code, self.codes(rep)), (1, ["not-measured"]))
            code, rep = self.check(root / "face.png", "--ignore-box", "0,0,47,47")      # the box covers the art
            self.assertEqual((code, self.codes(rep)), (1, ["not-measured"]))
            self.assertIn("ignore boxes", rep["images"][0]["problems"][0]["message"])
            code, rep = self.check(root / "face.png", "--ignore-box", "0,0,9,9")        # part of it: still measured
            self.assertEqual(code, 0, rep)

    def test_colour_cap_per_frame_of_a_strip(self):
        def frame(seed):                                          # 8 colours per frame, different in each frame
            cols = [((seed * 40 + i * 25) % 256, (seed * 90 + i * 11) % 256, 60 + i * 20, 255) for i in range(8)]
            return [[cols[(x // 2 + y // 4) % 8] for x in range(16)] for y in range(16)]
        frames = [frame(s) for s in range(4)]
        strip = [sum((f[y] for f in frames), []) for y in range(16)]   # 64x16, 4 frames of 16, 32 colours in all
        busy = [r[:] for r in strip]
        for x in range(16, 32):                                   # frame 2 gets 16 extra colours
            busy[0][x] = (x * 7, 200, 13, 255)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "effects").mkdir()
            write_png(root / "effects" / "fire.png", strip)
            write_png(root / "effects" / "busy.png", busy)
            fire = root / "effects" / "fire.png"
            code, rep = self.check(fire, "--max-colors", "12", "--scale", "1")
            self.assertEqual(code, 1)                             # whole strip: 32 colours over a cap of 12
            self.assertIn("too-many-colors", self.codes(rep))
            code, rep = self.check(fire, "--max-colors", "12", "--scale", "1", "--frame-width", "16")
            self.assertEqual(code, 0, rep)
            img = rep["images"][0]
            self.assertEqual((img["frames"], img["max_frame_colors"], img["frames_over_cap"]), (4, 8, 0))

            def config(rule):
                (root / "gd.config.json").write_text(json.dumps(
                    {"pixel_art": {"scale": 1, "rules": [dict({"match": "*effects/*", "max_colors": 12}, **rule)]}}),
                    encoding="utf-8")
            config({"frames": 4})
            code, rep = self.check(root / "effects")
            self.assertEqual(code, 1)
            by = {i["path"]: i for i in rep["images"]}
            self.assertEqual(by["effects/fire.png"]["problems"], [])
            self.assertEqual([p["code"] for p in by["effects/busy.png"]["problems"]], ["too-many-colors"])
            self.assertIn("frame 2", by["effects/busy.png"]["problems"][0]["message"])
            code, out = run_rc(PIXEL_CHECK, fire)
            self.assertIn("4 frames, at most 8 each", out)
            config({"frames": 3})                                 # 64 is not 3 frames
            code, rep = self.check(fire)
            self.assertEqual((code, self.codes(rep)), (1, ["frame-size"]))
            config({"frame_width": 24})
            code, rep = self.check(fire)
            self.assertEqual((code, self.codes(rep)), (1, ["frame-size"]))
            config({"frame_width": 16, "tile": 16})               # two scopes for one image
            self.assertEqual(self.check(fire)[0], 2)
            config({"tile": 16})                                  # --frame-width replaces the rule's scope
            code, rep = self.check(fire, "--frame-width", "32")
            self.assertEqual((code, rep["images"][0]["frames"], self.codes(rep)), (1, 2, ["too-many-colors"]))
            config({"frames": 0})
            self.assertEqual(self.check(fire)[0], 2)

    def test_background_colour_inside_the_figure(self):
        ground, body = (60, 80, 50, 255), (180, 150, 120, 255)

        def figure(around):                                       # 20x20: a body with an ink outline
            rows = [[around] * 20 for _ in range(20)]
            for y in range(3, 17):
                for x in range(3, 17):
                    edge = x in (3, 16) or y in (3, 16)
                    rows[y][x] = INK if edge else body
            for y, x in ((8, 9), (8, 10), (9, 9), (9, 10)):       # a shade step that equals the ground
                rows[y][x] = ground
            return rows
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "sprite.png", figure(CLEAR))
            write_png(root / "portrait.png", figure(ground))         # the ground painted around the figure
            write_png(root / "sprite_x3.png", px_scale(figure(CLEAR), 3))
            sprite = root / "sprite.png"
            code, rep = self.check(sprite, "--scale", "1")
            self.assertEqual((code, self.codes(rep, "notes"), rep["images"][0]["background_inside"]), (0, [], 0))
            for name, scale, box in (("sprite.png", "1", [9, 8, 10, 9]), ("portrait.png", "1", [9, 8, 10, 9]),
                                     ("sprite_x3.png", "3", [27, 24, 32, 29])):
                code, rep = self.check(root / name, "--scale", scale, "--background-color", "#3c5032")
                img = rep["images"][0]
                self.assertEqual(code, 0, name)                       # a note, not a problem
                self.assertEqual(self.codes(rep, "notes"), ["background-inside"], name)
                self.assertEqual(img["background_inside"], 4, name)  # the painted ground is not counted
                self.assertEqual(img["background_inside_box"], box, name)
                self.assertIn("#3c5032", img["notes"][0]["message"])
            self.assertEqual(run_rc(PIXEL_CHECK, sprite, "--scale", "1", "--background-color", "3c5032",
                                    "--strict")[0], 1)
            code, out = run_rc(PIXEL_CHECK, sprite, "--scale", "1", "--background-color", "3c5032")
            self.assertIn("[background-inside]", out)
            self.assertEqual(run_rc(PIXEL_CHECK, sprite, "--background-color", "green")[0], 2)
            (root / "gd.config.json").write_text(json.dumps({"pixel_art": {
                "_why": "notes for people are skipped", "scale": 1,
                "rules": [{"match": "portrait*", "background_colors": ["#3c5032"], "_why": "frame fill"}]}}),
                encoding="utf-8")
            code, rep = self.check(root)
            self.assertEqual(code, 0, rep)
            by = {i["path"]: i for i in rep["images"]}
            self.assertEqual(by["portrait.png"]["background_inside"], 4)
            self.assertEqual(by["sprite.png"]["background_inside"], 0)   # no rule gives it a background
            for bad in ({"background_colors": ["#3c50"]}, {"background_colors": "#3c5032"}, {"why": "x"}):
                (root / "gd.config.json").write_text(json.dumps({"pixel_art": {"rules": [
                    dict({"match": "portrait*"}, **bad)]}}), encoding="utf-8")
                self.assertEqual(run_rc(PIXEL_CHECK, root)[0], 2, bad)


def make_ttf(path):
    """A tiny TrueType font for the caption tests: E (a simple glyph with a curve), an accent, and two
    composites: \u00c9 (E + accent) and \u1ebe (E + accent + accent, a Vietnamese capital)."""
    import struct

    def simple(contours):
        pts = [pt for c in contours for pt in c]
        xs, ys = [pt[0] for pt in pts], [pt[1] for pt in pts]
        out = struct.pack(">hhhhh", len(contours), min(xs), min(ys), max(xs), max(ys))
        end = -1
        for c in contours:
            end += len(c)
            out += struct.pack(">H", end)
        out += struct.pack(">H", 0) + bytes(pt[2] for pt in pts)
        for axis in (0, 1):
            last = 0
            for pt in pts:
                out += struct.pack(">h", pt[axis] - last)
                last = pt[axis]
        return out

    def composite(parts):
        out = struct.pack(">hhhhh", -1, 0, 0, 600, 1000)
        for k, (g, dx, dy) in enumerate(parts):
            flags = 0x1 | 0x2 | (0x20 if k < len(parts) - 1 else 0)
            out += struct.pack(">HHhh", flags, g, dx, dy)
        return out
    e_glyph = simple([[(50, 0, 1), (550, 0, 1), (550, 120, 1), (180, 120, 1), (180, 300, 1), (450, 300, 1),
                       (450, 420, 1), (180, 420, 1), (180, 580, 1), (550, 580, 1), (550, 700, 1), (50, 700, 1)],
                      [(250, 150, 1), (400, 150, 1), (420, 220, 0), (250, 260, 1)]])
    accent = simple([[(250, 0, 1), (400, 0, 1), (400, 120, 1), (250, 120, 1)]])
    glyphs = [b"", b"", e_glyph, accent, composite([(2, 0, 0), (3, 0, 760)]),
              composite([(2, 0, 0), (3, 0, 760), (3, 180, 880)])]
    cmap_chars = {0x20: 1, 0x45: 2, 0xC9: 4, 0x1EBE: 5}
    glyf, loca = b"", []
    for g in glyphs:
        loca.append(len(glyf))
        glyf += g + b"\0" * (-len(g) % 4)
    loca.append(len(glyf))
    n = len(glyphs)
    head = struct.pack(">IIIIHHqqhhhhHHhhh", 0x10000, 0, 0, 0x5F0F3CF5, 0, 1000, 0, 0, 0, -200, 600, 1000,
                       0, 8, 2, 1, 0)
    hhea = struct.pack(">IhhhHhhhhhhhhhhhH", 0x10000, 800, -200, 0, 600, 0, 0, 600, 1, 0, 0, 0, 0, 0, 0, 0, n)
    maxp = struct.pack(">IH", 0x5000, n)
    hmtx = b"".join(struct.pack(">Hh", 600 if g else 300, 0) for g in glyphs)
    codes = sorted(cmap_chars) + [0xFFFF]
    seg = len(codes)
    sub = struct.pack(">HHHHHHH", 4, 0, 0, seg * 2, 0, 0, 0)
    sub += b"".join(struct.pack(">H", c) for c in codes) + b"\0\0"
    sub += b"".join(struct.pack(">H", c) for c in codes)
    sub += b"".join(struct.pack(">H", (cmap_chars.get(c, 1) - c) & 0xFFFF) for c in codes)
    sub += b"\0\0" * seg
    sub = sub[:2] + struct.pack(">H", len(sub)) + sub[4:]
    cmap = struct.pack(">HHHHI", 0, 1, 3, 1, 12) + sub
    tables = {"cmap": cmap, "glyf": glyf, "head": head, "hhea": hhea, "hmtx": hmtx,
              "loca": b"".join(struct.pack(">I", v) for v in loca), "maxp": maxp}
    out = struct.pack(">IHHHH", 0x10000, len(tables), 0, 0, 0)
    offset, body = 12 + 16 * len(tables), b""
    for tag in sorted(tables):
        data = tables[tag] + b"\0" * (-len(tables[tag]) % 4)
        out += struct.pack(">4sIII", tag.encode(), 0, offset + len(body), len(tables[tag]))
        body += data
    Path(path).write_bytes(out + body)


class CompareSheetTest(unittest.TestCase):
    def read(self, path):
        import importlib.util
        spec = importlib.util.spec_from_file_location("pixel_check_for_tests", PIXEL_CHECK)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.read_png(Path(path))

    def test_sheet_layout_letters_and_nearest_zoom(self):
        a = [[(200, 30, 30, 255)] * 4 for _ in range(4)]
        b = [[(30, 30, 200, 255)] * 6 for _ in range(2)]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "a.png", a)
            write_png(root / "b.png", b)
            code, out = run_rc(COMPARE_SHEET, root / "sheet.png", root / "a.png", root / "b.png",
                               "--zoom", "1,3", "--bg", "ffffff", "--json")
            self.assertEqual(code, 0, out)
            rep = json.loads(out)
            self.assertEqual(rep["tool"], "compare_sheet")
            self.assertEqual([c["label"] for c in rep["columns"]], ["A", "B"])
            w, h, rows = self.read(root / "sheet.png")
            self.assertEqual([w, h], rep["size"])
            colours = {p[:3] for r in rows for p in r}
            self.assertEqual(colours, {(255, 255, 255), (200, 30, 30), (30, 30, 200), (17, 17, 17)})
            red = [(x, y) for y in range(h) for x in range(w) if rows[y][x][:3] == (200, 30, 30)]
            self.assertEqual(len(red), 16 + 16 * 9)                                     # x1 and x3, never smoothed
            ink_rows = [y for y in range(h) if any(rows[y][x][:3] == (17, 17, 17) for x in range(w))]
            self.assertGreater(max(ink_rows), max(y for _, y in red))                    # letters under the art

    def test_dark_background_gets_light_letters_and_custom_labels(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "a.png", [[(200, 30, 30, 255)] * 3] * 3)
            write_png(root / "b.png", [[(30, 200, 30, 255)] * 3] * 3)
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "a.png", root / "b.png",
                               "--bg", "101010", "--labels", "now,b2", "--json")
            self.assertEqual(code, 0, out)
            self.assertEqual([c["label"] for c in json.loads(out)["columns"]], ["NOW", "B2"])
            _, _, rows = self.read(root / "s.png")
            self.assertIn((238, 238, 238), {p[:3] for r in rows for p in r})

    def test_near_identical_options_and_too_many(self):
        base = px_sprite(32, 32, 3)
        twin = [r[:] for r in base]
        twin[10][10] = (1, 2, 3, 255)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "a.png", base)
            write_png(root / "b.png", twin)
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "a.png", root / "b.png", "--json")
            self.assertEqual(code, 1)
            self.assertEqual([p["code"] for p in json.loads(out)["problems"]], ["near-identical"])
            self.assertTrue((root / "s.png").exists())                                 # written anyway
            others = []
            for i in range(5):
                write_png(root / f"o{i}.png", px_sprite(16, 16, 10 + i))
                others.append(root / f"o{i}.png")
            code, out = run_rc(COMPARE_SHEET, root / "s5.png", *others, "--zoom", "1", "--json")
            self.assertEqual(code, 0, out)
            self.assertEqual([n["code"] for n in json.loads(out)["notes"]], ["too-many-options"])
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s5.png", *others, "--zoom", "1", "--strict")[0], 1)

    def test_diff_row_against_the_baseline(self):
        old = px_sprite(32, 32, 4)
        new = [r[:] for r in old]
        for y in range(10, 14):                                   # a 6x4 patch changes, nothing else
            for x in range(5, 11):
                new[y][x] = (250, 240, 120, 255)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "old.png", old)
            write_png(root / "new.png", new)
            write_png(root / "same.png", old)
            write_png(root / "other.png", px_sprite(20, 20, 5))
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "old.png", root / "new.png", root / "same.png",
                               root / "other.png", "--diff", "--zoom", "1,2", "--min-diff", "0", "--json")
            self.assertEqual(code, 0, out)
            rep = json.loads(out)
            by = {x["label"]: x for x in rep["diff"]}
            self.assertEqual(by["B"]["changed"], 24)
            self.assertEqual(by["B"]["changed_pct"], round(100 * 24 / 1024, 2))
            self.assertEqual(by["B"]["bbox"], [5, 10, 10, 13])
            self.assertEqual(by["C"]["changed"], 0)
            self.assertIsNone(by["C"]["bbox"])
            self.assertIsNone(by["D"]["changed"])
            self.assertEqual([n["code"] for n in rep["notes"]], ["diff-size-mismatch"])
            _, _, rows = self.read(root / "s.png")
            magenta = sum(1 for r in rows for p in r if p[:3] == (255, 0, 255))
            self.assertEqual(magenta, 24 * 2 * 2)                 # diff row drawn at the largest zoom
            code, out = run_rc(COMPARE_SHEET, root / "s2.png", root / "old.png", root / "new.png", "--diff")
            self.assertEqual(code, 0, out)
            self.assertIn("box x 5-10, y 10-13", out)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s3.png", root / "old.png", "--diff")[0], 2)
            code, out = run_rc(COMPARE_SHEET, root / "s4.png", root / "old.png", root / "new.png", "--json")
            self.assertIsNone(json.loads(out)["diff"])                                  # no diff row unless asked

    def test_exit_2_cases(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "a.png", [[(1, 2, 3, 255)] * 2] * 2)
            (root / "bad.png").write_bytes(b"nope")
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "a.png", root / "bad.png")[0], 2)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "missing.png")[0], 2)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "a.png", "--zoom", "0")[0], 2)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "a.png", "--bg", "zz")[0], 2)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.txt", root / "a.png")[0], 2)
            write_png(root / "big.png", [[(1, 2, 3, 255)] * 1200] * 2)
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "big.png", "--zoom", "8", "--json")
            self.assertEqual(code, 2)
            self.assertIn("limit", json.loads(out)["error"])
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "a.png", "--labels", "Café", "--json")
            self.assertEqual(code, 2)                                                   # bitmap font: A-Z 0-9 -
            self.assertIn("message to the owner", json.loads(out)["error"])
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "a.png", "--row-labels", "a")[0], 2)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "a.png", "--keep-rows", "1")[0], 2)

    def test_grid_of_assets_by_states(self):
        houses = [px_sprite(16, 16, 20 + i) for i in range(2)]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            files = []
            for i, base in enumerate(houses):
                fire = [r[:] for r in base]
                for y in range(2, 6):                              # flames on the roof, nothing at the base
                    fire[y][4:9] = [(250, 120 + 10 * y, 20, 255)] * 5
                ash = [[(p[0] // 3, p[1] // 3, p[2] // 3, p[3]) if p[3] else p for p in r] for r in base]
                for name, rows in (("base", base), ("fire", fire), ("ash", ash)):
                    write_png(root / f"h{i}_{name}.png", rows)
                    files.append(root / f"h{i}_{name}.png")
            code, out = run_rc(COMPARE_SHEET, root / "g.png", *files, "--cols", "3", "--row-labels", "mud,tile",
                               "--labels", "base,fire,ash", "--zoom", "2", "--diff", "--json")
            self.assertEqual(code, 0, out)
            rep = json.loads(out)
            self.assertEqual(rep["mode"], "grid")
            self.assertEqual([c["label"] for c in rep["columns"]], ["BASE", "FIRE", "ASH"])
            self.assertEqual([r["label"] for r in rep["rows"]], ["MUD", "TILE"])
            self.assertTrue(rep["rows"][1]["cells"][2]["path"].endswith("h1_ash.png"))
            fire = [x for x in rep["diff"] if x["label"] == "FIRE"]
            self.assertEqual([(x["row"], x["changed"], x["bbox"]) for x in fire],
                             [("MUD", 20, [4, 2, 8, 5]), ("TILE", 20, [4, 2, 8, 5])])
            w, h, rows = self.read(root / "g.png")
            self.assertEqual([w, h], rep["size"])
            self.assertEqual(sum(1 for r in rows for p in r if p[:3] == (255, 0, 255)),
                             sum(x["changed"] for x in rep["diff"]) * 2 * 2)   # a DIFF row per asset, at x2
            code, out = run_rc(COMPARE_SHEET, root / "g2.png", *files, "--cols", "3")
            self.assertEqual(code, 0, out)
            self.assertIn("grid 2x3", out)
            self.assertIn("2/C", out)
            # a state that barely differs from another in its row is a near twin
            twin = [r[:] for r in houses[0]]
            twin[8][8] = (1, 2, 3, 255)
            write_png(root / "twin.png", twin)
            code, out = run_rc(COMPARE_SHEET, root / "g3.png", files[0], root / "twin.png", "--cols", "2", "--json")
            self.assertEqual((code, [p["code"] for p in json.loads(out)["problems"]]), (1, ["near-identical"]))
            self.assertIn("1/A and 1/B", json.loads(out)["problems"][0]["message"])
            self.assertEqual(run_rc(COMPARE_SHEET, root / "g4.png", *files[:5], "--cols", "3")[0], 2)  # 5 of 6
            self.assertEqual(run_rc(COMPARE_SHEET, root / "g4.png", *files, "--cols", "3", "--zoom", "1,2")[0], 2)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "g4.png", *files, "--cols", "3", "--strip", "8")[0], 2)

    def test_keep_rows_guards_the_foot_line_of_derived_states(self):
        base = px_sprite(16, 14, 30) + [[CLEAR] * 16 for _ in range(2)]   # foot line at y 13, 2 empty rows below
        roof = [r[:] for r in base]
        roof[3][6] = (255, 140, 0, 255)                           # change high up: allowed
        foot = [r[:] for r in base]
        foot[12][7] = (255, 140, 0, 255)                          # change one row above the foot line
        below = [r[:] for r in base]
        below[15][2] = (90, 60, 30, 255)                          # a new pixel under the foot line
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name, rows in (("base", base), ("roof", roof), ("foot", foot), ("below", below)):
                write_png(root / f"{name}.png", rows)
            write_png(root / "taller.png", px_sprite(16, 18, 30))
            args = [root / "s.png", root / "base.png", root / "roof.png", root / "foot.png", root / "below.png",
                    root / "taller.png", "--min-diff", "0", "--zoom", "1", "--json"]
            code, out = run_rc(COMPARE_SHEET, *args, "--keep-rows", "1")
            rep = json.loads(out)
            self.assertEqual(code, 1)
            msgs = [p["message"] for p in rep["problems"] if p["code"] == "bottom-rows-changed"]
            self.assertEqual(len(msgs), 2)                        # below.png and taller.png
            self.assertTrue(msgs[0].startswith("D changes 1 px") and "y 15-15" in msgs[0], msgs)
            self.assertIn("16x18", msgs[1])
            by = {k["label"]: k for k in rep["keep_rows"]}
            self.assertEqual((by["B"]["from_y"], by["B"]["changed"]), (13, 0))
            self.assertEqual(by["C"]["changed"], 0)               # y 12 is above a 1-row guard
            code, out = run_rc(COMPARE_SHEET, *args, "--keep-rows", "2")
            rep = json.loads(out)
            self.assertEqual({k["label"]: k["changed"] for k in rep["keep_rows"]},
                             {"B": 0, "C": 1, "D": 1, "E": None})
            self.assertEqual(rep["keep_rows"][1]["bbox"], [7, 12, 7, 12])
            code, out = run_rc(COMPARE_SHEET, root / "s2.png", root / "base.png", root / "roof.png", "--keep-rows",
                               "3", "--min-diff", "0")
            self.assertEqual(code, 0, out)
            self.assertIn("keep B vs A: rows 11 and below unchanged", out)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "base.png", root / "roof.png",
                                    "--keep-rows", "0")[0], 2)

    def test_references_and_appended_rows_are_shown_not_checked(self):
        base = px_sprite(16, 16, 50)
        opts = []
        for k in range(4):                                         # 4 options besides the baseline
            o = [r[:] for r in base]
            for y in range(2, 6):
                o[y][2 + 3 * k:5 + 3 * k] = [(255, 60 * k, 0, 255)] * 3
            opts.append(o)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "base.png", base)
            for k, o in enumerate(opts):
                write_png(root / f"o{k}.png", o)
            write_png(root / "sibling.png", px_sprite(20, 24, 51))   # another approved asset, another size
            write_png(root / "twin.png", base)                         # identical to the baseline
            cap = [[(10 * (x % 20), 90, 40, 255) for x in range(300)] for _ in range(40)]
            write_png(root / "capture.png", cap)
            files = [root / "base.png"] + [root / f"o{k}.png" for k in range(4)]
            ref = f"{root / 'sibling.png'}:roof"                       # an absolute path with a drive on Windows
            code, out = run_rc(COMPARE_SHEET, root / "s.png", *files, "--diff", "--keep-rows", "2", "--zoom", "1,2",
                               "--ref", ref, "--ref", str(root / "twin.png"), "--append", f"{root / 'capture.png'}:cap",
                               "--json")
            self.assertEqual(code, 0, out)                            # no size mismatch, no row check on refs
            rep = json.loads(out)
            self.assertEqual(rep["notes"], [])                        # baseline + 4 options is not too many
            self.assertEqual([(r["label"], r["size"]) for r in rep["refs"]], [("ROOF", [20, 24]), ("R2", [16, 16])])
            self.assertEqual([x["label"] for x in rep["diff"]], ["B", "C", "D", "E"])
            self.assertEqual(len(rep["keep_rows"]), 4)
            self.assertEqual(rep["appended"][0]["label"], "CAP")
            w, h, rows = self.read(root / "s.png")
            self.assertEqual([w, h], rep["size"])
            self.assertGreaterEqual(w, 300)
            self.assertEqual(sum(1 for r in rows for p in r if p[:3] == (10, 90, 40)), 15 * 40)   # x1, once
            code, out = run_rc(COMPARE_SHEET, root / "s2.png", *files, root / "twin.png", "--diff", "--json")
            self.assertEqual([n["code"] for n in json.loads(out)["notes"]], ["too-many-options"])   # 5 besides
            code, out = run_rc(COMPARE_SHEET, root / "s3.png", *files[:2], "--ref", str(root / "sibling.png"))
            self.assertEqual(code, 0, out)
            self.assertIn("R1  ", out)
            self.assertIn("(ref, not checked)", out)
            code, out = run_rc(COMPARE_SHEET, root / "s4.png", *files[:3], "--cols", "3", "--ref",
                               str(root / "sibling.png"), "--diff", "--json")
            self.assertEqual(code, 0, out)
            self.assertEqual([c["label"] for c in json.loads(out)["columns"]], ["A", "B", "C"])
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s5.png", files[0], "--ref",
                                    f"{root / 'sibling.png'}:Bái")[0], 2)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s5.png", files[0], "--append", str(root / "nope.png"))[0], 2)

    def test_captions_in_any_language_with_a_truetype_font(self):
        a = [[(200, 30, 30, 255)] * 8 for _ in range(8)]
        b = [[(30, 30, 200, 255)] * 8 for _ in range(8)]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "a.png", a)
            write_png(root / "b.png", b)
            make_ttf(root / "f.ttf")
            args = [root / "a.png", root / "b.png", "--zoom", "1", "--bg", "ffffff", "--font", root / "f.ttf"]
            code, out = run_rc(COMPARE_SHEET, root / "plain.png", *args, "--json")
            self.assertEqual(code, 0, out)
            plain = json.loads(out)
            code, out = run_rc(COMPARE_SHEET, root / "cap.png", *args, "--caption", "a=E \u00c9 E\u0301",
                               "--caption", "B=\u1ebe", "--json")
            self.assertEqual(code, 0, out)
            rep = json.loads(out)
            self.assertEqual([c.get("caption") for c in rep["columns"]], ["E \u00c9 \u00c9", "\u1ebe"])  # NFC
            self.assertGreater(rep["size"][1], plain["size"][1])
            self.assertGreater(rep["size"][0], plain["size"][0])                 # columns widen for captions
            w, h, rows = self.read(root / "cap.png")
            cols = rep["layout"]["columns"]
            self.assertEqual([c["label"] for c in cols], ["A", "B"])
            top = plain["size"][1] - 16                                           # below the letters

            def ink(c):
                return sum(1 for y in range(top, h) for x in range(c["x"][0], c["x"][1] + 1)
                           if sum(rows[y][x][:3]) < 300)
            self.assertGreater(ink(cols[0]), 0)
            self.assertGreater(ink(cols[1]), 0)
            self.assertTrue(any(0 < sum(p[:3]) < 3 * 240 and p[:3] != (17, 17, 17)
                                for r in rows[top:] for p in r))                 # smoothed caption edges
            x0 = cols[0]["x"][0]
            self.assertEqual(rows[rep["layout"]["rows"][0]["y"][1]][x0 + (cols[0]["x"][1] - x0 - 7) // 2][:3],
                             (200, 30, 30))                                       # layout points at the art

            def caption_ink(text):
                code, out = run_rc(COMPARE_SHEET, root / "one.png", root / "a.png", "--zoom", "1", "--bg", "ffffff",
                                   "--font", root / "f.ttf", "--caption", f"A={text}", "--json")
                self.assertEqual(code, 0, out)
                below = json.loads(out)["layout"]["rows"][0]["y"][1] + 24 + 56     # under the letter row
                _, hh, rr = self.read(root / "one.png")
                return sum(1 for r in rr[below:] for p in r if sum(p[:3]) < 300)
            self.assertGreater(caption_ink("\u1ebe"), caption_ink("\u00c9"))     # composites draw their accents
            self.assertGreater(caption_ink("\u00c9"), caption_ink("E"))
            for bad in (["--caption", "A=EZ"],                                    # no glyph for Z
                        ["--caption", "Q=E"],                                     # no such column
                        ["--caption", "A"],
                        ["--caption", "A=E", "--caption", "A=E"]):
                self.assertEqual(run_rc(COMPARE_SHEET, root / "x.png", *args, *bad)[0], 2, bad)
            (root / "bad.ttf").write_bytes(b"OTTO" + b"\0" * 40)
            for font in (root / "bad.ttf", root / "missing.ttf", root / "a.png"):
                code, out = run_rc(COMPARE_SHEET, root / "x.png", root / "a.png", "--font", font, "--caption", "A=E",
                                   "--json")
                self.assertEqual(code, 2, font)
                self.assertIn("font", json.loads(out)["error"])

    def test_row_captions_in_any_language_for_grids_and_strips(self):
        cells = [[[(40 * k + 20, 200 - 30 * k, 90, 255)] * 6 for _ in range(6)] for k in range(4)]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            files = []
            for k, rows in enumerate(cells):
                write_png(root / f"c{k}.png", rows)
                files.append(root / f"c{k}.png")
            make_ttf(root / "f.ttf")
            args = [*files, "--cols", "2", "--row-labels", "hut,barn", "--zoom", "2", "--bg", "ffffff",
                    "--font", root / "f.ttf"]
            code, out = run_rc(COMPARE_SHEET, root / "plain.png", *args, "--json")
            self.assertEqual(code, 0, out)
            plain = json.loads(out)
            code, out = run_rc(COMPARE_SHEET, root / "cap.png", *args, "--row-caption", "hut=E\u0301 \u1ebe E E E E",
                               "--json")
            self.assertEqual(code, 0, out)
            rep = json.loads(out)
            self.assertEqual([r.get("caption") for r in rep["rows"]], ["\u00c9 \u1ebe E E E E", None])   # NFC
            self.assertGreater(rep["size"][0], plain["size"][0])                 # the label column widens
            first_col = rep["layout"]["columns"][0]["x"][0]
            row0 = rep["layout"]["rows"][0]["y"]
            self.assertGreater(row0[1] - row0[0], plain["layout"]["rows"][0]["y"][1] - plain["layout"]["rows"][0]["y"][0])
            w, h, rows = self.read(root / "cap.png")
            label_ink = [y for y in range(row0[0], row0[1] + 1) for x in range(16, first_col - 24)
                         if sum(rows[y][x][:3]) < 300]
            self.assertTrue(label_ink and max(label_ink) > row0[0] + 21)          # caption under the bitmap label
            self.assertTrue(any(0 < sum(rows[y][x][:3]) < 3 * 240 and rows[y][x][:3] != (17, 17, 17)
                                for y in range(row0[0], row0[1] + 1) for x in range(16, first_col - 24)))
            code, out = run_rc(COMPARE_SHEET, root / "s.png", files[0], files[1], "--strip", "6", "--zoom", "2",
                               "--font", root / "f.ttf", "--row-caption", "B=E", "--json")
            self.assertEqual(code, 0, out)                                        # default row labels A, B
            self.assertEqual([r.get("caption") for r in json.loads(out)["rows"]], [None, "E"])
            for bad in (["--row-caption", "shed=E"],                              # no such row
                        ["--row-caption", "hut=EZ"],                              # no glyph for Z
                        ["--row-caption", "hut"],
                        ["--row-caption", "hut=E", "--row-caption", "HUT=E"]):
                self.assertEqual(run_rc(COMPARE_SHEET, root / "x.png", *args, *bad)[0], 2, bad)
            code, out = run_rc(COMPARE_SHEET, root / "x.png", files[0], files[1], "--font", root / "f.ttf",
                               "--row-caption", "X1=E", "--json")
            self.assertEqual(code, 2)                                             # option rows are zooms
            self.assertIn("--cols or --strip", json.loads(out)["error"])

    def test_crop_measures_the_object_not_the_capture(self):
        old = [[(40 + (x * 3) % 50, 90, 60, 255) for x in range(160)] for _ in range(120)]
        new = [r[:] for r in old]
        for y in range(50, 58):                                    # an 8x8 change in a 160x120 capture
            new[y][70:78] = [(240, 200, 30, 255)] * 8
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "old.png", old)
            write_png(root / "new.png", new)
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "old.png", root / "new.png", "--diff", "--json")
            self.assertEqual(code, 1)                              # 0.33 % of the capture: a near twin
            rep = json.loads(out)
            self.assertEqual([p["code"] for p in rep["problems"]], ["near-identical"])
            twin = rep["problems"][0]
            self.assertEqual(twin["bbox"], [70, 50, 77, 57])       # where the small change sits
            self.assertIn("64 px in the box x 70-77, y 50-57 (100.0% of the box)", twin["message"])
            self.assertIn("--crop 70,50,77,57", twin["fix"])
            self.assertEqual((rep["diff"][0]["changed_pct"], rep["diff"][0]["box_pct"]), (0.33, 100.0))
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "old.png", root / "new.png", "--diff",
                               "--crop", "64,44,83,63", "--json")
            self.assertEqual(code, 0, out)
            rep = json.loads(out)
            self.assertEqual(rep["crop"], [64, 44, 83, 63])
            self.assertEqual(rep["columns"][0]["size"], [20, 20])
            self.assertEqual(rep["diff"][0]["changed_pct"], 16.0)
            self.assertEqual(rep["diff"][0]["bbox"], [6, 6, 13, 13])  # in the crop's pixels
            self.assertEqual(rep["diff"][0]["box_pct"], 100.0)
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "old.png", root / "new.png", "--crop",
                               "64,44,83,63")
            self.assertIn("crop 64,44,83,63", out)
            for bad in (["--crop", "0,0,160,10"], ["--crop", "5,5,2,9"], ["--crop", "1,2"],
                        ["--crop", "0,0,9,9", "--strip", "10"]):
                self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "old.png", root / "new.png", *bad)[0],
                                 2, bad)

    def test_strip_contact_sheet(self):
        frames = [px_sprite(10, 12, 40 + k) for k in range(4)]
        strip = [sum((f[y] for f in frames), []) for y in range(12)]                 # 40x12, 4 frames
        held = [sum((f[y] for f in (frames[0], frames[0], frames[1])), []) for y in range(12)]   # a held frame
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_png(root / "fire.png", strip)
            write_png(root / "smoke.png", held)
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "fire.png", root / "smoke.png", "--strip", "10",
                               "--zoom", "2", "--json")
            self.assertEqual(code, 0, out)                        # held frames are not near twins in a strip
            rep = json.loads(out)
            self.assertEqual(rep["mode"], "strip")
            self.assertEqual([c["label"] for c in rep["columns"]], ["1", "2", "3", "4"])
            self.assertEqual([r["label"] for r in rep["rows"]], ["A", "B"])
            self.assertIsNone(rep["rows"][1]["cells"][3])          # the shorter strip leaves an empty cell
            self.assertEqual(rep["rows"][0]["cells"][2]["frame"], 3)
            _, _, rows = self.read(root / "s.png")
            colours = {p[:3] for r in rows for p in r}
            self.assertTrue({p[:3] for f in frames for r in f for p in r if p[3]} <= colours)
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "fire.png", "--strip", "10", "--diff",
                               "--row-labels", "fire", "--json")
            self.assertEqual(code, 0, out)
            self.assertEqual([x["label"] for x in json.loads(out)["diff"]], ["2", "3", "4"])   # against frame 1
            code, out = run_rc(COMPARE_SHEET, root / "s.png", root / "fire.png", "--strip", "10")
            self.assertIn("4 frames of 10x12", out)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "fire.png", "--strip", "12")[0], 2)
            self.assertEqual(run_rc(COMPARE_SHEET, root / "s.png", root / "fire.png", "--strip", "10",
                                    "--row-labels", "a,b")[0], 2)


class InstallTest(unittest.TestCase):
    def test_install_and_init_are_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            game = repo / "my_game"
            game.mkdir()
            (repo / "CLAUDE.md").write_text("# Existing rules\n", encoding="utf-8")
            for _ in range(2):
                run(INSTALL, "--target", repo, "--init", game)
            skills = sorted(p.name for p in (repo / ".claude" / "skills").iterdir() if p.is_dir())
            self.assertEqual(len(skills), 20)
            self.assertTrue((game / "docs" / "design" / "PROJECT.md").exists())
            self.assertTrue((game / "docs" / "design" / "ROADMAP.md").exists())
            self.assertFalse((game / "docs" / "design" / "CLAUDE.snippet.md").exists())
            claude = (repo / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertTrue(claude.startswith("# Existing rules"))
            self.assertEqual(claude.count("<!-- gd-skills:begin -->"), 1)
            self.assertIn("my_game/docs/design/STATE.md", claude)
            self.assertIn("my_game/docs/design/ROADMAP.md", claude)

    def test_rules_go_to_agents_md_when_claude_md_imports_it(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            (repo / "AGENTS.md").write_text("# Shared rules\n", encoding="utf-8")
            (repo / "CLAUDE.md").write_text("# Claude\n\n<!-- gd-skills:begin -->\nold\n<!-- gd-skills:end -->\n\n@AGENTS.md\n",
                                            encoding="utf-8")
            for _ in range(2):
                run(INSTALL, "--target", repo, "--init", repo, "--agents")
            agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
            claude = (repo / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertTrue(agents.startswith("# Shared rules"))
            self.assertEqual(agents.count("<!-- gd-skills:begin -->"), 1)
            self.assertNotIn("gd-skills:begin", claude)
            self.assertIn("@AGENTS.md", claude)
            shared = sorted(p.name for p in (repo / ".agents" / "skills").iterdir() if p.is_dir())
            self.assertEqual(shared, sorted(p.name for p in (repo / ".claude" / "skills").iterdir() if p.is_dir()))
            self.assertTrue((repo / ".agents" / "skills" / ".gd-skills-version").exists())

    def test_existing_design_docs_are_kept(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            design = repo / "docs" / "design"
            design.mkdir(parents=True)
            (design / "STATE.md").write_text("mine", encoding="utf-8")
            run(INSTALL, "--target", repo, "--init", repo)
            self.assertEqual((design / "STATE.md").read_text(encoding="utf-8"), "mine")

    @staticmethod
    def installed(repo):
        return sorted(p.name for p in (repo / ".claude" / "skills").iterdir() if p.is_dir())

    def test_profile_installs_only_its_skills_and_switching_removes_the_rest(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            run(INSTALL, "--target", repo, "--profile", "coding")
            self.assertEqual(self.installed(repo), sorted([
                "gd-core", "gd-status", "gd-design-review", "gd-unstuck", "gd-prototype", "gd-feature-spec",
                "gd-originality", "gd-shaders", "gd-pixel-art", "gd-pose-ref"]))
            self.assertIn("profile: coding", (repo / ".claude" / "skills" / ".gd-skills-version")
                          .read_text(encoding="utf-8"))
            (repo / ".claude" / "skills" / "my-own-skill").mkdir()          # not a gd-* folder: kept
            out = run(INSTALL, "--target", repo, "--profile", "launch")
            self.assertIn("not in profile launch", out)
            self.assertEqual(self.installed(repo), sorted([
                "gd-core", "gd-status", "gd-feature-audit", "gd-ux-audit", "gd-playtest", "gd-production-plan",
                "gd-go-to-market", "my-own-skill"]))
            run(INSTALL, "--target", repo)                                   # default profile: full
            self.assertEqual(len([n for n in self.installed(repo) if n.startswith("gd-")]), 20)

    def test_dry_run_reports_removals_and_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            run(INSTALL, "--target", repo, "--profile", "design")
            before = self.installed(repo)
            out = run(INSTALL, "--target", repo, "--profile", "launch", "--init", repo, "--dry-run")
            self.assertIn("[dry-run] remove", out)
            self.assertIn("[dry-run] copy    gd-playtest", out)
            self.assertIn("[dry-run] create", out)
            self.assertEqual(self.installed(repo), before)
            self.assertFalse((repo / "docs").exists())
            self.assertFalse((repo / "CLAUDE.md").exists())
            self.assertFalse((repo / ".claude" / "settings.json").exists())

    def test_rules_block_keeps_only_installed_skills(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            run(INSTALL, "--target", repo, "--init", repo, "--profile", "coding")
            claude = (repo / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertIn("gd-design-review", claude)
            self.assertNotIn("gd-pipeline", claude)
            self.assertNotIn("Manual skills", claude)                       # coding has no manual skill
            run(INSTALL, "--target", repo, "--init", repo, "--profile", "launch")
            claude = (repo / "CLAUDE.md").read_text(encoding="utf-8")
            manual = next(line for line in claude.splitlines() if line.startswith("- Manual skills"))
            for n in ("feature-audit", "playtest", "production-plan", "go-to-market"):
                self.assertIn(f"`/gd-{n}`", manual)
            self.assertNotIn("gd-game-analysis", claude)
            self.assertEqual(claude.count("<!-- gd-skills:begin -->"), 1)

    def test_settings_json_is_created_once_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            run(INSTALL, "--target", repo, "--init", repo)
            settings = repo / ".claude" / "settings.json"
            deny = json.loads(settings.read_text(encoding="utf-8"))["permissions"]["deny"]
            self.assertIn("Read(**/.godot/**)", deny)
            self.assertFalse(any(".png" in r or ".wav" in r or ".ogg" in r for r in deny))
            settings.write_text('{"mine": true}', encoding="utf-8")
            out = run(INSTALL, "--target", repo, "--init", repo)
            self.assertIn("add to permissions.deny", out)
            self.assertEqual(settings.read_text(encoding="utf-8"), '{"mine": true}')

    def test_unknown_profile_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            code, _ = run_rc(INSTALL, "--target", d, "--profile", "everything")
            self.assertEqual(code, 2)
            self.assertFalse((Path(d) / ".claude").exists())


class ValidateTest(unittest.TestCase):
    def test_repo_is_valid(self):
        self.assertIn("0 errors", run(VALIDATE))

    def broken_copy(self, d, rel, old, new, count=1):
        root = Path(d) / "repo"
        for part in ("skills", ".claude-plugin"):
            shutil.copytree(REPO / part, root / part, ignore=shutil.ignore_patterns("__pycache__"))
        for f in ("README.md", "CHANGELOG.md"):
            shutil.copy(REPO / f, root / f)
        path = root / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_bytes(text.replace(old, new, count).encode("utf-8"))
        return root

    def assert_caught(self, rel, old, new, message, count=1):
        with tempfile.TemporaryDirectory() as d:
            code, out = run_rc(VALIDATE, "--root", self.broken_copy(d, rel, old, new, count))
            self.assertEqual(code, 1, out)
            self.assertIn(message, out)

    def test_catches_missing_boundary_section(self):
        self.assert_caught("skills/gd-unstuck/SKILL.md", "## When not to use", "## Elsewhere", "no 'When not to use'")

    def test_catches_unknown_skill_and_extra_frontmatter(self):
        self.assert_caught("skills/gd-status/SKILL.md", "→ `gd-unstuck`.", "→ `gd-unstuk`.", "unknown skill 'gd-unstuk'")
        self.assert_caught("skills/gd-status/SKILL.md", "name: gd-status\n", "name: gd-status\nlicense: MIT\n",
                           "exactly name and description")

    def test_catches_orphan_file_and_routing_gap(self):
        self.assert_caught("skills/gd-prototype/SKILL.md", "[templates/prototype-brief.md](templates/prototype-brief.md)",
                           "the brief template", "orphan file")

    def test_catches_new_skill_missing_from_routing_and_readme(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.broken_copy(d, "README.md", "A set of 20 skills", "A set of 21 skills")
            new = root / "skills" / "gd-newthing"
            new.mkdir()
            new.joinpath("SKILL.md").write_bytes(
                b"---\nname: gd-newthing\ndescription: Does a thing. Use when the thing is needed.\n---\n\n"
                b"# New\n\n## When not to use\n- Other things: `gd-core`.\n")
            code, out = run_rc(VALIDATE, "--root", root)
            self.assertEqual(code, 1, out)
            self.assertIn("gd-core routing does not mention `gd-newthing`", out)
            self.assertIn("README.md does not list `gd-newthing`", out)

    def test_catches_bad_manual_flag_and_missing_codex_policy(self):
        self.assert_caught("skills/gd-playtest/SKILL.md", "disable-model-invocation: true",
                           "disable-model-invocation: yes", "disable-model-invocation must be one of true, false")
        self.assert_caught("skills/gd-playtest/agents/openai.yaml", "allow_implicit_invocation: false",
                           "allow_implicit_invocation: true", "must come together")
        self.assert_caught("skills/gd-status/SKILL.md", "name: gd-status\n",
                           "name: gd-status\ndisable-model-invocation: true\n", "must come together")

    def test_catches_manual_skill_routed_as_automatic_and_the_reverse(self):
        self.assert_caught("skills/gd-core/SKILL.md", "`/gd-playtest`", "`gd-playtest`",
                           "must write the manual skill as `/gd-playtest`", count=-1)
        self.assert_caught("skills/gd-core/SKILL.md", "| `gd-unstuck` |", "| `/gd-unstuck` |",
                           "writes `/gd-unstuck` but the skill is not manual")
        self.assert_caught("README.md", "`/gd-playtest`", "`gd-playtest`", "must mark the manual skill as `/gd-playtest`",
                           count=-1)

    def test_catches_manual_skill_written_as_loadable_in_any_skill(self):
        self.assert_caught("skills/gd-pipeline/SKILL.md", "`/gd-go-to-market`", "`gd-go-to-market`",
                           "skills/gd-pipeline/SKILL.md: write the manual skill as `/gd-go-to-market`")

    def test_catches_stale_readme_version_badge(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.broken_copy(d, "README.md", "A set of", "A set of")
            readme = root / "README.md"
            text = re.sub(r"badge/version-[0-9.]+-", "badge/version-0.0.1-", readme.read_text(encoding="utf-8"))
            readme.write_bytes(text.encode("utf-8"))
            code, out = run_rc(VALIDATE, "--root", root)
            self.assertEqual(code, 1, out)
            self.assertIn("README.md version badge says 0.0.1", out)

    def test_catches_yaml_breaking_description(self):
        self.assert_caught("skills/gd-status/SKILL.md", "description: ", "description: Status: ",
                           "must not contain ': '")


CONTACT_SHEET = REPO / "skills" / "gd-pose-ref" / "scripts" / "contact_sheet.py"
POSE_RANGES = REPO / "skills" / "gd-pose-ref" / "scripts" / "pose_ranges.py"
POSE_FIXTURE = REPO / "tests" / "fixtures" / "pose_ref"


def pillow_available():
    try:
        import PIL.Image  # noqa: F401
        return True
    except ImportError:
        return False


class ContactSheetTest(unittest.TestCase):
    def read(self, path):
        import importlib.util
        spec = importlib.util.spec_from_file_location("contact_sheet_for_tests", CONTACT_SHEET)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.read_png(Path(path))

    def folder(self, d):
        """a.png (red, left half dark) with a source, b.png (blue, half transparent) without one."""
        root = Path(d) / "spear"
        root.mkdir()
        write_png(root / "a.png", [[(20, 20, 20, 255)] * 4 + [(200, 30, 30, 255)] * 4 for _ in range(12)])
        write_png(root / "b.png", [[(30, 30, 200, 255)] * 10 for _ in range(5)] +
                  [[(0, 0, 0, 0)] * 10 for _ in range(5)])
        shutil.copy(POSE_FIXTURE / "sources.json", root / "sources.json")
        return root

    def test_numbers_sources_and_layout(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.folder(d)
            out = Path(d) / "sheet.png"
            code, text = run_rc(CONTACT_SHEET, out, root, "--cell", "60x60", "--bg", "ffffff",
                                "--no-pillow", "--json")
            self.assertEqual(code, 0, text)                  # no-source and small are notes only
            rep = json.loads(text)
            self.assertEqual(rep["tool"], "contact_sheet")
            self.assertEqual(rep["backend"], "stdlib")
            self.assertEqual([(c["n"], Path(c["file"]).name) for c in rep["cells"]], [(1, "a.png"), (2, "b.png")])
            self.assertEqual(rep["cells"][0]["source"], "https://example.com/pin/1/")
            self.assertIsNone(rep["cells"][1]["source"])
            kinds = sorted(n["kind"] for n in rep["notes"])
            self.assertEqual(kinds, ["no-source", "small", "small"])
            w, h, rows = self.read(out)
            self.assertEqual([w, h], rep["size"])
            x0, y0, x1, y1 = rep["cells"][0]["box"]
            self.assertEqual((x1 - x0 + 1, y1 - y0 + 1), (8, 12))   # never scaled up
            self.assertEqual(rows[y0][x0][:3], (20, 20, 20))
            self.assertEqual(rows[y0][x1][:3], (200, 30, 30))
            bx0, by0, bx1, by1 = rep["cells"][1]["box"]
            self.assertEqual(rows[by1][bx0][:3], (255, 255, 255))      # transparent over --bg
            self.assertIn((24, 24, 24), {p[:3] for r in rows for p in r})   # number bar
            code, _ = run_rc(CONTACT_SHEET, out, root, "--cell", "60x60", "--no-pillow", "--strict")
            self.assertEqual(code, 1)                        # notes fail under --strict

    def test_mirror_grid_and_downscale(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.folder(d)
            out = Path(d) / "sheet.png"
            big = Path(d) / "big.png"                                  # 80x120: left half dark, right half red
            write_png(big, [[(20, 20, 20, 255)] * 40 + [(200, 30, 30, 255)] * 40 for _ in range(120)])
            rep = json.loads(run(CONTACT_SHEET, out, big, "--cell", "40x40", "--mirror", "1",
                                 "--grid", "2", "--no-pillow", "--json"))
            c = rep["cells"][0]
            self.assertTrue(c["mirrored"])
            self.assertEqual(c["size"], [80, 120])
            x0, y0, x1, y1 = c["box"]
            self.assertEqual((x1 - x0 + 1, y1 - y0 + 1), (27, 40))     # fitted into 40x40, proportions kept
            _, _, rows = self.read(out)
            self.assertEqual(rows[y0][x0][:3], (200, 30, 30))          # red now on the left
            self.assertEqual(rows[y1][x1][:3], (20, 20, 20))
            self.assertEqual(rows[y0 + 20][x0][:3], (255, 0, 200))    # dotted band line at half height
            self.assertEqual(rows[y0 + 19][x0][:3], (200, 30, 30))
            loose = Path(d) / "loose.png"                              # a folder without sources.json
            write_png(loose, [[(1, 2, 3, 255)]])
            rep = json.loads(run(CONTACT_SHEET, out, root / "a.png", loose, "--no-pillow", "--json"))
            self.assertIn("no-sources-file", [n["kind"] for n in rep["notes"]])

    def test_bad_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.folder(d)
            out = Path(d) / "sheet.png"
            (root / "c.jpg").write_bytes(b"not an image")
            code, text = run_rc(CONTACT_SHEET, out, root, "--no-pillow", "--json")
            self.assertEqual(code, 1, text)
            self.assertIn("unreadable", [p["kind"] for p in json.loads(text)["problems"]])
            (root / "sources.json").write_text("{broken", encoding="utf-8")
            code, text = run_rc(CONTACT_SHEET, out, root / "a.png", "--no-pillow", "--json")
            self.assertEqual(code, 1, text)
            self.assertEqual([p["kind"] for p in json.loads(text)["problems"]], ["bad-sources"])
            self.assertEqual(run_rc(CONTACT_SHEET, out, root / "c.jpg", "--no-pillow")[0], 2)
            self.assertEqual(run_rc(CONTACT_SHEET, out, Path(d) / "missing")[0], 2)
            self.assertEqual(run_rc(CONTACT_SHEET, Path(d) / "no" / "s.png", root / "a.png")[0], 2)
            self.assertEqual(run_rc(CONTACT_SHEET, out, root / "a.png", "--mirror", "5")[0], 2)
            self.assertEqual(run_rc(CONTACT_SHEET, out, root / "a.png", "--cell", "big")[0], 2)

    @unittest.skipUnless(pillow_available(), "Pillow not installed")
    def test_pillow_reads_jpeg(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            Image.new("RGB", (400, 600), (90, 120, 60)).save(root / "p.jpg", quality=95)
            rep = json.loads(run(CONTACT_SHEET, root / "sheet.png", root / "p.jpg", "--json"))
            self.assertEqual(rep["backend"], "pillow")
            x0, y0, x1, y1 = rep["cells"][0]["box"]
            self.assertEqual((x1 - x0 + 1, y1 - y0 + 1), (213, 320))   # default cell 240x320
            self.assertEqual([n["kind"] for n in rep["notes"]], ["no-sources-file"])


    def test_triage_pages_only_and_filters(self):
        """Paging keeps numbers, --only keeps numbers, --drop-small and --near-dup leave images off."""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "raw"
            root.mkdir()
            for k in range(1, 6):                                       # five distinct 40x40 images
                write_png(root / f"r_{k}.png", [[(200, 30, 30, 255) if (x * k // 40 + y) % 2 else (20, 20, 20, 255)
                                                 for x in range(40)] for y in range(40)])
            write_png(root / "r_6.png", [[(200, 30, 30, 255) if (x * 1 // 40 + y) % 2 else (20, 20, 20, 255)
                                          for x in range(40)] for y in range(40)])   # same picture as r_1
            out = Path(d) / "sheet.png"
            code, text = run_rc(CONTACT_SHEET, out, root, "--per-sheet", "2", "--cols", "2", "--cell", "60x60",
                                "--no-pillow", "--json")
            rep = json.loads(text)
            self.assertEqual([sh["images"] for sh in rep["sheets"]], [[1, 2], [3, 4], [5, 6]])
            self.assertEqual(Path(rep["sheets"][1]["out"]).name, "sheet_02.png")
            self.assertTrue(all(Path(sh["out"]).exists() for sh in rep["sheets"]))
            self.assertFalse(out.exists())
            rep = json.loads(run_rc(CONTACT_SHEET, out, root, "--near-dup", "3", "--cell", "60x60",
                                    "--per-sheet", "0", "--no-pillow", "--json")[1])
            self.assertEqual([(x["n"], x["why"], x["like"]) for x in rep["dropped"]], [(6, "near-duplicate", 1)])
            code, text = run_rc(CONTACT_SHEET, out, root, "--drop-small", "--only", "2,5", "--no-pillow", "--json")
            self.assertEqual(code, 2)                                   # 40 px images: nothing left to place
            self.assertIn("2 dropped (small); 5 dropped (small)", json.loads(text)["error"])
            rep = json.loads(run(CONTACT_SHEET, out, root, "--only", "4,2", "--no-pillow", "--json"))
            self.assertEqual([c["n"] for c in rep["cells"]], [2, 4])     # numbers stay those of the folder
            text = run(CONTACT_SHEET, out, root, "--only", "1,2,3,5", "--no-pillow")
            self.assertIn("sheet.png: images 1-3, 5, ", text.splitlines()[0])
            self.assertEqual(run_rc(CONTACT_SHEET, out, root, "--only", "9")[0], 2)

    def test_max_side_shrinks_cells(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "raw"
            root.mkdir()
            for k in range(20):
                write_png(root / f"r_{k:02d}.png", [[(k * 10, 0, 0, 255)] * 4 for _ in range(4)])
            out = Path(d) / "sheet.png"
            rep = json.loads(run(CONTACT_SHEET, out, root, "--cell", "400x500", "--no-pillow", "--json"))
            self.assertLessEqual(max(rep["size"]), 1600)                # 5 x 4 cells fitted into 1600
            self.assertEqual(len(rep["sheets"]), 1)
            rep = json.loads(run(CONTACT_SHEET, out, root, "--cell", "400x500", "--max-side", "0",
                                 "--no-pillow", "--json"))
            self.assertEqual(rep["cell"], [400, 500])


class PoseRangesTest(unittest.TestCase):
    def test_ranges_counts_and_skips(self):
        rep = json.loads(run(POSE_RANGES, POSE_FIXTURE / "pose_notes.json", "--json"))
        self.assertEqual(rep["tool"], "pose_ranges")
        self.assertEqual((rep["used"], rep["skipped"]), (4, 1))
        g = rep["measures"]["grip_gap_sw"]
        self.assertEqual((g["n"], g["min"], g["median"], g["max"]), (4, 0.3, 1.1, 1.5))
        self.assertEqual(g["images"], [1, 2, 3, 4])
        self.assertEqual(rep["measures"]["torso_turn_deg"]["n"], 2)    # null is not read
        self.assertEqual(rep["counts"]["rear_hand_at"], {"hip": 2, "waist": 1})
        self.assertEqual(rep["problems"], [])
        self.assertEqual([n["kind"] for n in rep["notes"]], ["few-samples"])

    def test_view_filter_and_markdown(self):
        rep = json.loads(run(POSE_RANGES, POSE_FIXTURE / "pose_notes.json", "--view", "side,three_quarter", "--json"))
        self.assertEqual((rep["used"], rep["skipped"]), (3, 2))
        self.assertEqual(rep["measures"]["grip_gap_sw"]["max"], 1.5)
        self.assertEqual(rep["measures"]["shaft_deg"]["median"], 10)
        md = run(POSE_RANGES, POSE_FIXTURE / "pose_notes.json", "--view", "side,three_quarter")
        self.assertIn("| grip_gap_sw | shoulder widths | 3 | 1 | 1.2 | 1.5 | 1, 2, 3 |", md)
        self.assertEqual(run_rc(POSE_RANGES, POSE_FIXTURE / "pose_notes.json", "--strict")[0], 1)

    def test_planted_problems(self):
        code, text = run_rc(POSE_RANGES, POSE_FIXTURE / "pose_notes_bad.json", "--json")
        self.assertEqual(code, 1, text)
        rep = json.loads(text)
        self.assertEqual(sorted(p["kind"] for p in rep["problems"]),
                         ["bad-value", "bad-value", "not-a-number", "out-of-range"])
        self.assertIn("unknown-measure", [n["kind"] for n in rep["notes"]])

    def test_bad_files(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "x.json"
            bad.write_text('{"topic": "no poses"}', encoding="utf-8")
            self.assertEqual(run_rc(POSE_RANGES, bad)[0], 2)
            bad.write_text("{", encoding="utf-8")
            self.assertEqual(run_rc(POSE_RANGES, bad)[0], 2)
            self.assertEqual(run_rc(POSE_RANGES, Path(d) / "missing.json")[0], 2)
            self.assertEqual(run_rc(POSE_RANGES, POSE_FIXTURE / "pose_notes.json", "--view", "sideways")[0], 2)

    def test_template_is_clean(self):
        tpl = REPO / "skills" / "gd-pose-ref" / "templates" / "pose_notes.json"
        code, text = run_rc(POSE_RANGES, tpl, "--json")
        self.assertEqual(code, 0, text)
        self.assertEqual(json.loads(text)["problems"], [])


FETCH_REFS = REPO / "skills" / "gd-pose-ref" / "scripts" / "fetch_refs.py"
COLLECT_JS = REPO / "skills" / "gd-pose-ref" / "scripts" / "collect_pins.js"


def run_stdin(stdin, *args):
    out = subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True,
                         encoding="utf-8", input=stdin)
    return out.returncode, out.stdout


class FetchRefsTest(unittest.TestCase):
    """No real network: file:// URLs and a local HTTP server stand in for the image host."""

    def site(self, d):
        site = Path(d) / "site" / "736x"
        site.mkdir(parents=True)
        write_png(site / "a.png", [[(200, 30, 30, 255)] * 320 for _ in range(400)])
        write_png(site / "b.png", [[(30, 30, 200, 255)] * 20 for _ in range(30)])         # small
        shutil.copy(site / "a.png", site / "a_copy.png")                                   # same bytes
        (site / "fake.png").write_bytes(b"<html>login</html>")
        return site

    def batch(self, site, names, query="spear guard side view"):
        return {"query": query, "page": "https://www.pinterest.com/search/pins/?q=x", "collected": "2026-12-21",
                "pins": [{"pin": f"https://www.pinterest.com/pin/{n}/", "img": (site / n).as_uri(), "alt": n}
                         for n in names], "wall": False}

    def test_add_dry_run_fetch_and_rerun(self):
        with tempfile.TemporaryDirectory() as d:
            site = self.site(d)
            topic = Path(d) / "refs" / "spear-guard"
            topic.mkdir(parents=True)
            queue = topic / "queue.json"
            code, text = run_stdin(json.dumps(self.batch(site, ["a.png", "b.png"])), FETCH_REFS, queue, "--add", "-")
            self.assertEqual(code, 0, text)
            self.assertEqual(text.count("\n"), 1)                                   # one summary line
            self.assertIn("+2 pins (0 already queued), 2 queued over 1 queries", text)
            batch2 = Path(d) / "b2.json"                                            # a quoted JSON string works too
            batch2.write_text(json.dumps(json.dumps(self.batch(site, ["b.png", "a_copy.png", "fake.png",
                                                                  "missing.png"], "q2"))), encoding="utf-8")
            rep = json.loads(run(FETCH_REFS, queue, "--add", batch2, "--json"))
            self.assertEqual((rep["added"], rep["already"], rep["queued"]), (3, 1, 5))
            text = run(FETCH_REFS, queue, "--dry-run")
            self.assertIn("would fetch 5 of 5 new pins (0 left for a later run", text)
            self.assertFalse((topic / "raw").exists())                              # dry run writes nothing
            code, text = run_rc(FETCH_REFS, queue, "--max", "3", "--delay", "0", "--json")
            rep = json.loads(text)
            self.assertEqual(code, 0, text)
            self.assertEqual([f["file"] for f in rep["fetched"]], ["spear-guard_001.png", "spear-guard_002.png"])
            self.assertEqual(rep["skipped"], {"known": 0, "duplicate": 1})          # a_copy: same bytes as a
            self.assertEqual(rep["left"], 2)
            self.assertEqual([n["kind"] for n in rep["notes"]], ["small"])
            src = json.loads((topic / "raw" / "sources.json").read_text(encoding="utf-8"))
            e = src["images"][0]
            self.assertEqual((e["url"], e["size"], e["query"]), ("https://www.pinterest.com/pin/a.png/", [320, 400],
                                                                  "spear guard side view"))
            self.assertEqual(src["searched"], ["q2", "spear guard side view"])
            code, text = run_rc(FETCH_REFS, queue, "--delay", "0")                  # the rest: two failures
            self.assertEqual(code, 1, text)
            self.assertEqual(text.count("\n"), 1)
            self.assertIn("fetched 0", text)
            self.assertIn("failed 2", text)
            rep = json.loads(run_rc(FETCH_REFS, queue, "--delay", "0", "--json")[1])
            self.assertEqual(sorted(p["kind"] for p in rep["problems"]), ["failed", "failed"])
            self.assertEqual(rep["skipped"]["known"], 3)              # a, b and the duplicate need no request
            self.assertEqual(run_rc(FETCH_REFS, queue, "--strict", "--max", "1", "--delay", "0")[0], 1)
            # the contact sheet reads the sources fetch_refs wrote
            sheet = json.loads(run_rc(CONTACT_SHEET, topic / "sheet.png", topic / "raw", "--no-pillow", "--json")[1])
            self.assertEqual(sheet["cells"][0]["source"], "https://www.pinterest.com/pin/a.png/")

    def test_guards(self):
        with tempfile.TemporaryDirectory() as d:
            site = self.site(d)
            repo = Path(d) / "game"
            (repo / ".git").mkdir(parents=True)
            queue = repo / "queue.json"
            queue.write_text(json.dumps(self.batch(site, ["a.png"])), encoding="utf-8")   # a bare batch is a queue
            code, text = run_rc(FETCH_REFS, queue, "--delay", "0")
            self.assertEqual(code, 2)
            self.assertIn("inside the git repo", text)
            self.assertEqual(run_rc(FETCH_REFS, queue, "--delay", "0", "--allow-git")[0], 0)
            self.assertEqual(run_rc(FETCH_REFS, queue, "--max", "101")[0], 2)
            self.assertEqual(run_rc(FETCH_REFS, Path(d) / "none.json")[0], 2)
            bad = Path(d) / "bad.json"
            bad.write_text('{"pins": [{"img": "no-url"}]}', encoding="utf-8")
            self.assertEqual(run_rc(FETCH_REFS, bad)[0], 2)
            wall = json.dumps({"query": "x", "pins": [], "wall": True})
            code, text = run_stdin(wall, FETCH_REFS, Path(d) / "q.json", "--add", "-")
            self.assertEqual(code, 1, text)
            self.assertIn("details: --json", text)

    def test_http_size_fallback_and_rate_limit(self):
        import http.server
        import threading
        site_root = None
        hits = []

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **kw):
                super().__init__(*a, directory=str(site_root), **kw)

            def do_GET(self):
                hits.append(self.path)
                if self.path.startswith("/limit/"):
                    self.send_response(429)
                    self.end_headers()
                    return
                super().do_GET()

            def log_message(self, *a):
                pass

        with tempfile.TemporaryDirectory() as d:
            site_root = Path(d) / "site"
            (site_root / "originals").mkdir(parents=True)
            write_png(site_root / "originals" / "p.png", [[(90, 120, 60, 255)] * 300 for _ in range(300)])
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                base = f"http://127.0.0.1:{server.server_address[1]}"
                topic = Path(d) / "refs" / "t"
                topic.mkdir(parents=True)
                queue = topic / "queue.json"
                queue.write_text(json.dumps({"topic": "t", "batches": [{"query": "q", "pins": [
                    {"pin": "https://www.pinterest.com/pin/1/", "img": f"{base}/736x/p.png"},
                    {"pin": "https://www.pinterest.com/pin/2/", "img": f"{base}/limit/x.png"},
                    {"pin": "https://www.pinterest.com/pin/3/", "img": f"{base}/736x/never.png"}]}]}),
                    encoding="utf-8")
                code, text = run_rc(FETCH_REFS, queue, "--delay", "0", "--json")
                rep = json.loads(text)
                self.assertEqual(code, 1, text)
                self.assertEqual([f["file"] for f in rep["fetched"]], ["t_001.png"])   # 736x missing, originals used
                self.assertEqual([p["kind"] for p in rep["problems"]], ["rate-limited"])
                self.assertEqual(rep["left"], 2)                                      # stopped: pin 3 never asked
                self.assertEqual(hits, ["/736x/p.png", "/originals/p.png", "/limit/x.png"])
            finally:
                server.shutdown()
                server.server_close()


class CollectPinsTest(unittest.TestCase):
    def test_snippet_is_shipped(self):
        js = COLLECT_JS.read_text(encoding="utf-8")
        for needle in ("pinimg.com", "/736x/", "scrollBy", "MAX_PINS", "wall", "__gdPoseRefBatch", "fetch_refs.py"):
            self.assertIn(needle, js)
        for banned in (".click(", "fetch(", "XMLHttpRequest", "password\")"):
            self.assertNotIn(banned, js)                                           # reads the page, acts on nothing

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_snippet_parses(self):
        out = subprocess.run(["node", "--check", str(COLLECT_JS)], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)


if __name__ == "__main__":
    unittest.main()
