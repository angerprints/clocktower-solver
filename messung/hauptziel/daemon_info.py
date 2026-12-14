"""Versuch im Speicher (14.12.2026): Der Dämon blufft eher Information.

    python3 messung/hauptziel/daemon_info.py SCRIPT OUT.jsonl FIRST LAST NIGHTS [FAKTOR] [STRAFE]

An Patricks Tisch behauptet der Dämon eher einen Charakter mit Information
als seine Schergen (14.12.2026). Jede Welt, in der der Dämon einen solchen
Charakter behauptet (und lügt), bekommt den FAKTOR (Standard 2), jede, in
der er lügend einen Charakter ohne Information behauptet, die STRAFE
(Standard 1). Sonst wie dmeas.py (stille Nächte eingetragen).
"""
import sys
sys.path.insert(0, ".")
sys.path.insert(0, "tests")
from botc import solver as S
from claims import INFO_CHARACTERS

FACTOR = float(sys.argv[6]) if len(sys.argv) > 6 else 2.0
PENALTY = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
_prior = S.prior_weight


def prior_weight(world, state):
    w = _prior(world, state)
    claims = state.dealt_claims()
    for p in range(state.n_players):
        if S.TEAM.get(world.roles[p]) != "demon":
            continue
        claim = claims.get(p)
        if not claim or not S.is_lying(world, state, p):
            continue
        w *= FACTOR if claim in INFO_CHARACTERS else PENALTY
    return w


S.prior_weight = prior_weight
sys.argv = sys.argv[:6]
exec(open("messung/dmeas.py").read())
