"""python3 scherge_vorn.py SEED... — Bad Moon Rising, last open morning:
for the true Demon D and the Minion M standing before it, how their
weight comes about (how many worlds, how heavy, what the other seat is
in them). One JSON line per seed."""
import sys, random, collections, json
sys.path.insert(0, "."); sys.path.insert(0, "tests")
import simulate, claims as C
from botc import scripts, solver as S
from botc.info import GameState
sc = scripts.BAD_MOON_RISING
TEAM = simulate.TEAM
for seed in map(int, sys.argv[1:]):
    rng = random.Random(seed); n = [7, 8, 9, 10][seed % 4]
    d, h = simulate.play(n, rng, nights=4, script=sc)
    cl, wk, notes = C.claims_for(d, rng, script=sc)
    last = min(4, d.game_ends_after or 4)
    told = C.told_table(d, h, cl, notes, last, seed)
    st = GameState(n_players=n, script=sc, claims=cl, wakes=wk, infos=told,
                   votes=dict(d.votes), nominations=dict(d.nominations),
                   **d.record(told=False))
    _a, valid, _l = S.solve_or_repair(st)
    D = next(s for s in range(n) if TEAM.get(d.roles[s]) == "demon")
    acc = collections.defaultdict(lambda: dict(w=0.0, n=0, other=collections.Counter(), cost=0.0, prior=0.0))
    T = 0.0
    for w in valid:
        c = S.explanation_cost(w, st)
        if c is None: continue
        p = S.prior_weight(w, st); wt = p * c; T += wt
        for s in range(n):
            if TEAM.get(w.roles[s]) == "demon":
                a = acc[s]; a["w"] += wt; a["n"] += 1; a["cost"] += c * wt; a["prior"] += p * wt
    share = {s: acc[s]["w"] / T for s in acc}
    M = max((s for s in share if s != D), key=lambda s: share[s])
    def other(dem, oth):
        cnt = collections.Counter()
        for w in valid:
            if TEAM.get(w.roles[dem]) != "demon": continue
            c = S.explanation_cost(w, st)
            if c is None: continue
            cnt[TEAM.get(w.roles[oth], "?")] += S.prior_weight(w, st) * c
        t = sum(cnt.values()) or 1
        return {k: round(v / t, 2) for k, v in cnt.items()}
    rows = collections.Counter(r.player for r in told)
    out = dict(seed=seed, n=n, kind=d.roles[D], D=D, M=M, Mrole=d.roles[M],
               Dclaim=cl.get(D), Mclaim=cl.get(M), Drows=rows[D], Mrows=rows[M],
               Dshare=round(100 * share.get(D, 0), 1), Mshare=round(100 * share[M], 1),
               Dn=acc[D]["n"], Mn=acc[M]["n"],
               Dcost=round(acc[D]["cost"] / max(acc[D]["w"], 1e-12), 3),
               Mcost=round(acc[M]["cost"] / max(acc[M]["w"], 1e-12), 3),
               Dprior=acc[D]["prior"] / max(acc[D]["w"], 1e-12),
               Mprior=acc[M]["prior"] / max(acc[M]["w"], 1e-12),
               M_when_D=other(D, M), D_when_M=other(M, D))
    print(json.dumps(out), flush=True)
