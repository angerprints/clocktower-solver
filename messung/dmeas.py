"""How often (a script name ending in +A adds the Alchemist) is the Demon found? python3 dmeas.py SCRIPT OUT.jsonl FIRST LAST NIGHTS [untold]

Since 14.12.2026 quiet nights and days got through are told, as the page
knows them (Patrick: "Stille Nächte als Standard"); `untold` measures as
before, comparable with the files up to a1fcfd5."""
import sys, random, time, json
sys.path.insert(0, "."); sys.path.insert(0, "tests")
import simulate, claims as C
from botc import scripts, solver as S
from botc.info import GameState
from botc.worlds import World
sc = {"BMR": scripts.BAD_MOON_RISING, "SV": scripts.SECTS_AND_VIOLETS,
      "TB": scripts.TROUBLE_BREWING}.get(sys.argv[1].rstrip("+A"))
# "TB+A": the script with the Alchemist added (04.11.2026).
if sys.argv[1].endswith("+A"):
    sc = scripts.from_ids(sc.name + " + Alchemist", list(sc.keys) + ["Alchemist"])
first, last, nights = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
TOLD = not (len(sys.argv) > 6 and sys.argv[6] == "untold")
out = open(sys.argv[2], "a")
for seed in range(first, last):
    rng = random.Random(seed); n = [7, 8, 9, 10][seed % 4]
    d, h = simulate.play(n, rng, nights=nights, script=sc)
    cl, wk, notes = C.claims_for(d, rng, script=sc)
    # Who among the good lied, and how (15.11.2026, B Weg 1): the result is
    # reported for honest boards and boards with a lie apart.
    lies = set()
    for s_, t_ in notes.items():
        if "for no reason" in t_:
            lies.add("Chaos")
        elif "hiding behind" in t_ and simulate.TEAM[d.roles[s_]] not in ("minion", "demon"):
            lies.add("versteckt")
    # The evil bluffers report as their character would (16.11.2026, A and
    # B Weg 1, claude/hauptziel-bluff-lesarten.md).
    last_night = min(nights, d.game_ends_after or nights, d.nights_played)
    told = C.told_table(d, h, cl, notes, last_night, seed)
    bluffed = len(told) - len(C.heard_by_table(h, notes))
    st = GameState(n_players=n, script=sc, claims=cl, wakes=wk,
                   infos=told,
                   votes=dict(d.votes), nominations=dict(d.nominations), **d.record(told=TOLD))
    end = f"D{last_night}"
    demon = d.demon_at(end)
    if demon is None: demon = d.demon_at(f"N{last_night}")
    dealt = next(r for r in d.roles if simulate.TEAM[r] == "demon")
    kind = d.role_at(demon, end)
    alive = sorted(d.alive_at(end))
    t = time.time()
    ok = S.explanation_cost(d.world(), st) is not None
    r = S.analyze(st, rng=random.Random(1))
    dt = time.time() - t
    rows = r["rows"] or []
    dp = rows[demon]["demon_pct"] if rows else None
    pcts = [row["demon_pct"] for row in rows]
    rank = (1 + sum(p > dp + 1e-9 for p in pcts)) if rows else None
    tied = sum(abs(p - dp) <= 1e-9 for p in pcts) if rows else None
    # among the living only: who would you execute next?
    lrank = (1 + sum(pcts[p] > dp + 1e-9 for p in alive)) if rows and demon in alive else None
    rec = dict(seed=seed, n=n, dealt=dealt, kind=kind, demon=demon, ended=d.game_ends_after, ended_at=d.ended_at,
               demon_alive=demon in alive, alive=len(alive), ok=ok, valid=r["valid"],
               sampled=bool(r.get("sampled")), dp=dp, rank=rank, tied=tied, lrank=lrank,
               top=max(pcts) if pcts else None, ep=rows[demon]["evil_pct"] if rows else None,
               claim=cl.get(demon), roles=list(d.roles), claims={str(k): v for k, v in cl.items()},
               deaths={str(k): v for k, v in d.deaths.items()}, changes=[list(map(str, c)) for c in d.changes],
               pcts=[round(p, 2) for p in pcts], t=round(dt, 1),
               lie="+".join(sorted(lies)) or "keine", bluffed=bluffed)
    out.write(json.dumps(rec) + "\n"); out.flush()
