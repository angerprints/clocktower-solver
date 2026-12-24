"""Stellen 2, 11, 19, 80 and 126 (24.12.2026): a poison rests while its No
Dashii, Vigormortis or Poisoner is drunk; an evil player handed a good
character may lie; a source the dying Sweetheart left drunk ended in the
night; a drunk Tinker does not simply go, and it may go on night one."""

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

import app                                         # noqa: E402
import claims as C                                 # noqa: E402
import make_fixtures                               # noqa: E402
import nightwalk                                   # noqa: E402
import play_games                                  # noqa: E402
import simulate                                    # noqa: E402
import botc.solver as S                            # noqa: E402
from botc.info import GameState                    # noqa: E402

ND = ("NoDashii", "Courtier", "Innkeeper", "Sailor")
XBH = ("Xaan", "Barber", "PitHag")
#        seed, must, nights
KEPT = [(1660, ND), (2346, ND), (1801, XBH), (1414, XBH), (1909, XBH),
        (529, ("Cannibal", "Sweetheart"))]


def game(seed, must):
    rng = random.Random(seed)
    script = play_games.an_awkward_script(rng, must_have=must)
    n = [7, 8, 9, 10, 11][seed % 5]
    deal, heard = simulate.play(n, rng, nights=4, script=script)
    claims, wakes, notes = C.claims_for(deal, rng, script=script)
    told = C.told_table(deal, heard, claims, notes,
                        min(4, deal.game_ends_after or 4,
                            deal.nights_played), seed)
    state = GameState(n_players=n, script=script, claims=claims, wakes=wakes,
                      infos=list(told), votes=dict(deal.votes),
                      nominations=dict(deal.nominations), **deal.record())
    return deal, heard, state


class TheTrueWorldStands(SolverTest):

    def test_in_the_games_that_lost_it(self):
        for seed, must in KEPT:
            with self.subTest(seed=seed):
                deal, _heard, state = game(seed, must)
                self.assertIsNotNone(
                    S.explanation_cost(deal.world(), state))


class TheNightsAgree(SolverTest):

    def test_with_the_new_rules(self):
        for seed, night, must in (
                (2854, 2, ND),
                (912, 3, ("NoDashii", "Mathematician", "Courtier",
                          "Sweetheart", "Philosopher")),
                (1282, 2, ("NoDashii", "Mathematician", "Courtier",
                           "Sweetheart", "Philosopher")),
                (2344, 2, ("Vigormortis", "Poisoner", "Innkeeper",
                           "Flowergirl", "Oracle"))):
            with self.subTest(seed=seed):
                deal, heard, _state = game(seed, must)
                got = nightwalk.walk(deal, night, nightwalk.hidden_from(
                    deal, night, heard))
                self.assertEqual(set(got.died),
                                 set(deal.died_on(f"N{night}")))
                self.assertFalse(got.untold)


def board(claims, events, infos=(), days=(1,)):
    return {"n_players": len(claims),
            "players": [{"claim": c, "events": events.get(i, [])}
                        for i, c in enumerate(claims)],
            "infos": list(infos), "days_done": list(days),
            "script": {"name": "Tinker", "characters": [
                "chef", "empath", "washerwoman", "investigator",
                "undertaker", "sage", "courtier", "gambler", "tinker",
                "moonchild", "witch", "imp"]}}


TOWN = ["Chef", "Empath", "Tinker", "Washerwoman", "Undertaker", "Sage",
        "Courtier", "Investigator"]
NAMED = {"type": "CourtierChoice", "night": 1, "player": 6, "role": "Tinker"}


class BothLanguagesAgree(SolverTest):

    def js(self, payloads):
        node = shutil.which("node")
        if node is None:
            self.skipTest("no node")
        script = ("import {solveBoard} from './js/api.mjs';"
                  "console.log(JSON.stringify(JSON.parse(process.argv[1])"
                  ".map(p => { const r = solveBoard(p);"
                  " return r.error ? {error: r.error} : {valid: r.valid,"
                  " rows: r.rows.map(x => [x.evil_pct, x.demon_pct])};})))")
        got = subprocess.run([node, "--input-type=module", "-e", script,
                              json.dumps(payloads)], cwd=ROOT,
                             capture_output=True, text=True, timeout=600)
        self.assertEqual(got.returncode, 0, got.stderr)
        return json.loads(got.stdout)

    def test_the_tinker(self):
        boards = [board(TOWN, {2: ["N1"]}),
                  board(TOWN, {2: ["N2"], 0: ["N2"]}, days=(1, 2)),
                  board(TOWN, {2: ["N2"], 0: ["N2"]}, [NAMED], days=(1, 2))]
        mine = [app.run_solve(json.loads(json.dumps(b))) for b in boards]
        # On night one it may go; drunk for the Courtier it does not.
        self.assertGreater(mine[0]["valid"], 0)
        self.assertGreater(mine[1]["valid"], mine[2]["valid"])
        for one, theirs in zip(mine, self.js(boards)):
            self.assertEqual(theirs["valid"], one["valid"])
            for (evil, demon), row in zip(theirs["rows"], one["rows"]):
                self.assertAlmostEqual(evil, row["evil_pct"], places=6)
                self.assertAlmostEqual(demon, row["demon_pct"], places=6)

    def test_the_assassin_ends_the_tea_ladys_guard(self):
        bmr = ["grandmother", "sailor", "chambermaid", "exorcist",
               "innkeeper", "gambler", "gossip", "courtier", "professor",
               "minstrel", "tealady", "pacifist", "fool", "tinker",
               "moonchild", "goon", "lunatic", "godfather",
               "devilsadvocate", "assassin", "mastermind", "zombuul",
               "pukka", "shabaloth", "po"]
        claims = ["Tinker", "TeaLady", "Chambermaid", "Fool", "Gambler",
                  "Minstrel", "Pacifist", "Professor"]
        both = board(claims, {0: ["N2"], 2: ["N2"]}, days=(1, 2))
        one = board(claims, {0: ["N2"]}, days=(1, 2))
        for b in (both, one):
            b["script"]["characters"] = bmr
        mine = [app.run_solve(json.loads(json.dumps(b)))
                for b in (both, one)]
        for a, theirs in zip(mine, self.js([both, one])):
            self.assertNotIn("error", theirs)
            self.assertGreater(a["valid"], 0)
            self.assertEqual(theirs["valid"], a["valid"])
            for (evil, demon), row in zip(theirs["rows"], a["rows"]):
                self.assertAlmostEqual(evil, row["evil_pct"], places=6)
                self.assertAlmostEqual(demon, row["demon_pct"], places=6)

    def test_on_games_only_the_new_rules_keep(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("no node")
        cases = []
        for seed, must in KEPT[:3]:
            rng = random.Random(seed)
            script = play_games.an_awkward_script(rng, must_have=must)
            case = make_fixtures.played(
                f"stelle-126-{seed}", script, seed,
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
