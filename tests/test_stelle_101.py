"""Stelle 101 (02.11.2026): a Philosopher somebody made later chooses.

Patrick: "ein Philo, welcher durch das Grubenweib erschaffen wurde, darf in
der nächsten Nacht aktiv werden" — the rule of Stelle 100: a character
made later in the night acts that night only if its place comes after;
the Philosopher's (100) comes before the Pit-Hag's (280), the Barber's
and the Huntsman's, so one made by them chooses the night after. In the
simulator it never chose at all.

Found on the way (seed 171): the simulator's Chambermaid did not count a
Philosopher waking to choose after the first night.
"""
import random
import sys
import pathlib
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent
                       / "tools"))
from helpers import SolverTest                    # sets up the import path

import botc.solver as S                           # noqa: E402
from botc.info import GameState, PhilosopherChoice  # noqa: E402

# seed: the characters its gate line asks for. Each has a Philosopher made
# later that chose on a later night.
# 319, 116 and 403 since 20.11.2026 (171, 54 and 152 before): the
# simulator's Demon mostly kills good players now and plays them otherwise.
# 340 since 16.12.2026 (319 before): Patrick's table behaviour.
PLAYED = {340: ("PitHag", "Philosopher"),
          32: ("PitHag", "Philosopher"),
          116: ("Huntsman", "Damsel", "Philosopher"),
          403: ("Barber", "Philosopher")}


def game(seed, must):
    import claims as C
    import play_games
    import simulate
    rng = random.Random(seed)
    script = play_games.an_awkward_script(rng, must_have=must)
    n = [7, 8, 9, 10, 11][seed % 5]
    deal, heard = simulate.play(n, rng, nights=4, script=script)
    cl, wk, _ = C.claims_for(deal, rng, script=script)
    st = GameState(n_players=n, script=script, claims=cl, wakes=wk,
                   infos=list(heard), votes=dict(deal.votes),
                   nominations=dict(deal.nominations), **deal.record())
    return deal, heard, st


class AMadePhilosopherChooses(SolverTest):

    def test_on_a_later_night_and_the_true_world_is_kept(self):
        for seed, must in PLAYED.items():
            deal, heard, st = game(seed, must)
            with self.subTest(seed=seed):
                late = [h for h in heard if isinstance(h, PhilosopherChoice)
                        and h.night > 1]
                self.assertTrue(late)
                for row in late:
                    # Made, not dealt — and on an earlier night.
                    self.assertNotEqual(deal.roles[row.player], "Philosopher")
                    self.assertTrue(any(
                        who == row.player and what == "Philosopher"
                        and int(when[1:]) < row.night
                        for when, who, what in deal.changes))
                self.assertIsNotNone(S.explanation_cost(deal.world(), st))



class AMadePhilosopherSwapsTheNightItChooses(SolverTest):
    """24.12.2026: a Philosopher the Huntsman made on night 3 takes the
    Snake Charmer on night 4, at its place near the front of the night,
    and swaps with the Fang Gu at the charmer's turn the same night (seed
    116). The swap rule asked for the ability as the night began and found
    none. Python and JavaScript must say the same of the board."""

    def test_python_and_javascript_agree(self):
        import json
        import shutil
        import subprocess
        import tempfile
        import make_fixtures
        import play_games
        node = shutil.which("node")
        if node is None:
            self.skipTest("no node")
        rng = random.Random(116)
        script = play_games.an_awkward_script(
            rng, must_have=PLAYED[116])
        case = make_fixtures.played("stelle-101-swap-116", script, 116, 8,
                                    4, rng=rng)
        case["expect"] = make_fixtures.answer(
            json.loads(json.dumps(case["payload"])))
        self.assertGreater(case["expect"]["valid"], 0)
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as f:
            json.dump({"note": "", "places": make_fixtures.PLACES,
                       "cases": [case]}, f)
        root = pathlib.Path(__file__).resolve().parent.parent
        got = subprocess.run([node, str(root / "js" / "dump_solve.mjs"),
                              f.name], capture_output=True, text=True,
                             timeout=600)
        self.assertEqual(got.returncode, 0, got.stderr)
        js = json.loads(got.stdout)["stelle-101-swap-116"]
        self.assertEqual(js["valid"], case["expect"]["valid"])
        for mine, theirs in zip(case["expect"]["rows"], js["rows"]):
            for key in ("evil_pct", "demon_pct"):
                self.assertAlmostEqual(mine[key], theirs[key], places=3)


if __name__ == "__main__":
    unittest.main()
