"""The Storyteller executes for breaking the Cerenovus's madness (12.12.2026).

The page and the solver knew the execution for madness since October
(status "M"); the simulator never played it, so no played game asked the
solver about one. Now it does, by the readings in
claude/cerenovus-hinrichtung-lesarten.md (all Weg 1): only a player who
broke madness in the open, after a madness that was real, half the time,
as the day's execution, never one the gallows would not kill or whose
execution ends the game, drawn from a stream of its own so every other
game plays as before. And a madness execution has nobody who nominated
(G), in Python and JavaScript.
"""
import json
import pathlib
import random
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import SolverTest                    # sets up the import path

import botc.solver as S                           # noqa: E402
from botc import scripts                          # noqa: E402
from botc.info import CerenovusMadness, GameState  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SV = scripts.SECTS_AND_VIOLETS
GAMES, NIGHTS = 400, 4


def play(seed):
    import claims as C
    import simulate
    n = [7, 8, 9, 10, 11][seed % 5]
    rng = random.Random(seed)
    deal, heard = simulate.play(n, rng, nights=NIGHTS, script=SV)
    claims, wakes, _notes = C.claims_for(deal, rng, script=SV)
    state = GameState(n_players=n, script=SV, claims=claims, wakes=wakes,
                      infos=list(heard), votes=dict(deal.votes),
                      nominations=dict(deal.nominations), **deal.record())
    return deal, heard, state


class TheStorytellerExecutesForMadness(SolverTest):

    @classmethod
    def setUpClass(cls):
        cls.played = [(seed, *play(seed)) for seed in range(GAMES)]
        cls.mad = [(seed, deal, heard, state, day, seat)
                   for seed, deal, heard, state in cls.played
                   for day, seat in deal.madness_executions.items()]

    def test_it_is_played(self):
        self.assertGreater(len(self.mad), 10)

    def test_only_a_good_player_who_said_so(self):
        for seed, deal, heard, _st, day, seat in self.mad:
            with self.subTest(seed=seed, day=day):
                self.assertEqual(deal.side_at(seat, f"D{day}"), "good")
                self.assertTrue(any(
                    isinstance(row, CerenovusMadness) and row.night == day
                    and row.player == seat for row in heard))
                self.assertEqual(deal.mad_broke[day], seat)

    def test_it_is_the_days_execution(self):
        for seed, deal, _h, state, day, seat in self.mad:
            with self.subTest(seed=seed, day=day):
                self.assertEqual(deal.deaths_of(seat)[-1], f"E{day}")
                self.assertNotIn(day, deal.executions)
                self.assertNotIn(day, deal.virgin_executed)
                self.assertEqual(state.executed_on(day), seat)
                self.assertIn(f"M{day}", deal.events(seat))

    def test_never_the_saint(self):
        for seed, deal, _h, _st, day, seat in self.mad:
            with self.subTest(seed=seed, day=day):
                self.assertNotEqual(deal.role_at(seat, f"D{day}"), "Saint")

    def test_the_true_world_survives(self):
        for seed, deal, _h, state, day, _seat in self.mad:
            with self.subTest(seed=seed, day=day):
                self.assertIsNotNone(S.explanation_cost(deal.world(), state))


class EveryOtherGamePlaysAsBefore(SolverTest):
    """F Weg 1: the Storyteller's draw does not touch the game's own."""

    def test_with_it_switched_off_nothing_else_moves(self):
        import simulate
        before = {}
        for seed in range(150):
            deal, heard, _st = play(seed)
            if not deal.madness_executions:
                before[seed] = (dict(deal.deaths), repr(heard))
        keep = simulate.MADNESS_EXECUTED
        simulate.MADNESS_EXECUTED = 0.0
        try:
            for seed, (deaths, said) in before.items():
                deal, heard, _st = play(seed)
                with self.subTest(seed=seed):
                    self.assertEqual(dict(deal.deaths), deaths)
                    self.assertEqual(repr(heard), said)
        finally:
            simulate.MADNESS_EXECUTED = keep
        self.assertGreater(len(before), 100)


def a_payload(events_of_the_soldier):
    """Seven seats on a script like Trouble Brewing with a Leviathan and
    a Cerenovus: the Leviathan (seat 7) the only one to nominate on day 1,
    the Soldier (seat 4) executed that day."""
    from make_fixtures import ids
    ids_ = ["banshee", "sage", "chef", "empath", "farmer", "undertaker",
            "monk", "ravenkeeper", "slayer", "soldier", "bountyhunter",
            "cultleader", "king", "butler", "drunk", "recluse", "saint",
            "poisoner", "spy", "scarletwoman", "mezepheles", "cerenovus",
            "imp", "leviathan", "yaggababble"]
    script = scripts.from_ids("Like Trouble Brewing, with a Cerenovus", ids_)
    roles = ["Chef", "Empath", "Monk", "Soldier", "Undertaker", "Cerenovus",
             "Leviathan"]
    players = []
    for seat, role in enumerate(roles):
        players.append({"claim": role,
                        "events": events_of_the_soldier if seat == 3 else [],
                        "nominated": [1] if seat == 6 else []})
    payload = {"n_players": 7, "players": players, "days_done": [1],
               "infos": [{"type": "LeviathanAnnounced", "night": 1,
                          "player": 0}],
               "script": {"name": script.name, "characters": ids(script)}}
    return payload, roles


def python_cost(payload, roles):
    import app
    from botc.worlds import World
    got = []
    real = app.analyze

    def keep(state, **kw):
        got.append(state)
        return real(state, **kw)
    app.analyze = keep
    try:
        app.run_solve(json.loads(json.dumps(payload)))
    finally:
        app.analyze = real
    return S.explanation_cost(World(tuple(roles), (None,) * len(roles)),
                              got[0])


def js_cost(payload, roles):
    js = ("import {readBoard} from './js/api.mjs';"
          "import {explanationCost} from './js/scoring.mjs';"
          "import {World} from './js/worlds.mjs';"
          "const [p, roles]=JSON.parse(process.argv[1]);"
          "const {state}=readBoard(p);"
          "console.log(JSON.stringify(explanationCost("
          "new World(roles, roles.map(() => null)), state)));")
    got = subprocess.run(["node", "--input-type=module", "-e", js,
                          json.dumps([payload, roles])],
                         cwd=ROOT, capture_output=True, text=True,
                         timeout=600)
    if got.returncode:
        raise AssertionError(got.stderr)
    return json.loads(got.stdout)


class NobodyNominatedAMadnessExecution(SolverTest):
    """G Weg 1. The Leviathan "nominates and executes" the Soldier and good
    wins — so with one nominator on the day, the town's execution of the
    Soldier says the Leviathan or the Soldier was not working. The
    Storyteller's execution for madness was nobody's nomination."""

    def test_the_storytellers_execution_costs_nothing(self):
        payload, roles = a_payload(["M1"])
        self.assertEqual(python_cost(payload, roles), 1.0)
        self.assertEqual(js_cost(payload, roles), 1.0)

    def test_the_towns_execution_still_does(self):
        payload, roles = a_payload(["X1"])
        py = python_cost(payload, roles)
        self.assertNotEqual(py, 1.0)
        self.assertEqual(js_cost(payload, roles), py)


class ThePageReadsAPlayedOneTheSame(SolverTest):

    def test_python_and_javascript_agree(self):
        import app
        from make_fixtures import played
        for seed in range(GAMES):
            n = [7, 8, 9, 10, 11][seed % 5]
            payload = played(f"m{seed}", SV, seed, n, NIGHTS)["payload"]
            if any(e.startswith("M") for p in payload["players"]
                   for e in p["events"]):
                break
        else:
            self.fail("no played board with an execution for madness")
        py = app.run_solve(json.loads(json.dumps(payload)))
        js = ("import {solveBoard} from './js/api.mjs';"
              "const r=solveBoard(JSON.parse(process.argv[1]),"
              "{maxWorlds: 600000});"
              "console.log(JSON.stringify([r.valid, r.sampled]));")
        got = subprocess.run(["node", "--input-type=module", "-e", js,
                              json.dumps(payload)], cwd=ROOT,
                             capture_output=True, text=True, timeout=900)
        self.assertEqual(got.returncode, 0, got.stderr)
        valid, sampled = json.loads(got.stdout)
        self.assertGreater(py["valid"], 0)
        if not py["sampled"] and not sampled:
            self.assertEqual(valid, py["valid"])


if __name__ == "__main__":
    unittest.main()
