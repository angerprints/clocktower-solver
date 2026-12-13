"""Stelle 93 (found 28.10.2026, fixed 12.12.2026): a board nothing fits
unless a good player lies.

The page let no good player lie unless asked, so a game where an Outsider
hid behind a Townsfolk claim left it empty: "Nothing fits", and nothing to
go on. Now the page asks once more with good lies allowed and says so
(`good_lies` in the reply), in Python (`app.run_solve`) and in the
browser (`solveBoard`). Seed 146 of Trouble Brewing, seven players, three
nights, is such a game.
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

from botc import scripts                          # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED = 146


def payload():
    from make_fixtures import played
    rng = random.Random(SEED)
    return played(f"s{SEED}", scripts.TROUBLE_BREWING, SEED, 7, 3,
                  rng=rng)["payload"]


def in_js(board):
    js = ("import {solveBoard} from './js/api.mjs';"
          "const r=solveBoard(JSON.parse(process.argv[1]));"
          "console.log(JSON.stringify([r.valid, !!r.good_lies]));")
    got = subprocess.run(["node", "--input-type=module", "-e", js,
                          json.dumps(board)], cwd=ROOT,
                         capture_output=True, text=True, timeout=600)
    assert got.returncode == 0, got.stderr
    return json.loads(got.stdout)


class ABoardNothingFitsHonestly(SolverTest):

    def test_fits_nothing_without_a_lie(self):
        import app
        asked = []
        real = app.analyze

        def spy(state, **kw):
            got = real(state, **kw)
            asked.append((kw.get("allow_good_lies"), got["valid"]))
            return got
        app.analyze = spy
        try:
            reply = app.run_solve(payload())
        finally:
            app.analyze = real
        self.assertEqual(asked[0], (False, 0))
        self.assertEqual(asked[1][0], True)
        self.assertTrue(reply.get("good_lies"))
        self.assertGreater(reply["valid"], 0)

    def test_asked_for_lies_it_says_nothing_extra(self):
        import app
        board = dict(payload(), allow_good_lies=True)
        reply = app.run_solve(board)
        self.assertNotIn("good_lies", reply)
        self.assertGreater(reply["valid"], 0)

    def test_both_languages_agree(self):
        import app
        board = payload()
        reply = app.run_solve(board)
        self.assertEqual(in_js(board), [reply["valid"], True])


if __name__ == "__main__":
    unittest.main()
