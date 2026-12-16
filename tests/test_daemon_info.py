"""At Patrick's table the Demon bluffs information (14./15.12.2026).

Patrick: the Demon rather claims a character with information than its
Minions do. The simulator plays it since 14.12.2026 (70 % when one of its
bluffs has some, `tests/claims.py`), and the solver knows it since
15.12.2026: a lying Demon's claim of such a character makes a world
likelier, any other claim less likely, by how much depends on the script's
share of such characters (`demon_bluff_odds`). Measured beforehand, in
memory (`messung/hauptziel/daemon_info.py`).

One list of those characters and one rate, in Python and JavaScript, and
the simulator takes both from the solver.
"""
import json
import pathlib
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import SolverTest                    # sets up the import path

import botc.solver as S                           # noqa: E402
from botc import scripts                          # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAMES = ["TROUBLE_BREWING", "BAD_MOON_RISING", "SECTS_AND_VIOLETS"]


def node(source, *args):
    got = subprocess.run(["node", "--input-type=module", "-e", source,
                          *args], cwd=ROOT, capture_output=True, text=True,
                         timeout=900)
    if got.returncode:
        raise AssertionError(got.stderr)
    return json.loads(got.stdout)


class OneListOneRate(SolverTest):

    def test_both_languages_name_the_same_characters(self):
        js = node("import {infoCharacters} from './js/report.mjs';"
                  "console.log(JSON.stringify([...infoCharacters()]));")
        self.assertEqual(sorted(js), sorted(S.info_characters()))
        self.assertIn("Grandmother", js)
        self.assertNotIn("Gambler", js)          # a choice, not information
        self.assertNotIn("Banshee", js)          # tells the town

    def test_both_languages_give_the_same_odds(self):
        js = node("import {demonBluffOdds} from './js/report.mjs';"
                  "import * as s from './js/scripts.mjs';"
                  f"console.log(JSON.stringify({json.dumps(NAMES)}"
                  ".map(n => demonBluffOdds(s[n]))));")
        for name, (info, other) in zip(NAMES, js):
            py = S.demon_bluff_odds(getattr(scripts, name))
            self.assertAlmostEqual(info, py[0], places=12)
            self.assertAlmostEqual(other, py[1], places=12)

    def test_the_odds(self):
        """Few such characters (Bad Moon Rising has two) make the claim of
        one telling, many (Sects & Violets) make the other claims so."""
        tb, bmr, sv = (S.demon_bluff_odds(getattr(scripts, n))
                       for n in NAMES)
        self.assertAlmostEqual(tb[0], 1.67, places=2)
        self.assertAlmostEqual(tb[1], 0.40, places=2)
        self.assertAlmostEqual(bmr[0], 2.64, places=2)
        self.assertAlmostEqual(bmr[1], 0.78, places=2)
        self.assertAlmostEqual(sv[0], 1.37, places=2)
        self.assertAlmostEqual(sv[1], 0.33, places=2)

    def test_no_such_rate_no_odds(self):
        keep = S.DEMON_TAKES_INFO
        S.DEMON_TAKES_INFO = 0.0
        try:
            self.assertEqual(S.demon_bluff_odds(scripts.TROUBLE_BREWING),
                             (1.0, 1.0))
        finally:
            S.DEMON_TAKES_INFO = keep

    def test_the_simulator_takes_the_solvers(self):
        import claims as C
        self.assertIs(C.INFO_CHARACTERS, S.info_characters())
        self.assertEqual(C.DEMON_TAKES_INFO, S.DEMON_TAKES_INFO)
        self.assertIn("DEMON_TAKES_INFO", S.PRIOR_RANGES)


class TheSolverKnowsIt(SolverTest):

    def test_the_grandmother_is_suspected_more(self):
        """The Grandmother and the Chambermaid are the two Bad Moon Rising
        characters with information: with the table habit, each is likelier
        the Demon than without it, and the others less."""
        import app
        from test_bluff_preis import bmr_case
        case = bmr_case()
        keep = S.DEMON_TAKES_INFO
        try:
            S.DEMON_TAKES_INFO = 0.0
            before = [r["demon_pct"] for r in app.run_solve(case)["rows"]]
            S.DEMON_TAKES_INFO = keep
            after = [r["demon_pct"] for r in app.run_solve(case)["rows"]]
        finally:
            S.DEMON_TAKES_INFO = keep
        self.assertGreater(after[0], before[0])      # Grandmother
        self.assertGreater(after[2], before[2])      # Chambermaid
        self.assertLess(after[1], before[1])         # Sailor

    def test_python_and_javascript_agree(self):
        import app
        from test_bluff_preis import bmr_case
        case = bmr_case()
        js = node("import {solveBoard} from './js/api.mjs';"
                  "const r=solveBoard(JSON.parse(process.argv[1]));"
                  "console.log(JSON.stringify(r.error ? r.error : {"
                  " valid: r.valid,"
                  " rows: r.rows.map(x => [x.evil_pct, x.demon_pct])}));",
                  json.dumps(case))
        py = app.run_solve(case)
        self.assertNotIsInstance(js, str, js)
        self.assertEqual(js["valid"], py["valid"])
        for (je, jd), row in zip(js["rows"], py["rows"]):
            self.assertAlmostEqual(je, row["evil_pct"], places=6)
            self.assertAlmostEqual(jd, row["demon_pct"], places=6)


if __name__ == "__main__":
    unittest.main()
