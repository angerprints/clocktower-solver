"""How a table claims, which is most of what the solver ever reads.

The simulator has always dealt honest boards: every good player claiming
what they are, every evil player taking a clean bluff nobody else wanted.
That is a table that does not exist, and a solver tested only against it
is being asked the easy question.

What a real table does, and what this produces:

  * **Good players mostly tell the truth**, either a full claim or a
    softclaim — "I wake every night", "I never wake" — which the board
    already records as a wake pattern.
  * **About one in ten lies anyway.** Nearly all of those are Outsiders
    hiding behind a Townsfolk claim, which is ordinary self-preservation.
    A few are chaos: somebody claiming whatever, for no reason worth
    modelling.
  * **Evil is handed three bluffs** that are not in play and takes one,
    at random rather than cleverly.
  * **And on a bigger table the bluffs collide.** With four evil players
    and three bluffs between them, somebody ends up double-claiming a
    character a good player really has.

The chaos claim is the part worth defending. Every other lie here is one
the solver already expects and prices — an Outsider hiding costs 0.35, a
Townsfolk lying costs 0.02. If those were the only lies generated, the
simulation would keep agreeing with the solver's own assumptions and
prove nothing. A claim with no logic behind it is the noise a real table
has, and it is the only thing here that can surprise the priors.

Random rather than clever, deliberately. The moment this reasons about
which bluff is *plausible*, it is doing a weak version of the solver's
own job — and the two would agree because they share an assumption,
rather than because the solver is right.
"""

import random

from botc.roles import (OUTSIDERS, TEAM, TOWNSFOLK, is_evil,
                        knows_what_it_is, must_hide)

# How often a good player says something untrue. Most tables have one.
GOOD_LIE_CHANCE = 0.10
# Of those lies, how many are an Outsider hiding rather than pure chaos.
# The rest, 2 % of good players, claim anything for no reason; a
# Townsfolk in the hiding share has nothing to hide behind and tells the
# truth (18.11.2026).
HIDING_SHARE = 0.8
# How often somebody softclaims a wake pattern instead of a character.
SOFTCLAIM_CHANCE = 0.15


def _pool(deal, script=None):
    """The good characters somebody on this board could claim to be.

    Off the script rather than off the global lists, which is not a
    detail: a chaos claim drawn from every character in the catalogue
    produced a Fortune Teller on Bad Moon Rising, and the solver
    correctly refused a board where somebody claims a character that is
    not in the bag.
    """
    script = script or getattr(deal, "script", None)
    if script is None:
        from botc import scripts as script_mod
        script = script_mod.TROUBLE_BREWING
    return list(script.townsfolk), list(script.outsiders)


# How often the Demon bluffs a character with information when one of its
# bluffs has some, and which those are: the solver's, so both agree
# (Patrick, 14.12.2026).
from botc.solver import DEMON_TAKES_INFO, info_characters  # noqa: E402
INFO_CHARACTERS = info_characters()


def bluffs_for(deal, rng, count=3, script=None):
    """The three characters the Storyteller hands evil to lie with.

    Not in play, which includes anything a Drunk believes it is: the
    Storyteller has that token on the board and does not offer it twice.
    """
    townsfolk, outsiders = _pool(deal, script)
    in_play = set(deal.roles) | {b for b in deal.believes if b}
    # And never the Drunk. It is not a token anybody ever sees — the
    # Storyteller hands the seat a *Townsfolk* token and says nothing —
    # so there is no such thing as a Drunk to bluff as, and a table where
    # somebody claims it is a table that has never happened.
    #
    # The same goes for any character whose whole point is that its
    # holder does not know: a Marionette believes it is a Townsfolk too.
    never_seen = {"Drunk", "Marionette", "Lunatic"}
    spare = [t for t in townsfolk + outsiders
             if t not in in_play and t not in never_seen]
    rng.shuffle(spare)
    return spare[:count]


def _hiding_claim(deal, seat, rng, script=None):
    """An Outsider claiming to be a Townsfolk nobody has taken."""
    townsfolk, _outsiders = _pool(deal, script)
    taken = set(deal.roles) | {b for b in deal.believes if b}
    spare = [t for t in townsfolk if t not in taken and t != "Drunk"]
    return rng.choice(spare) if spare else None


def claims_for(deal, rng, script=None):
    """What each seat says it is, and what it says about waking.

    Returns (claims, wakes, notes) — the last a per-seat account of *why*
    each claim is what it is, which is what makes a played-out game worth
    reading afterwards.
    """
    townsfolk, outsiders = _pool(deal, script)
    # Nobody claims the Drunk, even at random: it is not a token anybody
    # has ever been handed.
    pool = [k for k in townsfolk + outsiders
            if k not in ("Drunk", "Marionette", "Lunatic")]

    bluffs = bluffs_for(deal, rng, script=script)
    # Handed out one at a time, so the team does not double up on itself.
    # More evil players than bluffs means somebody has to improvise, and
    # then a clash with a *good* claim is exactly what happens.
    spare = list(bluffs)
    rng.shuffle(spare)
    claims, wakes, notes = {}, {}, {}
    # The Demon takes a bluff with information first, mostly (Patrick,
    # 14.12.2026: „eher mit Information“, 70 %); its Minions share the
    # rest. Drawn from a stream of its own (ints only).
    demon_takes = {}
    side = random.Random(hash((rng.getstate(), 11)))
    for seat in range(deal.n):
        role = deal.roles[seat]
        if TEAM.get(role) == "demon" and knows_what_it_is(role) \
                and side.random() < DEMON_TAKES_INFO:
            info = [b for b in spare if b in INFO_CHARACTERS]
            if info:
                demon_takes[seat] = info[0]
                spare.remove(info[0])

    for seat in range(deal.n):
        role = deal.roles[seat]
        honest = deal.apparent(seat)        # what a Drunk thinks it is

        # Turned good by a swap: a Demon a Snake Charmer swapped with is
        # a Snake Charmer now, knows it, and says so. Its opening bluff
        # stood instead, so the rows it went on to write as the Snake
        # Charmer were charged to whoever else claimed one (29.09.2026).
        became = [(when, who, what) for when, who, what in deal.changes
                  if who == seat]
        # An evil seat that said it was handed a character (a Spy made the
        # Farmer, Stelle 58, E): it claims what it became.
        if became and seat in getattr(deal, "evil_told_became", ()):
            claims[seat] = became[-1][2]
            notes[seat] = f"the {role}, made the {claims[seat]}, saying so"
            continue
        if became:
            when, _who, now = became[-1]
            if deal.side_at(seat, when) == "good" and now != role \
                    and not is_evil(now):
                claims[seat] = now
                notes[seat] = f"was the {role}, now the {now}, claiming it"
                continue

        # A Marionette is evil and does not know it, so it claims the
        # token it was handed like any good player — only the knowing
        # evil bluff.
        # A Lord of Typhon's or a Kazali's Minion saw a good token before
        # it turned, and that token is surely not in play: mostly it
        # claims that one (Lord of Typhon D, Weg 1, "aber nicht
        # ausschließlich", 19.10.2026; Kazali C, Weg 1, 20.10.2026).
        token = getattr(deal, "first_tokens", {}).get(seat)
        if token and not became and rng.random() < 0.7:
            claims[seat] = token
            notes[seat] = f"evil, claiming the {token} it was handed first"
            continue
        if is_evil(role) and knows_what_it_is(role):
            # The team knows each other and divides the three between
            # them, so two Minions do not walk in claiming the same
            # thing. Taking one each is the whole reason there are three.
            #
            # Left to chance, they collided with *each other* two-thirds
            # of the time — which is not a table anybody has played at,
            # and it made the solver's job far easier than it should be.
            if seat in demon_takes:
                claims[seat] = demon_takes[seat]
                notes[seat] = f"evil, bluffing as the {claims[seat]}"
            elif spare:
                claims[seat] = spare.pop()
                notes[seat] = f"evil, bluffing as the {claims[seat]}"
            else:
                # More evil than bluffs, so somebody has to improvise —
                # and the thing they actually do is claim a character a
                # good player really has, forcing a double-claim the town
                # must resolve. Re-using a *bluff* would mean two evil
                # claiming the same not-in-play character, which is the
                # one thing a team that knows each other never does.
                honest = [deal.apparent(p) for p in range(deal.n)
                          if not is_evil(deal.roles[p])]
                claims[seat] = (rng.choice(honest) if honest
                                else rng.choice(bluffs or ["Mayor"]))
                notes[seat] = (f"evil, out of bluffs — double-claiming "
                               f"the {claims[seat]}")
            continue

        # Made mad by the Cerenovus last night, and playing along: it
        # claims the character it was shown (Patrick, 14.12.2026, 70 %).
        # Only for the day the board ends on; an older madness is over.
        last = getattr(deal, "game_ends_after", None) \
            or getattr(deal, "nights_played", 0)
        along = getattr(deal, "mad_along", {}).get(last)
        if along is not None and along[0] == seat:
            claims[seat] = along[1]
            notes[seat] = (f"the {role}, mad about being the {along[1]} "
                           f"(Cerenovus)")
            # Mad about what it really has — its own character, or the one
            # a Philosopher took: no lie, so nothing to make up (23.12.2026,
            # seed 971 of the Al-Hadikhia gate: a Philosopher that took the
            # Savant invented Savant days, and the solver weighed them).
            import simulate as _sim
            if along[1] == role or _sim._took(deal, seat, along[1],
                                              f"N{max(last, 1)}"):
                notes[seat] = (f"the {role}, mad about being the "
                               f"{along[1]}, which it has (Cerenovus, "
                               f"honest)")
            continue

        # A Mutant never says it is an Outsider: it might be executed
        # for it. It always stands behind a Townsfolk nobody has taken.
        if must_hide(role):
            hidden = _hiding_claim(deal, seat, rng, script)
            if hidden:
                claims[seat] = hidden
                notes[seat] = f"the {role}, hiding behind the {hidden}"
                continue

        # A Pixie mad about the Townsfolk it was shown claims to be it:
        # its ability asks it to (11.10.2026).
        if role == "Pixie" and getattr(deal, "pixie_mad", {}).get(seat):
            claims[seat] = deal.pixie_learned[seat]
            notes[seat] = (f"the Pixie, mad about being the "
                           f"{claims[seat]}")
            continue

        # Who shot in the open, or whose nominator just fell as a Virgin,
        # has shown the town what it is and says so (Stelle 59).
        if seat in getattr(deal, "shown_in_the_open", ()):
            claims[seat] = honest
            notes[seat] = f"good {role}, shown in the open, claiming it"
            continue

        # A Hermit that thinks it is the Demon bluffs as the Demon would
        # (Eremit Stufe 2, C), from the bluffs the team holds.
        if role == "Hermit" and TEAM.get(honest) == "demon":
            claims[seat] = spare.pop() if spare else rng.choice(pool)
            notes[seat] = f"the Hermit, thinking it is the {honest}, bluffing"
            continue

        if rng.random() < GOOD_LIE_CHANCE:
            hides = rng.random() < HIDING_SHARE
            if TEAM[role] == "outsider" and hides:
                hidden = _hiding_claim(deal, seat, rng, script)
                if hidden:
                    claims[seat] = hidden
                    notes[seat] = (f"good {role}, hiding behind the "
                                   f"{hidden}")
                    continue
            # Chaos: whatever came to mind. No logic to model, which is
            # the point of having it. Rare, as this module's text always
            # said: only the lies that are not an Outsider hiding, 2 % of
            # good players. Until 18.11.2026 every Townsfolk lie was
            # chaos, a third of all games (Patrick's answer A Weg 1,
            # claude/hauptziel-chaos-2-lesarten.md); the Townsfolk that
            # would have hidden tells the truth instead.
            if not hides or TEAM[role] == "outsider":
                claims[seat] = rng.choice(pool)
                notes[seat] = (f"good {role}, claiming the {claims[seat]} "
                               f"for no reason")
                continue

        if rng.random() < SOFTCLAIM_CHANCE:
            # A softclaim: no character, only when they wake. The board
            # records this as a wake pattern and the solver fits every
            # character that matches.
            from botc.catalogue import CHARACTERS
            # From the `wake` set, not from `nights`.
            #
            # `nights` describes the *shape* of an ability — "conditional"
            # for a Sage, "other" for a Demon — and is not something a
            # player can say at the table. The patterns anybody can claim
            # are the five in WAKE_PATTERNS, and a seat softclaiming
            # "conditional" fits no character at all: the search then
            # produced no world with that seat as itself, and the true
            # world was never enumerated.
            #
            # Third time this exact confusion has bitten. The Chambermaid
            # read `nights` and thought Demons slept through night one;
            # the solver's own waking check did the same.
            choices = sorted(CHARACTERS[honest].wake)
            pattern = rng.choice(choices) if choices else None
            if pattern:
                wakes[seat] = pattern
                notes[seat] = f"good {role}, softclaiming \u201c{pattern}\u201d"
                continue

        claims[seat] = honest
        notes[seat] = (f"good {role}, claiming honestly"
                       if honest == role
                       else f"the Drunk, honestly claiming the {honest}")

    return claims, wakes, notes


def heard_by_table(heard, notes):
    """What the table was told, once the chaos liars have kept quiet.

    A good player claiming some other character for no reason does not go
    on reporting the readings of the one it really has: it makes up
    something for its claim, or says nothing (Patrick, 15.11.2026, E Weg
    1). Its own rows are kept back here; what it makes up for its claim is
    added with the evil bluffers' (`bluffed_rows`, since 17.11.2026). Rows
    the whole table saw (`hard`) stay: a Slayer's shot is not the
    shooter's to hide.
    """
    # Not one the dice gave its own character: no lie, nothing to keep
    # back — a Gambler that kept its guess back left its death unexplained
    # (23.12.2026, seed 2452 of the Al-Hadikhia gate).
    quiet = {seat for seat, why in notes.items()
             if "for no reason" in why and not _claims_its_own(why)}
    return [row for row in heard
            if getattr(row, "player", None) not in quiet or row.hard()]


# An evil bluffer's made-up readings (Patrick, 16.11.2026,
# `claude/hauptziel-bluff-lesarten.md`). A: every evil seat bluffing a
# character reports as often as the real one would. B: off the table's
# claims — what its character would see if everybody were what they say,
# its own team good — and only where the character needs somebody evil
# does it point at a good player.
#
# Characters whose reading cannot exist without somebody evil: in the
# world of the claims they have nobody to name, so the bluffer frames a
# good player as that evil (B Weg 1).
NEEDS_EVIL = {"Investigator": ("minion",), "Clockmaker": ("demon", "minion")}

# Dead before it woke hears nothing; dying tonight only these hear.
from botc.roles import TEAM as _TEAM  # noqa: E402


def bluffers(deal, notes):
    """The seats that walked in with a bluff and must keep it alive.

    A good player lying for no reason is one too since 17.11.2026 (Patrick,
    claude/hauptziel-final3-lesarten.md, B Weg 1): it makes up what its
    claim would be told, as his answer E of 15.11.2026 had it ("erfindet
    passend oder schweigt"). It kept quiet while the evil bluffers did."""
    out = []
    for seat, why in notes.items():
        if "for no reason" in why and _claims_its_own(why):
            # The dice gave it its own character: no lie to keep up, and
            # what it would make up could contradict what it was told.
            continue
        if ("bluffing" in why or "double-claiming" in why
                or "it was handed first" in why or "for no reason" in why
                or _mad_along(why) or _mad_pixie(why)):
            out.append(seat)
    return sorted(out)


def _mad_along(why):
    """A good player the Cerenovus made mad, playing along (14.12.2026):
    since 16.12.2026 it makes up the readings of the character it claims,
    like a bluffer (Patrick, I). What it was told before stays on the
    table: it said so in the open on the days before (keeping it back lost
    a Philosopher's choice, SV seed 16)."""
    return "mad about being the" in why and why.endswith("(Cerenovus)")


def _mad_pixie(why):
    """A Pixie mad about the Townsfolk it was shown: since 22.12.2026 it
    makes up that character's readings like a bluffer too (Patrick, L),
    until it has the ability itself (`simulate._pixie_gain`)."""
    return why.startswith("the Pixie, mad about being the ")


def _claims_its_own(why):
    """"good Chef, claiming the Chef for no reason" — no lie at all."""
    try:
        role = why[len("good "):].split(",")[0]
        said = why.split("claiming the ")[1].split(" for no reason")[0]
    except IndexError:
        return False
    return role == said


def _claim_world(deal, claims, frame=None):
    """A copy of the finished game in which every seat is what it says.

    The bluffer does not know the grimoire; it knows what the table has
    claimed, its own team's bluffs among them. Built after the game, on
    a copy, because a reading is generated by acting — a Sailor's choice
    makes somebody drunk on the deal it is asked of.

    `frame` maps seats to the evil character the bluffer pins on them,
    for a character that cannot read anything without one.
    """
    import copy
    cw = copy.deepcopy(deal)
    roles = []
    for p in range(deal.n):
        said = claims.get(p)
        if said is None:
            # A softclaim names no character; the seat is good to anybody
            # who is not on the evil team, and evil only if it is one.
            said = deal.apparent(p)
        roles.append(said)
    for p, evil in (frame or {}).items():
        roles[p] = evil
    cw.roles = roles
    cw.believes = [None] * deal.n
    cw.changes, cw.side_changes = [], []
    cw.handovers, cw.babysat, cw.line2 = [], {}, ()
    cw._as_demon = None
    cw.first_tokens = {}
    cw.role_at = lambda seat, phase: roles[seat]
    cw.apparent = lambda seat: roles[seat]
    cw.token = lambda seat, phase: None
    cw.side_at = lambda seat, phase: (
        "evil" if _TEAM.get(roles[seat]) in ("minion", "demon") else "good")
    cw.working = lambda seat, night, by_day=False: True
    return cw


def bluffed_rows(deal, claims, notes, last_night, rng):
    """What the evil bluffers said they learned, night by night.

    Read off a world of the claims (`_claim_world`), through the same
    generator the real characters use, so a bluffed Empath says what an
    Empath would say among these claims — usually that its neighbours
    are good — and a bluffed Undertaker names the claim of whoever was
    executed. A Fortune Teller there has a red herring like any other,
    a good player the bluffer picks; it is not the bluffer's own team.
    """
    import simulate as S
    liars = bluffers(deal, notes)
    if not liars:
        return []
    team = {p for p in range(deal.n) if is_evil(deal.roles[p])}
    good = [p for p in range(deal.n) if p not in team]
    script = getattr(deal, "script", None)
    cw = _claim_world(deal, claims)
    cw.red_herring = rng.choice(good) if good else None
    framed = {}
    out = []
    # A mad Pixie that has its Townsfolk's ability is told for real from
    # that night on; it makes up only the nights before.
    gained = {seat: S._pixie_gain(deal, seat) for seat in liars
              if deal.roles[seat] == "Pixie"}
    for night in range(1, last_night + 1):
        for seat in liars:
            role = claims.get(seat)
            if role is None:
                continue
            if gained.get(seat) and night >= gained[seat][1]:
                continue
            died = deal.deaths.get(seat)
            if died is not None and S._died_before(deal, seat, night):
                continue
            if died == f"N{night}" and role not in S.ON_DEATH:
                continue
            world = cw
            if role in NEEDS_EVIL and script is not None:
                frame = framed.get(seat)
                if frame is None:
                    pool = [p for p in good if p != seat]
                    rng.shuffle(pool)
                    frame = {}
                    for kind, p in zip(NEEDS_EVIL[role], pool):
                        options = list(script.minions if kind == "minion"
                                       else script.demons)
                        if options:
                            frame[p] = rng.choice(options)
                    framed[seat] = frame
                world = _claim_world(deal, claims, frame)
                world.red_herring = cw.red_herring
            try:
                made = S._for_role(world, seat, role, night, rng)
            except Exception:
                made = None
            if made is not None:
                out.append(made)
        # Two that are not told at night. A Savant visits the Storyteller
        # by day; a Moonchild chooses once it has died, and is answered
        # the night after. A bluffer that did neither would stand out.
        day_rows = []
        try:
            S._savant_visits(cw, night, day_rows, rng)
        except Exception:
            day_rows = []
        out.extend(r for r in day_rows
                   if r.player in liars and claims.get(r.player) == "Savant")
        if night > 1:
            day = night - 1
            for seat in liars:
                if claims.get(seat) != "Moonchild":
                    continue
                if deal.deaths.get(seat) not in (f"N{day}", f"D{day}",
                                                 f"E{day}"):
                    continue
                others = [p for p in deal.alive_at(f"N{night}") if p != seat]
                if others:
                    out.append(S.MoonchildChoice(night, seat,
                                                 target=rng.choice(others)))
    return out


def told_table(deal, heard, claims, notes, last_night, seed):
    """Everything the table hears in a measured game: what the honest
    seats were told, less the chaos liars' rows (15.11.2026), plus what
    the evil bluffers made up (16.11.2026). Its own random stream, so the
    game itself and everything drawn before this stay as they were."""
    import random
    rng = random.Random(f"bluff-{seed}")
    return (heard_by_table(heard, notes)
            + bluffed_rows(deal, claims, notes, last_night, rng))


def confirm_readings(deal, heard, rng, chance=0.6):
    """Tick the readings a table could honestly have established.

    Two conditions, and the second is the one that matters.

    The reading has to be **true** — a table does not confirm something
    that turned out wrong. And the table has to have been *able* to check
    it: the seats it named have to be settled by something else, which
    for an Undertaker means the character it read was later confirmed by
    other means.

    The cheap version of this — mark any true reading — was tempting and
    wrong. It would hand the solver information a real table never had,
    because the simulator can see the grimoire and the table cannot.
    Calibration measured against that would flatter the solver, and the
    whole point of calibration is to stop flattering it.

    Even then, not always: tables do not verify everything, so `chance`
    is how often somebody bothers.
    """
    settled = _settled_seats(deal)
    for row in heard:
        if not _was_true(deal, row):
            continue
        if not _table_could_check(deal, row, settled):
            continue
        if rng.random() < chance:
            row.confirmed = True
    return heard


def _settled_seats(deal):
    """Seats whose character the table could have established.

    Deliberately narrow: a seat that died and was seen, which is the
    commonest way a table learns anything for certain. Widening this is
    the same trap as marking every true reading — it invents knowledge
    the table did not have.
    """
    return {seat for seat in range(deal.n) if deal.deaths.get(seat)}


def _was_true(deal, row):
    """Did this reading hold in the world that actually happened?"""
    from botc.info import GameState
    from botc.worlds import World
    kind = type(row).__name__
    if kind in ("SavantInfo", "ArtistInfo", "HighPriestessInfo",
                "GeneralInfo", "FishermanAdvice"):
        return False              # never checkable; the content is free text
    state = GameState(n_players=deal.n, script=getattr(deal, "script", None),
                      claims={}, **deal.record())
    try:
        return bool(row.holds(deal.world(),
                              state, None))
    except Exception:
        return False


def _table_could_check(deal, row, settled):
    """Could the table have established this, without the grimoire?

    The seats a reading names have to be settled. A reading that names
    nobody — a Chef count, an Empath count — cannot be checked at all,
    which is exactly right: those are the readings a table argues about
    rather than confirms.
    """
    named = [getattr(row, f, None) for f in ("a", "b", "target")]
    named = [x for x in named if isinstance(x, int)]
    return bool(named) and all(x in settled for x in named)
