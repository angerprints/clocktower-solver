"""Versuch im Speicher (14.12.2026): Der Dämon blufft eher Information.

    python3 messung/hauptziel/daemon_info.py SCRIPT OUT.jsonl FIRST LAST NIGHTS [FAKTOR] [STRAFE]

An Patricks Tisch behauptet der Dämon eher einen Charakter mit Information
als seine Schergen (14.12.2026). Jede Welt, in der der Dämon einen solchen
Charakter behauptet (und lügt), bekommt den FAKTOR (Standard 2), jede, in
der er lügend einen Charakter ohne Information behauptet, die STRAFE
(Standard 1). Mit `auto` statt FAKTOR folgen beide aus dem Anteil der
Charaktere mit Information im Skript (siehe `odds`). Sonst wie dmeas.py (stille Nächte eingetragen).
"""
import sys
sys.path.insert(0, ".")
sys.path.insert(0, "tests")
from botc import solver as S
from claims import INFO_CHARACTERS

from claims import DEMON_TAKES_INFO

AUTO = len(sys.argv) > 6 and sys.argv[6] == "auto"
FACTOR = 2.0 if AUTO or len(sys.argv) <= 6 else float(sys.argv[6])
PENALTY = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
_prior = S.prior_weight
_odds = {}


def odds(state):
    """auto: from the script's share q of info characters. The Demon takes
    one when any of its three bluffs has one (1-(1-q)^3), at the table's
    rate; otherwise it claims like any liar."""
    if not AUTO:
        return FACTOR, PENALTY
    key = id(state.script)
    if key not in _odds:
        good = list(state.script.townsfolk) + list(state.script.outsiders)
        q = sum(g in INFO_CHARACTERS for g in good) / len(good)
        takes = DEMON_TAKES_INFO * (1 - (1 - q) ** 3)
        _odds[key] = (takes / q + 1 - takes, 1 - takes) if q else (1, 1)
    return _odds[key]


def prior_weight(world, state):
    w = _prior(world, state)
    claims = state.dealt_claims()
    factor, penalty = odds(state)
    for p in range(state.n_players):
        if S.TEAM.get(world.roles[p]) != "demon":
            continue
        claim = claims.get(p)
        if not claim or not S.is_lying(world, state, p):
            continue
        w *= factor if claim in INFO_CHARACTERS else penalty
    return w


S.prior_weight = prior_weight
sys.argv = sys.argv[:6]
exec(open("messung/dmeas.py").read())
