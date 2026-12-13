"""The strict reading of quiet nights (13.12.2026).

Every kill a Shabaloth does not make needs its own reason: one shield no
longer covers both. A Pukka's victim was poisoned by it since last night,
so its own ability saves nobody. With it two things the strict reading
needs to keep true worlds: a Grandmother killed outright needs nothing of
her grief, and a Goon chosen second stops the Shabaloth's second kill.

Measured first in memory (messung/stille_streng.py, claude/stille-streng-
lesarten.md): Bad Moon Rising, 450 games, the Demon in front 195.6 ->
202.9 (ties shared), and no true world lost in 9,000 games.

Each board here in Python and in JavaScript, by the page's own reader.
"""
import json
import pathlib
import shutil
import subprocess
import unittest
from unittest import mock

from helpers import SolverTest                    # sets up the import path

import app                                        # noqa: E402
from botc import scripts                          # noqa: E402
from botc import solver as S                      # noqa: E402
from botc.worlds import World                     # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
BMR = scripts.BAD_MOON_RISING


class _Built(Exception):
    pass


def board(roles, events=None, quiet=(), done=(1,)):
    """Every seat claims what it is; `events` by seat."""
    events = events or {}
    return {"n_players": len(roles), "allow_good_lies": False,
            "players": [{"claim": r, "events": events.get(i, [])}
                        for i, r in enumerate(roles)],
            "infos": [], "quiet_nights": list(quiet), "days_done": list(done),
            "script": {"name": BMR.name, "characters": list(BMR.keys)}}


def in_python(payload, roles):
    got = {}

    def keep(state, *args, **kwargs):
        got["state"] = state
        raise _Built
    with mock.patch.object(app, "analyze", keep):
        try:
            reply = app.run_solve(json.loads(json.dumps(payload)))
        except _Built:
            return S.explanation_cost(
                World(tuple(roles), (None,) * len(roles)), got["state"])
    raise AssertionError(reply)


def in_js(payload, roles):
    js = ("import {readBoard} from './js/api.mjs';"
          "import {explanationCost} from './js/scoring.mjs';"
          "import {World} from './js/worlds.mjs';"
          "const [p, roles] = JSON.parse(process.argv[1]);"
          "const {state} = readBoard(p);"
          "console.log(JSON.stringify(explanationCost("
          "new World(roles, roles.map(() => null)), state)));")
    got = subprocess.run(["node", "--input-type=module", "-e", js,
                          json.dumps([payload, roles])], cwd=ROOT,
                         capture_output=True, text=True, timeout=300)
    if got.returncode:
        raise AssertionError(got.stderr)
    return json.loads(got.stdout)


#         0            1         2          3            4         5           6
SHAB = ["Chambermaid", "Gossip", "Gambler", "Professor", "Tinker", "Godfather",
        "Shabaloth"]
FOOL = ["Fool", "Chambermaid", "Gossip", "Gambler", "Tinker", "Godfather",
        "Shabaloth"]
PUKKA = ["Fool", "Chambermaid", "Gossip", "Gambler", "Tinker", "Godfather",
         "Pukka"]


@unittest.skipUnless(NODE, "Node is not installed")
class BothLanguages(SolverTest):

    def both(self, payload, roles):
        py = in_python(payload, roles)
        js = in_js(payload, roles)
        if py is None:
            self.assertIsNone(js)
        else:
            self.assertAlmostEqual(js, py, places=9)
        return py

    def test_a_shabaloth_that_killed_one_owes_the_other(self):
        """Nobody could have kept its second kill off anyone."""
        self.assertIsNone(self.both(board(SHAB, {0: ["N2"]}), SHAB))

    def test_a_corpse_can_take_the_second(self):
        """Aimed at somebody already dead: the corpse's price."""
        got = self.both(board(SHAB, {1: ["X1"], 0: ["N2"]}), SHAB)
        self.assertIsNotNone(got)
        self.assertLess(got, 1.0)

    def test_a_goon_chosen_second_stops_it(self):
        roles = SHAB[:4] + ["Goon"] + SHAB[5:]
        self.assertEqual(self.both(board(roles, {0: ["N2"]}), roles), 1.0)

    def test_one_fool_does_not_cover_a_quiet_night(self):
        self.assertIsNone(self.both(board(FOOL, quiet=(2,)), FOOL))

    def test_a_fool_and_a_corpse_do(self):
        got = self.both(board(FOOL, {1: ["X1"]}, quiet=(2,)), FOOL)
        self.assertIsNotNone(got)

    def test_the_pukkas_victim_saves_nobody_by_its_own_ability(self):
        """The Fool it poisoned dies, so the Fool's free death no longer
        explains the night for nothing: only the Pukka itself stopped,
        at that price."""
        got = self.both(board(PUKKA, quiet=(2,)), PUKKA)
        self.assertIsNotNone(got)
        self.assertLess(got, 1.0)

    def test_a_grandmother_taken_beside_her_grandchild(self):
        """Both killed outright: nothing is asked of her grief, so she
        need not have been impaired."""
        from botc.info import GrandmotherInfo
        roles = ["Grandmother", "Chambermaid", "Gossip", "Gambler", "Tinker",
                 "Godfather", "Shabaloth"]
        payload = board(roles, {0: ["N2"], 1: ["N2"]})
        payload["infos"] = [{"type": "GrandmotherInfo", "night": 1, "player": 0,
                             "target": 1, "role": "Chambermaid"}]
        self.assertTrue(GrandmotherInfo)
        self.assertEqual(self.both(payload, roles), 1.0)


if __name__ == "__main__":
    unittest.main()
