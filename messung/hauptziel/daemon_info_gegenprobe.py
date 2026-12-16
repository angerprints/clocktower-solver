"""Gegenprobe (16.12.2026): Was kostet die Tischgewohnheit, wenn der Dämon
sie nicht hat?

    python3 messung/hauptziel/daemon_info_gegenprobe.py SCRIPT OUT.jsonl FIRST LAST NIGHTS SPIEL SOLVER

SPIEL: wie oft der Simulator-Dämon einen Charakter mit Information blufft
(0 = wie jeder Lügner). SOLVER: was der Solver annimmt
(`DEMON_TAKES_INFO`). Sonst wie dmeas.py (stille Nächte eingetragen).
"""
import sys
sys.path.insert(0, ".")
sys.path.insert(0, "tests")
from botc import solver as S
import claims as C

C.DEMON_TAKES_INFO = float(sys.argv[6])
S.DEMON_TAKES_INFO = float(sys.argv[7])
sys.argv = sys.argv[:6]
exec(open("messung/dmeas.py").read())
