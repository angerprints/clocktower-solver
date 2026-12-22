"""The strict reading of quiet nights, measured in memory (12.12.2026).

    python3 messung/stille_streng.py VARIANT SCRIPT OUT.jsonl FIRST LAST NIGHTS

VARIANT is `base` (the solver as it was), `strict`, or `built` (the solver
as it is, with no patch: for after the strict reading went in):

  * a Shabaloth that killed one player has its second kill to account for:
    a shield on another seat, not the one it killed (an Exorcist cannot
    be it, since the Shabaloth killed);
  * a Shabaloth that killed nobody needs two shields on two seats, or an
    Exorcist, or itself stopped — one shield no longer covers both kills;
  * the Pukka's target was poisoned since last night, so its own ability
    does not keep it alive (a Sailor, a Fool, a Soldier);
  * with it, two things the strict reading needs to keep true worlds: a
    Grandmother killed outright needs nothing of her grief for the same
    grandchild, and a Goon chosen second stops the Shabaloth's second
    kill (it is drunk from then on).

Quiet nights and days are told (record(told=True)), unlike dmeas.py: the
strict reading only ever speaks about a night without a body. Otherwise
the same record as dmeas.py, readable with dmeas_bericht.py, plus
`ok_base`: whether the true world survives without the patch too.

Patches deaths._account_for through its source; if that function changes,
the script stops instead of measuring something else.
"""
import inspect
import itertools
import json
import random
import sys
import time

sys.path.insert(0, ".")
sys.path.insert(0, "tests")
import simulate, claims as C                      # noqa: E402
from botc import scripts, solver as S, deaths as D  # noqa: E402
from botc.info import GameState                   # noqa: E402

variant = sys.argv[1]
assert variant in ("base", "strict", "built"), variant

ORIGINAL = D._account_for
src = inspect.getsource(D._account_for)

OLD_FIRED = '''            if used[cause.name] > 0:
                # It did the killing, so there is nothing to explain —
                # except that whoever did it was working.
                if cause.actor is not None and cause.actor_kills_working:
                    if cause.actor in impaired:
                        continue
                    working = working | {cause.actor}
                grown.append((cost, impaired, working, used, before))
                continue
'''
NEW_FIRED = '''            if used[cause.name] > 0:
                if cause.actor is not None and cause.actor_kills_working:
                    if cause.actor in impaired:
                        continue
                    working = working | {cause.actor}
                if STRICT_SECOND(cause, used):
                    for c2, imp2, wk2 in SECOND_KILL(world, state, night, cause,
                                                     impaired, directly,
                                                     followed):
                        grown.append((cost * c2, set(impaired) | imp2,
                                      working | wk2, used, before))
                    continue
                grown.append((cost, impaired, working, used, before))
                continue
'''
OLD_SHIELDS = '''            for target in sorted(cause.seats):
                for shield in shields_on(world, state, night, target,
                                         cause.kind, cause):
                    if shield.bars_only:
                        continue
                    if shield.needs is not None and shield.needs in impaired:
                        continue          # it was impaired, so it held nothing
                    grown.append((
                        cost * shield.cost, set(impaired),
                        working | ({shield.needs} if shield.needs is not None
                                   else set()),
                        used, before,
                    ))
'''
NEW_SHIELDS = '''            for c2, wk2 in NO_KILL(world, state, night, cause, impaired,
                                   cause.seats):
                grown.append((cost * c2, set(impaired), working | wk2,
                              used, before))
'''
OLD_EXCUSE = '''                for target in sorted(seats):
                    for shield in shields_on(world, state, night, target,
                                             cause.kind, cause):
                        if shield.bars_only:
                            continue
                        if shield.needs is not None \\
                                and shield.needs in impaired:
                            continue
                        grown.append((
                            cost * shield.cost, set(impaired),
                            working | ({shield.needs}
                                       if shield.needs is not None
                                       else set()),
                            used, earlier,
                        ))
'''
NEW_EXCUSE = '''                for c2, wk2 in NO_KILL(world, state, night, cause, impaired,
                                       seats):
                    grown.append((cost * c2, set(impaired), working | wk2,
                                  used, earlier))
'''
OLD_GRIEF = '''                elif hit.seat in imp:
                    grown.append((c, imp, wk | {hit.needs}))
'''
NEW_GRIEF = '''                elif STRICT and hit.seat in directly:
                    grown.append((c, set(imp), set(wk)))
                elif hit.seat in imp:
                    grown.append((c, imp, wk | {hit.needs}))
'''
if variant != "built":
    for old in (OLD_FIRED, OLD_SHIELDS, OLD_EXCUSE, OLD_GRIEF):
        assert src.count(old) == 1, "deaths._account_for changed: " + old[:60]


def needs(shield):
    return {shield.needs} if shield.needs is not None else set()


def usable(world, state, night, cause, impaired, target):
    """Shields on this seat that could have held, as the solver offers
    them — and, strictly, not the Pukka's target's own ability."""
    out = []
    for shield in D.shields_on(world, state, night, target, cause.kind,
                               cause):
        if shield.bars_only:
            continue
        if shield.needs is not None and shield.needs in impaired:
            continue
        if variant == "strict" and cause.victim_impaired_at is not None \
                and shield.needs == target:
            continue                      # poisoned by the Pukka
        out.append(shield)
    return out


def NO_KILL(world, state, night, cause, impaired, seats):
    """A cause that had to fire and killed nobody: what kept them alive."""
    pairs = [(t, s) for t in sorted(seats)
             for s in usable(world, state, night, cause, impaired, t)]
    if variant != "strict" or cause.kind != D.DEMON or cause.capacity != 2:
        return [(s.cost, needs(s)) for _t, s in pairs]
    out = [(s.cost, needs(s)) for _t, s in pairs if s.by == "Exorcist"]
    rest = [(t, s) for t, s in pairs if s.by != "Exorcist"]
    for (t1, s1), (t2, s2) in itertools.combinations(rest, 2):
        if t1 != t2:
            out.append((s1.cost * s2.cost, needs(s1) | needs(s2)))
    return out


def STRICT_SECOND(cause, used):
    return (variant == "strict" and cause.kind == D.DEMON
            and cause.capacity == 2 and used[cause.name] == 1)


def SECOND_KILL(world, state, night, cause, impaired, directly, followed):
    """A Shabaloth that killed one: its second kill was kept off somebody
    else."""
    gone = set(directly) | set(followed)
    out = []
    phase = f"N{night}"
    for t in sorted(cause.seats):
        if t in gone:
            continue
        # Chosen second, the Goon makes the Shabaloth drunk: that kill
        # fails (the first has already happened).
        if world.role_at(t, phase) == "Goon" \
                and t in state.alive_set(phase) and t not in impaired:
            out.append((1.0, set(), {t}))
        for s in usable(world, state, night, cause, impaired, t):
            if s.by == "Exorcist":
                continue
            out.append((s.cost, set(), needs(s)))
    return out


ns = D.__dict__
ns.update(NO_KILL=NO_KILL, STRICT_SECOND=STRICT_SECOND,
          SECOND_KILL=SECOND_KILL, STRICT=(variant == "strict"))
if variant != "built":
    exec(src.replace(OLD_FIRED, NEW_FIRED).replace(OLD_SHIELDS, NEW_SHIELDS)
         .replace(OLD_EXCUSE, NEW_EXCUSE).replace(OLD_GRIEF, NEW_GRIEF), ns)
PATCHED = D._account_for


def kept_without_patch(world, st):
    D._account_for = ORIGINAL
    try:
        return S.explanation_cost(world, st) is not None
    finally:
        D._account_for = PATCHED


sc = {"BMR": scripts.BAD_MOON_RISING, "SV": scripts.SECTS_AND_VIOLETS,
      "TB": scripts.TROUBLE_BREWING}[sys.argv[2]]
first, last, nights = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
only_truth = len(sys.argv) > 7 and sys.argv[7] == "truth"
out = open(sys.argv[3], "a")
for seed in range(first, last):
    rng = random.Random(seed)
    n = [7, 8, 9, 10][seed % 4]
    d, h = simulate.play(n, rng, nights=nights, script=sc)
    cl, wk, notes = C.claims_for(d, rng, script=sc)
    last_night = min(nights, d.game_ends_after or nights, d.nights_played)
    told = C.told_table(d, h, cl, notes, last_night, seed)
    st = GameState(n_players=n, script=sc, claims=cl, wakes=wk, infos=told,
                   votes=dict(d.votes), nominations=dict(d.nominations),
                   **d.record(told=True))
    end = f"D{last_night}"
    demon = d.demon_at(end)
    if demon is None:
        demon = d.demon_at(f"N{last_night}")
    dealt = next(r for r in d.roles if simulate.TEAM[r] == "demon")
    kind = d.role_at(demon, end)
    alive = sorted(d.alive_at(end))
    t = time.time()
    ok = S.explanation_cost(d.world(), st) is not None
    ok_base = kept_without_patch(d.world(), st) if variant == "strict" else ok
    rec = dict(seed=seed, n=n, dealt=dealt, kind=kind, demon=demon, ok=ok,
               ok_base=ok_base, quiet=sorted(st.quiet_nights or ()))
    if not only_truth:
        r = S.analyze(st, rng=random.Random(1))
        rows = r["rows"] or []
        dp = rows[demon]["demon_pct"] if rows else None
        pcts = [row["demon_pct"] for row in rows]
        rank = (1 + sum(p > dp + 1e-9 for p in pcts)) if rows else None
        tied = sum(abs(p - dp) <= 1e-9 for p in pcts) if rows else None
        lrank = (1 + sum(pcts[p] > dp + 1e-9 for p in alive)) \
            if rows and demon in alive else None
        rec.update(ended=d.game_ends_after, ended_at=d.ended_at,
                   demon_alive=demon in alive, alive=len(alive),
                   valid=r["valid"], sampled=bool(r.get("sampled")), dp=dp,
                   rank=rank, tied=tied, lrank=lrank,
                   top=max(pcts) if pcts else None,
                   ep=rows[demon]["evil_pct"] if rows else None,
                   claim=cl.get(demon), roles=list(d.roles),
                   pcts=[round(p, 2) for p in pcts],
                   lie="keine", bluffed=0)
    rec["t"] = round(time.time() - t, 1)
    out.write(json.dumps(rec) + "\n")
    out.flush()
