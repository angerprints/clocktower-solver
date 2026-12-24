"""How early is the Demon found? The Demon's place, morning by morning.
   python3 messung/dverlauf.py SCRIPT OUT.jsonl FIRST LAST [MAXNIGHTS]
   python3 messung/dverlauf.py lesen OUT.jsonl ...

Stellen 24 and 31 (24.12.2026). Each game is played once to its end (or
MAXNIGHTS, 5 unless said) and stopped again at every morning it was still
open: the same seed plays the same nights, the claims are those the table
has by then, quiet nights and days are told, and a liar "for no reason"
keeps quiet, as in every measurement since 14.12.2026. One line per
morning. `share` is the Demon's part of the first place among the living:
1 alone in front, 1/2 with one other, 0 behind."""
import collections
import json
import random
import sys

sys.path.insert(0, "."); sys.path.insert(0, "tests")


def lesen(files):
    rows = [json.loads(line) for f in files for line in open(f)]
    for script in ("TB", "BMR", "SV"):
        mine = [r for r in rows if r["script"] == script]
        if not mine:
            continue
        print(f"{script}: {len({r['seed'] for r in mine})} Partien")
        for title, key in (("Morgen", "morning"), ("Lebende", "alive")):
            groups = collections.defaultdict(list)
            for r in mine:
                groups[r[key]].append(r)
            for k in sorted(groups, reverse=key == "alive"):
                g = groups[k]
                chance = sum(1 / r["alive"] for r in g) / len(g)
                print(f"  {title} {k:2}: {len(g):4} Bretter, vorn "
                      f"{100 * sum(r['share'] for r in g) / len(g):5.1f} %"
                      f"  (Zufall {100 * chance:4.1f} %)")
        # From which morning on is it in front and stays there?
        by_game = collections.defaultdict(list)
        for r in mine:
            by_game[r["seed"]].append(r)
        since = collections.Counter()
        for game in by_game.values():
            game.sort(key=lambda r: r["morning"])
            k = None
            for r in reversed(game):
                if r["share"] < 0.5:
                    break
                k = r["morning"]
            since[k] += 1
        print("  vorn und dort geblieben ab Morgen:",
              {str(k): v for k, v in sorted(
                  since.items(), key=lambda kv: (kv[0] is None, kv[0]))})


if sys.argv[1] == "lesen":
    lesen(sys.argv[2:])
    sys.exit()

import claims as C
import simulate
from botc import scripts, solver as S
from botc.info import GameState

name = sys.argv[1]
sc = {"BMR": scripts.BAD_MOON_RISING, "SV": scripts.SECTS_AND_VIOLETS,
      "TB": scripts.TROUBLE_BREWING}[name]
most = int(sys.argv[5]) if len(sys.argv) > 5 else 5
out = open(sys.argv[2], "a")
for seed in range(int(sys.argv[3]), int(sys.argv[4])):
    n = [7, 8, 9, 10][seed % 4]
    whole, _ = simulate.play(n, random.Random(seed), nights=most, script=sc)
    last = whole.nights_played
    if whole.mastermind_day is not None:
        last = whole.mastermind_day - 1
    elif whole.ended_at is not None:
        last = int(whole.ended_at[1:]) - (whole.ended_at[0] == "N")
    for k in range(1, last + 1):
        rng = random.Random(seed)
        d, h = simulate.play(n, rng, nights=k, script=sc)
        if d.ended_at is not None or d.mastermind_day is not None:
            break
        cl, wk, notes = C.claims_for(d, rng, script=sc)
        h = C.told_table(d, h, cl, notes, k, seed)
        st = GameState(n_players=n, script=sc, claims=cl, wakes=wk,
                       infos=list(h), votes=dict(d.votes),
                       nominations=dict(d.nominations), **d.record(told=True))
        demon = d.demon_at(f"D{k}")
        alive = sorted(d.alive_at(f"D{k}"))
        got = S.analyze(st, rng=random.Random(1))
        rows = got["rows"] or []
        share = 0.0
        if rows and demon in alive:
            top = max(rows[p]["demon_pct"] for p in alive)
            front = [p for p in alive
                     if abs(rows[p]["demon_pct"] - top) <= 1e-9]
            share = 1 / len(front) if demon in front else 0.0
        out.write(json.dumps(dict(
            script=name, seed=seed, n=n, morning=k, alive=len(alive),
            share=share, kind=d.role_at(demon, f"D{k}"),
            valid=got["valid"],
            pct=rows[demon]["demon_pct"] if rows else None)) + "\n")
        out.flush()
