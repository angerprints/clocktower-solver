"""A Philosopher that died and came back is a new one: its old choice is
gone (Stelle 69), and whoever it had drunk with it is sober again
(24.12.2026, seed 936: the Professor raised it on night 2, and the real
Banshee's death on night 4 was announced)."""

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
import play_games                                  # noqa: E402
import botc.solver as S                            # noqa: E402
from botc.info import (BansheeAnnounced, GameState,  # noqa: E402
                       PhilosopherChoice)
from botc.worlds import World                      # noqa: E402

GATE = ("Sweetheart", "Shabaloth", "Professor")
ROLES = ["Philosopher", "Banshee", "Professor", "Chef", "Empath",
         "Poisoner", "Imp"]


class ItsDrunkIsSoberAgain(SolverTest):

    def drunk_on(self, night, **kw):
        rng = random.Random(936)
        script = play_games.an_awkward_script(rng, must_have=GATE)
        keys = set(script.keys)
        self.assertLessEqual({"Philosopher", "Banshee", "Professor"}, keys)
        st = GameState(n_players=7, script=script,
                       claims=dict(enumerate(ROLES)),
                       infos=[PhilosopherChoice(1, 0, role="Banshee"),
                              BansheeAnnounced(4, 1)],
                       days_done={1, 2, 3, 4}, **kw)
        return S.a_philosopher_drunks_whoever_had_it(
            World(tuple(ROLES), (None,) * 7), st, night)

    def test_drunk_while_it_lives(self):
        for night in (1, 2, 3, 4):
            self.assertTrue(self.drunk_on(night), night)

    def test_sober_once_it_came_back(self):
        kw = dict(deaths={0: ("E1",)}, resurrections={0: ("N2",)})
        self.assertTrue(self.drunk_on(1, **kw))
        for night in (3, 4):
            self.assertFalse(self.drunk_on(night, **kw), night)


class BothLanguagesAgree(SolverTest):

    def test_on_the_game_it_was_found_in(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("no node")
        rng = random.Random(936)
        script = play_games.an_awkward_script(rng, must_have=GATE)
        case = make_fixtures.played("philosoph-zurueck-936", script, 936, 8,
                                    4, rng=rng)
        case["expect"] = make_fixtures.answer(
            json.loads(json.dumps(case["payload"])))
        self.assertGreater(case["expect"]["valid"], 0)
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as f:
            json.dump({"note": "", "places": make_fixtures.PLACES,
                       "cases": [case]}, f)
        got = subprocess.run([node, str(ROOT / "js" / "dump_solve.mjs"),
                              f.name], capture_output=True, text=True,
                             timeout=600)
        self.assertEqual(got.returncode, 0, got.stderr)
        js = json.loads(got.stdout)["philosoph-zurueck-936"]
        self.assertEqual(js["valid"], case["expect"]["valid"])
        for mine, theirs in zip(case["expect"]["rows"], js["rows"]):
            for key in ("evil_pct", "demon_pct"):
                self.assertAlmostEqual(mine[key], theirs[key], places=3)


if __name__ == "__main__":
    unittest.main()
