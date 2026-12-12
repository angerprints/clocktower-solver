"""Looking back on a real game (js/review.mjs, tools/review_game.mjs).

Phase 4: a game played by real people, the grimoire opened at the end,
and every morning solved again as the table knew it. Judged the way the
table judges it (30.09.2026): was the Demon found?
"""

import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest

from helpers import SolverTest                    # sets up the import path

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE = shutil.which("node")


def node(script, *args):
    got = subprocess.run([NODE, "--input-type=module", "-e", script, *args],
                         cwd=ROOT, capture_output=True, text=True,
                         timeout=600)
    if got.returncode:
        raise AssertionError(got.stderr)
    return json.loads(got.stdout.strip().splitlines()[-1])


BOARD = {
    "n_players": 7,
    "players": [
        {"claim": "Washerwoman", "events": ["X1"]},
        {"claim": "Empath", "events": ["N2"], "voted": [1, 2]},
        {"claim": "Chef", "events": ["X2"]},
        {"claim": "Slayer"},
        {"claim": "Undertaker"},
        {"claim": "Monk"},
        {"claim": "Saint"},
    ],
    "infos": [
        {"type": "Empath", "night": 1, "player": 1, "count": 0},
        {"type": "Undertaker", "night": 2, "player": 4, "target": 0,
         "role": "Washerwoman"},
        {"type": "SlayerShot", "night": 2, "player": 3, "target": 5,
         "died": False},
    ],
    "quiet_nights": [], "days_done": [1, 2],
    "script": {"name": "Trouble Brewing", "characters": None},
}


@unittest.skipUnless(NODE, "Node is not installed")
class EachMorningAsTheTableKnewIt(SolverTest):

    @classmethod
    def setUpClass(cls):
        cls.got = node("""
            import {boardAt, lastNight} from "./js/review.mjs";
            const b = JSON.parse(process.argv[1]);
            const at = k => boardAt(b, k);
            console.log(JSON.stringify({
              last: lastNight(b),
              two: at(2), one: at(1), three: at(3)}));
        """, json.dumps(BOARD))

    def test_the_game_reaches_the_night_after_the_last_execution(self):
        self.assertEqual(self.got["last"], 3)

    def test_night_events_count_up_to_that_night(self):
        events = [p["events"] for p in self.got["two"]["players"]]
        self.assertIn("N2", events[1])

    def test_a_day_counts_only_once_it_is_over(self):
        """At dawn after night 2, day 1's execution is known and day 2's
        is not — it has not happened yet."""
        two = [p["events"] for p in self.got["two"]["players"]]
        self.assertEqual(two[0], ["X1"])
        self.assertEqual(two[2], [])
        three = [p["events"] for p in self.got["three"]["players"]]
        self.assertEqual(three[2], ["X2"])

    def test_readings_by_night_and_day_rows_by_day(self):
        kinds = [r["type"] for r in self.got["two"]["infos"]]
        self.assertEqual(kinds, ["Empath", "Undertaker"])
        kinds = [r["type"] for r in self.got["three"]["infos"]]
        self.assertIn("SlayerShot", kinds)

    def test_votes_and_finished_days_too(self):
        self.assertEqual(self.got["two"]["players"][1]["voted"], [1])
        self.assertEqual(self.got["two"]["days_done"], [1])
        self.assertEqual(self.got["one"]["days_done"], [])


@unittest.skipUnless(NODE, "Node is not installed")
class JudgedByTheDemon(SolverTest):

    def test_place_and_ties(self):
        got = node("""
            import {judge} from "./js/review.mjs";
            const rows = [10, 40, 40, 5].map((d, i) =>
              ({player: i, demon_pct: d, evil_pct: d}));
            const truth = ["Chef", "Imp", "Empath", "Poisoner"];
            const clear = ["Chef", "Empath", "Imp", "Poisoner"];
            console.log(JSON.stringify({
              level: judge({rows, valid: 1}, truth),
              behind: judge({rows, valid: 1},
                            ["Imp", "Chef", "Empath", "Poisoner"])}));
        """)
        self.assertEqual(got["level"]["demon"]["rank"], 1)
        self.assertEqual(got["level"]["demon"]["level"], 1)
        self.assertTrue(got["level"]["found"])
        self.assertEqual(got["behind"]["demon"]["rank"], 3)
        self.assertFalse(got["behind"]["found"])

    def test_a_starpass_counts_either_demon(self):
        got = node("""
            import {trueDemons} from "./js/review.mjs";
            console.log(JSON.stringify(
              trueDemons(["Imp", "Chef", "Imp", "Baron"])));
        """)
        self.assertEqual(got, [0, 2])

    def test_the_last_morning_is_not_taken_to_be_going_on(self):
        """The solver reads "the game goes on" as evidence when a Zombuul
        is on the script: two alive and no winner puts the Demon among
        the dead. A finished game's last morning is the one board that
        must not be told so (04.10.2026) — every earlier one is."""
        got = node("""
            import {review} from "./js/review.mjs";
            const seen = [];
            const solve = board => {
              seen.push(!!board.game_over);
              return {rows: [{player: 0, demon_pct: 100, evil_pct: 100}],
                      valid: 1};
            };
            const board = JSON.parse(process.argv[1]);
            review(board, ["Imp"], {solve});
            console.log(JSON.stringify(seen));
        """, json.dumps(BOARD))
        self.assertEqual(got, [False, False, True])


@unittest.skipUnless(NODE, "Node is not installed")
class ASavedGameCanBeSentOn(SolverTest):

    def test_the_tool_reads_what_the_page_saves(self):
        game = {
            "format": "clocktower-solver-game", "version": 1,
            "script": {"name": "Trouble Brewing", "author": "",
                       "characters": None, "fabled": []},
            "game": {"n": 7, "players": BOARD["players"],
                     "infos": BOARD["infos"], "quiet": [], "done": [1, 2],
                     "fabled": [],
                     "truth": ["Washerwoman", "Empath", "Chef", "Slayer",
                               "Poisoner", "Imp", "Saint"]}}
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as f:
            json.dump(game, f)
        got = subprocess.run([NODE, str(ROOT / "tools" / "review_game.mjs"),
                              f.name, "--json"], cwd=ROOT,
                             capture_output=True, text=True, timeout=600)
        self.assertEqual(got.returncode, 0, got.stderr)
        out = json.loads(got.stdout)
        self.assertEqual(out["demons"], [5])
        self.assertEqual([n["night"] for n in out["nights"]], [1, 2, 3])
        self.assertTrue(all("demon" in n for n in out["nights"]))

    def test_without_the_truth_it_says_what_to_do(self):
        game = {"format": "clocktower-solver-game", "version": 1,
                "game": {"n": 7, "players": BOARD["players"], "infos": []}}
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as f:
            json.dump(game, f)
        got = subprocess.run([NODE, str(ROOT / "tools" / "review_game.mjs"),
                              f.name], cwd=ROOT, capture_output=True,
                             text=True, timeout=60)
        self.assertEqual(got.returncode, 2)
        self.assertIn("After the game", got.stderr)


# Stelle 9 (12.12.2026): seat 5 said Monk, then Undertaker from day 3,
# and its Undertaker readings were heard only then. Seat 7 said nothing
# until day 2.
CHANGED = json.loads(json.dumps(BOARD))
CHANGED["players"][4]["claims"] = [{"day": 1, "claim": "Monk"},
                                   {"day": 3, "claim": "Undertaker"}]
CHANGED["players"][6]["claims"] = [{"day": 1, "claim": ""},
                                   {"day": 2, "claim": "Saint"}]


@unittest.skipUnless(NODE, "Node is not installed")
class AClaimCountsFromTheDayItWasSaid(SolverTest):

    @classmethod
    def setUpClass(cls):
        cls.got = node("""
            import {boardAt} from "./js/review.mjs";
            const [b, plain] = JSON.parse(process.argv[1]);
            const at = (x, k) => boardAt(x, k);
            console.log(JSON.stringify({
              b: [1, 2, 3].map(k => at(b, k)),
              plain: [1, 2, 3].map(k => at(plain, k))}));
        """, json.dumps([CHANGED, BOARD]))

    def claims(self, k):
        return [p["claim"] for p in self.got["b"][k - 1]["players"]]

    def test_the_claim_of_each_morning(self):
        self.assertEqual(self.claims(1)[4], "Monk")
        self.assertEqual(self.claims(2)[4], "Monk")
        self.assertEqual(self.claims(3)[4], "Undertaker")

    def test_no_claim_before_the_first(self):
        self.assertEqual(self.claims(1)[6], "")
        self.assertEqual(self.claims(2)[6], "Saint")

    def test_a_reading_is_heard_once_its_character_is_claimed(self):
        """The night 2 Undertaker reading is in the board of morning 3,
        not of morning 2."""
        two = [r["type"] for r in self.got["b"][1]["infos"]]
        three = [r["type"] for r in self.got["b"][2]["infos"]]
        self.assertNotIn("Undertaker", two)
        self.assertIn("Undertaker", three)

    def test_other_rows_are_not_held_back(self):
        """A public shot is no reading of a claimed character."""
        three = [r["type"] for r in self.got["b"][2]["infos"]]
        self.assertIn("SlayerShot", three)
        self.assertIn("Empath", [r["type"] for r in self.got["b"][0]["infos"]])

    def test_without_a_history_nothing_changes(self):
        for k in (1, 2, 3):
            with self.subTest(morning=k):
                got = self.got["plain"][k - 1]
                self.assertEqual([p["claim"] for p in got["players"]],
                                 [p["claim"] for p in BOARD["players"]])
        two = [r["type"] for r in self.got["plain"][1]["infos"]]
        self.assertIn("Undertaker", two)

    def test_the_seats_claim_now_is_the_last_one(self):
        """The dropdown corrects the claim on the seat now; the history's
        last entry follows it."""
        fixed = json.loads(json.dumps(CHANGED))
        fixed["players"][4]["claim"] = "Ravenkeeper"
        got = node("""
            import {boardAt} from "./js/review.mjs";
            const b = JSON.parse(process.argv[1]);
            console.log(JSON.stringify([boardAt(b, 2).players[4].claim,
                                        boardAt(b, 3).players[4].claim]));
        """, json.dumps(fixed))
        self.assertEqual(got, ["Monk", "Ravenkeeper"])

    def test_the_solver_reads_a_board_with_a_history(self):
        import app
        board = json.loads(json.dumps(CHANGED))
        del board["script"]                       # Trouble Brewing
        reply = app.run_solve(board)
        self.assertNotIn("error", reply)
        self.assertGreater(reply["valid"], 0)


if __name__ == "__main__":
    unittest.main()
