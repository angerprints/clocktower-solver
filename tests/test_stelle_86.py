"""Stelle 86 (Patrick, 24.12.2026): an Engineer choosing a Demon while a
Zombuul has already died once. It becomes that Demon and is really dead, as
the board shows it: no Demon lives and good has won. So a game that goes on
says the Engineer was drunk or poisoned, or it is another world."""

import json
import pathlib
import random
import subprocess
import sys
import unittest

from helpers import SolverTest                    # sets up the import path

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import botc.solver as S                            # noqa: E402
from botc import info as I, scripts                # noqa: E402
from botc.info import GameState                    # noqa: E402
from botc.worlds import World                      # noqa: E402

IDS = ["engineer", "chef", "empath", "monk", "washerwoman", "investigator",
       "soldier", "saint", "spy", "baron", "imp", "zombuul"]
SCRIPT = scripts.from_ids("Ingenieur und Zombuul", IDS)
DRUNK = scripts.from_ids("mit Giftmischer", IDS + ["poisoner"])

#    0           1       2         3        4              5
R = ["Engineer", "Chef", "Empath", "Monk", "Washerwoman", "Saint",
     "Spy", "Zombuul"]
C = ["Engineer", "Chef", "Empath", "Monk", "Washerwoman", "Saint",
     "Soldier", "Investigator"]


def cost(over, pick="Imp", roles=R, script=SCRIPT, deaths=None):
    st = GameState(
        n_players=8, script=script, claims=dict(enumerate(C)),
        infos=[I.EngineerChoice(3, 0, roles=(pick,))],
        days_done={1, 2}, quiet_nights={2, 3}, game_over=over,
        deaths={7: ("E2",)} if deaths is None else deaths)
    return S.explanation_cost(World(tuple(roles), (None,) * 8), st)


class TheRule(SolverTest):

    def test_the_game_going_on_refuses_it(self):
        self.assertIsNone(cost(over=False))

    def test_the_game_ending_there_bears_it_out(self):
        self.assertIsNotNone(cost(over=True))

    def test_a_poisoned_engineer_changed_nothing(self):
        roles = R[:6] + ["Poisoner", "Zombuul"]
        self.assertIsNotNone(cost(over=False, roles=roles, script=DRUNK))

    def test_choosing_the_zombuul_changes_nothing(self):
        self.assertIsNotNone(cost(over=False, pick="Zombuul"))

    def test_a_zombuul_still_up_is_simply_changed(self):
        self.assertIsNotNone(cost(over=False, deaths={4: ("E2",)}))


def _play(seed):
    import claims as Cl
    import play_games
    import simulate
    rng = random.Random(seed)
    script = play_games.an_awkward_script(rng, must_have=("Engineer",
                                                          "Zombuul"))
    n = [7, 8, 9, 10, 11][seed % 5]
    deal, heard = simulate.play(n, rng, nights=5, script=script)
    raw = list(heard)
    claims, wakes, notes = Cl.claims_for(deal, rng, script=script)
    heard = Cl.told_table(deal, heard, claims, notes, deal.nights_played, seed)
    return deal, raw, GameState(
        n_players=n, script=script, claims=claims, wakes=wakes,
        infos=list(heard), votes=dict(deal.votes),
        nominations=dict(deal.nominations), **deal.record(told=True))


class TheSimulator(SolverTest):

    def test_good_wins_there_and_the_true_world_stands(self):
        import nightwalk
        for seed in (1653, 2203, 2249, 2259, 2625):
            with self.subTest(seed=seed):
                deal, raw, st = _play(seed)
                self.assertEqual(deal.ended_why, "engineer")
                self.assertTrue(st.game_over)
                self.assertIsNotNone(S.explanation_cost(deal.world(), st))
                night = deal.nights_played
                self.assertEqual(deal.died_on(f"N{night}"), set())
                got = nightwalk.walk(
                    deal, night, nightwalk.hidden_from(deal, night, raw))
                self.assertEqual((got.died, got.untold), (set(), set()))
                # Going on, only a drunk or poisoned Engineer explains it. Two
                # of the five have somebody on the board who could have done it.
                st.game_over = False
                if seed not in (2249, 2259):
                    self.assertIsNone(S.explanation_cost(deal.world(), st))


class FoundOnTheWay(SolverTest):
    """Games the two gates with the Engineer lost or replayed differently."""

    def kept(self, seed, must, nights=4):
        import claims as Cl
        import play_games
        import simulate
        rng = random.Random(seed)
        script = play_games.an_awkward_script(rng, must_have=must)
        n = [7, 8, 9, 10, 11][seed % 5]
        deal, heard = simulate.play(n, rng, nights=nights, script=script)
        claims, wakes, notes = Cl.claims_for(deal, rng, script=script)
        heard = Cl.told_table(deal, heard, claims, notes,
                              min(nights, deal.game_ends_after or nights,
                                  deal.nights_played), seed)
        st = GameState(n_players=n, script=script, claims=claims,
                       wakes=wakes, infos=list(heard),
                       votes=dict(deal.votes),
                       nominations=dict(deal.nominations),
                       **deal.record(told=True))
        self.assertIsNotNone(S.explanation_cost(deal.world(), st), seed)
        return deal

    def test_a_scarlet_woman_made_a_wraith_takes_no_star(self):
        deal = self.kept(165, ("Engineer", "Zombuul"))
        self.assertEqual(deal.changes, [("N1", 4, "Wraith")])
        self.assertEqual(deal.ended_why, "slayer")

    def test_a_dead_fang_gu_is_no_second_demon(self):
        deal = self.kept(1906, ("Engineer", "Zombuul", "ScarletWoman"))
        self.assertIn("Zombuul", [r for _p, _s, r in deal.changes])

    def test_a_philosopher_that_took_the_drunk_speaks_for_itself(self):
        self.kept(102, ("Engineer", "Zombuul", "ScarletWoman"))

    def test_on_a_masterminds_day_the_choice_changes_nothing(self):
        # The Demon, no Zombuul, is dead already and the game goes on: a
        # working Engineer choosing another Demon ends nothing.
        roles = R[:6] + ["Mastermind", "Imp"]
        script = scripts.from_ids("mit Drahtzieher", IDS + ["mastermind"])
        st = GameState(
            n_players=8, script=script, claims=dict(enumerate(C)),
            infos=[I.EngineerChoice(3, 0, roles=("Zombuul",))],
            days_done={1, 2}, quiet_nights={3}, deaths={7: ("E2",),
                                                        4: ("N2",)})
        self.assertIsNotNone(
            S.explanation_cost(World(tuple(roles), (None,) * 8), st))

    def test_a_spy_the_engineer_took_was_in_play(self):
        self.kept(1124, ("Engineer", "SnakeCharmer", "PitHag", "Barber"))

    def test_a_summoner_it_took_may_hang_before_the_third_night(self):
        self.kept(2676, ("Engineer", "Summoner", "Leviathan"))

    def test_the_leviathan_did_not_nominate_the_innkeepers_pair(self):
        self.kept(590, ("Huntsman", "Damsel", "ScarletWoman", "PitHag"))


class BothLanguagesAgree(SolverTest):

    def test_on_the_same_board_ended_and_going_on(self):
        import app

        def pay(over, ids=IDS):
            players = [{"claim": c, "events": ["X2"] if i == 7 else []}
                       for i, c in enumerate(C)]
            return {"n_players": 8, "players": players,
                    "infos": [{"type": "EngineerChoice", "night": 3,
                               "player": 0, "roles": ["Imp"]}],
                    "script": {"name": "x", "characters": ids},
                    "days_done": [1, 2], "quiet_nights": [2, 3],
                    "game_over": over}
        cases = [pay(True), pay(False), pay(False, IDS + ["poisoner"]),
                 pay(False, IDS + ["mastermind"])]
        script = ("import {solveBoard} from './js/api.mjs';"
                  "const ps=JSON.parse(process.argv[1]);"
                  "console.log(JSON.stringify(ps.map(p => {"
                  " const r = solveBoard(p); if (r.error) return r.error;"
                  " return {valid: r.valid,"
                  "  rows: r.rows.map(x => [x.evil_pct, x.demon_pct])};"
                  "})));")
        got = subprocess.run(["node", "--input-type=module", "-e", script,
                              json.dumps(cases)], cwd=ROOT,
                             capture_output=True, text=True, timeout=600)
        self.assertEqual(got.returncode, 0, got.stderr)
        seen = []
        for p, j in zip(cases, json.loads(got.stdout)):
            r = app.run_solve(p)
            self.assertNotIn("error", r)
            self.assertEqual(j["valid"], r["valid"])
            seen.append((r["valid"], round(r["rows"][7]["demon_pct"], 3)))
            for (je, jd), row in zip(j["rows"], r["rows"]):
                self.assertAlmostEqual(je, row["evil_pct"], places=6)
                self.assertAlmostEqual(jd, row["demon_pct"], places=6)
        self.assertNotEqual(seen[0], seen[1])


if __name__ == "__main__":
    unittest.main()
