"""Stelle 120 (found 19.11.2026, fixed 10.12.2026): a No Dashii that a tea
party turns into something else, and a Professor beside it later that
night.

Seed 92 of the Hatter's line: the No Dashii (seat 3) kills the Hatter in
night 2, and at the party straight after the Demons' turn (546) it
chooses the Vigormortis. Its Townsfolk neighbours were poisoned until
then, and the Professor (seat 1) raises the Town Crier at 640, sober.
The impairment plan settles whole nights, and the sources a turn before
the party saw (`impairment._before_a_party`) came in forced: the
Professor was poisoned all night, his raising could not be, and the
world that really happened was thrown out.

Those sources are on offer now, never forced, in Python and JavaScript.
"""
import json
import pathlib
import random
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent
                       / "tools"))
from helpers import SolverTest                    # sets up the import path

import botc.solver as S                           # noqa: E402
from botc import impairment                       # noqa: E402
from botc.info import GameState                   # noqa: E402
from botc.worlds import TeaParty, Timeline        # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED = 92


def game(seed=SEED):
    import claims as C
    import play_games
    import simulate
    rng = random.Random(seed)
    script = play_games.an_awkward_script(rng, must_have=("Hatter",))
    n = [7, 8, 9, 10, 11][seed % 5]
    deal, heard = simulate.play(n, rng, nights=4, script=script)
    cl, wk, _ = C.claims_for(deal, rng, script=script)
    st = GameState(n_players=n, script=script, claims=cl, wakes=wk,
                   infos=list(heard), votes=dict(deal.votes),
                   nominations=dict(deal.nominations), **deal.record())
    return deal, st


class TheGame(SolverTest):

    def test_it_is_the_one_described(self):
        deal, st = game()
        self.assertEqual((deal.roles[1], deal.roles[3], deal.roles[5]),
                         ("Professor", "NoDashii", "Hatter"))
        self.assertIn("N2", st.died_at(5))
        self.assertEqual(deal.tea_made.get((3, 2)), "Vigormortis")
        self.assertIn(6, st.resurrections)

    def test_the_true_world_is_kept(self):
        deal, st = game()
        self.assertIsNotNone(S.explanation_cost(deal.world(), st))


class TheSourcesBeforeTheParty(SolverTest):

    def test_are_on_offer(self):
        deal, st = game()
        view = Timeline(deal.world(),
                        (TeaParty(phase="N2", seat=3, role="Vigormortis",
                                  side="evil", slot=546),))
        st._epoch = None
        got = [s for s in impairment.sources_on(view, st, 2)
               if s.name.startswith("No Dashii")]
        self.assertTrue(got)
        self.assertFalse(any(s.unavoidable() for s in got))


class BothLanguagesAgree(SolverTest):
    """The board is too big to count exactly (over 600,000 legal worlds),
    so the true world's cost is compared, as for Stelle 111."""

    def test_on_the_true_world(self):
        import play_games
        from make_fixtures import played
        deal, st = game()
        rng = random.Random(SEED)
        script = play_games.an_awkward_script(rng, must_have=("Hatter",))
        payload = played("s92", script, SEED, [7, 8, 9, 10, 11][SEED % 5],
                         4, rng=rng)["payload"]
        js = ("import {readBoard} from './js/api.mjs';"
              "import {explanationCost} from './js/scoring.mjs';"
              "import {World} from './js/worlds.mjs';"
              "const [p, roles, believes]=JSON.parse(process.argv[1]);"
              "const {state}=readBoard(p);"
              "console.log(JSON.stringify(explanationCost("
              "new World(roles, believes), state)));")
        got = subprocess.run(
            ["node", "--input-type=module", "-e", js,
             json.dumps([payload, list(deal.roles),
                         list(deal.world().believes)])],
            cwd=ROOT, capture_output=True, text=True, timeout=600)
        self.assertEqual(got.returncode, 0, got.stderr)
        from_js = json.loads(got.stdout)
        from_py = S.explanation_cost(deal.world(), st)
        self.assertIsNotNone(from_js)
        self.assertAlmostEqual(from_js, from_py, places=6)


if __name__ == "__main__":
    unittest.main()
