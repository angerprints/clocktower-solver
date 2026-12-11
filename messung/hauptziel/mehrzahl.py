"""python3 mehrzahl.py SCRIPT OUT.jsonl GRUNDMESSUNG.jsonl — Patrick's
"Mehrzahl ausgleichen" (10.12.2026): on every last open morning with three
alive, which seat would be on top if each seat's Demon weight were the
sum of its worlds (today), their mean, or the best of them. One solve per
board, the same as dmeas; the per-world weights are caught at `_tally`."""
import sys, random, json, collections
sys.path.insert(0, "."); sys.path.insert(0, "tests")
import simulate, claims as C
from botc import scripts, solver as S
from botc.info import GameState
sc = {"BMR": scripts.BAD_MOON_RISING, "SV": scripts.SECTS_AND_VIOLETS,
      "TB": scripts.TROUBLE_BREWING}[sys.argv[1]]
out = open(sys.argv[2], "a")
# A fourth argument "alle": every game of the baseline, not just the last
# three.
every = len(sys.argv) > 4 and sys.argv[4] == "alle"
seeds = [r["seed"] for r in map(json.loads, open(sys.argv[3]))
         if every or r["alive"] == 3]
caught = []
_tally = S._tally
def spy(acc, world, view, state, weight, n, phase):
    # The world itself, not its id: a freed world's id comes back for the
    # next one, and two worlds would merge (found 11.12.2026).
    caught.append((world, frozenset(view.demons_at(phase)), weight))
    return _tally(acc, world, view, state, weight, n, phase)
S._tally = spy
for seed in seeds:
    rng = random.Random(seed); n = [7, 8, 9, 10][seed % 4]; nights = 4
    d, h = simulate.play(n, rng, nights=nights, script=sc)
    cl, wk, notes = C.claims_for(d, rng, script=sc)
    last_night = min(nights, d.game_ends_after or nights)
    told = C.told_table(d, h, cl, notes, last_night, seed)
    st = GameState(n_players=n, script=sc, claims=cl, wakes=wk, infos=told,
                   votes=dict(d.votes), nominations=dict(d.nominations),
                   **d.record(told=False))
    end = f"D{last_night}"
    demon = d.demon_at(end)
    if demon is None: demon = d.demon_at(f"N{last_night}")
    caught.clear()
    r = S.analyze(st, rng=random.Random(1))
    total = collections.Counter(); best = collections.Counter(); worlds = collections.defaultdict(set)
    per = collections.defaultdict(float)
    for world, dems, wt in caught:
        for s in dems:
            per[(id(world), s)] += wt
    for (wid, s), wt in per.items():
        total[s] += wt; best[s] = max(best[s], wt); worlds[s].add(wid)
    mean = {s: total[s] / len(worlds[s]) for s in total}
    def top(score):
        if demon not in score: return False
        return all(score[s] <= score[demon] + 1e-15 for s in score)
    rec = dict(seed=seed, n=n, demon=demon, alive=len(d.alive_at(end)), sampled=bool(r.get("sampled")),
               rows_top=(r["rows"] and all(row["demon_pct"] <= r["rows"][demon]["demon_pct"] + 1e-9 for row in r["rows"])),
               sum=top(total), mean=top(mean), max=top(best),
               worlds={str(s): len(v) for s, v in worlds.items()},
               total={str(s): v for s, v in total.items()},
               best={str(s): v for s, v in best.items()})
    out.write(json.dumps(rec) + "\n"); out.flush()
