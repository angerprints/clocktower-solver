"""The gate for new characters: mixed games that must contain them.

   python3 messung/tor.py N NIGHTS START CHARACTER...
   python3 messung/tor.py 40 4 0 Steward Knight Shugenja Nightwatchman King

A new character has no script of its own, so `tools/play_games.py` builds
an awkward one around it (`an_awkward_script(must_have=...)`): several
droison sources, characters that move characters about, Demons from
three scripts. Each game is then asked three things.

  1. Does the solver keep the world that was played? A game it rejects
     is counted twice over: at all, and "because of the new rows" — it is
     kept once the rows the new characters produced are taken away. The
     rest were lost to something the mixing itself brings out, which the
     run with no character named measures on its own.
  2. Does the night-walk replay every night to the same deaths, told
     everything (`untold` empty)?
  3. Where the walk derives a new character's reading itself, does it
     agree with what the simulator said? Only working seats, and no
     Vortox, since those are told something untrue on purpose.

With no CHARACTER it measures the mixed scripts as they are.
"""
import collections
import random
import sys
import time

sys.path.insert(0, ".")
sys.path.insert(0, "tests")
sys.path.insert(0, "tools")
import claims as C                                            # noqa: E402
import nightwalk                                              # noqa: E402
import play_games                                             # noqa: E402
import simulate                                               # noqa: E402
from botc import solver as S                                  # noqa: E402
from botc.info import GameState                               # noqa: E402
from botc.worlds import World                                 # noqa: E402

N, nights, start = (int(x) for x in sys.argv[1:4])
NEW = tuple(sys.argv[4:])


def is_new(row):
    return getattr(row, "source_role", None) in NEW


def touches_new(row, deal):
    """A row the new characters show up in without producing it: a
    Chambermaid that asked about a Wraith (08.10.2026)."""
    if type(row).__name__ != "ChambermaidInfo":
        return False
    # The Wraith (08.10.2026), and the High Priestess and the General,
    # woken every night (12.10.2026).
    counted = {"Wraith", "HighPriestess", "General"} & set(NEW)
    return any(deal.role_at(p, f"N{row.night}") in counted
               for p in (row.a, row.b))


def asked_of(row):
    """What the walk has to be handed to answer for this row."""
    kind = type(row).__name__
    if kind == "StewardInfo":
        return row.target
    if kind == "KnightInfo":
        return (row.a, row.b)
    return None


def agrees(row, answer):
    """Does the walk's own answer allow what the simulator said?"""
    kind = type(row).__name__
    if kind in ("StewardInfo", "KnightInfo"):
        return answer is True
    if kind == "ShugenjaInfo":
        return answer is None or answer == row.clockwise
    if kind == "KingInfo":
        return (answer is False) if not row.role else (
            answer is not False and row.role in answer)
    return True


rows = collections.Counter()
dealt = collections.Counter()
lost, lost_to_new = [], []
# The Hatter (22.10.2026): games with a tea party, games the solver does
# not reckon yet (its first stage: a claimed Hatter dead at night, or a
# second Demon through the Summoner), and of the lost games those whose
# tea party followed a Hatter nobody claimed — the Barber's price (T).
hatter = collections.Counter()
unreckoned, lost_hidden = [], []
walked = collections.Counter()
walk_bad, read_bad = [], []
t0 = time.time()
for seed in range(start, start + N):
    rng = random.Random(seed)
    script = play_games.an_awkward_script(rng, must_have=NEW)
    n = [7, 8, 9, 10, 11][seed % 5]
    deal, heard = simulate.play(n, rng, nights=nights, script=script)
    claims, wakes, notes = C.claims_for(deal, rng, script=script)
    # The chaos liars keep quiet (15.11.2026, E Weg 1); the evil bluffers
    # report as their character would (16.11.2026, B Weg 1).
    # The walk is the grimoire's: it gets what each seat was really told,
    # not what the table heard (a chaos liar keeps its rows back, and the
    # walk then counted its choices as untold; 22.12.2026).
    grim = heard
    heard = C.told_table(deal, heard, claims, notes,
                         min(nights, deal.game_ends_after or nights,
                             deal.nights_played), seed)

    def cost(said):
        state = GameState(n_players=n, script=script, claims=claims,
                          wakes=wakes, infos=list(said),
                          votes=dict(deal.votes),
                          nominations=dict(deal.nominations), **deal.record())
        return S.explanation_cost(
            deal.world(), state)

    for role in deal.roles:
        if role in NEW:
            dealt[role] += 1
    for row in heard:
        if is_new(row) or touches_new(row, deal):
            kind = type(row).__name__
            if kind == "KingInfo" and not row.role:
                kind += ", nothing"
            rows[kind] += 1
    skip = False
    # The Engineer (26.10.2026): games where it chose, and where its
    # choice changed somebody.
    if "Engineer" in NEW:
        chose = any(type(r).__name__ == "EngineerChoice" for r in heard)
        hatter["engineer chose"] += chose
        hatter["engineer changed"] += chose and bool(
            getattr(deal, "tea_made", {}))
    if "Hatter" in NEW or "Engineer" in NEW:
        tea = getattr(deal, "tea_made", {})
        hatter["tea party"] += bool(tea) and "Hatter" in NEW
        state = GameState(n_players=n, script=script, claims=claims,
                          wakes=wakes, infos=list(heard),
                          votes=dict(deal.votes),
                          nominations=dict(deal.nominations), **deal.record())
        why = S.hatter_unreckoned(deal.world(), state)
        if why is not None:
            hatter[why] += 1
            unreckoned.append(seed)
            skip = True
    if not skip and cost(heard) is None:
        lost.append(seed)
        if NEW and cost([r for r in heard if not is_new(r)
                         and not touches_new(r, deal)]) is not None:
            lost_to_new.append(seed)
        if "Hatter" in NEW and getattr(deal, "tea_made", None):
            said = S.hatter_claimants(state)
            # And a Hermit with the Hatter's ability (07.11.2026).
            if not any(seat in said for seat in range(n)
                       if deal.roles[seat] == "Hatter"
                       or deal.philosophies.get(seat) == "Hatter"
                       or (deal.roles[seat] == "Hermit"
                           and simulate._took(deal, seat, "Hatter",
                                              "N1"))):
                lost_hidden.append(seed)

    # How far the game really got. `game_ends_after` is only set when
    # evil wins; an Alsaahir guessing right ends it too, and this then
    # walked nights nobody had played and counted every choosing
    # character on the board as untold (corrected 07.10.2026).
    played = deal.nights_played
    vortox = "Vortox" in deal.roles or any(
        became == "Vortox" for _at, _who, became in deal.changes)
    for night in range(1, played + 1):
        hidden = nightwalk.hidden_from(deal, night, grim)
        mine = [r for r in grim if r.night == night and is_new(r)]
        hidden[("asked", night)] = {
            **(hidden.get(("asked", night)) or {}),
            **{r.player: asked_of(r) for r in mine
               if asked_of(r) is not None}}
        try:
            got = nightwalk.walk(deal, night, hidden)
        except Exception as err:                              # noqa: BLE001
            walk_bad.append((seed, night, repr(err)))
            continue
        if night > 1:
            walked["nights"] += 1
            if got.died != deal.died_on(f"N{night}") or got.untold:
                walk_bad.append((seed, night, sorted(got.died),
                                 sorted(deal.died_on(f"N{night}")),
                                 sorted(got.untold)))
        answers = {(r[1], r[2]): r[3] for r in got.readings}
        for row in mine:
            kind = type(row).__name__
            if kind == "NightwatchmanSeen":
                # Said by whoever was woken, about a seat the walk saw
                # point at them with its ability working.
                walked["Nightwatchman"] += 1
                woke = got.woken_by_nightwatchman
                if not any(who == row.player for who in woke.values()):
                    read_bad.append((seed, night, kind, row.player, woke))
                continue
            if kind == "BansheeAnnounced":
                # Announced by the simulator; the walk should have seen
                # that seat fall to whoever holds the Demon.
                walked["Banshee"] += 1
                fell = [by for _slot, what, who, by, *_ in
                        (e + (None,) for e in got.log if len(e) >= 3)
                        if what == "died" and who == row.player]
                if not any(simulate.TEAM.get(by) == "demon" for by in fell):
                    read_bad.append((seed, night, kind, row.player, fell))
                continue
            if kind == "NightwatchmanChoice" or vortox:
                continue
            if not deal.working(row.player, night):
                continue
            key = (row.player, row.source_role)
            if key not in answers:
                continue
            walked[row.source_role] += 1
            if not agrees(row, answers[key]):
                read_bad.append((seed, night, kind, row, answers[key]))

print(f"{N} gemischte Partien ab {start}, {nights} Nächte, "
      f"mit {', '.join(NEW) or 'nichts Neuem'} ({time.time() - t0:.0f} s)")
print(f" wahre Welt verworfen: {len(lost)}, davon wegen der neuen Zeilen: "
      f"{len(lost_to_new)} {lost_to_new[:30]}")
print(f"   alle verworfenen: {lost[:40]}")
print(f" Night-Walk: {len(walk_bad)} von {walked['nights']} Nächten "
      f"weichen ab {walk_bad[:6]}")
print(f" Auskünfte, Night-Walk gegen Simulator: {len(read_bad)} weichen ab "
      f"von {sum(v for k, v in walked.items() if k != 'nights')} "
      f"{ {k: v for k, v in sorted(walked.items()) if k != 'nights'} } "
      f"{read_bad[:6]}")
print(f" ausgeteilt: {dict(sorted(dealt.items()))}")
if "Hatter" in NEW or "Engineer" in NEW:
    print(f" Hutmacher/Ingenieur: {dict(sorted(hatter.items()))}, nicht gerechnet "
          f"(weggelassen): {len(unreckoned)} {unreckoned[:20]}")
    print(f"   verworfen nach einer Teeparty eines nicht behaupteten "
          f"Hutmachers (gewollt, T): {len(lost_hidden)} {lost_hidden[:20]}")
print(f" Zeilen: {dict(sorted(rows.items()))}")
