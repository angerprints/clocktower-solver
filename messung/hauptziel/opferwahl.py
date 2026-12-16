"""Versuch im Speicher (14.12.2026): Die Wahl der Opfer als Wahrscheinlichkeit.

    python3 messung/hauptziel/opferwahl.py SCRIPT OUT.jsonl FIRST LAST NIGHTS [POWER]

Der Dämon wählt nachts (fast nur) Gute. Wie wahrscheinlich die tatsächlichen
Toten einer Nacht in einer Welt sind, hängt davon ab, wie viele Gute damals
lebten: Je weniger Gute zur Wahl standen, desto wahrscheinlicher genau diese.
Jede Welt bekommt dafür je Nacht mit Toten den Faktor (1 / Gute am Leben) je
Toten. Welten, in denen die Bösen am Leben blieben, werden dadurch
wahrscheinlicher als Welten, in denen ein Toter der Scherge war.

POWER (Standard 1) schwächt oder verstärkt den Faktor. Sonst wie dmeas.py
(stille Nächte eingetragen), lesbar mit dmeas_bericht.py und final3.py.
"""
import sys
sys.path.insert(0, ".")
from botc import solver as S

POWER = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
_prior = S.prior_weight


def prior_weight(world, state):
    w = _prior(world, state)
    nights = {}
    for p, phase in state.death_phases():
        if phase and phase[0].upper() == "N":
            k = int(phase[1:])
            nights[k] = nights.get(k, 0) + 1
    for k, died in nights.items():
        alive = state.alive_set(f"N{k}")
        good = sum(1 for p in alive if not S.is_evil(world.roles[p]))
        if good:
            w *= (1.0 / good) ** (died * POWER)
    return w


S.prior_weight = prior_weight
sys.argv = sys.argv[:6]
exec(open("messung/dmeas.py").read())
