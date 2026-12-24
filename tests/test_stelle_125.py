"""Stellen 40, 50, 124 and 125 (24.12.2026): the Goon answers each early
chooser at its own turn, a Sweetheart that dies twice leaves two players
drunk, one drunk as she dies leaves nobody, and on the Xaan's night a seat
that changed in the middle of it may have been sober."""

import json
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import SolverTest                    # sets up the import path

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_fixtures                               # noqa: E402
import nightwalk                                   # noqa: E402
import play_games                                  # noqa: E402
import simulate                                    # noqa: E402
import botc.solver as S                            # noqa: E402
from botc import scripts                           # noqa: E402
from botc.info import GameState                    # noqa: E402
from botc.worlds import World                      # noqa: E402


def game(seed, must):
    rng = random.Random(seed)
    script = play_games.an_awkward_script(rng, must_have=must)
    return simulate.play([7, 8, 9, 10, 11][seed % 5], rng, nights=4,
                         script=script)


class TheNightsAgree(SolverTest):

    def check(self, seed, night, must, died):
        deal, heard = game(seed, must)
        self.assertEqual(set(deal.died_on(f"N{night}")), died)
        got = nightwalk.walk(deal, night,
                             nightwalk.hidden_from(deal, night, heard))
        self.assertEqual(set(got.died), died)
        self.assertFalse(got.untold)
        return deal

    def test_40_a_poisoner_choosing_the_goon_poisons_nobody(self):
        deal = self.check(772, 2, ("VillageIdiot", "Lleech", "Preacher"),
                          {1})
        self.assertEqual(deal.goon_first[2], (2, 7))
        self.assertNotIn(2, deal.poisoned)

    def test_50_the_sailor_chooses_the_goon_before_the_monk(self):
        deal = self.check(1361, 3, ("Minstrel", "Harpy", "Professor"), set())
        self.assertEqual(deal.goon_first[3], (3, 2))

    def test_125_a_a_guard_ends_as_the_sweetheart_falls(self):
        self.check(1136, 3, ("Huntsman", "Damsel", "Barber", "Philosopher",
                             "Chambermaid"), {2, 4, 6})

    def test_125_b_a_drunk_sweetheart_leaves_nobody_drunk(self):
        deal = self.check(326, 3, ("VillageIdiot", "Lleech", "Preacher"),
                          {0, 2, 6})
        self.assertNotIn(7, simulate.droisoned_at(deal, 3))

    def test_125_c_a_lleech_at_the_tea_party_lets_its_host_go(self):
        self.check(81, 4, ("Philosopher", "SnakeCharmer", "Hatter"), {3, 6})


    def test_a_spy_back_beside_a_tea_lady_ends_her_guard(self):
        self.check(1535, 2, ("Sweetheart", "Shabaloth", "Professor",
                             "AlHadikhia"), {0, 2})


    def test_the_new_gates_of_24_12(self):
        goon = ("Goon", "Poisoner", "Monk", "Witch", "Sailor")
        cannibal = ("Cannibal", "Sweetheart")
        for seed, night, must in (
                (414, 3, goon), (1323, 2, goon),
                (1549, 3, goon),
                (2044, 4, ("Xaan", "Barber", "PitHag")),
                (572, 4, ("Hermit", "Sweetheart")),
                (224, 2, cannibal), (323, 4, cannibal),
                (1626, 2, cannibal), (2116, 3, cannibal),
                (2293, 4, cannibal)):
            with self.subTest(seed=seed):
                deal, heard = game(seed, must)
                got = nightwalk.walk(deal, night, nightwalk.hidden_from(
                    deal, night, heard))
                self.assertEqual(set(got.died),
                                 set(deal.died_on(f"N{night}")))
                self.assertFalse(got.untold)


ROLES = ["Sweetheart", "Oracle", "Clockmaker", "Dreamer", "Mutant",
         "Witch", "FangGu"]


class SheDiesTwice(SolverTest):

    def drunk(self, night, **kw):
        st = GameState(n_players=7, script=scripts.SECTS_AND_VIOLETS,
                       claims=dict(enumerate(ROLES)), infos=[],
                       days_done={1, 2, 3, 4}, **kw)
        return len(S.a_sweetheart_leaves_somebody_drunk(
            World(tuple(ROLES), (None,) * 7), st, night))

    def test_one_player_for_each_death(self):
        kw = dict(deaths={0: ("N2", "N4")}, resurrections={0: ("N3",)})
        self.assertEqual([self.drunk(n, **kw) for n in (1, 2, 3, 4)],
                         [0, 1, 1, 2])

    def test_the_simulator_says_so_too(self):
        deal, _heard = game(3356, ("Sweetheart", "Shabaloth", "Professor",
                                   "AlHadikhia"))
        self.assertEqual(deal.deaths_of(5), ["E1", "N3"])


def xaan_board(rows=()):
    """The Barber dies on night 2, the Xaan's (two Outsiders dealt), and
    the Demon may have swapped with a Townsfolk after killing her."""
    claims = ["Chef", "Empath", "Barber", "Klutz", "Washerwoman",
              "Undertaker", "Sage", "Investigator"]
    events = {2: ["N2"], 7: ["X2"], 0: ["N3"]}
    return {"n_players": 8,
            "players": [{"claim": c, "events": events.get(i, [])}
                        for i, c in enumerate(claims)],
            "infos": list(rows),
            "script": {"name": "Xaan", "characters": [
                "chef", "empath", "washerwoman", "investigator",
                "undertaker", "sage", "barber", "klutz", "mutant", "xaan",
                "witch", "imp"]},
            "days_done": [1, 2, 3]}


class TheXaansNight(SolverTest):

    ROW = {"type": "Undertaker", "night": 3, "player": 5, "target": 7,
           "role": "Empath"}

    def test_125_d_a_demon_that_swapped_after_its_kill(self):
        import app
        board = xaan_board([self.ROW])
        mine = app.run_solve(json.loads(json.dumps(board)))
        # 250 while the seat it left counted as poisoned all night.
        self.assertEqual(mine["valid"], 258)
        node = shutil.which("node")
        if node is None:
            self.skipTest("no node")
        script = ("import {solveBoard} from './js/api.mjs';"
                  "const r = solveBoard(JSON.parse(process.argv[1]));"
                  "console.log(JSON.stringify({valid: r.valid,"
                  " rows: r.rows.map(x => [x.evil_pct, x.demon_pct])}));")
        got = subprocess.run([node, "--input-type=module", "-e", script,
                              json.dumps(board)], cwd=ROOT,
                             capture_output=True, text=True, timeout=300)
        self.assertEqual(got.returncode, 0, got.stderr)
        js = json.loads(got.stdout)
        self.assertEqual(js["valid"], mine["valid"])
        for (evil, demon), row in zip(js["rows"], mine["rows"]):
            self.assertAlmostEqual(evil, row["evil_pct"], places=6)
            self.assertAlmostEqual(demon, row["demon_pct"], places=6)


class BothLanguagesAgree(SolverTest):

    def test_on_the_games_they_were_found_in(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("no node")
        twice = ("Sweetheart", "Shabaloth", "Professor", "AlHadikhia")
        cases = []
        for seed, must in ((1131, twice), (2526, twice), (3356, twice)):
            rng = random.Random(seed)
            script = play_games.an_awkward_script(rng, must_have=must)
            case = make_fixtures.played(
                f"stelle-125-{seed}", script, seed,
                [7, 8, 9, 10, 11][seed % 5], 4, rng=rng)
            case["expect"] = make_fixtures.answer(
                json.loads(json.dumps(case["payload"])))
            cases.append(case)
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as f:
            json.dump({"note": "", "places": make_fixtures.PLACES,
                       "cases": cases}, f)
        got = subprocess.run([node, str(ROOT / "js" / "dump_solve.mjs"),
                              f.name], capture_output=True, text=True,
                             timeout=900)
        self.assertEqual(got.returncode, 0, got.stderr)
        js = json.loads(got.stdout)
        for case in cases:
            mine, theirs = case["expect"], js[case["name"]]
            self.assertEqual(theirs["valid"], mine["valid"], case["name"])
            for a, b in zip(mine["rows"], theirs["rows"]):
                for key in ("evil_pct", "demon_pct"):
                    self.assertAlmostEqual(a[key], b[key], places=3,
                                           msg=case["name"])


if __name__ == "__main__":
    unittest.main()
