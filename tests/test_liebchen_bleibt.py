"""A Sweetheart's player stays drunk when she is brought back (Patrick,
24.12.2026): "from now on" is for good, whoever raises her."""

import pathlib
import random
import sys
import unittest

from helpers import SolverTest                    # sets up the import path

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent
                       / "tools"))
import nightwalk                                   # noqa: E402
import play_games                                  # noqa: E402
import simulate                                    # noqa: E402


class HerPlayerStaysDrunk(SolverTest):

    def setUp(self):
        # Dead on night 2, brought up by the Shabaloth on night 3.
        rng = random.Random(896)
        script = play_games.an_awkward_script(
            rng, must_have=("PlagueDoctor", "Summoner"))
        self.deal, self.heard = simulate.play(
            [7, 8, 9, 10, 11][896 % 5], rng, nights=4, script=script)
        self.seat = self.deal.roles.index("Sweetheart")
        self.drunk = (self.seat + 1) % self.deal.n

    def test_the_game_is_the_one_meant(self):
        self.assertIn("N2", self.deal.deaths_of(self.seat))
        self.assertIsNotNone(self.deal.back_at(self.seat, "N3"))

    def test_drunk_from_her_death_on_and_after_her_return(self):
        self.assertNotIn(self.drunk, simulate.droisoned_at(self.deal, 1))
        for night in range(2, self.deal.nights_played + 1):
            self.assertIn(self.drunk,
                          simulate.droisoned_at(self.deal, night), night)

    def test_the_walk_agrees(self):
        for night in range(2, self.deal.nights_played + 1):
            hidden = nightwalk.hidden_from(self.deal, night, self.heard)
            got = nightwalk.walk(self.deal, night, hidden)
            self.assertEqual(set(got.died),
                             set(self.deal.died_on(f"N{night}")), night)
            self.assertFalse(got.untold, night)


if __name__ == "__main__":
    unittest.main()
