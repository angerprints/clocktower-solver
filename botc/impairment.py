"""Whose ability was not working, and what could have stopped it.

Drunk and poisoned are one thing. A poisoned Soldier can be killed at
night; a drunk Empath's count is invented; a poisoned Monk guards
nobody. The cause differs and nothing downstream cares — so this module
talks about a seat being *impaired* on a night, and leaves what did it to
the sources registered below.

Trouble Brewing has two sources and they look nothing alike, which is
what makes the shape worth having. The Drunk is impaired every night of
the game for free, because that is simply what they are. The Poisoner
impairs one seat a night and has to have guessed right, which costs. Bad
Moon Rising adds four more — the Sailor every night, the Innkeeper from
the second, the Courtier for three nights running, the Minstrel hitting
everybody at once — and none of them fit "the Poisoner did it".

The search never enumerates who was impaired. It works the other way
round: something came out wrong, so somebody must have been impaired, and
the question is whether the sources in play could have managed it and
what that costs. Same as the poison schedule always was, generalised.
"""

from itertools import permutations
from typing import NamedTuple

from .info import (begin_reads, end_reads, phase_index,
                   replay_reads)


class Source(NamedTuple):
    """One thing that can stop abilities working on a given night.

    `seats` is who it could have reached, `capacity` how many at once,
    and `cost` what each hit is worth as a weight multiplier — how lucky
    it had to be to land where the world needs it. A source that reaches
    everybody for free, like being the Drunk, costs nothing.

    `cost` may be a number or a function of the seat, because some
    sources are far likelier to land on one seat than another. The Sailor
    is the case: whichever of two people it drunks is the Storyteller's
    call, and a Storyteller treats it as a price the town pays rather
    than a weapon to point at evil — so the Sailor drunking itself is
    ordinary and the Sailor drunking the evil player it picked is not.
    """

    name: str
    seats: frozenset
    capacity: int = 1
    cost: float = 1.0
    # Hitting the same seat as last night is cheaper than a fresh guess,
    # because that is what people actually do.
    repeat_cost: float = 1.0
    # The seat whose ability this is, for a source that rests while that
    # seat is drunk or poisoned and is otherwise unavoidable: a Preacher's
    # Minions, a Xaan's night (10.10.2026). See `plan_night_resting`.
    actor: object = None
    # The seat whose death ends it, for a source with no `actor`: the No
    # Dashii, the Vigormortis, the Pukka, the Goon. Dying in the night,
    # it covers the night and not the day after (Stelle 113, as Stelle
    # 104 for the sources with an actor). Changes nothing else.
    holder: object = None

    def price(self, seat, again=False):
        rate = self.repeat_cost if again else self.cost
        return rate(seat) if callable(rate) else rate

    def free_for_everyone(self):
        """Nothing to be lucky about, whoever it lands on."""
        return (not callable(self.cost) and not callable(self.repeat_cost)
                and self.cost >= 1.0 and self.repeat_cost >= 1.0)

    def unavoidable(self):
        """Free **and** it hits everything it reaches: being the Drunk, a
        Minstrel, a No Dashii's two neighbours.

        Free is not enough. A Sweetheart drunks one player out of the
        whole table, a Vigormortis one of two, a Goon one of whoever chose
        it — free, because the Storyteller picks, but they pick *one*.
        Treating their whole reach as impaired made every seat impaired
        once a Sweetheart had died, so "the Demon was working" could never
        hold. The engine of the single-player game exposed it (phase 1):
        a working Demon that killed on the night after a Sweetheart's
        death was called impossible.
        """
        return self.free_for_everyone() and self.capacity >= len(self.seats)


SOURCE_RULES = []

# An Organ Grinder drunk by its own choice. Named so the Mathematician can
# leave it out: "due to another character's ability", and this is nobody
# else's (table ruling, 10.10.2026).
ORGAN_GRINDER_BY_CHOICE = "Organ Grinder, by choice"


def source_rule(fn):
    """Register something that can impair a seat.

    Called with (world, state, night) and returns the Sources it offers
    that night, or an empty list.
    """
    SOURCE_RULES.append(fn)
    return fn


def sources_on(world, state, night):
    """Everything that could impair somebody on this night of this world.

    Kept on the view it was asked of. Within one story the Demon's kill
    asks it to know whether the Demon could have been stopped, and the
    impairment plan asks it again for every night it settles — the same
    answer each time, and on a busy Sects & Violets board a sixth of the
    solve went on working it out again.
    """
    # Always of the whole night, whoever's turn is asking (Hatter stage
    # 3b, 23.10.2026): the impairment plan settles whole nights, and the
    # answer is kept for every asker. A Demon's kill, read at the Demons'
    # turn, once left a No Dashii's neighbours from before a Barber's swap
    # in here for the plan to find (SV, seed 722).
    from .worlds import READ_AT
    if READ_AT[0] is not None:
        was = READ_AT[0]
        READ_AT[0] = None
        try:
            return sources_on(world, state, night)
        finally:
            READ_AT[0] = was
    # Good for this state in this epoch only — see `solver.best_story`.
    epoch = getattr(state, "_epoch", None)
    memo = getattr(world, "_sources_memo", None)
    if memo is None or memo[0] is not state or memo[1] != epoch:
        memo = (state, epoch, {})
        try:
            object.__setattr__(world, "_sources_memo", memo)
        except AttributeError:
            pass
    # The hidden choices of this telling move a Lleech's poison
    # (solver._hidden_choices), so they are part of the key.
    key = (night, getattr(state, "_hidden", None))
    kept = memo[2].get(key)
    if kept is None:
        # With whose side the rules asked about, for the next story that
        # is handed this answer (`info.note_side_read`).
        got = []
        begin_reads()
        try:
            for rule in SOURCE_RULES:
                got.extend(rule(world, state, night))
            got.extend(_before_a_party(world, state, night, got))
        finally:
            reads = end_reads()
        memo[2][key] = (got, reads)
    else:
        got, reads = kept
        if reads:
            replay_reads(reads)
    return list(got)


# Each source at its own turn of the night, for a night a tea party split
# (Hatter stage 3c, 23.10.2026): by rule name, the character whose turn it
# is. The plan settles whole nights, so a source asked only at the end of
# such a night loses what the old character did before the party — a
# Vigormortis's dead Minion poisoning a Snake Charmer at its turn, before
# the Demon chose the Leviathan (gate, seeds 1242 and 2897). Asked at its
# turn as well, it is kept; a new one after the party is offered too.
# Permissive both ways: the true world is never lost, though a world may
# keep a poisoning the night did not have room for.
SOURCE_TURNS = {"poisoner": "Poisoner",
                "a_no_dashii_poisons_its_townsfolk_neighbours": "NoDashii",
                "a_vigormortis_poisons_beside_its_dead_minions":
                    "Vigormortis",
                "a_philosopher_drunks_whoever_had_it": "Philosopher",
                "a_boffin_philosopher_drunks_whoever_had_it": "Philosopher",
                "a_cannibal_philosopher_drunks_whoever_had_it":
                    "Philosopher",
                "a_pukka_poisons_whoever_it_will_kill": "Pukka",
                "a_sailor_drunks_one_of_two": "Sailor",
                "a_courtier_names_a_character": "Courtier",
                "an_organ_grinder_may_drink": "OrganGrinder",
                "a_widow_poisons_one": "Widow",
                "a_preacher_silences_its_minions": "Preacher",
                "a_lleech_poisons_its_host": "Lleech",
                "an_innkeeper_drunks_one_of_the_two_it_guards": "Innkeeper",
                "an_alchemist_poisons": "Poisoner"}


def _before_a_party(world, state, night, got):
    """The sources only a turn before a tea party in the night saw."""
    from .catalogue import slot_of
    from .worlds import TeaParty, reading_at
    phase = f"N{night}"
    if not any(isinstance(c, TeaParty) and c.phase == phase
               and c.slot is not None
               for c in getattr(world, "changes", ())):
        return []
    have = {(s.name, frozenset(s.seats), s.capacity, s.actor) for s in got}
    out = []
    for rule in SOURCE_RULES:
        key = SOURCE_TURNS.get(rule.__name__)
        slot = slot_of(key, night) if key else None
        if slot is None:
            continue
        with reading_at(phase, slot, slot):
            for source in rule(world, state, night):
                mark = (source.name, frozenset(source.seats),
                        source.capacity, source.actor)
                if mark not in have:
                    have.add(mark)
                    out.append(until_it_ended(source))
    return out


def until_it_ended(source):
    """A source only a turn before the party saw held until the party,
    and the plan settles whole nights: whoever had to work after it may
    have been sober by then. On offer, never forced (Stelle 120,
    10.12.2026: a No Dashii that chose the Vigormortis at the party after
    killing the Hatter kept a Professor at 640 poisoned all night, and
    the true world was lost)."""
    if not source.unavoidable():
        return source
    return source._replace(cost=lambda who: 1.0,
                           repeat_cost=lambda who: 1.0)


def _alive_through(world, state, seat, night):
    """Was this seat still able to act on this night?"""
    return seat in state.alive_set(f"N{night}")


@source_rule
def always_impaired(world, state, night):
    """Whoever was handed the wrong token.

    They are impaired every night of the game and it costs nothing —
    being the Drunk is not a piece of luck, it is what they are. Elsewhere
    the Marionette and the Lunatic are the same story.
    """
    # Holding a token *is* being a believer, and the tokens are already
    # on the world — so this is a tuple scan rather than a character
    # lookup per seat per night.
    #
    # Until the seat's character changes. A Drunk a Fang Gu jumped into
    # *is* the Fang Gu and kills like one; kept impaired by a token it
    # no longer lives by, it could not have made the kills the board
    # shows, and the true world had no plan at all (07.10.2026).
    phase = f"N{night}"
    # A Summoner's Marionette-to-be that was the Drunk or the Lunatic
    # until the Demon came is one all along (22.10.2026).
    # A seat the Storyteller made the Marionette (the Plague Doctor's
    # jinx, Pestdoktor Stufe 2, G) is one from then on, and not before.
    def puppet(seat):
        return any(role == "Marionette" for _at, role in
                   world.plague_made(seat))
    # Not a Hermit that thinks it is somebody else (Eremit Stufe 2, B):
    # its Outsider abilities work, and what it is told as that one is made
    # up (`roles.ability_state`).
    seats = frozenset(seat for seat, token in enumerate(world.believes)
                      if token is not None
                      and world.roles[seat] != "Hermit"
                      and ((world.role_at(seat, phase) == "Marionette")
                           if puppet(seat) else
                           (world.role_at(seat, phase) == world.roles[seat]
                            or (world.roles[seat] == "Marionette"
                                and world.role_at(seat, phase)
                                in ("Drunk", "Lunatic")))))
    if not seats:
        return []
    return [Source("believer", seats, capacity=len(seats), cost=1.0,
                   repeat_cost=1.0)]


def make_poisoner_rule(hit_cost, repeat_cost):
    """The Poisoner, as a source.

    The costs are read late, through callables, so the sensitivity pass
    can still move the solver's constants and have it mean something.
    """

    def poisoner(world, state, night):
        # Looked up per night: a Poisoner who inherits the Demon has
        # stopped being the Poisoner.
        seat = world.find_at("Poisoner", f"N{night}")
        if seat is None or not _alive_through(world, state, seat, night):
            return []
        reach = state.alive_set(f"N{night}")
        return [Source("Poisoner", reach, capacity=1,
                       cost=hit_cost(), repeat_cost=repeat_cost(),
                       actor=seat)]

    return poisoner


def arrangements(sources, cap=64):
    """Every way tonight's sources could have been placed.

    `plan_night` prices an arrangement somebody else chose; this proposes
    them. The distinction sounds small and is the whole reason the
    night-walk could not be switched on: the walk needs a concrete
    assignment to replay, and a cost model has none to give.

    Free sources are not enumerated. A Drunk holding somebody else's
    token reaches exactly one seat and always hits it; a Minstrel
    silences everybody. There is nothing to choose, so they are folded in
    as a fixed part of every arrangement.

    Yields `(fixed, chosen)` where `chosen` maps a source name to the
    seat it took. Capped, because a Poisoner with twelve seats beside a
    Monk with twelve is a hundred and forty-four before anything else —
    and the cap is the number worth measuring rather than assuming.
    """
    fixed = set()
    paid = []
    for source in sources:
        if source.unavoidable():
            fixed |= set(source.seats)
        elif source.seats:
            paid.append(source)

    out = [(frozenset(fixed), {})]
    for source in paid:
        grown = []
        # A source that takes more than one seat hands over a tuple.
        #
        # An Innkeeper drunks one of the two it protects and its capacity
        # says two, so giving it a single seat made the walk try to
        # iterate an integer. The source knows how many it takes, so this
        # is the place to say so rather than making every caller guess.
        import itertools
        width = max(1, min(source.capacity, len(source.seats)))
        picks = (sorted(source.seats) if width == 1
                 else list(itertools.combinations(sorted(source.seats),
                                                  width)))
        for base, chosen in out:
            for pick in picks:
                taken = dict(chosen)
                taken[source.name] = pick
                seats = {pick} if isinstance(pick, int) else set(pick)
                grown.append((base | seats, taken))
            if len(grown) >= cap:
                break
        out = grown[:cap]
    return out


def plan_night(sources, required, forbidden, previous, day=None):
    """Could these sources have impaired exactly who the world needs?

    `required` must be impaired, `forbidden` must not be. Returns
    (cost, who each source hit) for the cheapest arrangement, or None if
    there is no arrangement at all.

    Free sources are applied first: a seat covered by one needs nothing
    else, and a seat a free source cannot avoid reaching makes a
    `forbidden` seat impossible.

    `day`, when given, is (day_required, day_forbidden, dying) for a
    night one of whose sources died in it — see `_plan_night_split`.
    """
    if day is not None:
        return _plan_night_split(sources, required, forbidden, previous,
                                 *day)
    free = [s for s in sources if s.unavoidable()]
    paid = [s for s in sources if s not in free]

    covered_free = set()
    for source in free:
        covered_free |= source.seats
    if covered_free & set(forbidden):
        return None                       # something unavoidable reached them

    if set(required) & set(forbidden):
        return None                       # asked to be working and not

    outstanding = [seat for seat in required if seat not in covered_free]
    if not outstanding:
        return 1.0, {}

    # One seat to cover and one source that can pay for it is what nearly
    # every night looks like, and it is worth not building the machinery
    # for it. Trouble Brewing never looks like anything else.
    if len(outstanding) == 1 and len(paid) == 1:
        seat, source = outstanding[0], paid[0]
        if source.capacity < 1 or seat not in source.seats \
                or seat in forbidden:
            return None
        same = previous.get(source.name) == seat
        return source.price(seat, same), {source.name: seat}

    # Beyond that the numbers stay tiny, so trying the arrangements
    # outright is simpler than being clever and just as fast.
    slots = []
    for source in paid:
        slots.extend([source] * source.capacity)
    if len(outstanding) > len(slots):
        return None

    best, best_hits = None, None
    # In the order they come, which is the order the JavaScript tries
    # them in. Two arrangements often cost the same, the first one found
    # is kept, and what it chose decides what the *next* night costs — so
    # walking a `set` of them, in whatever order the hashes fell, let the
    # two languages disagree on a tie (03.10.2026).
    for arrangement in permutations(range(len(slots)), len(outstanding)):
        cost, hits, ok = 1.0, {}, True
        for seat, slot in zip(outstanding, arrangement):
            source = slots[slot]
            if seat not in source.seats or seat in forbidden:
                ok = False
                break
            same = previous.get(source.name) == seat
            cost *= source.price(seat, same)
            hits[source.name] = seat
        if ok and (best is None or cost > best):
            best, best_hits = cost, hits
    if best is None:
        return None
    return best, best_hits


def _plan_night_split(sources, required, forbidden, previous,
                      day_required, day_forbidden, dying):
    """`plan_night` for a night in which a source's actor died.

    "An ability always ends with death", and the drunkenness or poison it
    gave with it (table ruling, v3.1.4, 03.10.2026). A night and the day
    after it share one span in the plan, so a source whose actor died
    that night still reached into the day — an Innkeeper killed in the
    night that drunk the Tea Lady kept her drunk at the gallows, and the
    neighbour she saved there threw the world out (Stelle 104, seed 2517).

    `required` holds the night's demands and the day's together;
    `day_required` and `day_forbidden` are the day's alone. A source in
    `dying` worked only until its actor died: it may impair somebody the
    night needs impaired and the day needs working, and it cannot be the
    reason somebody was impaired by day.
    """
    def lasts(source):
        return source not in dying

    free = [s for s in sources if s.unavoidable()]
    paid = [s for s in sources if s not in free]

    by_night, by_day = set(), set()
    for source in free:
        by_night |= source.seats
        if lasts(source):
            by_day |= source.seats
    if by_night & set(forbidden) or by_day & set(day_forbidden):
        return None                       # something unavoidable reached them
    if set(required) & set(forbidden) \
            or set(day_required) & set(day_forbidden):
        return None                       # asked to be working and not

    def covered(seat):
        return seat in (by_day if seat in day_required else by_night)

    outstanding = [seat for seat in required if not covered(seat)]
    if not outstanding:
        return 1.0, {}

    slots = []
    for source in paid:
        slots.extend([source] * source.capacity)
    if len(outstanding) > len(slots):
        return None

    best, best_hits = None, None
    for arrangement in permutations(range(len(slots)), len(outstanding)):
        cost, hits, ok = 1.0, {}, True
        for seat, slot in zip(outstanding, arrangement):
            source = slots[slot]
            if seat not in source.seats or seat in forbidden \
                    or (seat in day_required and not lasts(source)) \
                    or (seat in day_forbidden and lasts(source)):
                ok = False
                break
            same = previous.get(source.name) == seat
            cost *= source.price(seat, same)
            hits[source.name] = seat
        if ok and (best is None or cost > best):
            best, best_hits = cost, hits
    if best is None:
        return None
    return best, best_hits


# Sources that rest while their actor is drunk or poisoned and are
# otherwise unavoidable: the two silencers, and a Lleech's poison on its
# host (11.10.2026).
RESTING = ("Preacher", "Xaan", "Lleech", "Lleech, till the swap",
           "No Dashii", "Vigormortis")


def rests_with(source):
    """The seat whose drunkenness or poison lays this source to rest: its
    actor, or the Demon behind a No Dashii's or a Vigormortis's poison
    (Stelle 2, 24.12.2026: "every impairment is dormant while its source is
    drunk or poisoned", the table's ruling of 02.10.2026). Those two are
    kept as holders, so a Mathematician still counts their poison as
    certain wherever nothing can reach the Demon."""
    if source.name not in RESTING:
        return None
    return source.actor if source.actor is not None else source.holder


def plan_night_resting(sources, required, forbidden, previous, day=None):
    """`plan_night`, and if nothing fits, the same night with one resting
    source set aside and its actor impaired instead.

    "Every impairment is dormant while its source is drunk or poisoned"
    (table ruling, 02.10.2026). For an unavoidable source that is the
    only way out of it: a Minion the Preacher silenced that worked
    anyway, a Townsfolk that read true on the Xaan's night. Tried one
    source at a time, in the order they came.
    """
    working = silenced_out(sources)
    got = plan_night(working, required, forbidden, previous, day)
    if got is not None:
        return got
    for source in working:
        off = rests_with(source)
        if off is None or not source.unavoidable() or off in forbidden:
            continue
        rest = silenced_out([
            s for s in sources if s is not source
            and not (s.name == source.name and rests_with(s) == off)])
        wanted = sorted(set(required) | {off})
        got = plan_night(rest, wanted, forbidden, previous, day)
        if got is not None:
            return got
    return None


# The two that take an ability away outright, and so stop every other
# source whose actor they reach: a Preacher's Minions, a Xaan's Townsfolk
# (10.10.2026). And a Philosopher's on whoever held what it took: two
# Sailors both choose, and only the Philosopher's drunkenness lands,
# because the real one is drunk (table ruling J, 13.10.2026). Only these:
# what an older source does to another's actor was never asked of the
# plan, and is left as it was.
SILENCERS = ("Preacher", "Xaan", "Philosopher")


def silenced_out(sources):
    """Sources whose own actor a silencer reached tonight do nothing."""
    gone = set()
    for source in sources:
        if source.name in SILENCERS and source.unavoidable():
            gone |= set(source.seats)
    if not gone:
        return list(sources)
    return [s for s in sources
            if s.actor is None or s.actor not in gone
            or s.name in SILENCERS]
