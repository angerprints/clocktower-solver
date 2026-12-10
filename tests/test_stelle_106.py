"""Stelle 106 (03.11.2026): the Farmer's heir and the Barber on one night.

On the night sheet the Barber's swap is at 590 and the Farmer at 690:
"If a Farmer died tonight, choose another good player and make them the
Farmer." So the heir is chosen from the board the swap left. The
simulator chose it first, before the swap, and then had to keep the
fresh heir out of the swap, or the swap would hand it a character the
dawn overwrote (Stelle 5, seed 1931). Now it chooses at the Farmer's
place, after the Barber and the Huntsman, and a seat the Demon swapped
may be made the Farmer. The solver stamps the heir at dawn already,
after every swap of the night, and needs nothing.
"""
import pathlib
import random
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent
                       / "tools"))
from helpers import SolverTest                    # sets up the import path

import botc.solver as S                           # noqa: E402
from botc.info import BecameInfo, GameState       # noqa: E402

MUST = ("Barber", "Farmer", "PitHag")


def game(seed, must=MUST):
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


class TheHeirIsChosenAfterTheSwap(SolverTest):

    def test_a_swapped_seat_may_be_made_the_farmer(self):
        # Seed 3364 since 10.12.2026 (2802 before, a game the simulator
        # whose Demon mostly kills good players no longer plays). The
        # Barber (seat 7) hanged on day 3; in night 4 the Demon swaps the
        # Snake Charmer (9) and the Bounty Hunter (2), and the Farmer (8)
        # dies. At 690 seat 9, a Bounty Hunter by then, is made the
        # Farmer.
        deal, heard, st = game(3364)
        self.assertEqual(deal.roles[7], "Barber")
        self.assertEqual(deal.deaths.get(7), "E3")
        self.assertEqual(deal.deaths.get(8), "N4")
        self.assertEqual(deal.barber_swaps.get(4), (9, 2))
        self.assertEqual(deal.changes[-3:],
                         [("N4", 9, "BountyHunter"), ("N4", 2, "SnakeCharmer"),
                          ("D4", 9, "Farmer")])
        self.assertTrue(any(isinstance(r, BecameInfo) and r.player == 9
                            and r.role == "Farmer" and r.night == 4
                            for r in heard))
        self.assertIsNotNone(S.explanation_cost(deal.world(), st))

    def test_the_heir_comes_after_every_swap_of_its_night(self):
        # 3364 and 8 since 10.12.2026 (2802 and 1931 before).
        for seed in (3364, 8):
            deal, _heard, _st = game(seed, MUST if seed == 3364
                                     else ("PitHag", "Farmer",
                                           "Politician"))
            with self.subTest(seed=seed):
                for i, (when, _who, what) in enumerate(deal.changes):
                    if what != "Farmer" or when[0] != "D":
                        continue
                    later = deal.changes[i + 1:]
                    self.assertFalse(any(w == f"N{when[1:]}"
                                         for w, _s, _r in later))


if __name__ == "__main__":
    unittest.main()
