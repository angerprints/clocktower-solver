"""Step 2 of the solver: what do players say - and does it fit the world?

Core idea: a piece of information constrains a world ONLY if that player
truly holds the role that produces it. If they are evil (lying) or the
Drunk, any statement is possible. Poisoning is not enumerated; it is
only checked for feasibility at the end (see solver.py).
"""

from dataclasses import dataclass, field
from itertools import product
from typing import Optional

from .catalogue import CHARACTERS
from .roles import (TOWNSFOLK, OUTSIDERS, MINIONS, DEMONS, TEAM, is_evil,
                    evil_registrations, is_really_role,
                    registers_as_role)


# --------------------------------------------------------------------------
# Game state
# --------------------------------------------------------------------------

def _as_phases(value):
    """One phase or several, always returned as a tuple."""
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(value)


_PHASE_INDEX = {}


def babysitter_at(w, phase):
    """Who babysits Lil' Monsta at this moment and so "is the Demon", or
    None (21.10.2026). The Demon of a story whose seat holds no Demon
    character: only a babysitter is that. Readings that look for a Demon
    *character* ask this as well.

    Only in a story somebody babysits in. A Pit-Hag that made the Demon
    something else leaves a Demon holding no Demon character too, and
    reading that as a babysitter lost worlds on boards without Lil'
    Monsta (21.10.2026)."""
    if not getattr(w, "lil_monsta", False):
        return None
    demon = w.demon_at(phase)
    if demon is None or TEAM[w.role_at(demon, phase)] == "demon":
        return None
    return demon


def phase_index(phase):
    """'N1' -> 0, 'D1' -> 1, 'N2' -> 2, ...

    Only two kinds of moment: 'N' for a night and 'D' for a day. Whether
    a daytime death was an execution is recorded separately, because the
    two facts are independent — a player can be executed and live, and a
    player can die in the day without being executed.

    'E' is accepted for old saved games, which used it to mean an
    execution death.
    """
    got = _PHASE_INDEX.get(phase)
    if got is None:
        kind, num = phase[0].upper(), int(phase[1:])
        got = (num - 1) * 2 + (0 if kind == "N" else 1)
        _PHASE_INDEX[phase] = got
    return got


# --------------------------------------------------------------------------
# Whose side was asked about
# --------------------------------------------------------------------------
# Two stories of one world often differ only in *which* seat turned evil:
# the Bounty Hunter's evil Townsfolk, the player a Mezepheles turned. If
# explaining one of them never asked which side either seat was on, the
# other is explained by the very same steps and costs the same — so it
# need not be explained again (`solver.best_story`, 11.10.2026).
#
# For that the questions are written down while a story is explained: for
# each seat, the moments its side was asked about, as bits. Everything
# that reads a side goes through `alignment_at` on a world or a timeline,
# or through `knows_it_turned_evil`; both note it here.
#
# A stack, because the memos inside an explanation (a night's deaths, a
# night's sources) keep their answer for the next story that shares it:
# they keep what was asked along with it, and say so again when the
# answer is reused.

_READS = []
# Only on a script where somebody can turn evil that way: everywhere else
# there is nothing to recall, and nothing is written down.
_LISTENING = [False]
_NOTHING = {}


def listen_for_sides(on):
    _LISTENING[0] = bool(on)
    del _READS[:]


def note_side_read(seat, phase):
    if _READS:
        got = _READS[-1]
        got[seat] = got.get(seat, 0) | (1 << (phase_index(phase) + 2))


def begin_reads():
    if _LISTENING[0]:
        _READS.append({})


def end_reads():
    """What was asked since `begin_reads`, handed on to whoever is
    listening further out."""
    if not _LISTENING[0]:
        return _NOTHING
    got = _READS.pop()
    replay_reads(got)
    return got


def replay_reads(reads):
    if _READS and reads:
        into = _READS[-1]
        for seat, bits in reads.items():
            into[seat] = into.get(seat, 0) | bits


@dataclass
class GameState:
    n_players: int
    claims: dict = field(default_factory=dict)   # {index: "Role"}
    # Which characters were in the bag. Everything the search does is
    # relative to this; the default is only the first script implemented.
    script: object = None
    # Which Fabled the Storyteller put on the table. Public knowledge, so
    # this is told to the solver rather than discovered by it — what a
    # Fabled *did* stays hidden, which is the point of the Sentinel.
    fabled: tuple = ()
    # {index: "self" | "confirmed"} - see worlds._candidates
    certainties: dict = field(default_factory=dict)
    # {index: -3..+3} social read; negative reads good, positive reads evil
    reads: dict = field(default_factory=dict)
    # Seats somebody thinks may have been handed the wrong token. A
    # suspicion about their *information*, not about their side.
    suspects: dict = field(default_factory=dict)
    # {index: "never"|"first"|"every"|"other"|"sometimes"} - soft claims
    # about waking at night; see roles.WAKE
    wakes: dict = field(default_factory=dict)
    # {seat: ("N2",) or ("D1", "N4")} — every moment they died. A tuple,
    # because death stopped being permanent: a Professor can raise a
    # Townsfolk, and whoever it raised can be killed again.
    deaths: dict = field(default_factory=dict)
    # {seat: ("N3",)} — every moment they came back. Nothing about this
    # assumes the character doing it is good; plenty of scripts raise the
    # dead for reasons of their own.
    resurrections: dict = field(default_factory=dict)
    # {day: seat} - who the town executed that day, whether or not it
    # killed them. Kept apart from `deaths` because the two come apart:
    # a Zombuul survives its first execution, and a Devil's Advocate can
    # save somebody from theirs. The day still ends either way.
    executions: dict = field(default_factory=dict)
    # Nights on which nobody died at all. Strong information: something
    # has to have stopped the kill.
    quiet_nights: set = field(default_factory=set)
    # Days the town got through without executing anybody. No world is
    # ruled out by it — the solver already assumes no execution unless
    # one is recorded — but it says the game *reached* that day, which
    # bounds how long a lineage can run and how far a Mastermind's extra
    # day can stretch.
    days_done: set = field(default_factory=set)
    # The game has ended, and the board is what it looked like then.
    #
    # Unsaid, the solver takes the game to be going on — which is what
    # somebody at the table is asking about, and it is evidence: with a
    # Zombuul on the script, two players alive and the game not over
    # means one of the dead is not (see `_the_game_went_on` in
    # solver.py). A board entered after the end has no such "now".
    game_over: bool = False
    # Who voted, and who nominated, on each day. Nothing else on the
    # board needs either — they exist because the Flowergirl and the Town
    # Crier ask about them, and a day is where they belong rather than a
    # seat, since "did the Demon vote today" is a question about a day.
    votes: dict = field(default_factory=dict)
    nominations: dict = field(default_factory=dict)
    # Two things the table sees plainly, each of which gives away a
    # character nobody chose to reveal. A seat dropping dead as it
    # nominates is a Witch; a seat executed for breaking ceremadness is a
    # Cerenovus. Neither needs the hidden choice modelled — recording
    # what happened does the work, which is the only way the solver can
    # get at either of them.
    witch_deaths: set = field(default_factory=set)      # {day: seat}
    madness_executions: set = field(default_factory=set)
    infos: list = field(default_factory=list)
    names: list = field(default_factory=list)    # optional, display only

    def alive_at(self, phase):
        """Who was still standing at this moment.

        Worked out from the whole run of a seat's life rather than from
        one death, because a seat can die, be raised and die again.
        Cached: the impairment plan asks this for every night of every
        world, and the answer does not change while a board is solved.
        """
        cached = self._alive_cache.get(phase)
        if cached is not None:
            return cached
        pi = phase_index(phase)
        alive = [p for p in range(self.n_players) if self._alive(p, pi)]
        self._alive_cache[phase] = alive
        return alive

    def _alive(self, seat, index):
        """Standing at this point, given everything that happened to them.

        A death takes effect *after* the moment it happened: somebody
        killed on night two was alive during night two, which is what
        every check that asks "who was around then" means. A return takes
        effect *at* its moment, because that is when they are back.
        """
        standing = True
        for at, living in self._life.get(seat, ()):
            if living:
                if at <= index:
                    standing = True
            elif at < index:
                standing = False
        return standing

    def died_at(self, seat):
        """Every moment this seat died. Usually one, sometimes none."""
        return self.deaths.get(seat, ())

    def death_phases(self):
        """(seat, phase) for every death on the record."""
        for seat, phases in (self.deaths or {}).items():
            for phase in phases:
                yield seat, phase

    def __post_init__(self):
        self._alive_cache = {}
        self._alive_set_cache = {}
        if self.script is None:
            from .scripts import DEFAULT
            self.script = DEFAULT

        # Two tidying jobs.
        #
        # A single phase is accepted wherever a tuple belongs, because one
        # death is what a seat usually has and writing `{2: "N3"}` is how
        # anybody would say it.
        #
        # And "executed on day n" written as a death is split apart:
        # `deaths[seat] = "E1"` is how most people describe it and how the
        # older saved games recorded it, but the two facts are separate.
        # The death goes in `deaths` as an ordinary day death and the
        # execution goes in `executions`, which is what lets a board say
        # somebody was executed and lived.
        moved = {}
        for seat, phases in (self.deaths or {}).items():
            out = []
            for phase in _as_phases(phases):
                if phase and phase[0].upper() == "E":
                    day = int(phase[1:])
                    out.append(f"D{day}")
                    self.executions.setdefault(day, seat)
                else:
                    out.append(phase)
            moved[seat] = tuple(out)
        self.deaths = moved
        self.resurrections = {seat: _as_phases(phases) for seat, phases
                              in (self.resurrections or {}).items()}

        # One run of events per seat, in order, so aliveness is a question
        # about a moment rather than about a single death.
        self._life = {}
        for seat in set(self.deaths) | set(self.resurrections):
            events = [(phase_index(p), False) for p in self.deaths.get(seat, ())]
            events += [(phase_index(p), True)
                       for p in self.resurrections.get(seat, ())]
            # A death and a return at the same moment reads as the return,
            # since that is the only order in which both could be true.
            self._life[seat] = tuple(sorted(events, key=lambda e: (e[0], e[1])))

    def executed_on(self, day):
        """Who the town executed that day, alive or dead afterwards."""
        return (self.executions or {}).get(day)

    def execution_death(self, day):
        """Who was executed that day *and* died of it.

        This is what the Undertaker learns from, and what the Saint's
        losing condition keys off. An execution somebody walked away from
        gives neither of them anything.
        """
        seat = self.executed_on(day)
        if seat is None:
            return None
        return seat if f"D{day}" in self.died_at(seat) else None

    def final_phase(self):
        """The latest moment the game has reached.

        What "evil" means for a seat depends on when you ask, so the
        report has to pick a moment. It picks now.
        """
        # Held for the length of one `solver.best_story`, which asks it
        # for every story of the world and changes nothing meanwhile.
        held = self.__dict__.get("_final_phase_held")
        if held is not None:
            return held
        latest = "N1"
        for _seat, phase in self.death_phases():
            if phase_index(phase) > phase_index(latest):
                latest = phase
        for phases in (self.resurrections or {}).values():
            for phase in phases:
                if phase_index(phase) > phase_index(latest):
                    latest = phase
        for night in (self.quiet_nights or ()):
            if phase_index(f"N{night}") > phase_index(latest):
                latest = f"N{night}"
        # A day the town got through without executing anybody still
        # happened, and saying so is how the board records that the game
        # moved on.
        for day in (self.days_done or ()):
            if phase_index(f"D{day}") > phase_index(latest):
                latest = f"D{day}"
        for info in self.infos:
            phase = f"N{info.night}"
            if phase_index(phase) > phase_index(latest):
                latest = phase
        return latest

    def philosophies(self):
        """Which character each Philosopher took, and from when.

        {seat: (role, phase)}. Read off the ledger rather than the world,
        because it is a declared action: the table watched somebody claim
        it, and whether they really are the Philosopher is a question the
        world answers separately.
        """
        got = getattr(self, "_philosophies", None)
        if got is None:
            got = {}
            for info in self.infos:
                if getattr(info, "source_role", None) == "Philosopher" \
                        and getattr(info, "role", None):
                    got[info.player] = (info.role, f"N{info.night}")
            self._philosophies = got
        return got

    def dealt_claims(self):
        """The claims as the search reads them.

        A seat that said it was handed its character ("Claim changed")
        is searched as what it said before: the first `was` of its rows,
        not what it claims now. A Farmer's heir, a Pit-Hag's good victim,
        a Barber's swap (Stelle 58, B, 14.10.2026). Its claim still says
        what it is now, which is whose readings it gives.

        Only for a seat that has a claim, so a board with one claim set
        aside keeps it set aside.
        """
        key = (len(self.infos), tuple(sorted((self.claims or {}).items())))
        got = self.__dict__.get("_dealt_claims")
        if got is not None and got[0] == key:
            return got[1]
        out = dict(self.claims or {})
        first = {}
        for info in self.infos:
            if type(info).__name__ != "BecameInfo" or not info.was \
                    or info.player not in out \
                    or info.was not in self.script.keys:
                continue
            if info.player not in first or info.night < first[info.player][0]:
                first[info.player] = (info.night, info.was)
        for seat, (_night, was) in first.items():
            out[seat] = was
        # A Philosopher that took the Drunk claims the Townsfolk it was
        # shown; it was dealt the Philosopher (I and S, 14.10.2026).
        for seat, (taken, _since) in self.philosophies().items():
            if taken == "Drunk" and seat in out and seat not in first \
                    and out[seat] != "Cannibal":
                out[seat] = "Philosopher"
        self._dealt_claims = (key, out)
        return out

    def alive_set(self, phase):
        """`alive_at` as a set, cached. Sources ask for it per night of
        every world, and building it each time is most of what the
        impairment plan costs."""
        cached = self._alive_set_cache.get(phase)
        if cached is None:
            cached = frozenset(self.alive_at(phase))
            self._alive_set_cache[phase] = cached
        return cached

    def label(self, i):
        if self.names and i < len(self.names):
            return f"{i}:{self.names[i]}"
        return str(i)


# --------------------------------------------------------------------------
# Information types
# --------------------------------------------------------------------------
# Every info knows: which night/day, who received it, and which role
# produced it.

def _misregistered(w, seat, phase, claimed):
    """Did this seat have to misregister to match what it was shown as?

    True only when it is *not* that character and could show as one.
    A seat that really is what it was called leaned on nothing.
    """
    if seat is None:
        return False
    actual = w.role_at(seat, phase)
    return actual != claimed and registers_here(w, seat, phase, claimed)


@dataclass
class Info:
    night: int
    # The person who said this out loud, claiming it as their own info.
    player: int
    # How far you believe the reading itself, -3 to +3, separately from
    # whoever announced it. This is the piece that matters for readings
    # attributed to a role nobody has claimed, where there is no seat to
    # form an opinion about.
    trust: int = 0
    # Did the table later establish that this reading was *right*?
    #
    # Different from `trust`, which says "I believe this row is real" and
    # prices making it up. This says the content checked out — an
    # Undertaker whose reading matched what was later confirmed, a
    # Washerwoman whose pair turned out as described.
    #
    # Evidence rather than proof, and it accumulates: a seat right four
    # nights running is much harder to doubt than one right once. It
    # never reaches certainty, because a Spy reading the grimoire can
    # feed a Minion true information all game.
    #
    # The players tick it, between them. Nothing here can derive it —
    # the solver does not know what the table later agreed.
    confirmed: bool = False
    source_role = None

    # Is this row a *choice* the seat made, rather than information it
    # was told?
    #
    # A Vortox makes Townsfolk abilities yield false information — and a
    # choice is not information. Nobody told a Philosopher what it took;
    # it decided. Nobody told a Courtier which character to name, or a
    # Klutz where to point, or a Gambler what to guess.
    #
    # The distinction matters because the *consequences* still land: a
    # Philosopher that took the Town Crier gets the Town Crier's ability
    # and **that** reading is inverted; a Gambler that guesses wrong
    # still dies; a Snake Charmer that chose the Vortox still swaps
    # character and alignment with it. The choice is untouched, what
    # follows from it is not.
    #
    # Left as False here, so anything not saying otherwise is treated as
    # information — which is the safe direction: a reading wrongly
    # inverted shows up as an impossible board, and a choice wrongly
    # inverted shows up as nothing at all.
    is_a_choice = False

    def leaned_on(self, w, s, seat=None):
        """Seats this reading needed to *misregister* to hold.

        **A droisoned character cannot misregister.** A Storyteller may
        choose freely what a droisoned *information* role yields, because
        the information is arbitrary — but registration is a plain
        ability, and a plain ability simply does not function. A poisoned
        Recluse is a Recluse and shows as one.

        `holds` cannot decide this on its own, because whether a seat was
        droisoned is not known when it runs: droisoning is *chosen* as
        part of the explanation, by the impairment plan, which settles
        afterwards. So a row reports which seats it leaned on instead,
        and those seats are forbidden from being droisoned that night —
        the plan already understands "must not be impaired", and this is
        simply the first caller to use it for registration.

        Nothing by default. Only rows whose answer can turn on
        registration need say anything.
        """
        return ()

    def is_information(self, state):
        """Does a Vortox reach this row?

        **A Vortox falsifies information roles and nothing else.** Asking
        that character by character is how it was done for a long time,
        and it was got wrong twice — a Philosopher's choice was inverted
        when nothing had told it anything, and a Snake Charmer's swap was
        flipped so a charmer claimed to have swapped with a seat it never
        touched.

        So it is one question answered in one place. A row is information
        unless it is a *choice* the seat announced, or its content is
        kept rather than weighed.

        A character that changes who holds what — a Farmer making a new
        Farmer, a Pit-Hag creating somebody — yields no information at
        all, and a Vortox has nothing to falsify.
        """
        return not self.is_a_choice and self.weighed(state)

    def weighed(self, state):
        """Is this row's content actually checked?

        Nearly always. The exceptions are rows that are *kept* rather
        than solved — a Savant's pair, an Artist's question — and the
        Mathematician on a script whose droison sources are not all
        built.

        It matters because those rows answer `holds` with True by
        default, and under a Vortox "true" is a claim: it would mean the
        Vortox was not working. A row that says nothing must go on saying
        nothing.
        """
        return True

    def hard(self):
        """True if this is a fact about the world rather than a claim.

        A claim only binds when the speaker really holds that role - if
        they are evil or the Drunk, they can say anything. A hard fact
        binds in every world and cannot be excused by poison either.
        """
        return False

    def source_seat(self, state):
        """Whose information this actually is.

        Usually the speaker. But handing your information to someone else
        and letting them share it is ordinary play, so when the speaker
        claims a different role and exactly one seat claims the matching
        one, the information is attributed to that seat instead - the
        speaker is relaying. With nobody to attribute it to, it falls back
        to the speaker's own claim.
        """
        if state.claims.get(self.player) == self.source_role:
            return self.player
        # A Philosopher speaking a reading it gained is not relaying — it
        # is the source. Without this the row is handed to whoever claims
        # that character, which is somebody else entirely, and the
        # Philosopher's own information ends up judged against a seat
        # that never said it.
        # One that took the Drunk reads as the Townsfolk it was shown,
        # which it may not have claimed yet: its rows are its own too
        # (24.12.2026, seed 102 of the gate Engineer, Zombuul, Scarlet
        # Woman: they went to the one Dreamer a Pit-Hag had made).
        took = state.philosophies().get(self.player)
        if took is not None and took[0] in (self.source_role, "Drunk") \
                and phase_index(f"N{self.night}") >= phase_index(took[1]):
            return self.player
        holders = [p for p, role in state.claims.items()
                   if role == self.source_role]
        if len(holders) == 1:
            return holders[0]
        # Nobody has claimed it. That does not make the information false -
        # there may well be an Empath nobody has heard from yet. Returning
        # None means "whoever turns out to hold this role", so the solver
        # fits the statement onto the unclaimed seats instead of the
        # speaker.
        return None

    def holds(self, world, state, red_herring, seat=None):
        """Is this reading true in that world?

        `seat` is who the information actually belongs to, which is not
        always the speaker - somebody may be relaying it. Checks that
        depend on where the character sits must use it.
        """
        raise NotImplementedError


@dataclass
class Washerwoman(Info):
    a: int = 0
    b: int = 0
    role: str = ""
    source_role = "Washerwoman"

    def holds(self, w, s, rh, seat=None):
        # Read at the night this was heard rather than at night one.
        # For a character dealt at the start those are the same; for one
        # a Pit-Hag made on night four they are not, and "your first
        # night" means the first night *of this character*.
        phase = f"N{self.night}"
        return (registers_here(w, self.a, phase, self.role) or
                registers_here(w, self.b, phase, self.role))

    def is_true(self, w, s, seat=None):
        """Whether one of the pair really *is* that character.

        Legality allows registration; truth does not. A Spy shown as the
        Slayer is still a Spy, so the reading is false — and a Vortox may
        produce it freely, because falsifying is exactly its job.
        """
        phase = f"N{self.night}"
        return any(who is not None and w.role_at(who, phase) == self.role
                   for who in (self.a, self.b))

    def leaned_on(self, w, s, seat=None):
        # Nothing, if one of the pair really is that character: either
        # could then have been droisoned. Only a match that *depends* on
        # registration needs the seat to have been working.
        phase = f"N{self.night}"
        for who in (self.a, self.b):
            if who is not None and w.role_at(who, phase) == self.role:
                return ()
        return tuple(who for who in (self.a, self.b)
                     if _misregistered(w, who, phase, self.role))

    def is_true(self, w, s, seat=None):
        """Whether one of the pair really *is* that character.

        Legality allows registration; truth does not. A Spy shown as the
        Slayer is still a Spy, so the reading is false — and a Vortox may
        produce it freely.
        """
        phase = f"N{self.night}"
        return any(who is not None and w.role_at(who, phase) == self.role
                   for who in (self.a, self.b))

    def leaned_on(self, w, s, seat=None):
        # If one of the pair really is that character, nothing was leaned
        # on and either could have been droisoned. Only when the match
        # *depends* on registration does the seat have to have been
        # working.
        phase = f"N{self.night}"
        for who in (self.a, self.b):
            if who is not None and w.role_at(who, phase) == self.role:
                return ()
        return tuple(who for who in (self.a, self.b)
                     if _misregistered(w, who, phase, self.role))


@dataclass
class Librarian(Info):
    a: Optional[int] = None
    b: Optional[int] = None
    role: str = ""
    source_role = "Librarian"

    def holds(self, w, s, rh, seat=None):
        if self.a is None:          # "no Outsiders in play"
            # Not "there are no Outsiders" — "none of them showed as one".
            # A Recluse registers as a Minion or the Demon whenever the
            # Storyteller likes, so a Librarian can honestly be told
            # nobody with a Recluse sitting right there. Demanding the
            # true team threw those worlds away, which is the wrong
            # direction to be wrong in: it ruled out a game that happens.
            return all(_can_show_as_something_else(
                w.role_at(p, f"N{self.night}")) for p in range(len(w.roles)))
        # Read at the night this was heard rather than at night one.
        # For a character dealt at the start those are the same; for one
        # a Pit-Hag made on night four they are not, and "your first
        # night" means the first night *of this character*.
        phase = f"N{self.night}"
        return (registers_here(w, self.a, phase, self.role) or
                registers_here(w, self.b, phase, self.role))

    def is_true(self, w, s, seat=None):
        """Whether one of the pair really *is* that character.

        Legality allows registration; truth does not. A Spy shown as the
        Slayer is still a Spy, so the reading is false — and a Vortox may
        produce it freely, because falsifying is exactly its job.
        """
        phase = f"N{self.night}"
        return any(who is not None and w.role_at(who, phase) == self.role
                   for who in (self.a, self.b))

    def leaned_on(self, w, s, seat=None):
        # Nothing, if one of the pair really is that character: either
        # could then have been droisoned. Only a match that *depends* on
        # registration needs the seat to have been working.
        phase = f"N{self.night}"
        for who in (self.a, self.b):
            if who is not None and w.role_at(who, phase) == self.role:
                return ()
        return tuple(who for who in (self.a, self.b)
                     if _misregistered(w, who, phase, self.role))

    def is_true(self, w, s, seat=None):
        """Whether one of the pair really *is* that character.

        Legality allows registration; truth does not. A Spy shown as the
        Slayer is still a Spy, so the reading is false — and a Vortox may
        produce it freely.
        """
        phase = f"N{self.night}"
        return any(who is not None and w.role_at(who, phase) == self.role
                   for who in (self.a, self.b))

    def leaned_on(self, w, s, seat=None):
        # If one of the pair really is that character, nothing was leaned
        # on and either could have been droisoned. Only when the match
        # *depends* on registration does the seat have to have been
        # working.
        phase = f"N{self.night}"
        for who in (self.a, self.b):
            if who is not None and w.role_at(who, phase) == self.role:
                return ()
        return tuple(who for who in (self.a, self.b)
                     if _misregistered(w, who, phase, self.role))


@dataclass
class Investigator(Info):
    a: int = 0
    b: int = 0
    role: str = ""
    source_role = "Investigator"

    def holds(self, w, s, rh, seat=None):
        # Read at the night this was heard rather than at night one.
        # For a character dealt at the start those are the same; for one
        # a Pit-Hag made on night four they are not, and "your first
        # night" means the first night *of this character*.
        phase = f"N{self.night}"
        return (registers_here(w, self.a, phase, self.role) or
                registers_here(w, self.b, phase, self.role))

    def is_true(self, w, s, seat=None):
        """Whether one of the pair really *is* that character.

        Legality allows registration; truth does not. A Spy shown as the
        Slayer is still a Spy, so the reading is false — and a Vortox may
        produce it freely.
        """
        phase = f"N{self.night}"
        return any(who is not None and w.role_at(who, phase) == self.role
                   for who in (self.a, self.b))

    def leaned_on(self, w, s, seat=None):
        # If one of the pair really is that character, nothing was leaned
        # on and either could have been droisoned. Only when the match
        # *depends* on registration does the seat have to have been
        # working.
        phase = f"N{self.night}"
        for who in (self.a, self.b):
            if who is not None and w.role_at(who, phase) == self.role:
                return ()
        return tuple(who for who in (self.a, self.b)
                     if _misregistered(w, who, phase, self.role))


def _can_show_as_something_else(role):
    """Could this character avoid being counted as an Outsider?

    True for everybody who is not one, and for an Outsider that may
    register as another team. The Butler, the Drunk and the Saint have no
    such option, so one of those in play means the Librarian is shown
    somebody.
    """
    if TEAM[role] != "outsider":
        return True
    return any(team != "outsider" for team in CHARACTERS[role].registers)


def _cult_on_script(s):
    got = getattr(s, "_cult_on_script", None)
    if got is None:
        got = s._cult_on_script = "CultLeader" in s.script.keys
    return got


def acts_as_cult_leader(w, s, seat, phase):
    """Holding the Cult Leader, or a Philosopher that took it."""
    role = w.role_at(seat, phase)
    if role == "CultLeader":
        return True
    if role != "Philosopher":
        return False
    took = s.philosophies().get(seat)
    return bool(took and took[0] == "CultLeader"
                and phase_index(phase) >= phase_index(took[1]))


def side_open(w, s, seat, phase):
    """Is this seat's side one nobody follows: a Goon, or a Philosopher
    that took the Goon (table ruling G, 13.10.2026: the side changes)."""
    if CHARACTERS[w.role_at(seat, phase)].alignment_open:
        return True
    # Not a Demon the Boffin gave it: it cannot turn good by it (their
    # jinx, 26.10.2026).
    if s is not None and took_it(w, s, seat, "Goon", phase) \
            and not has_boffin_ability(w, s, seat, "Goon", phase):
        return True
    # A Cannibal that had the Goon's ability, eaten or chosen as the
    # Philosopher, keeps the side it turned to after a new meal (the gate
    # of stage 2, seed 1443, 13.11.2026).
    return s is not None and "Cannibal" in s.script.keys \
        and w.role_at(seat, phase) == "Cannibal" \
        and any(took_it(w, s, seat, "Goon", f"N{k}")
                for k in range(2, int(phase[1:]) + 1))


def faux_paw_lycanthrope(w, s, phase, living=True):
    """The living Lycanthrope whose faux paw reads evil then, if any: a
    Philosopher that took it ahead of the holder it drunk (13.10.2026),
    else the holder. `living=False`: the dead too, for whose working a
    reading asks."""
    alive = s.alive_set(phase)
    for who in sorted(s.philosophies() or {}):
        if (who in alive or not living) \
                and took_it(w, s, who, "Lycanthrope", phase):
            return who
    lyc = w.find_at("Lycanthrope", phase)
    # Or a Cannibal that ate it, the holder dead (12.11.2026): the faux
    # paw reads evil while that one works.
    eaters = [p for p in cannibal_holders(w, s, "Lycanthrope", phase)
              if p in alive]
    if eaters and (lyc is None or lyc not in alive):
        return eaters[0]
    return lyc if lyc is not None and (lyc in alive or not living) \
        else None


def took_it(w, s, seat, role, phase):
    """Is this seat a Philosopher that took that character by then — or a
    Demon the Boffin gave its ability (`boffin_gift`, 26.10.2026)?

    "A Philosopher is that character, ability-wise" (table ruling): its
    ability goes with it to the end, death-triggered ones included —
    the Sweetheart's and the Barber's (way 1, 13.10.2026)."""
    taken = (s.philosophies() or {}).get(seat)
    if taken and taken[0] == role \
            and w.role_at(seat, phase) == "Philosopher" \
            and phase_index(phase) >= phase_index(taken[1]) \
            and not _back_since(s, seat, taken[1], phase):
        return True
    # A Cannibal that ate the Philosopher and chose (stage 2, C,
    # 13.11.2026): what it chose is its own while it has the Philosopher's
    # ability, until the next execution death takes it.
    if taken and taken[0] == role and role != "Philosopher" \
            and w.role_at(seat, phase) == "Cannibal" \
            and phase_index(phase) >= phase_index(taken[1]) \
            and not _back_since(s, seat, taken[1], phase) \
            and cannibal_ate(w, s, seat, taken[1]) == "Philosopher" \
            and cannibal_ate(w, s, seat, phase) == "Philosopher":
        return True
    return role is not None and (
        has_boffin_ability(w, s, seat, role, phase)
        or has_plague_ability(w, s, seat, role, phase)
        or has_hermit_ability(w, s, seat, role, phase)
        or has_cannibal_ability(w, s, seat, role, phase))


def _back_since(s, seat, since, phase):
    """Did this seat come back to life after `since`, up to `phase`? Then
    it is a new instance (ruling of 03.10.2026): a Philosopher that died
    and returned has not chosen yet, and what it took is gone (Stelle 69,
    Weg 1, 30.10.2026). A later choice is a row of its own."""
    low, high = phase_index(since), phase_index(phase)
    return any(low < phase_index(at) <= high
               for at in (getattr(s, "resurrections", None) or {}).get(seat, ())
               if at)


# --------------------------------------------------------------------------
# The Boffin (26.10.2026, claude/laborratte-lesarten.md)
# --------------------------------------------------------------------------
# Every ability the Boffin may have given that changes nothing the town
# sees, as one story (A Weg 3).
BOFFIN_UNSEEN = "*"

# "The Demon (even if drunk or poisoned) has a not-in-play good
# character's ability. You both know which." Which one is a story
# (`worlds.BoffinGift`, solver.a_boffin_gives_the_demon). The Demon has
# it while the Boffin lives; whether it works is the Boffin's sobriety,
# never the Demon's own — and an ability that would make its holder
# drunk (the Sailor's) makes the Boffin's copy drunk, which is the same
# as making the Boffin drunk, since it has no other ability.

def boffin_seat(w, s, phase):
    """The living seat holding the Boffin then, or None."""
    if "Boffin" not in s.script.keys:
        return None
    alive = s.alive_set(phase)
    for seat in range(len(w.roles)):
        if seat in alive and w.role_at(seat, phase) == "Boffin":
            return seat
    return None


def alchemist_boffin_seat(w, s, phase):
    """The living Alchemist with the Boffin's ability then, or None (group
    4, K; 4b, 05.11.2026): its gift is a mark of its own beside a real
    Boffin's, and rests on its sobriety."""
    if "Boffin" not in s.script.keys \
            or not getattr(w, "_plagues_by_seat", None):
        return None
    alive = s.alive_set(phase)
    for seat in range(len(w.roles)):
        if seat in alive and alchemy_holds(w, s, seat, "Boffin", phase):
            return seat
    return None


def alchemist_boffin_gift(w, s, seat, phase):
    """The good character whose ability this seat has through an
    Alchemist's Boffin then, or None: marked in this story, a Demon then,
    and that Alchemist alive (group 4b)."""
    if "Boffin" not in s.script.keys:
        return None
    got = w.alch_gift_at(seat, phase)
    if not got or got == BOFFIN_UNSEEN:
        return None
    if TEAM.get(w.role_at(seat, phase)) != "demon":
        return None
    if alchemist_boffin_seat(w, s, phase) is None:
        return None
    return got


def boffin_gift(w, s, seat, phase):
    """The good character whose ability this seat has through the Boffin
    at that moment, or None: marked on it in this story, the seat holding
    a Demon character then (a dead Demon keeps what works in death), and a
    Boffin alive. The story where it changes nothing the town sees
    (`BOFFIN_UNSEEN`) answers None to everything."""
    if "Boffin" not in s.script.keys:
        return None
    got = w.gift_at(seat, phase)
    if not got or got == BOFFIN_UNSEEN:
        return None
    if TEAM.get(w.role_at(seat, phase)) != "demon":
        return None
    if not boffin_working(w, s, phase):
        return None
    return got


def boffin_working(w, s, phase):
    """A living Boffin then — or the Storyteller holding its ability, the
    Plague Doctor's gift (Pestdoktor Stufe 2, D Weg 1), which never dies."""
    return boffin_seat(w, s, phase) is not None \
        or storyteller_has(w, "Boffin", phase)


# A Demon given the Philosopher's ability chooses once (H and M Weg 2,
# stage 2, 27.10.2026): the gift is then written "Philosopher>X>N2" — the
# Philosopher's ability, the one it took, and from when. "*" for one the
# town cannot see, "" for nothing.
def boffin_philosophy(chosen, since):
    return f"Philosopher>{chosen}>{since}"


def boffin_abilities(gift, phase):
    """The abilities a gift gives at that moment."""
    if not gift:
        return ()
    if not gift.startswith("Philosopher>"):
        return (gift,)
    _ph, chosen, since = gift.split(">")
    if chosen and phase_index(phase) >= phase_index(since):
        return ("Philosopher", chosen)
    return ("Philosopher",)


def has_boffin_ability(w, s, seat, role, phase):
    """Does this seat have that ability through the Boffin then?"""
    if role is None:
        return False
    got = boffin_gift(w, s, seat, phase)
    if got is not None and role in boffin_abilities(got, phase):
        return True
    # Or an Alchemist's Boffin gave it (group 4b).
    got = alchemist_boffin_gift(w, s, seat, phase)
    return got is not None and role in boffin_abilities(got, phase)


def boffin_holders(w, s, role, phase):
    """Every seat with that ability through the Boffin at that moment — a
    real one's or an Alchemist's. And a Hermit with it (07.11.2026): every
    place that asks who else has an ability asks this."""
    out = hermit_holders(w, s, role, phase)
    out += [p for p in cannibal_holders(w, s, role, phase) if p not in out]
    marked = set(getattr(w, "_gifts_by_seat", None) or ()) \
        | set(getattr(w, "_alch_gifts_by_seat", None) or ())
    if not marked or role is None:
        return out
    return out + [seat for seat in sorted(marked)
                  if seat not in out
                  and has_boffin_ability(w, s, seat, role, phase)]


# --------------------------------------------------------------------------
# The Hermit (07.11.2026, claude/eremit-lesarten.md): "You have all
# Outsider abilities." Every Outsider of the script but itself, at once,
# held the way a Philosopher holds what it took (`took_it`): the seat is
# the Hermit, ability-wise it is each of them. One that works after death
# goes on (the Recluse's, the Puzzlemaster's), one that fires at death
# fires then, and the rest stop with it, as for anybody. The Drunk's and
# the Lunatic's are what it believes, a token (`roles.hermit_tokens`,
# stage 2), and no ability of their own here.
HERMIT_NOT_YET = frozenset({"Drunk", "Lunatic"})
# What a Hermit that thinks it is a Townsfolk or the Demon would have to
# choose itself, and so does not (B Weg 1, 07.11.2026): the Butler's
# master, the Ogre's pick, the Moonchild's and the Klutz's on dying, the
# Golem's nomination, the Zealot's hands. The Puzzlemaster's drunk is
# none of its doing and stays; it guesses nothing.
# Only while it thinks it is a Townsfolk (Patrick, 12.11.2026): thinking
# it is the Demon, it still uses them.
HERMIT_CHOOSES = frozenset({"Butler", "Ogre", "Moonchild", "Klutz",
                            "Golem", "Zealot"})
_HERMIT_CACHE = {}


def hermit_abilities(script):
    """The Outsider abilities a Hermit of this script has."""
    keys = tuple(script.keys)
    got = _HERMIT_CACHE.get(keys)
    if got is None:
        got = frozenset(k for k in keys if TEAM.get(k) == "outsider"
                        and k != "Hermit" and k not in HERMIT_NOT_YET) \
            if "Hermit" in keys else frozenset()
        _HERMIT_CACHE[keys] = got
    return got


def hermit_thinks_townsfolk(w, seat):
    """Does the Hermit in this seat think it is a Townsfolk (the Drunk's
    ability, B)? Then it chooses nothing as an Outsider."""
    token = w.believes[seat]
    return bool(token) and TEAM.get(token) == "townsfolk"


def has_hermit_ability(w, s, seat, role, phase):
    """Is this seat the Hermit then, with that Outsider's ability? Not one
    it would have to choose with, if it thinks it is somebody else."""
    return s is not None and role in hermit_abilities(s.script) \
        and w.role_at(seat, phase) == "Hermit" \
        and not (role in HERMIT_CHOOSES and hermit_thinks_townsfolk(w, seat))


# --------------------------------------------------------------------------
# The Cannibal (12.11.2026, claude/kannibale-lesarten.md): "You have the
# ability of the recently killed executee. If they are evil, you are
# poisoned until a good player dies by execution." Patrick's answers: A a
# "you start knowing" ability works from the night after the execution, as
# the Philosopher's from the night it took it; B its own once-per-game use,
# once per character; C a row that does not fit a good executee rules the
# world out, a poisoned Cannibal's fit anything; D these come in stage 2.
# A Cannibal is no meal: an executed Cannibal has eaten itself, and its
# ability has ended with it.
# Stage 2 (13.11.2026, claude/kannibale-2-lesarten.md): the Philosopher's
# choice (C) and the Hermit's Outsiders (D) are its own. After the Drunk
# or the Lunatic (A, B) what it is told is made up, so their rows fit
# anything, as here. The Alchemist's Minion ability is its own too (stage
# 2b, 13.11.2026, `alchemy_gifts`).
CANNIBAL_NOT_YET = frozenset({"Drunk", "Lunatic", "Cannibal"})


def cannibal_meal(w, s, seat, phase):
    """(executee, character, side) of the last execution death before then
    — what the Cannibal in this seat ate — or None. The side is "good",
    "evil", or "either" for a Cult Leader that may have turned. A dead Cannibal keeps
    what it had when it died: the Cannibal's own ability ends there."""
    if s is None:
        return None
    last = _days_eaten_by(phase)
    # Dead now: what it ate before it died, its own execution not among
    # it. One the Professor brought back eats again.
    if seat not in s.alive_set(phase):
        caps = [int(died[1:]) - 1 for died in s.died_at(seat)
                if int(died[1:]) - 1 <= last]
        if caps:
            last = max(caps)
    for d in range(last, 0, -1):
        who = s.execution_death(d)
        # Its own execution eats nothing: what it had goes on, to fire at
        # its death (a Sweetheart's, a Moonchild's), found 13.11.2026.
        if who is not None and who != seat:
            side = w.alignment_at(who, f"D{d}")
            # A Cult Leader may have turned evil by then; the board does
            # not say, so the meal is either (12.11.2026).
            if side == "good" and acts_as_cult_leader(w, s, who, f"D{d}") \
                    and True in cult_sides(w, s, who, f"D{d}"):
                side = "either"
            return who, w.role_at(who, f"D{d}"), side
    return None


def _days_eaten_by(phase):
    """The last day whose execution counts by then: a night, or a day
    itself, the day before; the end of a day (`B`, `E`), that day."""
    kind, day = phase[0].upper(), int(phase[1:])
    return day if kind in ("B", "E") else day - 1


def cannibal_ate(w, s, seat, phase):
    """The good character whose ability the Cannibal here has then, or None
    (nothing eaten yet, an evil executee, or one stage 1 leaves out)."""
    if w.role_at(seat, phase) != "Cannibal":
        return None
    meal = cannibal_meal(w, s, seat, phase)
    if meal is None or meal[2] != "good":
        return None
    role = meal[1]
    if TEAM.get(role) not in ("townsfolk", "outsider") \
            or role in CANNIBAL_NOT_YET:
        return None
    return role


def cannibal_poisoned(w, s, seat, phase):
    """Is the Cannibal here poisoned by an evil meal then — or as drunk,
    having eaten the Drunk (stage 2, A, 13.11.2026)?"""
    if w.role_at(seat, phase) != "Cannibal":
        return False
    meal = cannibal_meal(w, s, seat, phase)
    return meal is not None and (meal[2] != "good" or meal[1] == "Drunk")


def cannibal_made_up(w, s, seat, phase):
    """Has the Cannibal here eaten the Drunk or the Lunatic (stage 2, A and
    B, 13.11.2026)? Then what it is told is made up, and the Storyteller
    may wake it, as the Drunk's Townsfolk or as the Demon, or not."""
    if w.role_at(seat, phase) != "Cannibal":
        return False
    meal = cannibal_meal(w, s, seat, phase)
    return meal is not None and meal[2] == "good" \
        and meal[1] in ("Drunk", "Lunatic")


def cannibal_has(s, ate, role):
    """Does a Cannibal that ate `ate` have that character's ability? The
    character itself; and every Outsider's, having eaten the Hermit, as
    the Hermit has them (stage 2, D, 13.11.2026). It believes nothing, so
    none of them is barred."""
    if ate is None or role is None:
        return False
    return ate == role or (ate == "Hermit"
                           and role in hermit_abilities(s.script))


def has_cannibal_ability(w, s, seat, role, phase):
    """Is this seat the Cannibal then, having eaten that character?"""
    return s is not None and role is not None and "Cannibal" in s.script.keys \
        and cannibal_has(s, cannibal_ate(w, s, seat, phase), role)


def cannibal_holders(w, s, role, phase):
    """The Cannibals that have eaten that character, then."""
    if s is None or role is None or "Cannibal" not in s.script.keys:
        return []
    return [p for p in range(len(w.roles))
            if cannibal_has(s, cannibal_ate(w, s, p, phase), role)]


def hermit_holders(w, s, role, phase):
    """The seats holding the Hermit then, if it has that ability."""
    if s is None or role not in hermit_abilities(s.script):
        return []
    return [seat for seat in range(len(w.roles))
            if w.role_at(seat, phase) == "Hermit"
            and not (role in HERMIT_CHOOSES
                     and hermit_thinks_townsfolk(w, seat))]


# --------------------------------------------------------------------------
# The Plague Doctor (28.10.2026, claude/pestdoktor-lesarten.md)
# --------------------------------------------------------------------------
# "If you die, the Storyteller gains a Minion ability." Nobody holds it:
# the Storyteller is the seat `STORYTELLER`, which no player is, so it is
# never drunk, poisoned or dead. Which ability is a story
# (`worlds.PlagueGift`, solver.a_plague_doctor_gives_the_storyteller).
STORYTELLER = None

# Every ability the Storyteller may gain that changes nothing the town
# sees (B Weg 3), as one story.
PLAGUE_UNSEEN = "*"


def storyteller_has(w, role, phase):
    """Has the Storyteller that Minion ability at this moment?"""
    return role is not None and role in w.plague_at(STORYTELLER, phase)


def has_plague_ability(w, s, seat, role, phase):
    """Was this Minion given that ability by the Plague Doctor's death —
    the Spy's, the Scarlet Woman's, the Wraith's, the Fearmonger's or the
    Goblin's, their jinxes (E Weg 1) — and is it a Minion still? Its own
    then: it rests while the Minion is drunk or poisoned."""
    if role is None or seat is None:
        return False
    if role in w.plague_at(seat, phase) \
            and TEAM.get(w.role_at(seat, phase)) == "minion":
        return True
    # Or the Alchemist's own, from the first night (`AlchemistGift`): a
    # good Townsfolk with it while it holds the Alchemist (04.11.2026) —
    # none their jinxes say it has not (group 4, 05.11.2026); a Cannibal
    # that ate it, the one that Alchemist had (stage 2b, 13.11.2026).
    return role not in ALCHEMY_NOT_HELD \
        and role in alchemy_gifts(w, s, seat, phase) \
        and acts_as_alchemist(w, s, seat, phase)


# Their jinxes (group 4, 05.11.2026, claude/alchemist-gruppe-4-lesarten.md):
# an Alchemist with one of these has no such ability — the Spy's, the
# Widow's and the Wraith's give it a guess instead (`AlchemistGuess`).
ALCHEMY_NOT_HELD = frozenset({"Spy", "Widow", "Wraith", "Marionette",
                              "Mastermind"})
ALCHEMY_GUESSES = frozenset({"Spy", "Widow", "Wraith"})


def alchemy_holds(w, s, seat, key, phase):
    """An Alchemist — or a Philosopher that took it — with that Minion's
    ability then (group 3, 05.11.2026)."""
    return key in alchemy_gifts(w, s, seat, phase) \
        and acts_as_alchemist(w, s, seat, phase)


def alchemy_gifts(w, s, seat, phase):
    """The Minion abilities this seat has as the Alchemist then: marked on
    its seat in this story — or, a Cannibal that ate the Alchemist, the
    one marked on that Alchemist's (stage 2b, D, 13.11.2026)."""
    if w.role_at(seat, phase) == "Cannibal":
        meal = cannibal_meal(w, s, seat, phase) \
            if cannibal_ate(w, s, seat, phase) == "Alchemist" else None
        return w.plague_at(meal[0], phase) if meal is not None else ()
    return w.plague_at(seat, phase)


def acts_as_alchemist(w, s, seat, phase):
    """Holding the Alchemist then — or a Philosopher that took it, from the
    night it chose, which gets a Minion ability of its own (Patrick,
    04.11.2026); or a Cannibal that ate it, with the one the Alchemist had
    (stage 2b, D, 13.11.2026)."""
    role = w.role_at(seat, phase)
    if role == "Alchemist":
        return True
    if role == "Cannibal":
        return s is not None and "Cannibal" in s.script.keys \
            and cannibal_ate(w, s, seat, phase) == "Alchemist"
    if role != "Philosopher":
        return False
    took = (s.philosophies() or {}).get(seat)
    return bool(took) and took[0] == "Alchemist" \
        and phase_index(phase) >= phase_index(took[1]) \
        and not _back_since(s, seat, took[1], phase)


def plague_holders(w, s, role, phase):
    """Every Minion with that ability through the Plague Doctor then."""
    marked = getattr(w, "_plagues_by_seat", None)
    if not marked or role is None:
        return []
    # And a Cannibal with the ability of the Alchemist it ate (stage 2b,
    # 13.11.2026): the mark is on that Alchemist's seat, not its own.
    seats = set(k for k in marked if k is not None) \
        | set(cannibal_holders(w, s, "Alchemist", phase))
    return [seat for seat in sorted(seats)
            if has_plague_ability(w, s, seat, role, phase)]


def plague_spy(w, seat, phase):
    """A Minion with the Spy's ability through the Plague Doctor then (its
    jinx, E Weg 1): from then on it registers as the Spy does (Pestdoktor
    Stufe 2, H Weg 1, 29.10.2026) — whether that needed it working is the
    plan's, as for the Spy (`_misregistered`)."""
    if seat is None or not getattr(w, "_plagues_by_seat", None):
        return False
    return "Spy" in w.plague_at(seat, phase) \
        and TEAM.get(w.role_at(seat, phase)) == "minion"


def registers_of(w, seat, phase):
    """The teams this seat may register as besides its own: its
    character's, and the Spy's where it has that ability (H Weg 1)."""
    got = CHARACTERS[w.role_at(seat, phase)].registers
    if plague_spy(w, seat, phase):
        return frozenset(got) | frozenset(CHARACTERS["Spy"].registers)
    return got


def registers_here(w, seat, phase, claimed):
    """`registers_as_role` for this seat at that moment: a Minion with the
    Spy's ability may show as a Townsfolk or an Outsider (H Weg 1)."""
    actual = w.role_at(seat, phase)
    if registers_as_role(actual, claimed):
        return True
    return claimed in TEAM and TEAM[claimed] in CHARACTERS["Spy"].registers \
        and plague_spy(w, seat, phase)


def evil_registrations_here(w, seat, phase):
    """`evil_registrations` for this seat at that moment, with the Spy's
    good for a Minion that has its ability (H Weg 1)."""
    got = evil_registrations(w.role_at(seat, phase),
                             w.alignment_at(seat, phase))
    if False not in got and plague_spy(w, seat, phase):
        return (True, False)
    return got


def sober_seat(w, s, seat, role, phase):
    """Whose sobriety this seat's ability as that character rests on: its
    own, or the Boffin's where the Boffin gave it (26.10.2026)."""
    if role is None or "Boffin" not in s.script.keys \
            or w.role_at(seat, phase) == role:
        return seat
    if has_boffin_ability(w, s, seat, role, phase):
        given = boffin_gift(w, s, seat, phase)
        if given is None or role not in boffin_abilities(given, phase):
            # An Alchemist's Boffin gave it: its sobriety (group 4b).
            got = alchemist_boffin_seat(w, s, phase)
            return seat if got is None else got
        got = boffin_seat(w, s, phase)
        if got is None and storyteller_has(w, "Boffin", phase):
            return STORYTELLER            # nothing can stop it (D Weg 1)
        return seat if got is None else got
    return seat


def drunk_by_its_philosopher(w, s, seat, role, phase):
    """Was the real holder drunk at that moment because a living
    Philosopher had taken its character? Then its ability did nothing —
    a Sweetheart or a Barber dying that way leaves nobody drunk and no
    swap (way 1, 13.10.2026)."""
    for who in (s.philosophies() or {}):
        if who != seat and who in s.alive_set(phase) \
                and took_it(w, s, who, role, phase):
            return True
    return False


def falls_as(w, s, seat, role, phase):
    """Did this seat die at that moment *as* that character, its ability
    working as far as a Philosopher is concerned: holding it, and not
    drunk because a Philosopher took it — or a Philosopher that took it."""
    if w.role_at(seat, phase) == role:
        return not drunk_by_its_philosopher(w, s, seat, role, phase)
    return took_it(w, s, seat, role, phase)


def holding_now(w, s, role, phase):
    """The seat holding that character now: the Demon if it is that one,
    else a living holder, else whoever held it first.

    `find_at` gives the first seat holding it, and a Demon that died and
    went to the Scarlet Woman still holds its character on its corpse.
    So a Po, a Pukka or a Vortox the Scarlet Woman inherited never acted:
    the rules asked the corpse (found 14.10.2026, Stelle 59, once a
    Slayer's shot handed a Po on in daylight)."""
    # Either of two living Demons (Hatter stage 2, 25.10.2026).
    for demon in w.demons_at(phase):
        if w.role_at(demon, phase) == role:
            return demon
    alive = s.alive_set(phase)
    first = None
    for seat in range(len(w.roles)):
        if w.role_at(seat, phase) == role:
            if seat in alive:
                return seat
            if first is None:
                first = seat
    return first


def works_as(w, s, seat, role, phase):
    """Could this seat's ability as that character have worked then, as
    far as a Philosopher is concerned? Holding it and not drunk because a
    Philosopher took it, or a Philosopher that took it. For what the town
    watched happen in daylight: a landed shot, a Virgin's nominator
    falling, a Golem's nominee, an Alsaahir's win (group 5, 14.10.2026)."""
    return falls_as(w, s, seat, role, phase)


def has_it(w, s, seat, role, phase):
    """Holding that character then, or a Philosopher that took it."""
    return w.role_at(seat, phase) == role or took_it(w, s, seat, role, phase)


def taken_by_a_philosopher(s, role):
    """Did any Philosopher on the board take that character?"""
    return any(taken == role for taken, _since
               in (s.philosophies() or {}).values())


def _may_be_impaired(w, s, seat, night):
    """Could anything have made this seat drunk or poisoned that night?

    Asked while the sources are being worked out, it says yes: that keeps
    worlds, and the sources may themselves be asking about a side."""
    if getattr(s, "_cult_busy", False):
        return True
    s._cult_busy = True
    try:
        from .impairment import sources_on
        return any(seat in source.seats for source in sources_on(w, s, night))
    finally:
        s._cult_busy = False


def _beside_alive(s, seat, phase):
    """The nearest seat each way that the board has as alive."""
    alive = s.alive_set(phase)
    n = s.n_players
    out = []
    for step in (1, -1):
        for gap in range(1, n):
            other = (seat + step * gap) % n
            if other in alive:
                if other not in out:
                    out.append(other)
                break
    return out


def cult_sides(w, s, seat, phase):
    """Every side a Cult Leader may be on at this moment, as "is it evil".

    "Each night, you become the alignment of an alive neighbour." At the
    end of every night, the first included; its turn is late (48, then
    66), so a reading that night still sees the side it had.

      * By how the neighbour **registers**, not by what it is: beside a
        Townsfolk and the Recluse it may turn evil, beside a Spy good
        (table ruling, 11.10.2026). Whichever neighbour and whichever
        reading is the Storyteller's, so every one is open.
      * Neighbours as the board has them. A Zombuul that died once
        registers as dead and is no neighbour (the same ruling).
      * Drunk or poisoned it keeps the side it had. Whether it was is the
        plan's to settle, so the old side stays open wherever something
        could have reached it that night.
      * Dead, it has no ability and stays as it was.
      * Somebody evil made the Cult Leader stays evil (its jinx with the
        Pit-Hag): not for one dealt it and turned later, which changes
        like any other.
    """
    done = (phase_index(phase) + 1) // 2      # nights that have ended
    sides = None
    base = None
    fixed = False
    for k in range(1, done + 1):
        night = f"N{k}"
        if not acts_as_cult_leader(w, s, seat, night):
            sides, base, fixed = None, None, False
            continue
        now = w.evil_at(seat, night)
        if sides is None:
            sides = {now}
            fixed = now and w.roles[seat] != w.role_at(seat, night)
        elif now != base:
            sides = {now}                 # turned by something else since
        base = now
        if fixed or seat not in s.alive_set(f"D{k}"):
            continue
        around = [p for p in _beside_alive(s, seat, f"D{k}") if p != seat]
        if not around:
            continue
        allowed = set()
        for other in around:
            if acts_as_cult_leader(w, s, other, night):
                allowed |= {True, False}
            else:
                allowed |= set(evil_options(w, s, other, night))
        if _may_be_impaired(w, s, seat, k):
            allowed |= sides
        sides = allowed
    if not acts_as_cult_leader(w, s, seat, phase):
        return {w.evil_at(seat, phase)}
    now = w.evil_at(seat, phase)
    if sides is None or now != base:
        return {now}
    return sides


def evil_options(w, s, seat, phase):
    """How this seat may register, evil or good, for a reading.

    `evil_registrations`, and one thing more: the Lycanthrope's faux paw.
    "One good player registers as evil" — surely, not perhaps — while the
    Lycanthrope lives and works (table ruling, 11.10.2026). Which player
    is a hidden choice the solver tries one by one (`state._hidden`), and
    whether the Lycanthrope worked is the plan's: so this answers for a
    working one unless asked otherwise (`state._faux_mode`), and leaves a
    mark that it was asked (`state._faux_hit`), so the caller can try the
    other way too (`solver._plain_failures`).
    """
    if s is not None and _cult_on_script(s) \
            and acts_as_cult_leader(w, s, seat, phase):
        # Its side is worked out from its neighbours — and it may still be
        # the faux paw, which reads evil whatever side that left it on
        # (open item 55, 12.10.2026: this returned before asking).
        got = tuple(sorted(cult_sides(w, s, seat, phase), reverse=True))
    elif s is not None and side_open(w, s, seat, phase):
        got = (True, False)               # a Philosopher's Goon
    else:
        got = evil_registrations_here(w, seat, phase)
    hidden = getattr(s, "_hidden", None) if s is not None else None
    if not hidden or hidden[0] is None or hidden[0] != seat:
        return got
    lyc = faux_paw_lycanthrope(w, s, phase)
    if lyc is None:
        return got
    s._faux_hit = True
    if getattr(s, "_faux_mode", "on") == "off":
        return got
    return (True,)


class _SidesFixed:
    """A world whose open sides are pinned one way: everything as `w` has
    it, but `evil_at` answers from `fixed` for the seats in it."""

    def __init__(self, w, fixed):
        self._w, self._fixed = w, fixed

    def __getattr__(self, name):
        return getattr(self._w, name)

    def evil_at(self, seat, phase):
        if seat in self._fixed:
            return self._fixed[seat]
        return self._w.evil_at(seat, phase)


def each_real_side(w, s, phase):
    """The world once for every way the sides nobody follows could really
    be at this moment: a Cult Leader's, which the solver leaves open
    (`cult_sides`), and a Goon's.

    For "was that reading true?" under a Vortox (Stelle 72, 22.10.2026):
    true only if it is true every way. Asked of the dealt side alone, a
    Cult Leader that had turned evil was counted good, an Oracle's false
    number read as true, and the Vortox had to be off.
    """
    open_ = []
    for seat in range(len(w.roles)):
        if s is not None and _cult_on_script(s) \
                and acts_as_cult_leader(w, s, seat, phase):
            sides = tuple(sorted(cult_sides(w, s, seat, phase)))
        elif s is not None and side_open(w, s, seat, phase):
            sides = (False, True)
        else:
            continue
        # And one settled on a side the deal does not show: a Cult Leader
        # that has turned evil, on one side only. Left out, the reading
        # was judged against the dealt good side (seed 208 of the line with
        # Acrobat and Pit-Hag, 31.10.2026).
        if len(sides) > 1 or (len(sides) == 1
                              and sides[0] != w.evil_at(seat, phase)):
            open_.append((seat, sides))
    if not open_:
        yield w
        return
    seats = [seat for seat, _ in open_]
    for combo in product(*(sides for _, sides in open_)):
        yield _SidesFixed(w, dict(zip(seats, combo)))


def _possible_evil_counts(world, players, phase, s=None):
    """All values "number of evil among these players" could take.

    Asked of a moment, because on scripts where a player can change
    alignment the answer is not the same all game.

    **These have no `leaned_on`, deliberately.** A count reading holds if
    the number it was given is anywhere in this range, and the range is
    built from every combination of how everybody could register — so
    there is no single seat the answer depended on. A Chef told "one"
    beside two Recluses leaned on *one of them*, and which is not a
    question the reading can answer.

    Handling it properly would mean carrying a set of alternative
    explanations rather than one, and forbidding droisoning in whichever
    the plan chose. That is a real piece of work and it is not this one.
    Until then a count reading is permissive here: it can still hold with
    a droisoned Recluse in the middle of it, which is wrong and is
    written down rather than half-fixed.
    """
    options = [evil_options(world, s, p, phase) for p in players]
    return {sum(combo) for combo in product(*options)}


@dataclass
class Chef(Info):
    count: int = 0
    source_role = "Chef"

    def holds(self, w, s, rh, seat=None):
        n = len(w.roles)
        phase = f"N{self.night}"
        options = [evil_options(w, s, p, phase) for p in range(n)]
        possible = set()
        for combo in product(*options):
            pairs = sum(1 for i in range(n)
                        if combo[i] and combo[(i + 1) % n])
            possible.add(pairs)
        return self.count in possible

    def is_true(self, w, s, seat=None):
        """Whether that is how many evil pairs there really are.

        **What is so, not what could have been said** (table ruling,
        07.10.2026). A Recluse beside the Demon may register as evil,
        which makes "one" a legal answer at a table with no evil pair —
        and it is still a false one, so a Vortox may give it. Asked of
        `holds`, it read as true and the Vortox had to be off.
        """
        n = len(w.roles)
        phase = f"N{self.night}"
        return self.count == sum(
            1 for i in range(n)
            if w.evil_at(i, phase) and w.evil_at((i + 1) % n, phase))


def _living_neighbours(state, night, p):
    """The nearest living seat each way, as the Empath sees it.

    In Trouble Brewing the Demon kills before the Empath wakes, so
    tonight's victim is already gone and the count reads past them.
    """
    phase = f"N{night}"
    alive = [q for q in state.alive_at(phase)
             if phase not in state.died_at(q)]
    if p not in alive or len(alive) < 3:
        return [x for x in alive if x != p]
    idx = alive.index(p)
    return [alive[(idx - 1) % len(alive)], alive[(idx + 1) % len(alive)]]


@dataclass
class Empath(Info):
    count: int = 0
    source_role = "Empath"

    def holds(self, w, s, rh, seat=None):
        who = self.player if seat is None else seat
        # Killed before they could wake: there is no reading to check.
        if f"N{self.night}" in s.died_at(who):
            return True
        nb = _living_neighbours(s, self.night, who)
        return self.count in _possible_evil_counts(w, nb, f"N{self.night}",
                                                   s)

    def is_true(self, w, s, seat=None):
        """Whether that many of its neighbours really are evil — see
        `Chef.is_true`."""
        who = self.player if seat is None else seat
        phase = f"N{self.night}"
        if phase in s.died_at(who):
            return False                  # never woke: nothing was said
        nb = _living_neighbours(s, self.night, who)
        return self.count == sum(1 for p in nb if w.evil_at(p, phase))


@dataclass
class FortuneTeller(Info):
    a: int = 0
    b: int = 0
    yes: bool = False
    source_role = "FortuneTeller"

    def holds(self, w, s, rh, seat=None):
        pair = (self.a, self.b)
        phase = f"N{self.night}"
        # Looking for the Demon specifically, not for evil — so a Goon
        # that has turned is nothing to it.
        #
        # **Any** seat holding a Demon character, dead or alive, not just
        # the one doing the killing: "If they choose a dead Demon, then
        # the Fortune Teller still receives a nod" (wiki). After the
        # Scarlet Woman takes over, the executed Imp is still an Imp. This
        # asked `demon_at` — who acts tonight — and a true yes on the old
        # Imp read as impossible. Found by the engine of the single-player
        # game, which had it right.
        hard_demon = any(TEAM[w.role_at(x, phase)] == "demon" for x in pair) \
            or babysitter_at(w, phase) in pair
        recluse = any(w.role_at(x, phase) == "Recluse" for x in pair)
        herring = rh in pair
        if self.yes:
            return hard_demon or recluse or herring
        # A "no" means: no actual Demon and not the red herring.
        # The Recluse MAY register as good, so it does not interfere.
        return (not hard_demon) and (not herring)

    def is_true_with(self, w, rh):
        """Whether the answer is what its ability really yields, with the
        red herring on this seat.

        A Demon in the pair, or the herring: the herring is the Fortune
        Teller's own ability and is as real to it as the Demon. A Recluse
        is not — a yes on one is legal and false (table ruling,
        07.10.2026; see `Chef.is_true`). Takes the herring, which
        `is_true` elsewhere has no need of, hence the other name.
        """
        pair = (self.a, self.b)
        phase = f"N{self.night}"
        really = any(TEAM[w.role_at(x, phase)] == "demon" for x in pair) \
            or babysitter_at(w, phase) in pair or rh in pair
        return self.yes == really


@dataclass
class Undertaker(Info):
    target: int = 0
    role: str = ""
    source_role = "Undertaker"

    def holds(self, w, s, rh, seat=None):
        # Only an execution that killed somebody gives the Undertaker
        # anything, and the character they held when it happened is not
        # the character they were dealt if the Demon changed hands.
        day = self.night - 1
        if s.execution_death(day) != self.target:
            return False
        return registers_here(w, self.target, f"D{day}", self.role)

    def is_true(self, w, s, seat=None):
        """Whether the executed seat really was that character."""
        return w.role_at(self.target, f"D{self.night - 1}") == self.role

    def leaned_on(self, w, s, seat=None):
        # Read at the day of the execution, which is when the seat had to
        # be showing as what the Undertaker was told.
        day = self.night - 1
        if _misregistered(w, self.target, f"D{day}", self.role):
            return (self.target,)
        return ()


@dataclass
class Ravenkeeper(Info):
    target: int = 0
    role: str = ""
    source_role = "Ravenkeeper"

    def holds(self, w, s, rh, seat=None):
        return registers_here(w, self.target, f"N{self.night}", self.role)

    def is_true(self, w, s, seat=None):
        """Whether that seat really was that character."""
        return w.role_at(self.target, f"N{self.night}") == self.role

    def leaned_on(self, w, s, seat=None):
        phase = f"N{self.night}"
        if _misregistered(w, self.target, phase, self.role):
            return (self.target,)
        return ()


def _registers_townsfolk(role):
    return TEAM[role] == "townsfolk" or role == "Spy"


@dataclass
class GrandmotherInfo(Info):
    """Shown a good player and the character they hold.

    That seat is the grandchild from then on — a token the Storyteller
    puts down, not a character anybody holds. Whether the reading was
    true or invented, the token goes on the seat she was shown, which is
    why the grandchild is read off this row rather than off the world.
    """

    target: int = 0
    role: str = ""
    source_role = "Grandmother"

    def holds(self, w, s, rh, seat=None):
        # Read on the night she was shown it: the first, or the night
        # she came back from the dead and was shown a new one.
        phase = f"N{self.night}"
        shown = w.role_at(self.target, phase)
        if not registers_here(w, self.target, phase, self.role):
            return False
        # She is shown a *good* player, and the Spy can be one of those —
        # a Minion with its ability too (Pestdoktor Stufe 2, H).
        return not w.evil_at(self.target, phase) or shown == "Spy" \
            or plague_spy(w, self.target, phase)

    def is_true(self, w, s, seat=None):
        """Whether that seat really is that character, and good — see
        `Chef.is_true`."""
        phase = f"N{self.night}"
        return w.role_at(self.target, phase) == self.role \
            and not w.evil_at(self.target, phase)


def _its_demon_may_be_off(source, tonight):
    """Could the Demon behind this poison be drunk or poisoned itself, and
    the poison rest (Stelle 2, 24.12.2026)? Only a No Dashii's and a
    Vigormortis's, and only where something reaches that seat."""
    from .impairment import rests_with
    off = rests_with(source)
    return off is not None and any(
        off in other.seats for other in tonight if other is not source)


def _possible_impairment_counts(world, state, night):
    """How many seats could have been impaired on this night.

    **And how many abilities went wrong without being impaired.** Those
    are different things, and the Acrobat is what forced the distinction:
    an Acrobat whose pick was droisoned should die, and a Tea Lady beside
    it stops that. Nothing was poisoned — the ability was *prevented* —
    and by the rules a prevented ability is one that went wrong, so a
    Mathematician sees it.

    Counted as a widening of the top of the range rather than a
    certainty, because whether the Acrobat would have died depends on
    where the night's droisoning landed, which is settled later.


    A range rather than a number, because the solver never decides where
    a Poisoner went unless something forces it. What it does know is the
    shape: whoever is *always* impaired — anybody holding somebody else's
    token, or a whole table a Minstrel has silenced — plus at most one
    seat per source that has to land somewhere.

    The bottom of the range is the always-impaired on their own, which
    assumes every source landed on somebody already impaired. The top is
    those plus every source landing somewhere fresh.

    Returned as a pair, since every count between the two is reachable:
    a source that can hit a fresh seat can also hit one already taken.
    """
    from .impairment import sources_on

    # Only the living have an ability to go wrong. A swapped Snake
    # Charmer stays poisoned after it dies, and counting the corpse made
    # a Mathematician's honest nought impossible (29.09.2026). The
    # simulator counted a dead Drunk but not a dead Snake Charmer, so the
    # two disagreed in both directions at once.
    living = set(state.alive_set(f"N{night}"))

    always, movable = set(), []
    # Whether a source is certain is decided on its whole reach, and only
    # then are the living counted: a Vigormortis may put its poison on a
    # dead Townsfolk, and trimming the reach first made its one living
    # choice look certain.
    from .impairment import ORGAN_GRINDER_BY_CHOICE
    tonight = sources_on(world, state, night)
    for source in tonight:
        # Its own choice, so not another character's doing (10.10.2026).
        if source.name == ORGAN_GRINDER_BY_CHOICE:
            continue
        # A Pixie refused its ability: nobody's ability went wrong.
        if source.name == "Pixie, not granted":
            continue
        # Free *and* reaching everybody it touches — a Drunk holding
        # somebody else's token, a Minstrel silencing the table. Those
        # have capacity enough for their whole reach and there is nothing
        # to choose.
        #
        # A free source that still has to pick is a different thing: a
        # Vigormortis poisons *one* of the two Townsfolk beside a dead
        # Minion and the Storyteller chooses which. Counting its whole
        # reach as certainly impaired said two where the answer was one —
        # and worse, a capacity of one against a reach of two came out as
        # a range of (0, 0), because it went into `always` and `always`
        # was then compared against nothing.
        # A Preacher or a Xaan rests while it is drunk or poisoned itself,
        # and that is settled by the plan, not here: either way, as with
        # a source that picks (10.10.2026). So does every source with a
        # seat behind it (`actor`): a Courtier poisoned by the Xaan when it
        # named the Pixie made nobody drunk, and the Mathematician's
        # honest nought read as impossible (Stelle 65, seed 1988,
        # 30.10.2026).
        if source.free_for_everyone() and source.capacity >= len(source.seats) \
                and source.actor is None \
                and not _its_demon_may_be_off(source, tonight):
            always |= set(source.seats) & living
        else:
            movable.append(source)

    # The Drunk's jinx with the Mathematician reaches a Hermit that thinks
    # it is a Townsfolk, where the Drunk is on the script (Patrick,
    # 12.11.2026): counted as the Drunk is, every night it lives. Not
    # impaired for that — its Outsider abilities work.
    if "Drunk" in state.script.keys:
        phase = f"N{night}"
        always |= {p for p in living if world.role_at(p, phase) == "Hermit"
                   and TEAM.get(world.believes[p]) == "townsfolk"}
    most = len(always)
    for source in movable:
        most += min(source.capacity, len(set(source.seats) & living - always))
    return len(always), min(most, state.n_players)


def _could_be_minion(world, seat, phase):
    """Could this seat have shown as a Minion, if the Storyteller liked?"""
    return (world.team_at(seat, phase) == "minion"
            or "minion" in CHARACTERS[world.role_at(seat, phase)].registers)


def _must_be_minion(world, seat, phase):
    """Is there no way for this seat to have shown as anything else?

    A Spy is a Minion that registers as good, so it can nominate without
    the Town Crier hearing a thing. Nobody else on these scripts can.
    """
    if world.team_at(seat, phase) != "minion":
        return False
    return not any(t != "minion"
                   for t in registers_of(world, seat, phase))


@dataclass
class FlowergirlInfo(Info):
    """Whether the Demon voted during the day just gone.

    Asked on the night after, so a reading on night three is about day
    two. Read off the Demon at that day rather than off the deal, because
    after a handover the question is about whoever held it then.
    """

    voted: bool = False
    source_role = "Flowergirl"

    def weighed(self, state):
        # A day voted with eyes closed left no votes on the board, and the
        # Storyteller still saw who voted: nothing to check it against
        # (10.10.2026). Kept and not weighed, so a Vortox reads nothing
        # into it either.
        return not any(type(info).__name__ == "BlindVote"
                       and info.night == self.night - 1
                       for info in state.infos)

    def holds(self, w, s, rh, seat=None):
        day = self.night - 1
        if day < 1:
            return False              # there was no day before the first
        if not self.weighed(s):
            return True
        phase = f"D{day}"
        demons = w.demons_at(phase)
        if not demons:
            return not self.voted     # no Demon, so it voted for nothing
        # Either of two living Demons (Hatter stage 2, B Weg 1).
        voted = (s.votes or {}).get(day, ())
        return any(d in voted for d in demons) == self.voted


@dataclass
class TownCrierInfo(Info):
    """Whether a Minion nominated during the day just gone.

    A "yes" needs only one nominator who could have shown as a Minion —
    the Storyteller chooses how anybody registers. A "no" is the harder
    claim: every nominator has to have been able to show as something
    else, which a Spy can and an ordinary Minion cannot.
    """

    nominated: bool = False
    source_role = "TownCrier"

    def holds(self, w, s, rh, seat=None):
        day = self.night - 1
        if day < 1:
            return False
        phase = f"D{day}"
        who = (s.nominations or {}).get(day, ())
        if self.nominated:
            return any(_could_be_minion(w, seat_, phase) for seat_ in who)
        return not any(_must_be_minion(w, seat_, phase) for seat_ in who)

    def is_true(self, w, s, seat=None):
        """Whether a Minion really nominated, as against could have.

        `holds` allows for registration both ways — a Spy may be shown as
        a Townsfolk, so "no Minion nominated" is a legal thing to say on
        a day one did. That is right for legality and wrong for truth,
        and a Vortox needs truth: it falsifies what an ability yields,
        and a reading made false by registration is already false.
        """
        day = self.night - 1
        if day < 1:
            return False
        phase = f"D{day}"
        who = (s.nominations or {}).get(day, ())
        really = any(TEAM[w.role_at(seat_, phase)] == "minion"
                     for seat_ in who)
        return really if self.nominated else not really


@dataclass
class OracleInfo(Info):
    """How many of the dead are evil.

    The Empath's question asked of the other half of the table. Counted
    by how a seat *registers*, so a dead Recluse may be shown either way
    and a dead Spy likewise — which is why this is a set of possible
    answers rather than one.
    """

    count: int = 0
    source_role = "Oracle"

    def holds(self, w, s, rh, seat=None):
        # Including whoever fell tonight.
        #
        # The Oracle reads at slot 59 and a Demon kills at 24, so by the
        # time it counts, tonight's victim is dead. `alive_set` reports
        # who was alive at the *start* of the night, which is a different
        # question — and the night order is what makes the difference
        # visible.
        phase = f"N{self.night}"
        dead = [p for p in range(len(w.roles))
                if p not in s.alive_set(phase) or phase in s.died_at(p)]
        return self.count in _possible_evil_counts(w, dead, phase, s)

    def is_true(self, w, s, seat=None):
        """Whether that many of the dead really are evil — see
        `Chef.is_true`."""
        phase = f"N{self.night}"
        return self.count == sum(
            1 for p in range(len(w.roles))
            if (p not in s.alive_set(phase) or phase in s.died_at(p))
            and w.evil_at(p, phase))


@dataclass
class SeamstressInfo(Info):
    """Whether two players are the same side.

    Once per game, and strong: it splits the table in one reading. By
    registration, so a Recluse may read either way.
    """

    a: int = 0
    b: int = 0
    same: bool = False
    source_role = "Seamstress"

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        # Every way the pair could have registered, and whether any of
        # them gives the answer that was heard.
        # By the seat's side as it stands, like the Empath and the Chef:
        # a Pit-Hag's good Poisoner or an Ogre that turned is not the
        # side its character was printed on.
        for first in evil_options(w, s, self.a, phase):
            for second in evil_options(w, s, self.b, phase):
                if (first == second) == self.same:
                    return True
        return False

    def is_true(self, w, s, seat=None):
        """Whether the two really are on the same side — see
        `Chef.is_true`."""
        phase = f"N{self.night}"
        return (w.evil_at(self.a, phase) == w.evil_at(self.b, phase)) \
            == self.same


@dataclass
class JugglerInfo(Info):
    """How many of the day's guesses were right.

    Guessed publicly during the day, answered that night, so the row sits
    on the night the number arrived and carries the guesses with it.

    "Its first day" means the first day of *this* Juggler — a Pit-Hag can
    make one on night three, and it juggles on day three. Nothing here
    enforces which day that was; the row says which night the number came
    on, and that is what gets checked.

    Guesses are matched by registration, so guessing "Recluse" at a seat
    the Storyteller was showing as a Minion can be wrong even though the
    seat really is the Recluse.
    """

    guesses: tuple = ()          # ((seat, role), ...)
    count: int = 0
    source_role = "Juggler"

    def holds(self, w, s, rh, seat=None):
        # Guessed during the day before, so read at that day.
        phase = f"D{self.night - 1}"
        right = 0
        for guess in self.guesses:
            # The page sends {player, role} and the tests hand over
            # [seat, role]. Both are read here rather than normalised on
            # the way in, so a row loaded from an old save still means
            # what it meant when it was written.
            #
            # The JavaScript learned this months ago and Python never
            # did, because nothing had ever fed it a page-shaped row —
            # the corpus is built from tuples. A simulator producing the
            # page's shape found it in one game.
            if isinstance(guess, dict):
                who, role = guess.get("player"), guess.get("role")
            else:
                who, role = guess
            if role and registers_here(w, int(who), phase, role):
                right += 1
        return right == self.count

    def is_true(self, w, s, seat=None):
        """Whether that many guesses named what the seat really was —
        see `Chef.is_true`."""
        phase = f"D{self.night - 1}"
        right = 0
        for guess in self.guesses:
            if isinstance(guess, dict):
                who, role = guess.get("player"), guess.get("role")
            else:
                who, role = guess
            if role and w.role_at(int(who), phase) == role:
                right += 1
        return right == self.count


# What a Savant can be told, when it is one of these. Anything else stays
# words. Each is something the board can answer, and the list is kept
# short on purpose: a statement nobody types is a statement nobody needs.
SAVANT_KINDS = ("evil", "good", "same", "different", "demon_among",
                "in_play", "not_in_play", "outsiders", "is")


def savant_truths(says, w, phase, real=False, s=None):
    """Which answers could this statement have had?

    A set of booleans, because registration can make one statement
    either: a Recluse "is evil" is true or false as the Storyteller
    likes. With `real`, what the seat actually is — the Vortox's question,
    since a misregistered statement is already false.

    With the state, a side that moves is read as it may have moved: a
    Cult Leader's from its neighbours, a Philosopher's Goon either way.
    Without it, a Cult Leader that had turned was asked for the side it
    was dealt (found at the gate of Stelle 60, 19.10.2026). Not the
    Lycanthrope's faux paw, which `evil_options` adds for the other
    readings: whether it reaches a Savant is a question of its own.
    """
    kind = says.get("kind")
    n = len(getattr(w, "roles", ()))

    def evil(seat):
        # Its side is open either way, real or read: which side the Cult
        # Leader took or the Goon was given is the Storyteller's.
        if s is not None and _cult_on_script(s) \
                and acts_as_cult_leader(w, s, seat, phase):
            return set(cult_sides(w, s, seat, phase))
        if s is not None and side_open(w, s, seat, phase):
            return {True, False}
        if real:
            return {bool(w.evil_at(seat, phase))}
        return set(evil_registrations_here(w, seat, phase))

    if kind == "evil":
        return evil(int(says["seat"]))
    if kind == "good":
        return {not v for v in evil(int(says["seat"]))}
    if kind in ("same", "different"):
        want_same = kind == "same"
        return {(a == b) == want_same
                for a in evil(int(says["a"])) for b in evil(int(says["b"]))}
    if kind == "is":
        seat, role = int(says["seat"]), says["role"]
        actual = w.role_at(seat, phase)
        out = {actual == role}
        if not real and registers_here(w, seat, phase, role):
            out.add(True)
        return out
    if kind in ("in_play", "not_in_play"):
        role = says["role"]
        held = [w.role_at(p, phase) for p in range(n)]
        there = role in held
        out = {there}
        if not real and any(registers_here(w, p, phase, role)
                            for p in range(n)):
            out.add(True)
        return out if kind == "in_play" else {not v for v in out}
    if kind == "demon_among":
        seats = {int(x) for x in says.get("seats") or ()}
        out = {any(d in seats for d in w.demons_at(phase))}
        if not real and any(
                "demon" in CHARACTERS[w.role_at(p, phase)].registers
                for p in seats):
            out.add(True)
        return out
    if kind == "outsiders":
        count = int(says["count"])
        teams = [(w.role_at(p, phase), TEAM[w.role_at(p, phase)])
                 for p in range(n)]
        actual = sum(1 for _r, t in teams if t == "outsider")
        if real:
            return {actual == count}
        # Outsiders that can read as something else, and others that can
        # read as an Outsider, widen what the count could have been.
        lo = sum(1 for r, t in teams if t == "outsider"
                 and not (CHARACTERS[r].registers - {"outsider"}))
        hi = actual + sum(1 for p, (r, t) in enumerate(teams)
                          if t != "outsider"
                          and "outsider" in registers_of(w, p, phase))
        out = set()
        if lo <= count <= hi:
            out.add(True)
        if not (lo == hi == count):
            out.add(False)
        return out
    raise ValueError(f"not a Savant statement: {kind!r}")


@dataclass
class SavantInfo(Info):
    """Two statements, one true and one false.

    Written down as words, always. A Savant's pair can be anything from
    "the Demon sits beside an Outsider" to "no Minion has yet chosen a
    man", and checking arbitrary claims about a board is a different
    program from this one — so words alone are kept and shown and not
    weighed.

    But most of what a Storyteller actually says is one of a handful of
    shapes: somebody is evil, two players are on the same side, a
    character is in play, there are so many Outsiders. When *both*
    statements are entered as one of those (`first_says`,
    `second_says`, see `SAVANT_KINDS`), the row is weighed: exactly one
    of them was true. Under a Vortox both were false, and a droisoned
    Savant can have been told anything.

    Read on the day of the visit: the row's `night` is the day, and
    poison from that night reaches it, as it reaches the whole day.

    A Savant with nothing weighed is still not nothing: recording one is
    somebody claiming to have visited the Storyteller, so a world with no
    Savant in it pays for that claim the same as any other.
    """

    first: str = ""
    second: str = ""
    first_says: Optional[dict] = None
    second_says: Optional[dict] = None
    source_role = "Savant"

    def weighed(self, state):
        return bool(self.first_says) and bool(self.second_says)

    def _phase(self):
        return f"D{self.night}"

    def _visits(self, w):
        """The boards the Savant may have asked about: the day as it
        ended, and — when a Demon was made in daylight — the morning
        before it.

        Patrick, Stelle 60 (b), Weg 2 (19.10.2026): a Savant may visit
        the Storyteller at any time of the day, before a Slayer's hit or
        an execution or after it. A Scarlet Woman stepping up in daylight
        is the change that tells the two apart; a Farmer's heir, dated at
        the day too, came from the night and stays in the morning.
        """
        boards = [w]
        changes = getattr(w, "changes", None)
        if not changes:
            return boards
        day = phase_index(self._phase())
        kept = tuple(c for c in changes
                     if not (phase_index(c.phase) == day
                             and TEAM.get(getattr(c, "role", None))
                             == "demon"))
        if len(kept) != len(changes):
            from .worlds import Timeline
            boards.append(Timeline(w.world, kept) if kept else w.world)
        return boards

    def holds(self, w, s, rh, seat=None):
        if not self.weighed(s):
            return True                # the words are kept, not weighed
        for board in self._visits(w):
            one = savant_truths(self.first_says, board, self._phase(), s=s)
            two = savant_truths(self.second_says, board, self._phase(), s=s)
            if any(a != b for a in one for b in two):
                return True
        return False

    def is_true(self, w, s, seat=None):
        """For the Vortox: was anything in it *really* true? Under a
        working Vortox both statements are false — at whichever time of
        the day the Savant visited."""
        if not self.weighed(s):
            return False
        # True unless both could really have been false. A side that is
        # open (a Cult Leader's, a Goon's) can be either.
        return all(
            not (False in savant_truths(self.first_says, board,
                                        self._phase(), True, s)
                 and False in savant_truths(self.second_says, board,
                                            self._phase(), True, s))
            for board in self._visits(w))


@dataclass
class ArtistInfo(Info):
    """A yes-or-no question to the Storyteller — the question kept, the
    answer not solved.

    Same reason as the Savant: an Artist's question is whatever the
    player thought to ask, and it can be trivial or impossible. Recording
    it is still evidence there is an Artist.
    """

    question: str = ""
    answer: bool = False
    source_role = "Artist"

    def weighed(self, state):
        return False

    def holds(self, w, s, rh, seat=None):
        return True                    # kept, not weighed


@dataclass
class MoonchildChoice(Info):
    """Who the Moonchild pointed at on learning it died.

    Only a *good* target dies, so a seat that died the next day reads
    good and a seat that did not reads evil — which is the deduction, and
    it is the death rules that draw it rather than this row. What this
    does is say who was picked, since nobody else can know.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Moonchild"

    def holds(self, w, s, rh, seat=None):
        return True                    # the consequence is a death, not a claim


@dataclass
class ExorcistChoice(Info):
    """Which character the Exorcist named.

    Naming the Demon stops it waking, so a quiet night is explained by
    it — and that makes the seat holding that character likelier to be
    the Demon. The row records the choice; the shield rule does the rest.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Exorcist"

    def holds(self, w, s, rh, seat=None):
        return True


@dataclass
class InnkeeperChoice(Info):
    """The two the Innkeeper protected.

    Both are safe and one of them is drunk, and the Storyteller does not
    say which — so this narrows the drunk from the whole table to a pair,
    which is most of the value of confirming an Innkeeper at all.
    """

    is_a_choice = True

    a: int = 0
    b: int = 0
    source_role = "Innkeeper"

    def holds(self, w, s, rh, seat=None):
        return True


@dataclass
class SailorChoice(Info):
    """Who the Sailor chose.

    One of the two — the Sailor or whoever it chose — is drunk, and it is
    not told which. A Sailor executed and still standing was working, so
    in that case the drunk is the other one.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Sailor"

    def holds(self, w, s, rh, seat=None):
        return True


@dataclass
class OgreChoice(Info):
    """Who the Ogre picked on its first night.

    It takes that player's side for the rest of the game and is never
    told which — so the seat saying this cannot know what it means, and
    the solver can. The row records the choice; `an_ogre_picks_a_side`
    turns it into a side. From anybody but the Ogre it moves nothing.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Ogre"

    def holds(self, w, s, rh, seat=None):
        return True


@dataclass
class CerenovusMadness(Info):
    """"The Cerenovus made me mad about being the X", said by the one it
    chose.

    Madness itself leaves no mark: a player playing along is a good
    player lying, and the table cannot see that. What it can hear is
    somebody breaking madness to say they were shown the Cerenovus — and
    that says a Cerenovus is in play and was alive that night. The words
    can be made up like any other; a world with no Cerenovus pays for
    them as invented.

    The character has to be a good one: the Cerenovus picks a Townsfolk
    or an Outsider. Its own choice, so a Vortox does not reach it.
    """

    is_a_choice = True

    role: str = ""
    source_role = "Cerenovus"

    def holds(self, w, s, rh, seat=None):
        if TEAM.get(self.role) not in ("townsfolk", "outsider"):
            return False
        if seat is None or seat in s.alive_set(f"N{self.night}"):
            return True
        # Or an Alchemist with its ability, alive then (04.11.2026).
        from .solver import alchemists_with
        if alchemists_with(w, s, "Cerenovus", f"N{self.night}"):
            return True
        # Dead, and maddening people all the same: a Vigormortis's own
        # Minion keeps its ability.
        from .solver import killed_by_a_vigormortis
        return killed_by_a_vigormortis(w, s, seat, f"N{self.night}")


@dataclass
class PitHagChoice(Info):
    """A seat that became a character it was not dealt.

    Recorded rather than searched for, and that is the whole design.
    A Pit-Hag acts on any night, on any seat, for no reason the table
    sees — enumerating that would multiply the search by seats times
    characters times nights, almost all of it stories nothing is asking
    for. But when it *is* known, it is known loudly: somebody says they
    changed, and from then on they are answering as something else.

    Three things follow from the rules and are checked here.

    The character has to have been **not in play**, and that is read off
    the true assignment rather than off the tokens: a Drunk holding the
    Fortune Teller token does not stop a real Fortune Teller being made,
    because there is no Fortune Teller — only somebody who thinks so.

    The **side does not move**. A Townsfolk turned into the Poisoner is a
    *good Poisoner*: good side, Poisoner ability. Rare, legal, and the
    reason `Change` has kept its two halves apart since the Ogre.

    And the new character starts **that night**, which is why the
    first-night readings were taught to read their own night rather than
    night one.
    """

    is_a_choice = True

    target: int = 0
    role: str = ""
    source_role = "PitHag"

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        # The change is in the story — not necessarily still standing at
        # the end of the night: a Fang Gu that jumped into the new Barber
        # later the same night made it a Fang Gu by then, and the Pit-Hag's
        # own row read as false (29.09.2026).
        took = any(c.phase == phase and c.seat == self.target
                   and c.role == self.role
                   for c in getattr(w, "changes", ()))
        if not took and w.role_at(self.target, phase) != self.role:
            return False              # the change did not take
        # It could only make something nobody already was. Checked as the
        # night began, since by this phase the change has landed — and not
        # on the night before: a Politician the Farmer's death made the
        # Farmer at dawn was no longer in play (seed 1877, 30.10.2026).
        earlier = f"B{self.night - 1}" if self.night > 1 else "N1"
        if self.night > 1:
            for p in range(len(w.roles)):
                if p != self.target and w.role_at(p, earlier) == self.role:
                    return False
        return True


@dataclass
class SnakeCharmerChoice(Info):
    """Who the Snake Charmer pointed at, and whether anything happened.

    Recorded rather than guessed, because the outcome is visible: choose
    the Demon while working and you swap characters *and* sides with it,
    which the table finds out about immediately. Choose anybody else and
    nothing at all happens — and that is worth a lot, since it says that
    seat was not the Demon.

    A choice that did nothing is checked here. A choice that swapped is
    a change of character, so it is handled with the other handovers.
    """

    is_a_choice = True

    target: int = 0
    swapped: bool = False
    source_role = "SnakeCharmer"

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        if self.swapped:
            # Checked *after* the swap, because that is the world being
            # scored: the seat pointed at is now holding the Snake
            # Charmer's character, and whoever pointed has the star.
            #
            # Saying nothing here instead would make a swap almost free —
            # it would hold in every world, including the ones where the
            # target was never the Demon and no swap could have happened.
            #
            # Or at its turn, read at the row's place in the night: a
            # Pit-Hag later that night may have made it something else
            # (the Storyteller's, Pestdoktor Stufe 2, the gate, seed 21 of
            # line J, 29.10.2026).
            return w.role_at(self.target, f"D{self.night}") == "SnakeCharmer" \
                or w.role_at(self.target, phase) == "SnakeCharmer"
        # Nothing happened, so either they were not the Demon, or the
        # Snake Charmer was not working — and the second is somebody
        # else's excuse to pay for.
        #
        # Not the Demon **when it chose**, at slot 11 — the board as the
        # night began. A Fang Gu that jumped into that seat later the same
        # night made it the Demon by the end of it, and a charmer that had
        # rightly swapped nothing read as needing an excuse (29.09.2026).
        acted = f"B{self.night - 1}" if self.night > 1 else phase
        return self.target not in w.demons_at(acted)


@dataclass
class PhilosopherChoice(Info):
    """The night a Philosopher took somebody else's ability.

    It does not *become* that character — it keeps its own, and the
    chosen character may well be sitting elsewhere at the same time,
    which the world enumeration forbids two seats from doing. So this is
    an overlay: from this night on, that seat also acts as the chosen
    character.

    Which makes it the same machinery a Pit-Hag will need, from the other
    direction: a seat that started being something at a particular phase,
    where "first night" means the first night *since arriving*. A
    Philosopher taking the Juggler on night three juggles on day three
    and hears the number on night four.

    It may choose a character nobody holds, and it may choose an
    Outsider. A droisoned Philosopher still gains the ability — it simply
    malfunctions, like any other.
    """

    is_a_choice = True

    role: str = ""
    source_role = "Philosopher"

    def holds(self, w, s, rh, seat=None):
        # Choosing is the whole of it; there is no answer to be wrong
        # about. What it *gained* is checked wherever those readings are.
        return not is_evil(self.role)


@dataclass
class EvilTwinPair(Info):
    """Two seats that know each other, one good and one evil.

    Set on the first night, so that is where it is read. One of the pair
    is the Evil Twin itself and the other is good — which is a lot to
    learn from one row, and the reason it is worth recording even though
    the table only hears it if somebody says so.

    They usually claim the same character, and the point of that is that
    it is probably true for one of them. That is a prior rather than a
    rule, and the solver already prices a good player lying, so nothing
    extra is needed here.
    """

    a: int = 0
    b: int = 0
    source_role = "EvilTwin"

    def holds(self, w, s, rh, seat=None):
        # On its first night as the Evil Twin: the first, or the night it
        # took the character at a tea party, when it gets a twin from the
        # other side at once (M Weg 1, 22.10.2026).
        phase = f"N{self.night}"
        first, second = w.role_at(self.a, phase), w.role_at(self.b, phase)
        # Or an Alchemist with its ability, on the night it has it from: it
        # is the good twin, the other an evil player (group 3, I).
        for twin, other in ((self.a, self.b), (self.b, self.a)):
            if first != "EvilTwin" and second != "EvilTwin" \
                    and alchemy_holds(w, s, twin, "EvilTwin", phase):
                since = f"N{self.night - 1}" if self.night > 1 else None
                if since and alchemy_holds(w, s, twin, "EvilTwin", since):
                    return False
                # Its twin as the night began, or by its end: a Snake
                # Charmer's swap later that night (seed 1902 of line AP).
                began = f"B{self.night - 1}" if self.night > 1 else None
                start = (w.evil_at(twin, began) != w.evil_at(other, began)
                         if began else
                         is_evil(getattr(w, "world", w).roles[twin])
                         != is_evil(getattr(w, "world", w).roles[other]))
                return start or w.evil_at(twin, phase) != w.evil_at(other,
                                                                   phase)
        if "EvilTwin" not in (first, second):
            return False
        twin = self.a if first == "EvilTwin" else self.b
        # Or the night it was made by the Storyteller's Evil Twin (the jinx,
        # Pestdoktor Stufe 2, F Weg 1): that night, or the night after a day
        # it was made. Its side is kept, so the sides are asked of the seats.
        made = [at for at, role in w.plague_made(twin) if role == "EvilTwin"]
        if made:
            # The sides as the night began: the twin was chosen then, and a
            # Snake Charmer swapping it later that night changes nothing
            # about whom it was shown (the gate, seed 2386 of line P2C).
            began = f"B{self.night - 1}" if self.night > 1 else phase
            return any(at in (phase, f"D{self.night - 1}") for at in made) \
                and w.evil_at(self.a, began) != w.evil_at(self.b, began)
        if self.night > 1:
            if w.role_at(twin, f"D{self.night - 1}") == "EvilTwin":
                return False
        # One of each side, which follows from one of them being it — but
        # said outright, because a Pit-Hag could later make the other one
        # evil too and this row is about the first night.
        return is_evil(first) != is_evil(second)


@dataclass
class SageInfo(Info):
    """Killed by the Demon, it learns two players, one of them the killer.

    No misregistration here, which is unlike almost every other reading:
    it is shown *the Demon that killed it*, so a Recluse being shown as
    the Demon cannot fill the pair. Reading it the usual permissive way
    would be wrong by reflex.

    Read at the night it died, and off the Demon at that moment rather
    than off the deal — after a handover the killer is whoever held it
    then.
    """

    a: int = 0
    b: int = 0
    source_role = "Sage"

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        # Of two living Demons the one that killed — which one, the death
        # account settles (`solver.the_killer_of_two_was_named`).
        return any(d in (self.a, self.b) for d in w.demons_at(phase))


@dataclass
class NobleInfo(Info):
    """Three players, exactly one of whom is evil.

    **By registration, not by truth.** The Storyteller marks two players
    who register good and one who registers evil, so a Spy can sit among
    the two good ones and a Recluse can be the evil one. The wiki's own
    example has a Spy registering good, which leaves the Noble shown a
    set where *two* seats are really evil.

    So this asks whether there is any assignment of registrations under
    which exactly one of the three counts as evil — legal rather than
    true, the same distinction as everywhere else here.

    The Noble may be shown itself. Nothing forbids it, and being one of
    the two good ones is legal and useless.

    First night only. A Noble created mid-game learns on its own first
    night, which is the night it was created — not night one — and that
    is why the night is carried rather than assumed.
    """

    a: int = 0
    b: int = 0
    c: int = 0
    source_role = "Noble"

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        options = [evil_options(w, s, p, phase)
                   for p in (self.a, self.b, self.c)]
        return any(x + y + z == 1
                   for x in options[0]
                   for y in options[1]
                   for z in options[2])

    def is_true(self, w, s, seat=None):
        """Whether exactly one of the three really is evil.

        The Noble was the one character read strictly under a Vortox —
        false only if no registration could make it exactly one. Brought
        into line with the rest on 07.10.2026 ("Adlige auch"): two good
        players and a Recluse is nobody evil, which is false, whatever
        the Recluse could have been shown as. See `Chef.is_true`.
        """
        phase = f"N{self.night}"
        return sum(1 for p in (self.a, self.b, self.c)
                   if w.evil_at(p, phase)) == 1


@dataclass
class BecameInfo(Info):
    """A seat was handed a character it was not dealt, and says so.

    **Provenance, not a claim.** "I am the Farmer" and "I became the
    Farmer on night two" are different statements, and the speaker knows
    which one they are making — they were dealt something else and woken
    to be given a new token.

    Kept whether or not it moves a number, because this tool is for
    playing with as much as for solving with: "seat 3 claimed Monk until
    day 2 and claims Farmer now" is worth having written down even when
    the arithmetic is unchanged.

    `was` is the character they claimed before. It is for reading, not
    for the search, which derives the dealt role itself — and it goes
    stale if the claim is edited afterwards. A stale value beats silently
    rewriting somebody's notes.

    Nothing here forces the claim to be true. An evil player may file one
    and be lying, and the search still weighs that.
    """

    # The game hands the token over; the Storyteller is not telling
    # anybody anything, so a Vortox does not touch it.
    is_a_choice = True

    role: str = ""
    was: str = ""

    def said_by(self):
        return self.player

    def holds(self, w, s, rh, seat=None):
        after = f"D{self.night}"
        return (w.role_at(self.player, after) == self.role
                and w.roles[self.player] != self.role)


@dataclass
class AlsaahirGuess(Info):
    """A public daytime guess at the whole evil team, and what happened.

    **Once per day, if you publicly guess which players are Minion(s) and
    which are Demon(s), good wins.**

    Not an alignment question. Minions and Demons count *even if they are
    good* — a Pit-Hag can make a good Minion and it still has to be
    named. And a dead seat still holds its character, so a Fang Gu that
    jumped leaves two Demons to name: the corpse and the seat that
    inherited.

    Every seat whose **current character** is a Minion or a Demon, alive
    or dead, and each named as the right one. The slightest offset fails.

    A guess that *won* is proof: nothing but a sober, healthy Alsaahir
    naming the team exactly can end a game, so it binds in every world.
    A guess that did nothing is the interesting one — it rules out that
    exact team, unless the Alsaahir was droisoned. Same shape as the
    Slayer's empty shot, and stronger, because it eliminates a whole
    configuration rather than one seat.
    """

    # A Vortox falsifies *information*, and nobody tells the Alsaahir
    # anything. This is a public statement whose consequence the table
    # watches — the same shape as a Slayer's shot or a Virgin's
    # nomination, where the Storyteller does not answer and the game
    # does.
    #
    # Without this the guess was being inverted, and explaining it needed
    # the Vortox droisoned on the night matching the day number.
    is_a_choice = True

    demons: frozenset = frozenset()
    minions: frozenset = frozenset()
    won: bool = False
    source_role = "Alsaahir"

    def hard(self):
        # A game that ended is not a story anybody can tell. Written as
        # `settled` and never asked, so a won guess from a seat that could
        # not have been the Alsaahir cost 0.4 instead of ruling the world
        # out (found 14.10.2026 with group 5 of the Philosopher).
        return self.won

    def said_by(self):
        # Guessed in the open, so the guesser is never in doubt.
        return self.player

    def _exact(self, w, s, phase):
        """Does the guess name the current teams precisely?"""
        demons, minions = set(), set()
        for seat in range(len(w.roles)):
            role = w.role_at(seat, phase)
            if role is None:
                continue
            if TEAM[role] == "demon":
                demons.add(seat)
            elif TEAM[role] == "minion":
                minions.add(seat)
        return demons == set(self.demons) and minions == set(self.minions)

    def holds(self, w, s, rh, seat=None):
        phase = f"D{self.night}"
        if self.won:
            return (works_as(w, s, self.player, "Alsaahir", phase)
                    and self._exact(w, s, phase))
        # A guess that did nothing is only evidence if a real Alsaahir
        # made it — or a Philosopher that took it. Otherwise anybody may
        # guess and be wrong, which says nothing about the board.
        if not has_it(w, s, self.player, "Alsaahir", phase):
            return True
        return not self._exact(w, s, phase)


@dataclass
class BalloonistInfo(Info):
    """A player, shown for being a different character type than last night.

    **The Balloonist is never told the type** — only the player. So this
    row carries a seat and nothing else, and means nothing on its own:
    what it says is about the *pair* of consecutive nights.

    That makes it the first reading here whose truth is not a property of
    one night. Every other row can be checked against a world in
    isolation; this one needs the row before it.

    Registration applies, and it is what makes the chain interesting. A
    Recluse registers as a Minion or a Demon as well as being an
    Outsider, so the same seat can satisfy several links — the wiki notes
    a devious Storyteller could show the Recluse *every night*. The check
    is therefore not "do these two differ" but "is there an assignment of
    registrations under which every consecutive pair differs".

    Under a Vortox the reading must be false, and false here means the
    types were the **same** rather than different — which the wiki calls
    out as unique to this character.
    """

    target: int = 0
    source_role = "Balloonist"

    def holds(self, w, s, rh, seat=None):
        return True                       # the chain is judged elsewhere

    def weighed(self, state):
        # Kept rather than solved, for now. Judging it needs the whole
        # chain of Balloonist rows and a search over registrations, which
        # no single row can do — and a row that answers `True` in
        # isolation would look verified while checking nothing.
        return False


@dataclass
class AcrobatChoice(Info):
    """Who the Acrobat picked tonight.

    A **choice**, announced by the seat that made it — nobody told the
    Acrobat anything, so a Vortox has nothing to falsify here. What
    follows from the choice is another matter: if the seat picked is or
    *becomes* droisoned tonight, the Acrobat dies.

    That "becomes" is the whole difficulty. The check runs across the
    whole night, so a seat the Poisoner reaches after the Acrobat has
    chosen still kills it — which means this cannot be settled in night
    order. It is settled by the impairment plan instead, where an Acrobat
    death *requires* its target impaired and an Acrobat still standing
    *forbids* it.

    A dead player may be picked, and a dead droisoned one still kills:
    the Drunk is drunk whether or not it is breathing.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Acrobat"

    def holds(self, w, s, rh, seat=None):
        return True                       # a declared choice, always


@dataclass
class KlutzChoice(Info):
    """Who the Klutz pointed at on dying.

    Good loses on the spot if that player is evil, so a board where the
    game carried on says they were not — while it was working. A
    droisoned Klutz points wherever it likes and nothing happens, which
    is the same shape as the Saint being executed while poisoned.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Klutz"

    def holds(self, w, s, rh, seat=None):
        return not w.evil_at(self.target, f"N{self.night}")


# --------------------------------------------------------------------------
# Experimental, one at a time (from 05.10.2026)
# --------------------------------------------------------------------------

@dataclass
class StewardInfo(Info):
    """One player, who is good.

    **By registration**, like the Noble: the wiki's own second example is
    a Steward shown a Spy that is registering as good. So this asks
    whether the seat *could* have been shown as good, and says which seat
    it leaned on when that took a misregistration.

    Learned on its first night — night one, or the night it was made.
    """

    target: int = 0
    source_role = "Steward"

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        return False in evil_options(w, s, self.target, phase)

    def is_true(self, w, s, seat=None):
        """Whether that seat really is good, which is what a Vortox must
        not let it be told."""
        return not w.evil_at(self.target, f"N{self.night}")

    def leaned_on(self, w, s, seat=None):
        phase = f"N{self.night}"
        if w.evil_at(self.target, phase) and self.holds(w, s, None, seat):
            return (self.target,)
        return ()


@dataclass
class KnightInfo(Info):
    """Two players, neither of whom is the Demon.

    Truth rather than registration: a Recluse is not the Demon however
    it registers, so it may be shown, and nothing that merely *reads* as
    a Demon is one. "The Knight can learn Townsfolk, Outsiders or even
    Minions" — so this says what was so **that night**. A Minion it was
    shown can be the Demon by the next one, which is why the night is
    asked rather than the present.

    Under a Vortox the two "must include the Demon" (the wiki's example),
    which is this reading being false and needs nothing of its own.
    """

    a: int = 0
    b: int = 0
    source_role = "Knight"

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        if self.a == self.b:
            return False                  # "2 players"
        return all(TEAM[w.role_at(x, phase)] != "demon"
                   for x in (self.a, self.b)) \
            and babysitter_at(w, phase) not in (self.a, self.b)


def _round_the_circle(n, seat):
    """Every other seat as (steps, way): the shorter way round, and which
    way that is — 1 clockwise, -1 anticlockwise, 0 for the seat exactly
    opposite, which is as far one way as the other.

    Seats run clockwise, as the page draws them.
    """
    out = []
    for gap in range(1, n):
        other = (seat + gap) % n
        back = n - gap
        way = 1 if gap < back else (-1 if gap > back else 0)
        out.append((min(gap, back), way, other))
    return out


@dataclass
class ShugenjaInfo(Info):
    """Which way round its closest evil player sits.

    "If equidistant, this info is arbitrary", so a tie allows either
    answer — and the Shugenja is never told that it was one.

    **By registration** (table decision, 05.10.2026): a Recluse may be
    the closest evil player and a Spy may be passed over, as for the
    Chef and the Empath. So the direction given is legal when *some* way
    of registering puts the closest evil player there or makes a tie:
    the nearest seat that **can** read evil that way is no further than
    the nearest that **must** the other way.

    Like the counts, this names no seat it leaned on. Which Recluse the
    Storyteller used is not a question the answer can settle.
    """

    clockwise: bool = True
    source_role = "Shugenja"

    def _nearest(self, w, who, must, s=None):
        """The nearest seat each way that can — or must — read evil."""
        phase = f"N{self.night}"
        best = {1: None, -1: None}
        for steps, way, other in _round_the_circle(len(w.roles), who):
            reads = evil_options(w, s, other, phase)
            if (reads != (True,)) if must else (True not in reads):
                continue
            for side in ((1, -1) if way == 0 else (way,)):
                if best[side] is None or steps < best[side]:
                    best[side] = steps
        return best

    def holds(self, w, s, rh, seat=None):
        who = self.player if seat is None else seat
        said = 1 if self.clockwise else -1
        can = self._nearest(w, who, must=False, s=s)[said]
        must = self._nearest(w, who, must=True, s=s)[-said]
        if can is None:
            # Nobody that way could read evil. Only with nobody the
            # other way either is there nothing to contradict.
            return must is None
        return must is None or can <= must

    def is_true(self, w, s, seat=None):
        """Strictly closer that way, by what the seats really are.

        A tie is not true and not false — it is arbitrary — so under a
        Vortox either answer may be given, and this says no.
        """
        who = self.player if seat is None else seat
        phase = f"N{self.night}"
        said = 1 if self.clockwise else -1
        mine = other = None
        for steps, way, there in _round_the_circle(len(w.roles), who):
            if not w.evil_at(there, phase):
                continue
            if way == said:
                mine = steps if mine is None else min(mine, steps)
            else:
                other = steps if other is None else min(other, steps)
        return mine is not None and (other is None or mine < other)


def really_living(w, s, night):
    """Who is alive when the King counts, which is late in the night.

    After tonight's deaths: the King acts once every kill has landed, so
    whoever fell tonight is among the dead already (table decision,
    05.10.2026).

    And by what is so rather than by what the board shows: a Zombuul
    that has died once is on the board as dead and is not (table
    decision, 05.10.2026). So the King counts it among the living, and
    may be shown it as a living character.
    """
    phase = f"N{night}"
    living = {q for q in s.alive_at(phase) if phase not in s.died_at(q)}
    if "Zombuul" in s.script.keys:
        zombuul = holding_now(w, s, "Zombuul", phase)
        if zombuul is not None and zombuul not in living:
            now = phase_index(phase)
            gone = [at for at in s.died_at(zombuul) if phase_index(at) <= now]
            if len(gone) == 1:
                living.add(zombuul)
    return living


def the_dead_outnumber_or_equal(w, s, night):
    """The King's condition, at the King's turn.

    And its jinx with the Leviathan: "if the Leviathan is in play and at
    least 1 player is dead, the King learns an alive character each
    night" (11.10.2026)."""
    living = really_living(w, s, night)
    dead = s.n_players - len(living)
    if dead >= len(living):
        return True
    if dead < 1 or "Leviathan" not in s.script.keys:
        return False
    phase = f"N{night}"
    return any(w.role_at(p, phase) == "Leviathan" for p in living)


@dataclass
class KingInfo(Info):
    """A character that is alive — or, said aloud, that it learned nothing.

    "Each night, if the dead equal or outnumber the living, you learn 1
    alive character." Two things are said by a row like this: that the
    condition was met, and that somebody alive holds the character.

    The character is **by registration**, as an Undertaker's is: a Spy
    may be shown as a Townsfolk. A Drunk is alive as the Drunk, not as
    the token it holds.

    `role` left empty is the King saying it learned **nothing** tonight.
    That is worth entering on a board that looks as though it should
    have: with a Zombuul on the script, a King told nothing while the
    board shows as many dead as living means one of the dead is not.
    The empty row is not information a Vortox can falsify — a King whose
    condition is not met is simply not woken — so under a Vortox it is
    kept and not weighed, which errs towards keeping worlds.
    """

    role: str = ""
    source_role = "King"

    def is_information(self, state):
        return bool(self.role)

    def holds(self, w, s, rh, seat=None):
        met = the_dead_outnumber_or_equal(w, s, self.night)
        if not self.role:
            return not met
        if not met:
            return False
        phase = f"N{self.night}"
        return any(registers_here(w, p, phase, self.role)
                   for p in really_living(w, s, self.night))

    def is_true(self, w, s, seat=None):
        """Whether somebody alive really holds it. Under a Vortox the
        King is shown a character that is not alive."""
        if not self.role:
            return False
        phase = f"N{self.night}"
        return any(w.role_at(p, phase) == self.role
                   for p in really_living(w, s, self.night))


@dataclass
class NightwatchmanChoice(Info):
    """Who the Nightwatchman pointed at, said by the Nightwatchman.

    Kept, and it dates the choice — the Nightwatchman is woken every
    night until this one and never after, which is what a Chambermaid
    counts. It proves nothing about the player chosen (table decision,
    05.10.2026): only that player saying they were woken does, and that
    is `NightwatchmanSeen`.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Nightwatchman"

    def holds(self, w, s, rh, seat=None):
        return True


@dataclass
class NightwatchmanSeen(Info):
    """"I was woken and shown that X is the Nightwatchman", said by the
    player the Nightwatchman chose.

    The ability is the Nightwatchman's and the words are somebody
    else's, so this row is never attributed to a claim: it belongs to
    whoever holds the Nightwatchman in the world being asked.

    Three things follow, all from the wiki's examples:

      * It is true only of the seat that really is the Nightwatchman,
        alive at its turn — which is late, after the kills.
      * A drunk or poisoned Nightwatchman wakes **nobody**. So a row
        that held needed it working that night, and a row that did not
        hold cannot be excused by poisoning it: nobody was told
        anything, and the words were made up. The same goes for a Drunk
        holding the token.
      * Under a Vortox the chosen player is shown the **wrong** player,
        which is the ordinary inversion and needs nothing of its own.

    Whether the speaker was drunk is beside the point. It is not their
    ability.
    """

    # Told to somebody other than the holder: see the reading loop in
    # solver.py, which is the one place that asks.
    witnessed = True

    shown: int = 0
    source_role = "Nightwatchman"

    def source_seat(self, state):
        # Whoever chose them that night, when its row is written down: a
        # Philosopher that took the Nightwatchman, shown wrongly under a
        # Vortox, was read as the real one it made drunk (seed 2126 of
        # the line with Philosopher, Snake Charmer and Hatter, 31.10.2026).
        # Otherwise whoever holds it, never a claim.
        return next((info.player for info in state.infos
                     if type(info).__name__ == "NightwatchmanChoice"
                     and info.night == self.night
                     and getattr(info, "target", None) == self.player),
                    None)

    def holds(self, w, s, rh, seat=None):
        if seat is None or self.shown != seat:
            return False
        phase = f"N{self.night}"
        return seat in s.alive_set(phase) and phase not in s.died_at(seat)

    def leaned_on(self, w, s, seat=None):
        # Not a misregistration — but the same demand: for this to have
        # been said, that seat was not drunk or poisoned that night.
        return (seat,) if seat is not None else ()


_UNBUILT = {}


def _unbuilt_impairer(script):
    """Can something on this script droison that is not built? Asked of
    every Mathematician reading in every story; the answer is the
    script's, so it is worked out once per script."""
    key = tuple(script.keys)
    got = _UNBUILT.get(key)
    if got is None:
        got = _UNBUILT[key] = any(c.impairs and not c.modelled
                                  for c in script.characters())
    return got


@dataclass
class MathematicianInfo(Info):
    """How many abilities went wrong tonight.

    A reading about the solver's own workings rather than about the
    table, and the only one of its kind: every other row says something
    about who holds what, while this one says how much of the night
    misfired.

    Two things about it are approximations, and both are the permissive
    kind — they rule out numbers that cannot happen and never rule out a
    world that could.

    The first is that this checks the count is *reachable* rather than
    forcing the impairment plan to produce it. The plan posits a
    poisoning only when something would otherwise be false, so on a quiet
    board it has no opinion about where the Poisoner went; insisting it
    match a count would mean deciding that everywhere, for every world.

    The second is the span. "Since dawn" straddles the day before and
    tonight, while the solver's impairment spans run night-then-day. The
    night's own span is used, which is the larger part of what is being
    asked about.
    """

    count: int = 0
    source_role = "Mathematician"

    def weighed(self, state):
        # Silent on a script it cannot account for, and silence has to
        # survive a Vortox.
        return not _unbuilt_impairer(state.script)

    def holds(self, w, s, rh, seat=None):
        # It can only count what the solver knows how to break. A script
        # with characters still to be built may have any number of ways
        # to go wrong that nothing here has heard of, and ruling out a
        # number on that basis would throw away worlds that really
        # happened — the wrong direction to be wrong in.
        #
        # So on a script that is not fully modelled this constrains
        # nothing, and says so, rather than being confidently wrong.
        if _unbuilt_impairer(s.script):
            return True
        low, high = _possible_impairment_counts(w, s, self.night)
        return low <= self.count <= high

    def is_true(self, w, s, seat=None):
        """For the Vortox: was the number certainly the true one?

        `holds` checks a range — the count could have been anything in
        it — so under a Vortox a number inside the range was read as
        true, and the Vortox or the Mathematician had to be droisoned. A
        false number can sit inside the range as well as a true one. Only
        a range of one, the shown number, is certainly true (Stelle 63,
        20.10.2026: a Vortox, a Snake Charmer and a Sailor, seed 2801).
        """
        if _unbuilt_impairer(s.script):
            return False
        low, high = _possible_impairment_counts(w, s, self.night)
        return low == high == self.count


@dataclass
class ClockmakerInfo(Info):
    """How many steps from the Demon to its nearest Minion.

    Steps around the circle, the shorter way, and the nearest Minion when
    there is more than one — so a Minion sitting beside the Demon is 1.

    First night only, which is why the dead never come into it: nobody
    has died yet. Read off the true Demon and the true Minions rather
    than off how anybody registers, because it is the Storyteller
    counting seats rather than a character reading anybody.
    """

    count: int = 0
    source_role = "Clockmaker"

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        demon = w.demon_at(phase)
        # "The Summoner registers as the Demon to the Clockmaker" (their
        # jinx), while there is no Demon yet. With no other Minion the
        # Clockmaker learns 0 (F, Patrick, 21.10.2026).
        summoner = None
        if demon is None and "Summoner" in w.roles:
            summoner = demon = w.find_at("Summoner", phase)
            # An Engineer took its character before the Clockmaker's turn:
            # no Demon and no Summoner, and the Storyteller holds its
            # ability (their jinx). Whatever the Storyteller says
            # (26.10.2026).
            if demon is None:
                return True
        # An Alchemist with the Summoner's ability is neither Minion nor
        # Demon and registers as neither: no Demon, always 0 (Patrick,
        # 06.11.2026, claude/alchemist-5b.md).
        if demon is None:
            from .worlds import alchemist_summoner
            if alchemist_summoner(w) is not None:
                return self.count == 0
        if demon is None:
            return False
        n = len(w.roles)
        # Not itself: a Minion babysitting Lil' Monsta is "the Demon" and
        # counts to its nearest other Minion (21.10.2026).
        steps = [min((m - demon) % n, (demon - m) % n)
                 for m in range(n)
                 if m != demon and w.team_at(m, phase) == "minion"]
        if summoner is not None and not steps:
            return self.count == 0
        return bool(steps) and min(steps) == self.count


@dataclass
class DreamerInfo(Info):
    """One good character and one evil one, and the target is one of them.

    Two constraints rather than one, which is what makes it strong: the
    pair has to be one of each side, *and* the seat asked about has to
    actually be one of the two. In a world where the Dreamer is genuine
    that narrows a seat to a choice of two.

    The Storyteller picks which is true and which is the decoy, and never
    says — so this holds whichever way round it was.
    """

    target: int = 0
    good_role: str = ""
    evil_role: str = ""
    source_role = "Dreamer"

    def holds(self, w, s, rh, seat=None):
        # One of each side, or the reading is not a Dreamer's at all.
        if is_evil(self.good_role) or not is_evil(self.evil_role):
            return False
        phase = f"N{self.night}"
        actual = w.role_at(self.target, phase)
        # Legality on the way in, truth on the way out.
        #
        # A Dreamer is *shown* one of these, and misregistration decides
        # what may be shown — but whether the reading was true is whether
        # the seat is one of them. Asking only about registration made a
        # Spy shown as the Slayer read as **true**, and a Vortox board
        # containing one had no legal world at all.
        return (registers_here(w, self.target, phase, self.good_role)
                or registers_here(w, self.target, phase, self.evil_role))

    def is_true(self, w, s, seat=None):
        """Whether the reading is *true*, as against merely legal.

        A Vortox falsifies what an ability yields, and misregistration is
        the mechanic that lets a Storyteller give false information
        legally — a Spy shown as the Slayer is still a Spy, so that
        reading is already false and a Vortox may produce it.
        `holds` answers "could this have been said"; this answers "was it
        so", and the inversion needs the second.
        """
        phase = f"N{self.night}"
        actual = w.role_at(self.target, phase)
        return (is_really_role(actual, self.good_role)
                or is_really_role(actual, self.evil_role))


@dataclass
class ChambermaidInfo(Info):
    """Two living players, and how many of them woke tonight.

    For their *own* ability. A Demon woken because the Exorcist chose it
    was woken to be told something, not to do anything, and does not
    count — which is why the answer can be a range rather than a number.
    """

    a: int = 0
    b: int = 0
    count: int = 0
    source_role = "Chambermaid"

    def _counts(self, w, s):
        """(counts with every Wraith sober, counts with them stopped, the
        Wraiths that make the difference)."""
        from .waking import possible_counts, woken_wraiths
        seats = (self.a, self.b)
        wraiths = woken_wraiths(w, s, seats, self.night)
        awake = possible_counts(w, s, seats, self.night)
        if not wraiths:
            return awake, awake, wraiths
        return awake, possible_counts(w, s, seats, self.night,
                                      asleep=wraiths), wraiths

    def holds(self, w, s, rh, seat=None):
        """Legal one way or the other. A drunk or poisoned Wraith is not
        woken (table ruling, 08.10.2026), so a count may need it sober or
        need it stopped — see `instead`."""
        awake, asleep, _ = self._counts(w, s)
        return self.count in awake or self.count in asleep

    def instead(self, w, s, seat=None):
        """What else could explain the number than the Chambermaid's own
        failing: (impaired, working), or None when nothing is needed.

        A count only a sober Wraith gives asks for it working; one only a
        stopped Wraith gives, for it impaired. Either way the Chambermaid
        being off would do as well, and the plan holds sets rather than
        alternatives — so the solver tries both (`_explain`).
        """
        awake, asleep, wraiths = self._counts(w, s)
        if self.count in awake and self.count not in asleep:
            return frozenset(), frozenset(wraiths)
        if self.count in asleep and self.count not in awake:
            return frozenset(wraiths), frozenset()
        return None

    def is_true(self, w, s, seat=None):
        """Whether the number *has* to be the right one.

        `holds` answers with a range where a waking is not written down
        — a Demon an Exorcist may have sent to bed, the first night of a
        Demon. A number inside a range of two may still be the wrong
        one, and wrong is what a Vortox needs: it was called true, the
        Vortox had to be off, and the game was lost (07.10.2026). Only a
        range of one leaves the Vortox no room.
        """
        awake, asleep, _ = self._counts(w, s)
        # A Wraith that may have been stopped leaves the number open too.
        return awake | asleep == {self.count}


@dataclass
class GamblerGuess(Info):
    """Named a player and guessed their character. Wrong means they die.

    Which way this cuts depends on whether they are still standing, so
    the row reads the deaths rather than carrying the answer. A Gambler
    who died guessed wrong; a Gambler who lived guessed right — or was
    impaired, which the plan can pay for. A Gambler who never dies
    therefore tells you very little, which is the character working as
    designed.
    """

    is_a_choice = True

    target: int = 0
    role: str = ""
    source_role = "Gambler"

    def holds(self, w, s, rh, seat=None):
        who = self.player if seat is None else seat
        # What the seat held when the guess was made: the Gambler is
        # tenth in the night, ahead of everything that moves a character
        # — the Snake Charmer at 11, the Pit-Hag at 16, a Barber's swap
        # at 40, every Demon. This asked about the night as a whole, so
        # a Gambler that named the Snake Charmer rightly, a moment before
        # it swapped with the Demon, had guessed wrong and lived
        # (07.10.2026).
        # At its turn of the night: after an Engineer at eight, before a
        # Snake Charmer at eleven (Stelle 94, 30.10.2026).
        from .worlds import reading_at
        from .catalogue import slot_of
        with reading_at(f"N{self.night}", slot_of("Gambler", 1) or 0,
                        slot_of("Gambler", self.night) or 0):
            right = registers_here(w, self.target, f"N{self.night}",
                                   self.role)
        if f"N{self.night}" in s.died_at(who):
            # Dead by morning is not the same as guessed wrong. It
            # guesses before the Demon acts, so one that guessed right
            # can be killed all the same — by the Demon, a Gossip, an
            # Assassin. This said "wrong, or impossible", and the true
            # world of a game where the Shabaloth took a Gambler that
            # had just named it correctly was thrown out (02.10.2026).
            #
            # What killed it is the night's business: the guess is only
            # offered as a cause when it was wrong. See
            # `solver.a_gambler_may_lose`.
            return True
        if right:
            return True
        # Wrong, and still standing. Impaired is one way; being kept alive
        # is the other. The row said only "impaired", so a Gambler a Tea
        # Lady was guarding guessed wrong, lived, and the board was
        # impossible (found with the Mastermind's wider sweep, 29.09.2026).
        #
        # Only a shield nobody had to aim, or an aimed one the record says
        # landed here. An Innkeeper *could* have picked the Gambler on any
        # night, and counting that made every wrong guess free on a board
        # with an Innkeeper — the Gambler would say nothing at all. Whether
        # the keeper was working is not asked, which errs toward keeping a
        # world rather than losing the true one.
        from .deaths import OTHER, shields_on
        for shield in shields_on(w, s, self.night, who, OTHER):
            if not shield.chosen or self._aimed_here(s, shield.by, who):
                return True
            # A Tea Lady who fell later the same night was still standing
            # when the guess was made — it guesses before the Demon acts.
            # Her shield is marked as aimed on such a night because the
            # plan cannot order the two, which is no reason to doubt it
            # here, where the order is known.
            if shield.by == "Tea Lady":
                return True
        return False

    def _aimed_here(self, s, by, seat):
        for info in s.infos:
            if getattr(info, "source_role", None) != by \
                    or info.night != self.night:
                continue
            if seat in (getattr(info, f, None) for f in ("target", "a", "b")):
                return True
        return False


@dataclass
class CourtierChoice(Info):
    """Named a character, not a player. Once per game.

    Whoever holds it is drunk for three days and nights. Naming a
    character nobody holds still spends the ability and does nothing at
    all, which is why this row constrains nothing by itself — its whole
    effect is the drunkenness it licenses.
    """

    is_a_choice = True

    role: str = ""
    source_role = "Courtier"

    def holds(self, w, s, rh, seat=None):
        return True


@dataclass
class VirginNomination(Info):
    """Someone nominated the seat claiming Virgin. night = the day number.

    Both outcomes carry information. If the nominator died, this is a
    fact the table watched: the Virgin is real, sober and healthy, and
    the nominator registered as a Townsfolk. If nothing happened, it only
    bites in worlds where that seat really is the Virgin - and then the
    nominator was no Townsfolk, or the Virgin was poisoned.
    """
    nominator: int = 0
    triggered: bool = True
    source_role = "Virgin"

    # What the town watched happen, not something the Storyteller told
    # anybody: a Vortox has nothing to falsify. It inverted a quiet
    # nomination under a Vortox once the simulator played the Virgin
    # (Stelle 59, 14.10.2026), as it once did the Alsaahir's guess.
    is_a_choice = True
    in_the_open = True

    def hard(self):
        # A trigger is a death everyone saw. A quiet nomination is not,
        # so it goes through the usual claim gate instead.
        return self.triggered

    def source_seat(self, state):
        return self.player

    def holds(self, w, s, rh, seat=None):
        phase = f"D{self.night}"
        # A Minion with the Spy's ability may show as a Townsfolk too
        # (Pestdoktor Stufe 2, H).
        spy = plague_spy(w, self.nominator, phase)
        if self.triggered:
            return (works_as(w, s, self.player, "Virgin", phase)
                    and (spy or _registers_townsfolk(
                        w.role_at(self.nominator, phase))))
        return spy or not _registers_townsfolk(
            w.role_at(self.nominator, phase))


# Older name, kept so existing scripts still run.
VirginTrigger = VirginNomination


@dataclass
class SlayerShot(Info):
    """night = the day number on which the shot was fired."""
    target: int = 0
    died: bool = False
    source_role = "Slayer"

    # A shot in the open, not information: a Vortox has nothing to
    # falsify (Stelle 59, 14.10.2026).
    is_a_choice = True
    in_the_open = True

    def hard(self):
        # A shot that killed someone is not a story anyone can tell - a
        # body hit the floor. Nothing but a real, sober, healthy Slayer
        # hitting the Demon can do that, so it binds in every world.
        return self.died

    def source_seat(self, state):
        # A shot happens in the open, so the shooter is never in doubt
        # and there is nothing here to relay.
        return self.player

    def holds(self, w, s, rh, seat=None):
        phase = f"D{self.night}"
        t = w.role_at(self.target, phase)
        # Any Demon, not only the Imp: this read `DEMONS`, which is
        # Trouble Brewing's list, while the JavaScript asks the team
        # (found 11.10.2026 with the Lleech).
        demon = TEAM.get(t) == "demon" \
            or babysitter_at(w, phase) == self.target
        hidden = getattr(s, "_hidden", None)
        host = hidden[1] if hidden else None
        if self.died:
            # Their jinx: "If the Slayer slays the Lleech host, the host
            # dies" (11.10.2026).
            hit_host = (host is not None and host >= 0
                        and self.target == host
                        and w.find_at("Lleech", phase) is not None)
            return (works_as(w, s, self.player, "Slayer", phase)
                    and (demon or t == "Recluse" or hit_host))
        # A shot that did nothing is only evidence if a real Slayer fired
        # it, and that is handled by the usual claim gate. A Lleech whose
        # host lives cannot die of it (11.10.2026).
        if t == "Lleech":
            return True
        return not demon


# --------------------------------------------------------------------------
# The second five experimental characters (07.10.2026)
# --------------------------------------------------------------------------

def went_on_after(state, day):
    """Did the game carry on past the end of this day?

    A day ticked off as got through, or anything at all on the record
    from the night after. A board with nothing later is one being read
    that evening, and says nothing either way.
    """
    if day in (state.days_done or ()):
        return True
    return phase_index(state.final_phase()) > phase_index(f"D{day}")


@dataclass
class BansheeAnnounced(Info):
    """The Storyteller told the table that the Banshee died tonight.

    "If the Demon kills you, all players learn this." **Not which seat**
    — only that it happened, and the table works the seat out from who
    is dead in the morning. So the row carries a night and nothing else;
    whoever is entered as saying it is beside the point, and it is the
    world that says where the Banshee was.

    A fact, like a Slayer's shot that killed: the Storyteller said it to
    everybody, so no world gets to call it made up. And it is only said
    for a Banshee whose ability worked — "if the Banshee is killed by the
    Demon but does not have their ability at that time ... do not tell
    the group" — so whoever it was cannot have been droisoned that night.
    A Drunk holding the token is no Banshee and is never announced.

    Not information a Vortox reaches: "if the Vortox kills the Banshee,
    all players learn that the Banshee has died" (their Jinx).

    **And that it was the Demon** — only a Demon's kill is announced
    (table ruling, 08.10.2026). That is the death machinery's question,
    so it is asked there: `an_announced_banshee_fell_to_the_demon` closes
    every other way of dying to that seat on that night.
    """

    source_role = "Banshee"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # nobody's claim: the world's

    def _who(self, w, s):
        phase = f"N{self.night}"
        began = f"B{self.night - 1}" if self.night > 1 else phase
        took = s.philosophies() or {}
        out = []
        for seat in range(len(w.roles)):
            if phase not in s.died_at(seat):
                continue
            held = {w.role_at(seat, began), w.role_at(seat, phase)}
            gained = took.get(seat)
            if "Banshee" in held or (
                    gained is not None and gained[0] == "Banshee"
                    and "Philosopher" in held
                    and phase_index(phase) >= phase_index(gained[1])):
                out.append(seat)
            # Or a Demon the Boffin gave it, an Imp that killed itself
            # (26.10.2026).
            elif has_boffin_ability(w, s, seat, "Banshee", began):
                out.append(seat)
        return tuple(out)

    def holds(self, w, s, rh, seat=None):
        return bool(self._who(w, s))

    def leaned_on(self, w, s, seat=None):
        return self._who(w, s)[:1]


@dataclass
class GoblinClaim(Info):
    """Nominated, a player said "I am the Goblin". `night` is the day.

    "If you publicly claim to be the Goblin when nominated & are executed
    that day, your team wins." Anybody may say it, and the Storyteller
    acts as though it were so — which is the point of saying it.

    So the words alone prove nothing. What does is the town calling the
    bluff: executed that day, dead of it, and the game carried on. Then
    the speaker was no Goblin — or was one whose ability was not working,
    which is the only excuse and has to be paid for like any other.

    An *event* rather than a reading: it is judged by what the day did,
    and whoever said it is whoever said it. A world where they are not
    the Goblin has nothing to explain.

    Executed is what counts, dead or not: a claimant a Devil's Advocate
    saved has still won (table ruling, 08.10.2026).
    """

    is_a_choice = True
    event = True
    source_role = "Goblin"

    def source_seat(self, state):
        return self.player

    def holds(self, w, s, rh, seat=None):
        return not self.must_have_failed(w, s)

    def must_have_failed(self, w, s):
        """Whose ability cannot have been working for this to be so."""
        day = self.night
        # Or a Minion the Plague Doctor's death gave it (their jinx,
        # 28.10.2026, E Weg 1).
        if w.role_at(self.player, f"D{day}") != "Goblin" \
                and not has_plague_ability(w, s, self.player, "Goblin",
                                           f"D{day}"):
            return ()
        # Executed is enough: "an ability that triggers on execution does
        # not need the execution to kill" (table ruling, 08.10.2026).
        if s.executed_on(day) != self.player:
            return ()
        if not went_on_after(s, day):
            return ()
        return (self.player,)



# --------------------------------------------------------------------------
# The fourth four (10.10.2026): Damsel, Fearmonger, Vizier, Organ Grinder.
# Every reading below is the table's ruling of 10.10.2026 unless it says
# otherwise.
# --------------------------------------------------------------------------

def _spy_ever(w, day):
    """Is or was a Spy — or a Widow — in play by the end of this day?
    Either poisons the Damsel (their jinxes; the Widow's 10.10.2026)."""
    # As dealt too: an Engineer on the first night may have taken the Spy's
    # character before the night was out (24.12.2026, seed 1124 of the gate
    # Engineer, Snake Charmer, Pit-Hag, Barber).
    if w.find_at("Spy", "N0") is not None \
            or w.find_at("Widow", "N0") is not None:
        return True
    for k in range(1, day + 1):
        for phase in (f"N{k}", f"D{k}"):
            if w.find_at("Spy", phase) is not None \
                    or w.find_at("Widow", phase) is not None:
                return True
    return False


@dataclass
class DamselGuess(Info):
    """A player publicly guessed who the Damsel is. `night` is the day.

    "All Minions know a Damsel is in play. If a Minion publicly guesses
    you (once), your team loses." Only a Minion's guess counts, and only
    the Minions' first: a Demon or a good player guessing changes nothing
    and spends nothing. A drunk or poisoned Minion guessing right still
    wins — it is the Damsel's ability that ends the game, not theirs. A
    drunk or poisoned Damsel ends nothing, and the guess is spent all the
    same. And "if the Spy is or has been in play, the Damsel is poisoned"
    (their jinx).

    So, like a Goblin's claim, this is judged by what came after: the
    Minions' first guess landing on a living Damsel, and the game going
    on, means the Damsel was not working that day.
    """

    target: int = 0
    is_a_choice = True
    event = True
    source_role = "Damsel"

    def source_seat(self, state):
        return self.player

    def holds(self, w, s, rh, seat=None):
        return not self.must_have_failed(w, s)

    def _the_minions_first(self, w, s):
        """Is this the first guess a Minion made?"""
        mine = None
        for idx, info in enumerate(s.infos):
            if info is self:
                mine = idx
        for idx, info in enumerate(s.infos):
            if not isinstance(info, DamselGuess) or info is self:
                continue
            earlier = (info.night, idx) < (self.night, mine)
            if earlier and w.team_at(info.player, f"D{info.night}") \
                    == "minion":
                return False
        return True

    def must_have_failed(self, w, s):
        """Whose ability cannot have been working for this to be so."""
        day = self.night
        phase = f"D{day}"
        if w.team_at(self.player, phase) != "minion":
            return ()
        # Or a Philosopher that took her (group 6, O, 14.10.2026).
        if not has_it(w, s, self.target, "Damsel", phase) \
                or self.target not in s.alive_set(phase):
            return ()
        if not self._the_minions_first(w, s):
            return ()
        if _spy_ever(w, day):
            return ()                     # poisoned all game: nothing
        if not went_on_after(s, day):
            return ()
        return (self.target,)


@dataclass
class FearmongerChose(Info):
    """The Storyteller told the table: the Fearmonger chose a player.

    "All players know if you choose a new player" — that it chose, never
    whom, and only when the player is a **new** one: choosing the same
    player again is not announced. So the row carries a night and
    nothing else, like the Banshee's announcement.

    A fact: a Fearmonger with its ability chose that night. Announced
    drunk or poisoned too, or the Storyteller would be telling the table
    about the poison. A missing announcement says nothing, since a board
    cannot record one.
    """

    source_role = "Fearmonger"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # nobody's claim: the world's

    def holds(self, w, s, rh, seat=None):
        from .solver import minion_still_acts
        phase = f"N{self.night}"
        seat = w.find_at("Fearmonger", phase)
        if seat is not None and minion_still_acts(w, s, seat, phase):
            return True
        # Or a Minion the Plague Doctor's death gave it (their jinx,
        # 28.10.2026, E Weg 1).
        return any(minion_still_acts(w, s, who, phase)
                   for who in plague_holders(w, s, "Fearmonger", phase))


@dataclass
class VizierAnnounced(Info):
    """The Storyteller told the table who the Vizier is. `night` is the day.

    "All players know you are the Vizier." Said on the Vizier's first day
    — day one for a dealt one, the day after a Pit-Hag made one — and
    only if it has its ability then: a Vizier drunk or poisoned on its
    first day has none, and is not announced at all. So the seat holds
    the Vizier that day, it is the first, and it was working.
    """

    source_role = "Vizier"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # the Storyteller's

    def holds(self, w, s, rh, seat=None):
        day = self.night
        # Or an Alchemist with its ability: everybody knows that too
        # (group 3, G, Patrick 05.11.2026).
        def vizier(phase):
            return w.role_at(self.player, phase) == "Vizier" \
                or alchemy_holds(w, s, self.player, "Vizier", phase)
        if not vizier(f"D{day}"):
            return False
        if self.player not in s.alive_set(f"D{day}"):
            return False
        return day == 1 or not vizier(f"D{day - 1}")

    def leaned_on(self, w, s, seat=None):
        return (self.player,)


@dataclass
class BlindVote(Info):
    """The table voted with its eyes closed today. `night` is the day.

    "All players keep their eyes closed when voting and the vote tally is
    secret." Everybody sees the Storyteller ask for it, so it is a fact:
    an Organ Grinder alive that day and working — not drunk by its own
    choice, nor by anything else. The other half lives in the solver: a
    day with votes on the board had no working Organ Grinder.
    """

    source_role = "OrganGrinder"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # what everybody saw

    def _grinder(self, w, s):
        phase = f"D{self.night}"
        seat = w.find_at("OrganGrinder", phase)
        if seat is None or seat not in s.alive_set(phase):
            return None
        return seat

    def _alchemists(self, w, s):
        """The living Alchemists with the Organ Grinder's ability that day
        (group 4, 05.11.2026): its jinx says "if both are sober, both are
        drunk", so either of the two may have closed the eyes."""
        phase = f"D{self.night}"
        alive = s.alive_set(phase)
        if not getattr(w, "_plagues_by_seat", None):
            return ()
        return tuple(p for p in range(len(w.roles)) if p in alive
                     and alchemy_holds(w, s, p, "OrganGrinder", phase))

    def holds(self, w, s, rh, seat=None):
        return self._grinder(w, s) is not None \
            or bool(self._alchemists(w, s))

    def leaned_on(self, w, s, seat=None):
        # Beside an Alchemist with its ability either may be the one: no
        # demand then, permissive and never wrong.
        if self._alchemists(w, s):
            return ()
        got = self._grinder(w, s)
        return () if got is None else (got,)



# --------------------------------------------------------------------------
# The fifth five (10.10.2026): Choirboy, Princess, Golem, Psychopath, Widow.
# Read with the table before anything was built; every reading below is
# its ruling of that day.
# --------------------------------------------------------------------------

def _could_register_as_demon(role):
    from .catalogue import CHARACTERS
    return TEAM[role] == "demon" or "demon" in CHARACTERS[role].registers


def _cannot_die_by_day(w, s, seat, phase):
    """Something that may have kept this seat alive through a daylight
    kill: a Sailor, a Fool, a Vizier, a Tea Lady's neighbour. Whether it
    was working is the plan's question; this only says it could have
    been, which is the direction that keeps worlds."""
    role = w.role_at(seat, phase)
    if role in ("Sailor", "Fool", "Vizier") \
            or alchemy_holds(w, s, seat, "Vizier", phase):
        return True
    # Or a Philosopher with one of those, or with the Tea Lady (13.10.2026).
    if any(took_it(w, s, seat, taken, phase) for taken in ("Sailor", "Fool")):
        return True
    return w.find_at("TeaLady", phase) is not None \
        or taken_by_a_philosopher(s, "TeaLady")


@dataclass
class ChoirboyInfo(Info):
    """Shown the Demon's player, on the night the Demon killed the King.

    "If the Demon kills the King, you learn which player is the Demon."
    Only the Demon's own kill — an execution or an Assassin does not
    count — and the King may be drunk or poisoned, it is still the King.
    A dead Choirboy learns nothing. A Recluse may register as the Demon.
    That the King died to the Demon is asked of the death machinery
    (`solver.a_choirboys_king_fell_to_the_demon`).
    """

    target: int = 0
    source_role = "Choirboy"

    def _kings(self, w, s):
        phase = f"N{self.night}"
        # And a Philosopher that took the King (group 6, Q).
        return [seat for seat in range(len(w.roles))
                if phase in s.died_at(seat)
                and has_it(w, s, seat, "King", phase)]

    def holds(self, w, s, rh, seat=None):
        phase = f"N{self.night}"
        if not self._kings(w, s):
            return False
        if self.target in w.demons_at(phase):
            return True
        return w.role_at(self.target, phase) == "Recluse"

    def is_true(self, w, s, seat=None):
        return bool(self._kings(w, s)) \
            and self.target in w.demons_at(f"N{self.night}")

    def leaned_on(self, w, s, seat=None):
        phase = f"N{self.night}"
        if self.target not in w.demons_at(phase) \
                and w.role_at(self.target, phase) == "Recluse":
            return (self.target,)
        return ()


@dataclass
class PrincessNominated(Info):
    """Whom the player claiming Princess nominated. `night` is the day.

    "On your 1st day, if you nominated & executed a player, the Demon
    doesn't kill tonight." A nomination everybody saw, so a fact; what it
    does is asked of the death machinery (`solver.a_princess_stops_the_
    demon`): her first day as the Princess, the nominee executed — dead
    of it or not — and her ability working at night.
    """

    target: int = 0
    is_a_choice = True
    source_role = "Princess"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return self.player

    def holds(self, w, s, rh, seat=None):
        return True


@dataclass
class GolemNomination(Info):
    """The player claiming Golem nominated, and whether the nominee died.

    "You may only nominate once per game. When you do, if the nominee is
    not the Demon, they die." A death everybody saw is a fact: a working
    Golem, its one nomination, and a nominee who did not register as the
    Demon. A nominee who lived says, of a real Golem, that it registered
    as the Demon, or could not die, or the Golem was not working — and a
    drunk Golem's nomination is spent all the same.
    """

    target: int = 0
    died: bool = False
    source_role = "Golem"

    def hard(self):
        return self.died

    def source_seat(self, state):
        return self.player

    def _earlier(self, s):
        for info in s.infos:
            if info is self:
                return False
            if isinstance(info, GolemNomination) \
                    and info.player == self.player \
                    and info.night <= self.night:
                return True
        return False

    def holds(self, w, s, rh, seat=None):
        phase = f"D{self.night}"
        target = w.role_at(self.target, phase)
        if self.died:
            return (works_as(w, s, self.player, "Golem", phase)
                    and TEAM[target] != "demon"
                    and babysitter_at(w, phase) != self.target
                    and not self._earlier(s))
        if self._earlier(s):
            return True                   # spent already: nothing happens
        # Dropped dead as it nominated (a Yaggababble's word): no ability
        # left to strike with (14.10.2026).
        if phase in s.died_at(self.player):
            return True
        return (_could_register_as_demon(target)
                or babysitter_at(w, phase) == self.target
                or _cannot_die_by_day(w, s, self.target, phase))

    def leaned_on(self, w, s, seat=None):
        return (self.player,) if self.died else ()


@dataclass
class PsychopathKill(Info):
    """A player declared themselves the Psychopath and chose somebody to
    die, in the open, before nominations. `night` is the day.

    A death everybody saw is a fact: a working Psychopath said it. A
    target who lived says, of a real one, that it could not die or the
    Psychopath was not working. (A Yaggababble's daylight kill could
    also explain a body; that Demon comes later.)
    """

    target: int = 0
    died: bool = False
    source_role = "Psychopath"

    def hard(self):
        return self.died

    def source_seat(self, state):
        return self.player

    def holds(self, w, s, rh, seat=None):
        phase = f"D{self.night}"
        if self.died:
            return ((w.role_at(self.player, phase) == "Psychopath"
                     or alchemy_holds(w, s, self.player, "Psychopath",
                                      phase))
                    and self.player in s.alive_set(phase))
        return _cannot_die_by_day(w, s, self.target, phase)

    def leaned_on(self, w, s, seat=None):
        return (self.player,) if self.died else ()


@dataclass
class PsychopathRoshambo(Info):
    """Roshambo was played on the gallows. `night` is the day.

    Only a Psychopath with its ability is offered it, so whoever the town
    executed that day is the Psychopath, working — for certain (table
    ruling, 10.10.2026), whichever way the game came out.
    """

    source_role = "Psychopath"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # what everybody saw

    def holds(self, w, s, rh, seat=None):
        day = self.night
        return (s.executed_on(day) == self.player
                and (w.role_at(self.player, f"D{day}") == "Psychopath"
                     or alchemy_holds(w, s, self.player, "Psychopath",
                                      f"D{day}")))

    def leaned_on(self, w, s, seat=None):
        return (self.player,)


@dataclass
class WidowKnown(Info):
    """"A Widow is in play", said by the good player who was told.

    "1 good player knows a Widow is in play." The ability is the Widow's
    and the words are somebody else's, as with the Nightwatchman: true
    only on the Widow's first night, and only if it had its ability then
    — a poisoned Widow tells nobody. The speaker's own state does not
    matter, a Drunk is told the truth; an evil speaker is no messenger.
    """

    witnessed = True
    source_role = "Widow"

    def source_seat(self, state):
        return None                       # whoever holds it, never a claim

    def is_information(self, state):
        return False                      # a Minion's ability, no Vortox

    def holds(self, w, s, rh, seat=None):
        from .solver import minion_still_acts
        if seat is None:
            return False
        phase = f"N{self.night}"
        if w.role_at(seat, phase) != "Widow":
            return False
        if self.night > 1 and w.role_at(seat, f"D{self.night - 1}") == "Widow":
            return False                  # not its first night
        return minion_still_acts(w, s, seat, phase)

    def _impaired_after_its_turn(self, w, s, seat):
        """Something acting later that night may have impaired it after
        it chose — a Pukka at 28 whose poison came due on it the night
        after, a Courtier at 19 naming the Widow. The plan knows whole
        nights, so it is not held to have worked (10.10.2026)."""
        phase = f"N{self.night}"
        if w.find_at("Pukka", phase) is not None \
                and f"N{self.night + 1}" in s.died_at(seat):
            return True
        return any(isinstance(info, CourtierChoice)
                   and info.night == self.night and info.role == "Widow"
                   for info in s.infos)

    def leaned_on(self, w, s, seat=None):
        if seat is None or self._impaired_after_its_turn(w, s, seat):
            return ()
        return (seat,)


# --------------------------------------------------------------------------
# The sixth five (10.10.2026): Preacher, Huntsman, Puzzlemaster, Xaan,
# Boomdandy. Every reading below is the table's ruling of that day.
# --------------------------------------------------------------------------

@dataclass
class PreacherChoice(Info):
    """Whom the Preacher chose tonight, said by the Preacher.

    "Each night, choose a player: a Minion, if chosen, learns this. All
    chosen Minions have no ability." What it does is asked of the plan
    (`solver.a_preacher_silences_its_minions`): a Minion it chose while
    working has no ability for as long as the Preacher lives and works.
    The row only says whom; a Preacher may choose the dead.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Preacher"

    def holds(self, w, s, rh, seat=None):
        return True


def _began(night):
    """The phase just before this night began — after a tea party at its
    very start (worlds.moment, 22.10.2026)."""
    return f"B{night - 1}" if night > 1 else "N0"


@dataclass
class HuntsmanChoice(Info):
    """Whom the Huntsman chose, once a game, said by the Huntsman.

    "Once per game, at night, choose a living player: the Damsel, if
    chosen, becomes a not-in-play Townsfolk." A Damsel it finds while it
    works is a Townsfolk from that night (`solver.a_huntsman_finds_the_
    damsel`), drunk or poisoned as she may be. Anybody else, or a Huntsman
    that was not working: nothing happens, and the choice is spent.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Huntsman"

    def _earlier(self, s):
        for info in s.infos:
            if info is self:
                return False
            if isinstance(info, HuntsmanChoice) \
                    and info.player == self.player \
                    and info.night <= self.night:
                return True
        return False

    def holds(self, w, s, rh, seat=None):
        if self._earlier(s):
            return True                   # spent already: nothing happens
        # A Philosopher that took her is found as well (group 6, P).
        if not has_it(w, s, self.target, "Damsel", _began(self.night)):
            return True
        return not has_it(w, s, self.target, "Damsel", f"D{self.night}")


@dataclass
class EngineerChoice(Info):
    """What the Engineer chose, once a game, said by the Engineer
    (26.10.2026, claude/ingenieur-lesarten.md).

    "Once per game, at night, choose which Minions or which Demon is in
    play." Either Minions of the script, or one Demon of the script — not
    both. Whoever already holds a chosen character keeps it; the rest are
    handed out to the other Minions, every way a story of its own (B and
    D Weg 1, `solver.an_engineer_rebuilds_the_evil`). A Demon chosen
    turns the Demon into it. Drunk or poisoned, nothing happens, and the
    choice is spent (C Weg 1) — asked by the impairment plan, where a
    working Engineer had to change something (`solver.engineer_failed`).
    """

    is_a_choice = True

    roles: tuple = ()
    source_role = "Engineer"

    def _earlier(self, s):
        for info in s.infos:
            if info is self:
                return False
            if isinstance(info, EngineerChoice) \
                    and info.player == self.player \
                    and info.night <= self.night:
                return True
        return False

    def chosen(self, s):
        """The characters it chose, each once, or None where no Engineer
        could have chosen them: off the script, Minions mixed with a
        Demon, or more than one Demon."""
        got = tuple(dict.fromkeys(self.roles or ()))
        if not got or any(k not in s.script.keys for k in got):
            return None
        teams = {TEAM.get(k) for k in got}
        if teams == {"minion"}:
            return got
        if teams == {"demon"} and len(got) == 1:
            return got
        return None

    def holds(self, w, s, rh, seat=None):
        if self._earlier(s):
            return True                   # spent already: nothing happens
        return self.chosen(s) is not None


@dataclass
class BoffinGave(Info):
    """Which good character's ability the Boffin gave the Demon, said by
    the Boffin (26.10.2026, claude/laborratte-lesarten.md) — from an evil
    player's notes, or told after the game.

    Without one, every ability the Boffin could have given is a story of
    its own (A Weg 3, `solver.a_boffin_gives_the_demon`); with one, only
    the named one, for the Demon of that night. A good character of the
    script (B Weg 1), and none of the four their jinxes forbid.
    """

    role: str = ""
    source_role = "Boffin"

    def given(self, s):
        """The character named, or None where no Boffin could give it."""
        key = self.role or ""
        if key not in s.script.keys or TEAM.get(key) not in (
                "townsfolk", "outsider") or key in BOFFIN_NEVER_GIVES:
            return None
        return key

    def holds(self, w, s, rh, seat=None):
        return self.given(s) is not None


@dataclass
class PlagueDoctorGave(Info):
    """Which Minion ability the Storyteller gained when the Plague Doctor
    died, as the table learned it (28.10.2026, claude/pestdoktor-
    lesarten.md) — told after the game, or worked out. `night` is the
    number of the night or day it died.

    Without one, every ability it could have been is a story of its own,
    those nobody sees together (B Weg 3); with one, only the named one. A
    Minion of the script (C Weg 1)."""

    role: str = ""
    source_role = "PlagueDoctor"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # the Storyteller's, not a seat's

    def given(self, s):
        """The Minion named, or None where it cannot be one."""
        key = self.role or ""
        if key not in s.script.keys or TEAM.get(key) != "minion":
            return None
        return key

    def holds(self, w, s, rh, seat=None):
        return self.given(s) is not None


@dataclass
class AlchemistHas(Info):
    """Which Minion ability the Alchemist has, as it says when it shows
    itself (04.11.2026, claude/alchemist-lesarten.md, B Weg 1). Learned
    on the first night, so `night` is 1.

    Without one, every Minion of the script is a story (C Weg 1: in play
    or not), those nobody sees together; with one, only the named one —
    on the seat that wrote it, where it is the Alchemist."""

    role: str = ""
    source_role = "Alchemist"

    def is_information(self, state):
        return False

    def given(self, s):
        """The Minion named, or None where it cannot be one."""
        key = self.role or ""
        if key not in s.script.keys or TEAM.get(key) != "minion":
            return None
        return key

    def holds(self, w, s, rh, seat=None):
        return self.given(s) is not None


@dataclass
class AlchemistGuess(Info):
    """After an execution, a living Alchemist publicly guessed a living
    player as the Spy, the Widow or the Wraith (group 4, 05.11.2026,
    claude/alchemist-gruppe-4-lesarten.md). `night` is the day.

    Their jinxes: "An Alchemist-Spy has no Spy ability & a Spy is in play.
    After each execution, a living Alchemist-Spy may publicly guess a
    living player as the Spy. If correct, the Demon must choose the Spy
    tonight." The Widow's and the Wraith's are the same. Patrick's L: the
    Demon attacks the one guessed that night — they die, unless something
    keeps them alive (`solver.alchemist_guessed`). Anybody may say it, so
    the row itself always holds: what it sets off is the Demon's."""

    target: int = 0
    is_a_choice = True
    event = True
    source_role = "Alchemist"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # what everybody saw

    def holds(self, w, s, rh, seat=None):
        return True


# Their jinxes (26.10.2026): the Demon cannot have the Drunk's, the
# Heretic's, the Ogre's or the Politician's ability.
BOFFIN_NEVER_GIVES = frozenset({"Drunk", "Heretic", "Ogre", "Politician",
                                # Not yet (Eremit, my decision 3).
                                "Hermit"})


@dataclass
class PuzzlemasterGuess(Info):
    """The Puzzlemaster's one guess at the drunk player, and whom the
    Storyteller then named. `night` is the day it guessed.

    "1 player is drunk, even if you die. If you guess (once) who it is,
    learn the Demon player, but guess wrong & get false info." Shown the
    Demon, it guessed right — the guessed player is the one it keeps
    drunk — or it was not working itself. Shown anybody else, nothing
    follows: that is what a wrong guess gets. Not a Townsfolk, so a
    Vortox changes nothing.
    """

    guess: int = 0
    shown: int = 0
    source_role = "Puzzlemaster"

    def _earlier(self, s):
        for info in s.infos:
            if info is self:
                return False
            if isinstance(info, PuzzlemasterGuess) \
                    and info.player == self.player \
                    and info.night <= self.night:
                return True
        return False

    def holds(self, w, s, rh, seat=None):
        return True                       # legal one way or the other

    def instead(self, w, s, seat=None):
        """Shown the Demon: the guess was the drunk player, or the
        Puzzlemaster itself was off (the solver tries both, `_explain`)."""
        if self._earlier(s):
            return None
        if self.shown not in w.demons_at(f"D{self.night}"):
            return None
        return frozenset({self.guess}), frozenset()


@dataclass
class BoomdandyExploded(Info):
    """The executed player exploded. `night` is the day; `pointed` is who
    died of the pointing afterwards, or -1 when it is not written down.

    "If you are executed, all but 3 players die. After a 10 to 1
    countdown, the player with the most players pointing at them, dies."
    Only a working Boomdandy explodes, and executed is enough, as for the
    Goblin (table ruling, 10.10.2026). The Demon is always among the
    three left standing: of the day's dead only the pointing may take it.
    """

    pointed: int = -1
    source_role = "Boomdandy"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # what everybody saw

    def holds(self, w, s, rh, seat=None):
        day = self.night
        phase = f"D{day}"
        if s.executed_on(day) != self.player \
                or not (w.role_at(self.player, phase) == "Boomdandy"
                        or alchemy_holds(w, s, self.player, "Boomdandy",
                                         phase)):
            return False
        if self.pointed < 0:
            return True
        # Every living Demon among the three left (Hatter stage 2).
        return not any(demon not in (self.player, self.pointed)
                       and phase in s.died_at(demon)
                       for demon in w.demons_at(phase))

    def leaned_on(self, w, s, seat=None):
        return (self.player,)


# --------------------------------------------------------------------------
# The seventh five experimental characters (11.10.2026)
# --------------------------------------------------------------------------

@dataclass
class PixieLearned(Info):
    """The Townsfolk the Pixie was shown on its first night, said by the
    Pixie itself.

    "You start knowing 1 in-play Townsfolk." In play, or a Spy registering
    as it (11.10.2026, as for the Washerwoman). Said by the Pixie about
    itself, whatever it claimed before: a mad Pixie claims the Townsfolk,
    so the claim cannot be what finds its source.
    """

    role: str = ""
    source_role = "Pixie"

    def source_seat(self, state):
        return self.player

    def holds(self, w, s, rh, seat=None):
        if TEAM.get(self.role) != "townsfolk":
            return False
        who = self.player if seat is None else seat
        phase = f"N{self.night}"
        return any(p != who and registers_here(w, p, phase, self.role)
                   for p in range(len(w.roles)))

    def is_true(self, w, s, seat=None):
        """Whether somebody really holds it — see `Chef.is_true`."""
        who = self.player if seat is None else seat
        phase = f"N{self.night}"
        return any(p != who and w.role_at(p, phase) == self.role
                   for p in range(len(w.roles)))


@dataclass
class VillageIdiotInfo(Info):
    """One player's side, as a Village Idiot learned it.

    "Each night, choose a player: you learn their alignment." By
    registration, like the Steward: a Spy may read good, a Recluse evil,
    and the Lycanthrope's faux paw reads evil. Any player, the dead and
    itself included.
    """

    target: int = 0
    evil: bool = False
    source_role = "VillageIdiot"

    def holds(self, w, s, rh, seat=None):
        return self.evil in evil_options(w, s, self.target,
                                         f"N{self.night}")

    def is_true(self, w, s, seat=None):
        return w.evil_at(self.target, f"N{self.night}") == self.evil

    def leaned_on(self, w, s, seat=None):
        # Only a seat misregistering by its own ability: the faux paw is
        # the Lycanthrope's doing, and asks the Lycanthrope to be working
        # instead (`solver._plain_failures`).
        phase = f"N{self.night}"
        # A Cult Leader's side is its own, turned or kept: nothing it has
        # to work for here — drunk or poisoned it keeps the side it had,
        # and nothing happens (Stelle 71, Patrick, 22.10.2026).
        if _cult_on_script(s) and acts_as_cult_leader(w, s, self.target,
                                                       phase):
            return ()
        if w.evil_at(self.target, phase) != self.evil \
                and self.evil in evil_registrations_here(w, self.target,
                                                         phase):
            return (self.target,)
        return ()


@dataclass
class LycanthropeChose(Info):
    """Whom the Lycanthrope chose tonight, said by the Lycanthrope.

    "Each night*, choose an alive player. If good, they die & the Demon
    doesn't kill tonight." Whether it killed is the death machinery's
    (`solver.a_lycanthrope_may_kill`). What this adds: a target alive in
    the morning registered evil, was the faux paw, was kept alive — or the
    Lycanthrope was not working, which is its source being off.
    """

    is_a_choice = True

    target: int = 0
    source_role = "Lycanthrope"

    def _shields(self, w, s):
        from .deaths import OTHER, shields_on
        return shields_on(w, s, self.night, self.target, OTHER)

    def _open(self, w, s, seat):
        """Nothing to explain: a first night, a target that died, a
        Lycanthrope not there to choose, or a target that may read evil."""
        phase = f"N{self.night}"
        if self.night < 2 or phase in s.died_at(self.target):
            return True
        if seat is None or seat not in s.alive_set(phase) \
                or self.target not in s.alive_set(phase):
            return True
        hidden = getattr(s, "_hidden", None)
        if hidden and hidden[0] == self.target:
            return True                   # the faux paw
        if side_open(w, s, self.target, phase):
            return True                   # a Philosopher's Goon, too
        return True in evil_registrations_here(w, self.target, phase)

    def holds(self, w, s, rh, seat=None):
        if self._open(w, s, seat):
            return True
        return bool(self._shields(w, s))

    def instead(self, w, s, seat=None):
        """Kept alive by somebody working, or the Lycanthrope was off."""
        if self._open(w, s, seat):
            return None
        shields = self._shields(w, s)
        if not shields or any(x.needs is None for x in shields):
            return None
        return frozenset(), frozenset({shields[0].needs})


@dataclass
class HarpyMadness(Info):
    """"The Harpy made me mad that X is evil", said by the one it chose.

    Like the Cerenovus's: it says a Harpy is in play and alive that
    night. The words can be made up like any other, and it says nothing
    about the second player's side.

    A Harpy drunk or poisoned when it chose tells nobody anything (table
    ruling 24, 05.10.2026, applied to the Harpy on 11.10.2026) — but one
    poisoned later that night, by a Pukka at 28 after its 18, told them
    all the same, and the plan knows whole nights. So the row does not
    ask it to have worked the night through, as for the Widow (found
    with the simulator, 11.10.2026).
    """

    is_a_choice = True

    second: int = 0
    source_role = "Harpy"

    def holds(self, w, s, rh, seat=None):
        if seat is None or seat in s.alive_set(f"N{self.night}"):
            return True
        from .solver import killed_by_a_vigormortis
        return killed_by_a_vigormortis(w, s, seat, f"N{self.night}")


# --------------------------------------------------------------------------
# The eighth five experimental characters (11.10.2026)
# --------------------------------------------------------------------------

def knows_it_turned_evil(w, seat, phase):
    """Has this seat been turned evil, knowingly, by this moment?

    The Bounty Hunter's evil Townsfolk and whoever a Mezepheles turned
    (`worlds.TurnedEvil`). They keep their character and their ability,
    are told the truth, and say what suits them — unlike an Ogre, which
    is never told which side it landed on.
    """
    from .worlds import TurnedEvil
    here = phase_index(phase)
    note_side_read(seat, phase)
    # And an evil player handed a good character, a Godfather a Pit-Hag made
    # the Fortune Teller: it kept its side, knows it, and says what suits it
    # (Stelle 126, 24.12.2026, seed 1414 of the gate Xaan, Barber, Pit-Hag).
    if getattr(w, "changes", ()) and is_evil(w.roles[seat]) \
            and TEAM.get(w.role_at(seat, phase)) in ("townsfolk",
                                                     "outsider") \
            and w.evil_at(seat, phase):
        return True
    return any(isinstance(change, TurnedEvil) and change.seat == seat
               and phase_index(change.phase) <= here
               for change in getattr(w, "changes", ()))


@dataclass
class BountyHunterInfo(Info):
    """An evil player, as the Bounty Hunter was shown them.

    "You start knowing 1 evil player. If the player you know dies, you
    learn another evil player tonight." By registration, like the
    Steward's: a Recluse or the Lycanthrope's faux paw may be shown, and
    a Spy is evil whatever it registers as (11.10.2026).

    A later row needs the one before it to have died by then — by day or
    in the night — and never names a player it named before. A row that
    is missing after a death says nothing: the table may not have heard.
    """

    target: int = 0
    source_role = "BountyHunter"

    def _earlier(self, s):
        return [info for info in s.infos
                if isinstance(info, BountyHunterInfo)
                and info.player == self.player and info.night < self.night]

    def _follows(self, s):
        earlier = self._earlier(s)
        if not earlier:
            return True
        if any(info.target == self.target for info in earlier):
            return False                  # never the same player twice
        last = max(earlier, key=lambda info: info.night)
        here = phase_index(f"N{self.night}")
        return any(phase_index(at) <= here for at in s.died_at(last.target))

    def holds(self, w, s, rh, seat=None):
        who = self.player if seat is None else seat
        if self.target == who or not self._follows(s):
            return False
        phase = f"N{self.night}"
        return True in evil_options(w, s, self.target, phase)

    def is_true(self, w, s, seat=None):
        """Whether that seat really is evil — see `Chef.is_true`."""
        return w.evil_at(self.target, f"N{self.night}")

    def leaned_on(self, w, s, seat=None):
        # Only a seat misregistering by its own ability, as for the
        # Village Idiot: a Recluse shown as evil.
        phase = f"N{self.night}"
        if w.evil_at(self.target, phase):
            return ()
        role = w.role_at(self.target, phase)
        if side_open(w, s, self.target, phase):
            return ()
        # A Cult Leader's side is its own (Stelle 71, 22.10.2026).
        if _cult_on_script(s) and acts_as_cult_leader(w, s, self.target,
                                                       phase):
            return ()
        if True in evil_registrations(role, w.alignment_at(self.target,
                                                            phase)):
            return (self.target,)
        return ()


@dataclass
class CultCalled(Info):
    """A player called their cult in the open, and who joined.
    `night` is the day.

    "If all good players choose to join your cult, your team wins." The
    Storyteller holds the vote as for an exile, so the dead vote too.
    Anybody may call one: only a real Cult Leader's says anything, and it
    says so by the game going on — then somebody who kept their hand
    down is good, or the Cult Leader was not working (table ruling,
    11.10.2026, way 1).

    An event, like a claim to be the Goblin: judged by what the day did.
    """

    is_a_choice = True
    event = True
    joined: frozenset = frozenset()
    source_role = "CultLeader"

    def source_seat(self, state):
        return self.player

    def holds(self, w, s, rh, seat=None):
        return not self.must_have_failed(w, s)

    def must_have_failed(self, w, s):
        day = self.night
        phase = f"D{day}"
        if not acts_as_cult_leader(w, s, self.player, phase) \
                or self.player not in s.alive_set(phase):
            return ()
        if not went_on_after(s, day):
            return ()
        for seat in range(s.n_players):
            if seat == self.player or seat in self.joined:
                continue
            if side_open(w, s, seat, phase):
                return ()                 # may be good, and stayed out
            if not w.evil_at(seat, phase):
                return ()                 # a good player who stayed out
        return (self.player,)


@dataclass
class AlHadikhiaChose(Info):
    """The three the Al-Hadikhia chose tonight, announced to everybody.

    Patrick, 21.10.2026 (claude/al-hadikhia-lesarten.md):

      A  Written down as a row, because the names are public. Who died
         and who came back is on the seats as always.
      B  A player kept from dying tonight counts as choosing life,
         whatever it chose; if all three lived, the others die and it
         stays (solver.an_al_hadikhia_chooses, through the shields).
      C  Drunk or poisoned, it chooses and the names are announced, but
         nothing happens.
      D  The same player may be chosen more than once.

    A fact about the night, not a reading: it holds if an Al-Hadikhia
    stood to choose — or, the Mastermind's jinx, one executed yesterday
    with a living Mastermind, choosing for the game.
    """

    a: Optional[int] = None
    b: Optional[int] = None
    c: Optional[int] = None
    source_role = "AlHadikhia"
    is_a_choice = True
    in_the_open = True

    def chosen(self):
        return [p for p in (self.a, self.b, self.c) if p is not None]

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # the Storyteller's announcement

    def holds(self, w, s, rh, seat=None):
        if self.night < 2:
            return False
        phase = f"N{self.night}"
        ah = holding_now(w, s, "AlHadikhia", phase)
        if ah is None or w.role_at(ah, phase) != "AlHadikhia":
            return False
        if ah in s.alive_set(phase):
            return True
        return al_hadikhia_for_the_game(w, s, ah, self.night)


def al_hadikhia_for_the_game(w, s, ah, night):
    """The Mastermind's jinx: executed yesterday with a living Mastermind,
    it chooses three good players tonight, and that decides the game."""
    day = night - 1
    if f"D{day}" not in s.died_at(ah) and f"E{day}" not in s.died_at(ah):
        return False
    mastermind = w.find_at("Mastermind", f"D{day}")
    return mastermind is not None and mastermind in s.alive_set(f"D{day}")


@dataclass
class LilMonstaBabysat(Info):
    """"I was woken and shown Lil' Monsta": said by a player the Minions
    chose to babysit it that night (21.10.2026, C, Weg 1).

    The Storyteller shows the token to whoever babysits, good or evil, and
    Lil' Monsta is no player, so nothing droisons it: a babysitter is told
    the truth. A good one says so; an evil one may say it falsely, like
    any made-up row (solver._plain_failures asks this directly).
    """

    source_role = "LilMonsta"

    def is_information(self, state):
        return False                      # no Townsfolk ability, no Vortox

    def source_seat(self, state):
        return self.player                # their own night, never relayed

    def holds(self, w, s, rh, seat=None):
        return w.demon_at(f"N{self.night}") == self.player \
            and babysitter_at(w, f"N{self.night}") == self.player


@dataclass
class LeviathanAnnounced(Info):
    """The Storyteller told the table a Leviathan is in play. `night` is
    the day.

    "All players know you are in play." Said on the Leviathan's first day
    — day one for a dealt one, the day after a Pit-Hag made one — and
    only if it has its ability then, as for the Vizier (table ruling,
    11.10.2026, way 2). So one is alive that day, it is its first, and
    it was working. Which seat is the world's to say.

    The other half lives in the solver: with no announcement on the
    board, a Leviathan was drunk or poisoned on its first day
    (`solver._leviathan_demands`).
    """

    source_role = "Leviathan"

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None                       # the Storyteller's

    def _who(self, w, s):
        day = self.night
        phase = f"D{day}"
        for seat in s.alive_set(phase):
            if w.role_at(seat, phase) != "Leviathan":
                continue
            if day == 1 or not any(
                    w.role_at(p, f"D{day - 1}") == "Leviathan"
                    for p in range(s.n_players)):
                return seat
        return None

    def holds(self, w, s, rh, seat=None):
        return self._who(w, s) is not None

    def leaned_on(self, w, s, seat=None):
        got = self._who(w, s)
        return () if got is None else (got,)


@dataclass
class ExecutionNomination(Info):
    """Who nominated the player the town executed today. `night` is the
    day.

    The board keeps who nominated and not whom, which was enough until
    the Leviathan: "if the Leviathan nominates and executes the Soldier,
    good wins", and the same for whoever the Innkeeper guards or the
    Exorcist chose (their jinxes). So with this row, and the game going
    on, the nominator was no working Leviathan
    (`solver._leviathan_demands`). On its own it says nothing.
    """

    is_a_choice = True
    source_role = None

    def hard(self):
        return True

    def is_information(self, state):
        return False

    def source_seat(self, state):
        return None

    def holds(self, w, s, rh, seat=None):
        return True


# --------------------------------------------------------------------------
# The ninth three experimental characters (12.10.2026)
# --------------------------------------------------------------------------
#
# All three are told what the Storyteller *believes*: whom to talk to,
# who is winning, what might help. There is no rule for any of it, so,
# like the Artist's question, each is kept and shown but not weighed
# (table ruling, way 1). A row still says somebody claims the character,
# and the claim is judged by its waking pattern like any other.


@dataclass
class HighPriestessInfo(Info):
    """The player the High Priestess was pointed at. Any player, alive or
    dead, good or evil: whoever the Storyteller thinks it should talk to
    most."""

    target: int = 0
    source_role = "HighPriestess"

    def weighed(self, state):
        return False

    def holds(self, w, s, rh, seat=None):
        return True                    # kept, not weighed


@dataclass
class GeneralInfo(Info):
    """Which side the Storyteller believes is winning: "good", "evil" or
    "neither"."""

    says: str = "neither"
    source_role = "General"

    def weighed(self, state):
        return False

    def holds(self, w, s, rh, seat=None):
        return True                    # kept, not weighed


@dataclass
class FishermanAdvice(Info):
    """The advice the Fisherman was given. `night` is the day.

    Once per game. A second visit is kept too, and the page says the
    Fisherman has already asked; nothing is weighed (way 1, 12.10.2026).
    """

    advice: str = ""
    source_role = "Fisherman"

    def weighed(self, state):
        return False

    def holds(self, w, s, rh, seat=None):
        return True                    # kept, not weighed
