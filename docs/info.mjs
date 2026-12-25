// Every kind of reading, and what makes each one true in a world.
//
// A reading knows which night it belongs to, who said it out loud, and
// which character produced it. `holds` answers the only question that
// matters: is this true in that world?
//
// Two things a reading does *not* decide. Whether the speaker actually
// held the character — that is the claim gate, and it lives in the
// solver. And whether they were impaired — poison is posited only when a
// statement would otherwise be false, which cannot be known until the
// statement has been checked.

import {CHARACTERS, slotOf} from "./catalogue.mjs";
import {TEAM, evilRegistrations, isEvil, isReallyRole, registersAsRole} from "./roles.mjs";
import {ORGAN_GRINDER_BY_CHOICE, killedByAVigormortis, minionStillActs, restsWith, sourcesOn}
  from "./impairment.mjs";
import {LISTENING, noteSideRead, phaseIndex} from "./phases.mjs";
import {Timeline, alchemistSummoner, readingAt} from "./worlds.mjs";
import {possibleCounts, reallyLiving, theDeadOutnumberOrEqual, wokenWraiths}
  from "./waking.mjs";
import {OTHER, shieldsOn} from "./deaths.mjs";

const DEMONS = new Set(Object.entries(TEAM)
  .filter(([, team]) => team === "demon").map(([key]) => key));

const registersTownsfolk = role =>
  TEAM[role] === "townsfolk" || role === "Spy";

// The Cult Leader (11.10.2026). See the same functions in info.py.

function cultOnScript(s) {
  if (s._cultOnScript === undefined)
    s._cultOnScript = s.script.keys.includes("CultLeader");
  return s._cultOnScript;
}

/** Holding the Cult Leader, or a Philosopher that took it. */
export function actsAsCultLeader(w, s, seat, phase) {
  const role = w.roleAt(seat, phase);
  if (role === "CultLeader") return true;
  if (role !== "Philosopher") return false;
  const took = s.philosophies()[seat];
  return !!(took && took[0] === "CultLeader"
            && phaseIndex(phase) >= phaseIndex(took[1]));
}

/** Could anything have made this seat drunk or poisoned that night?
 * Asked while the sources are being worked out, it says yes. */
function mayBeImpaired(w, s, seat, night) {
  if (s._cultBusy) return true;
  s._cultBusy = true;
  try {
    return sourcesOn(w, s, night).some(source => source.seats.has(seat));
  } finally {
    s._cultBusy = false;
  }
}

/** The nearest seat each way that the board has as alive. */
export function besideAlive(s, seat, phase) {
  const alive = s.aliveSet(phase);
  const n = s.nPlayers;
  const out = [];
  for (const step of [1, -1])
    for (let gap = 1; gap < n; gap++) {
      const other = (((seat + step * gap) % n) + n) % n;
      if (alive.has(other)) {
        if (!out.includes(other)) out.push(other);
        break;
      }
    }
  return out;
}

/** Every side a Cult Leader may be on at this moment, as "is it evil":
 * a Set of booleans. By how a living neighbour registers, at the end of
 * every night; drunk or poisoned, dead or made by somebody evil it keeps
 * the side it had. See `cult_sides` in info.py. */
export function cultSides(w, s, seat, phase) {
  const done = Math.floor((phaseIndex(phase) + 1) / 2);
  let sides = null, base = null, fixed = false;
  for (let k = 1; k <= done; k++) {
    const night = `N${k}`;
    if (!actsAsCultLeader(w, s, seat, night)) {
      sides = null; base = null; fixed = false;
      continue;
    }
    const now = !!w.evilAt(seat, night);
    if (sides === null) {
      sides = new Set([now]);
      fixed = now && w.roles[seat] !== w.roleAt(seat, night);
    } else if (now !== base) sides = new Set([now]);
    base = now;
    if (fixed || !s.aliveSet(`D${k}`).has(seat)) continue;
    const around = besideAlive(s, seat, `D${k}`).filter(p => p !== seat);
    if (!around.length) continue;
    const allowed = new Set();
    for (const other of around) {
      if (actsAsCultLeader(w, s, other, night)) {
        allowed.add(true); allowed.add(false);
      } else
        for (const side of evilOptions(w, s, other, night)) allowed.add(side);
    }
    if (mayBeImpaired(w, s, seat, k))
      for (const side of sides) allowed.add(side);
    sides = allowed;
  }
  const now = !!w.evilAt(seat, phase);
  if (!actsAsCultLeader(w, s, seat, phase)) return new Set([now]);
  if (sides === null || now !== base) return new Set([now]);
  return sides;
}

/** Every value "how many of these are evil" could take.
 *
 * Asked of a moment, because on scripts where somebody can change side
 * the answer is not the same all game.
 */
/** How this seat may register, evil or good, for a reading — and the
 * Lycanthrope's faux paw on top: "one good player registers as evil",
 * surely, while the Lycanthrope lives and works (11.10.2026). See
 * `evil_options` in info.py. */
/** Is this seat a Philosopher that took that character by then? Its
 * ability goes with it, death-triggered ones too (13.10.2026). See
 * botc/info.py. */
/** The living Lycanthrope whose faux paw reads evil then, if any: a
 * Philosopher that took it ahead of the holder it drunk (13.10.2026),
 * else the holder. See info.py. */
/** Is this seat's side one nobody follows: a Goon, or a Philosopher that
 * took the Goon (ruling G, 13.10.2026)? See info.py. */
export function sideOpen(w, s, seat, phase) {
  if (CHARACTERS[w.roleAt(seat, phase)].alignment_open) return true;
  // Not a Demon the Boffin gave it: it cannot turn good by it (their
  // jinx, 26.10.2026).
  if (!!s && tookIt(w, s, seat, "Goon", phase)
      && !hasBoffinAbility(w, s, seat, "Goon", phase)) return true;
  // A Cannibal that had the Goon's ability keeps the side it turned to
  // (13.11.2026). See info.py.
  if (!s || !s.script.keys.includes("Cannibal")
      || w.roleAt(seat, phase) !== "Cannibal") return false;
  const last = Number(phase.slice(1));
  for (let k = 2; k <= last; k++)
    if (tookIt(w, s, seat, "Goon", `N${k}`)) return true;
  return false;
}

/** The world once for every way the sides nobody follows could really be
 * at this moment — a Cult Leader's, a Goon's — for "was that reading
 * true?" under a Vortox: true only if true every way (Stelle 72,
 * 22.10.2026). See info.py. */
export function* eachRealSide(w, s, phase) {
  const open = [];
  for (let seat = 0; seat < w.roles.length; seat++) {
    let sides;
    if (s && cultOnScript(s) && actsAsCultLeader(w, s, seat, phase))
      sides = [...cultSides(w, s, seat, phase)].sort();
    else if (s && sideOpen(w, s, seat, phase)) sides = [false, true];
    else continue;
    // And one settled on a side the deal does not show (seed 208). See
    // info.py.
    if (sides.length > 1
        || (sides.length === 1 && sides[0] !== w.evilAt(seat, phase)))
      open.push([seat, sides]);
  }
  if (!open.length) { yield w; return; }
  const combos = open.reduce((acc, [, sides]) =>
    acc.flatMap(c => sides.map(x => [...c, x])), [[]]);
  for (const combo of combos) {
    const fixed = new Map(open.map(([seat], i) => [seat, combo[i]]));
    const view = Object.create(w);
    view.evilAt = (seat, ph) => fixed.has(seat) ? fixed.get(seat)
      : w.evilAt(seat, ph);
    yield view;
  }
}

export function fauxPawLycanthrope(w, s, phase, living = true) {
  const alive = s.aliveSet(phase);
  const who = Object.keys(s.philosophies() || {}).map(Number)
    .sort((a, b) => a - b);
  for (const p of who)
    if ((alive.has(p) || !living) && tookIt(w, s, p, "Lycanthrope", phase))
      return p;
  const lyc = w.findAt("Lycanthrope", phase);
  // Or a Cannibal that ate it, the holder dead (12.11.2026). See info.py.
  const eaters = cannibalHolders(w, s, "Lycanthrope", phase)
    .filter(p => alive.has(p));
  if (eaters.length && (lyc === null || lyc === undefined || !alive.has(lyc)))
    return eaters[0];
  return lyc !== null && lyc !== undefined && (alive.has(lyc) || !living)
    ? lyc : null;
}

/** Is this seat a Philosopher that took that character by then — or a
 * Demon the Boffin gave its ability (26.10.2026)? See info.py. */
/** Came back to life after `since`, up to `phase`: a new instance, and a
 * Philosopher's taking is gone (Stelle 69, Weg 1). See info.py. */
export function backSince(s, seat, since, phase) {
  const low = phaseIndex(since), high = phaseIndex(phase);
  return ((s.resurrections || {})[seat] || []).some(
    at => at && low < phaseIndex(at) && phaseIndex(at) <= high);
}

export function tookIt(w, s, seat, role, phase) {
  const taken = (s.philosophies() || {})[seat];
  if (taken && taken[0] === role && w.roleAt(seat, phase) === "Philosopher"
      && phaseIndex(phase) >= phaseIndex(taken[1])
      && !backSince(s, seat, taken[1], phase)) return true;
  // A Cannibal that ate the Philosopher and chose (stage 2, C). See info.py.
  if (taken && taken[0] === role && role !== "Philosopher"
      && w.roleAt(seat, phase) === "Cannibal"
      && phaseIndex(phase) >= phaseIndex(taken[1])
      && !backSince(s, seat, taken[1], phase)
      && cannibalAte(w, s, seat, taken[1]) === "Philosopher"
      && cannibalAte(w, s, seat, phase) === "Philosopher") return true;
  return hasBoffinAbility(w, s, seat, role, phase)
    || hasPlagueAbility(w, s, seat, role, phase)
    || hasHermitAbility(w, s, seat, role, phase)
    || hasCannibalAbility(w, s, seat, role, phase);
}

// ---------------------------------------------------------------------
// The Cannibal (12.11.2026). See info.py.
// ---------------------------------------------------------------------
export const CANNIBAL_NOT_YET = new Set(["Drunk", "Lunatic", "Cannibal"]);

/** [executee, character, side] of the last execution death before then,
 * or null; a dead Cannibal keeps what it had. See info.py. */
export function cannibalMeal(w, s, seat, phase) {
  if (!s) return null;
  // The last day whose execution counts by then. See info.py.
  const by = p => ["B", "E"].includes(p[0].toUpperCase())
    ? Number(p.slice(1)) : Number(p.slice(1)) - 1;
  let last = by(phase);
  // Dead now: what it ate before it died. See info.py.
  if (!s.aliveSet(phase).has(seat)) {
    const caps = [...s.diedAt(seat)].map(d => Number(d.slice(1)) - 1)
      .filter(k => k <= last);
    if (caps.length) last = Math.max(...caps);
  }
  for (let d = last; d >= 1; d--) {
    const who = s.executionDeath(d);
    // Its own execution eats nothing (13.11.2026). See info.py.
    if (who !== null && who !== undefined && who !== seat) {
      let side = w.alignmentAt(who, `D${d}`);
      // A Cult Leader that may have turned. See info.py.
      if (side === "good" && actsAsCultLeader(w, s, who, `D${d}`)
          && cultSides(w, s, who, `D${d}`).has(true)) side = "either";
      return [who, w.roleAt(who, `D${d}`), side];
    }
  }
  return null;
}

/** The good character whose ability the Cannibal here has then, or null. */
export function cannibalAte(w, s, seat, phase) {
  if (w.roleAt(seat, phase) !== "Cannibal") return null;
  const meal = cannibalMeal(w, s, seat, phase);
  if (!meal || meal[2] !== "good") return null;
  const role = meal[1];
  if (!["townsfolk", "outsider"].includes(TEAM[role])
      || CANNIBAL_NOT_YET.has(role)) return null;
  return role;
}

/** Is the Cannibal here poisoned by an evil meal then — or as drunk,
 * having eaten the Drunk (stage 2, A, 13.11.2026)? */
export function cannibalPoisoned(w, s, seat, phase) {
  if (w.roleAt(seat, phase) !== "Cannibal") return false;
  const meal = cannibalMeal(w, s, seat, phase);
  return !!meal && (meal[2] !== "good" || meal[1] === "Drunk");
}

/** Has the Cannibal here eaten the Drunk or the Lunatic? See info.py. */
export function cannibalMadeUp(w, s, seat, phase) {
  if (w.roleAt(seat, phase) !== "Cannibal") return false;
  const meal = cannibalMeal(w, s, seat, phase);
  return !!meal && meal[2] === "good"
    && (meal[1] === "Drunk" || meal[1] === "Lunatic");
}

/** Does a Cannibal that ate `ate` have that character's ability? Every
 * Outsider's, having eaten the Hermit (stage 2, D). See info.py. */
export function cannibalHas(s, ate, role) {
  if (ate === null || ate === undefined || role === null
      || role === undefined) return false;
  return ate === role || (ate === "Hermit"
                          && hermitAbilities(s.script).has(role));
}

/** Is this seat the Cannibal then, having eaten that character? */
export function hasCannibalAbility(w, s, seat, role, phase) {
  return !!s && role !== null && role !== undefined
    && s.script.keys.includes("Cannibal")
    && cannibalHas(s, cannibalAte(w, s, seat, phase), role);
}

/** The Cannibals that have eaten that character, then. */
export function cannibalHolders(w, s, role, phase) {
  if (!s || role === null || role === undefined
      || !s.script.keys.includes("Cannibal")) return [];
  const out = [];
  for (let p = 0; p < w.roles.length; p++)
    if (cannibalHas(s, cannibalAte(w, s, p, phase), role)) out.push(p);
  return out;
}

// ---------------------------------------------------------------------
// The Hermit (07.11.2026). See info.py.
// ---------------------------------------------------------------------
export const HERMIT_NOT_YET = new Set(["Drunk", "Lunatic"]);
/** What a Hermit that thinks it is somebody else would have to choose
 * itself, and so does not (B Weg 1). See info.py. */
export const HERMIT_CHOOSES = new Set(["Butler", "Ogre", "Moonchild", "Klutz",
                                       "Golem", "Zealot"]);
const HERMIT_CACHE = new Map();

/** The Outsider abilities a Hermit of this script has. */
export function hermitAbilities(script) {
  const key = script.keys.join(",");
  let got = HERMIT_CACHE.get(key);
  if (got === undefined) {
    got = new Set(script.keys.includes("Hermit")
      ? script.keys.filter(k => TEAM[k] === "outsider" && k !== "Hermit"
                                && !HERMIT_NOT_YET.has(k))
      : []);
    HERMIT_CACHE.set(key, got);
  }
  return got;
}

/** Does the Hermit in this seat think it is a Townsfolk (B)? Only then
 * does it choose nothing as an Outsider (Patrick, 12.11.2026). */
export function hermitThinksTownsfolk(w, seat) {
  const token = w.believes[seat];
  return !!token && TEAM[token] === "townsfolk";
}

/** Is this seat the Hermit then, with that Outsider's ability? */
export function hasHermitAbility(w, s, seat, role, phase) {
  return !!s && hermitAbilities(s.script).has(role)
    && w.roleAt(seat, phase) === "Hermit"
    && !(HERMIT_CHOOSES.has(role) && hermitThinksTownsfolk(w, seat));
}

/** The seats holding the Hermit then, if it has that ability. */
export function hermitHolders(w, s, role, phase) {
  if (!s || !hermitAbilities(s.script).has(role)) return [];
  const out = [];
  for (let seat = 0; seat < w.roles.length; seat++)
    if (w.roleAt(seat, phase) === "Hermit"
        && !(HERMIT_CHOOSES.has(role) && hermitThinksTownsfolk(w, seat)))
      out.push(seat);
  return out;
}

// ---------------------------------------------------------------------
// The Plague Doctor (28.10.2026). See info.py.
// ---------------------------------------------------------------------
/** The Storyteller, as the seat that holds what it gained: no player. */
export const STORYTELLER = null;
/** Every ability it may gain that the town cannot see (B Weg 3). */
export const PLAGUE_UNSEEN = "*";

/** Has the Storyteller that Minion ability at this moment? */
export function storytellerHas(w, role, phase) {
  return role !== null && role !== undefined && !!w.plagueAt
    && w.plagueAt(STORYTELLER, phase).includes(role);
}

/** Was this Minion given that ability by the Plague Doctor's death (E Weg
 * 1), and is it a Minion still? */
export function hasPlagueAbility(w, s, seat, role, phase) {
  if (role === null || role === undefined || seat === null
      || seat === undefined || !w.plagueAt) return false;
  if (w.plagueAt(seat, phase).includes(role)
      && TEAM[w.roleAt(seat, phase)] === "minion") return true;
  // Or the Alchemist's own, from the first night (04.11.2026) — none its
  // jinxes say it has not (group 4); a Cannibal's that ate it (2b).
  return !ALCHEMY_NOT_HELD.has(role)
    && alchemyGifts(w, s, seat, phase).includes(role)
    && actsAsAlchemist(w, s, seat, phase);
}

/** Their jinxes (group 4, 05.11.2026): an Alchemist with one of these has
 * no such ability — three give it a guess. See info.py. */
export const ALCHEMY_NOT_HELD = new Set(["Spy", "Widow", "Wraith",
  "Marionette", "Mastermind"]);
export const ALCHEMY_GUESSES = new Set(["Spy", "Widow", "Wraith"]);

/** An Alchemist, or a Philosopher that took it, with that Minion's ability
 * then (group 3, 05.11.2026). See info.py. */
export function alchemyHolds(w, s, seat, key, phase) {
  return !!w.plagueAt && alchemyGifts(w, s, seat, phase).includes(key)
    && actsAsAlchemist(w, s, seat, phase);
}

/** The Minion abilities this seat has as the Alchemist then — a Cannibal
 * that ate it, the one that Alchemist had (stage 2b). See info.py. */
export function alchemyGifts(w, s, seat, phase) {
  if (!w.plagueAt) return [];
  if (w.roleAt(seat, phase) === "Cannibal") {
    if (cannibalAte(w, s, seat, phase) !== "Alchemist") return [];
    const meal = cannibalMeal(w, s, seat, phase);
    return meal ? [...w.plagueAt(meal[0], phase)] : [];
  }
  return [...w.plagueAt(seat, phase)];
}

/** Holding the Alchemist then, or a Philosopher that took it, from the
 * night it chose (Patrick, 04.11.2026). See info.py. */
export function actsAsAlchemist(w, s, seat, phase) {
  const role = w.roleAt(seat, phase);
  if (role === "Alchemist") return true;
  // A Cannibal that ate it (stage 2b, 13.11.2026). See info.py.
  if (role === "Cannibal")
    return !!s && s.script.keys.includes("Cannibal")
      && cannibalAte(w, s, seat, phase) === "Alchemist";
  if (role !== "Philosopher") return false;
  const took = (s.philosophies() || {})[seat];
  return !!took && took[0] === "Alchemist"
    && phaseIndex(phase) >= phaseIndex(took[1])
    && !backSince(s, seat, took[1], phase);
}

/** The seats dealt the Alchemist, and the Philosophers that took it:
 * [[seat, phase]]. See solver.py `alchemist_seats`. */
export function alchemistSeats(world, state) {
  const out = [];
  world.roles.forEach((r, i) => { if (r === "Alchemist") out.push([i, "N1"]); });
  const took = (state && state.philosophies()) || {};
  for (const seat of Object.keys(took).map(Number).sort((a, b) => a - b))
    if (took[seat][0] === "Alchemist" && world.roles[seat] === "Philosopher")
      out.push([seat, took[seat][1]]);
  return out;
}

/** The living seats holding the Alchemist with that ability then. */
export function alchemistsWith(world, state, role, phase) {
  const alive = state.aliveSet(phase);
  // And a Cannibal that ate the Alchemist (stage 2b). See solver.py.
  const seats = alchemistSeats(world, state).map(([seat]) => seat)
    .concat(cannibalHolders(world, state, "Alchemist", phase)
      .filter(seat => world.roles[seat] !== "Alchemist"));
  return seats.filter(seat => alive.has(seat)
      && world.plagueAt
      && alchemyGifts(world, state, seat, phase).includes(role)
      && actsAsAlchemist(world, state, seat, phase));
}

/** Every Minion with that ability through the Plague Doctor then. */
export function plagueHolders(w, s, role, phase) {
  if (role === null || role === undefined || !w.plaguedSeats) return [];
  // And a Cannibal with the ability of the Alchemist it ate (2b).
  const seats = new Set(w.plaguedSeats());
  if (!seats.size) return [];
  for (const seat of cannibalHolders(w, s, "Alchemist", phase)) seats.add(seat);
  return [...seats].sort((a, b) => a - b)
    .filter(seat => hasPlagueAbility(w, s, seat, role, phase));
}

/** A Minion with the Spy's ability through the Plague Doctor then: it
 * registers as the Spy does (Pestdoktor Stufe 2, H Weg 1). See info.py. */
export function plagueSpy(w, seat, phase) {
  if (seat === null || seat === undefined || !w.plagueAt) return false;
  return w.plagueAt(seat, phase).includes("Spy")
    && TEAM[w.roleAt(seat, phase)] === "minion";
}

/** The teams this seat may register as besides its own. See info.py. */
export function registersOf(w, seat, phase) {
  const got = CHARACTERS[w.roleAt(seat, phase)].registers || [];
  if (plagueSpy(w, seat, phase))
    return [...new Set([...got, ...CHARACTERS.Spy.registers])];
  return got;
}

/** `registersAsRole` for this seat at that moment. See info.py. */
export function registersHere(w, seat, phase, claimed) {
  if (registersAsRole(w.roleAt(seat, phase), claimed)) return true;
  return claimed in TEAM && CHARACTERS.Spy.registers.includes(TEAM[claimed])
    && plagueSpy(w, seat, phase);
}

/** `evilRegistrations` for this seat at that moment. See info.py. */
export function evilRegistrationsHere(w, seat, phase) {
  const got = evilRegistrations(w.roleAt(seat, phase), w.alignmentAt(seat, phase));
  if (!got.includes(false) && plagueSpy(w, seat, phase)) return [true, false];
  return got;
}

// ---------------------------------------------------------------------
// The Boffin (26.10.2026). See info.py.
// ---------------------------------------------------------------------
/** Every ability the Boffin may have given that changes nothing the town
 * sees, as one story (A Weg 3). */
export const BOFFIN_UNSEEN = "*";

/** The living seat holding the Boffin then, or null. */
export function boffinSeat(w, s, phase) {
  if (!s.script.keys.includes("Boffin")) return null;
  const alive = s.aliveSet(phase);
  for (let seat = 0; seat < w.roles.length; seat++)
    if (alive.has(seat) && w.roleAt(seat, phase) === "Boffin") return seat;
  return null;
}

/** The living Alchemist with the Boffin's ability then, or null (group 4,
 * K; 4b). See info.py. */
export function alchemistBoffinSeat(w, s, phase) {
  if (!s.script.keys.includes("Boffin") || !w.plagueAt) return null;
  const alive = s.aliveSet(phase);
  for (let seat = 0; seat < w.roles.length; seat++)
    if (alive.has(seat) && alchemyHolds(w, s, seat, "Boffin", phase))
      return seat;
  return null;
}

/** What an Alchemist's Boffin gave this seat then, or null (group 4b). */
export function alchemistBoffinGiftOf(w, s, seat, phase) {
  if (!s.script.keys.includes("Boffin")) return null;
  const got = w.alchGiftAt ? w.alchGiftAt(seat, phase) : null;
  if (!got || got === BOFFIN_UNSEEN) return null;
  if (TEAM[w.roleAt(seat, phase)] !== "demon") return null;
  if (alchemistBoffinSeat(w, s, phase) === null) return null;
  return got;
}

/** The good character whose ability this seat has through the Boffin at
 * that moment, or null: marked in this story, a Demon character then,
 * and a Boffin alive. See info.py `boffin_gift`. */
export function boffinGiftOf(w, s, seat, phase) {
  if (!s.script.keys.includes("Boffin")) return null;
  const got = w.giftAt ? w.giftAt(seat, phase) : null;
  if (!got || got === BOFFIN_UNSEEN) return null;
  if (TEAM[w.roleAt(seat, phase)] !== "demon") return null;
  if (!boffinWorking(w, s, phase)) return null;
  return got;
}

/** A living Boffin then — or the Storyteller holding its ability, the
 * Plague Doctor's gift (Pestdoktor Stufe 2, D Weg 1). See info.py. */
export const boffinWorking = (w, s, phase) =>
  boffinSeat(w, s, phase) !== null || storytellerHas(w, "Boffin", phase);

/** A Demon given the Philosopher's ability chooses once (H and M Weg 2,
 * stage 2, 27.10.2026): "Philosopher>X>N2". See info.py. */
export const boffinPhilosophy = (chosen, since) => `Philosopher>${chosen}>${since}`;

/** The abilities a gift gives at that moment. See info.py. */
export function boffinAbilities(gift, phase) {
  if (!gift) return [];
  if (!gift.startsWith("Philosopher>")) return [gift];
  const [, chosen, since] = gift.split(">");
  if (chosen && phaseIndex(phase) >= phaseIndex(since))
    return ["Philosopher", chosen];
  return ["Philosopher"];
}

/** Does this seat have that ability through the Boffin then? */
export function hasBoffinAbility(w, s, seat, role, phase) {
  if (role === null || role === undefined) return false;
  const got = boffinGiftOf(w, s, seat, phase);
  if (got !== null && boffinAbilities(got, phase).includes(role)) return true;
  // Or an Alchemist's Boffin gave it (group 4b).
  const alt = alchemistBoffinGiftOf(w, s, seat, phase);
  return alt !== null && boffinAbilities(alt, phase).includes(role);
}

/** Every seat with that ability through the Boffin at that moment. */
export function boffinHolders(w, s, role, phase) {
  // And a Hermit with it (07.11.2026). See info.py.
  const out = hermitHolders(w, s, role, phase);
  for (const p of cannibalHolders(w, s, role, phase))
    if (!out.includes(p)) out.push(p);
  if (role === null || role === undefined || !w.giftedSeats) return out;
  const marked = [...new Set([...w.giftedSeats(),
                              ...(w.alchGiftedSeats ? w.alchGiftedSeats() : [])])]
    .sort((a, b) => a - b);
  return out.concat(marked.filter(seat => !out.includes(seat)
    && hasBoffinAbility(w, s, seat, role, phase)));
}

/** Whose sobriety this seat's ability as that character rests on: its
 * own, or the Boffin's where the Boffin gave it. See info.py. */
export function soberSeat(w, s, seat, role, phase) {
  if (role === null || role === undefined
      || !s.script.keys.includes("Boffin")
      || w.roleAt(seat, phase) === role) return seat;
  if (hasBoffinAbility(w, s, seat, role, phase)) {
    const given = boffinGiftOf(w, s, seat, phase);
    if (given === null || !boffinAbilities(given, phase).includes(role)) {
      // An Alchemist's Boffin gave it: its sobriety (group 4b).
      const alch = alchemistBoffinSeat(w, s, phase);
      return alch === null ? seat : alch;
    }
    const got = boffinSeat(w, s, phase);
    if (got === null && storytellerHas(w, "Boffin", phase))
      return STORYTELLER;                 // nothing can stop it (D Weg 1)
    return got === null ? seat : got;
  }
  return seat;
}

/** Was the real holder drunk then, because a living Philosopher had
 * taken its character? */
export function drunkByItsPhilosopher(w, s, seat, role, phase) {
  for (const key of Object.keys(s.philosophies() || {})) {
    const who = Number(key);
    if (who !== seat && s.aliveSet(phase).has(who)
        && tookIt(w, s, who, role, phase)) return true;
  }
  return false;
}

/** Did this seat die then *as* that character, as far as a Philosopher
 * is concerned: holding it and not drunk by one, or one that took it. */
export function fallsAs(w, s, seat, role, phase) {
  if (w.roleAt(seat, phase) === role)
    return !drunkByItsPhilosopher(w, s, seat, role, phase);
  return tookIt(w, s, seat, role, phase);
}

/** The seat holding that character now: the Demon if it is that one, else
 * a living holder, else whoever held it first. A Demon that went to the
 * Scarlet Woman still holds its character on its corpse, and the rules
 * asked the corpse (Stelle 59, 14.10.2026). See info.py. */
export function holdingNow(w, s, role, phase) {
  // Either of two living Demons (Hatter stage 2).
  for (const demon of w.demonsAt(phase))
    if (w.roleAt(demon, phase) === role) return demon;
  const alive = s.aliveSet(phase);
  let first = null;
  for (let seat = 0; seat < w.roles.length; seat++)
    if (w.roleAt(seat, phase) === role) {
      if (alive.has(seat)) return seat;
      if (first === null) first = seat;
    }
  return first;
}

/** Could this seat's ability as that character have worked then, as far
 * as a Philosopher is concerned? For what the town watched in daylight
 * (group 5, 14.10.2026). See info.py. */
export function worksAs(w, s, seat, role, phase) {
  return fallsAs(w, s, seat, role, phase);
}

/** Holding that character then, or a Philosopher that took it. */
export function hasIt(w, s, seat, role, phase) {
  return w.roleAt(seat, phase) === role || tookIt(w, s, seat, role, phase);
}

/** Did any Philosopher on the board take that character? */
export function takenByAPhilosopher(s, role) {
  return Object.values(s.philosophies() || {}).some(([taken]) => taken === role);
}

export function evilOptions(w, s, seat, phase) {
  let got;
  if (s && cultOnScript(s) && actsAsCultLeader(w, s, seat, phase)) {
    // From its neighbours — and it may still be the faux paw, which reads
    // evil whatever side that left it on (open item 55, 12.10.2026).
    const sides = cultSides(w, s, seat, phase);
    got = [true, false].filter(side => sides.has(side));
  } else if (s && sideOpen(w, s, seat, phase)) {
    got = [true, false];                 // a Philosopher's Goon
  } else {
    got = evilRegistrationsHere(w, seat, phase);
  }
  const hidden = s ? s._hidden : null;
  if (!hidden || hidden[0] === null || hidden[0] !== seat) return got;
  const lyc = fauxPawLycanthrope(w, s, phase);
  if (lyc === null) return got;
  s._fauxHit = true;
  if (s._fauxMode === "off") return got;
  return [true];
}

export function possibleEvilCounts(world, players, phase, s = null) {
  let sums = new Set([0]);
  for (const p of players) {
    const options = evilOptions(world, s, p, phase);
    const grown = new Set();
    for (const so_far of sums)
      for (const evil of options) grown.add(so_far + (evil ? 1 : 0));
    sums = grown;
  }
  return sums;
}

/** The nearest living seat each way, as the Empath sees it.
 *
 * The Demon kills before the Empath wakes, so tonight's victim is
 * already gone and the count reads past them.
 */
export function livingNeighbours(state, night, p) {
  const phase = `N${night}`;
  const alive = state.aliveAt(phase)
    .filter(q => !state.diedAt(q).includes(phase));
  const at = alive.indexOf(p);
  if (at === -1 || alive.length < 3) return alive.filter(x => x !== p);
  return [alive[(at - 1 + alive.length) % alive.length],
          alive[(at + 1) % alive.length]];
}

class Info {
  constructor(fields) {
    this.night = 1;
    this.player = 0;
    // How far you believe the reading itself, separately from whoever
    // announced it. This is the piece that matters for readings
    // attributed to a character nobody has claimed.
    this.trust = 0;
    Object.assign(this, fields);
  }

  /** A fact about the world rather than a claim.
   *
   * A claim only binds when the speaker really holds that character. A
   * hard fact binds in every world and cannot be excused by poison.
   */
  hard() { return false; }

  /** Whose information this actually is.
   *
   * Usually the speaker — but handing your reading to somebody else to
   * share is ordinary play, so when the speaker claims a different
   * character and exactly one seat claims the matching one, it is
   * attributed there instead. With nobody to attribute it to, null means
   * "whoever turns out to hold this", so the solver fits the statement
   * onto the unclaimed seats rather than onto the speaker.
   */
  sourceSeat(state) {
    if (state.claims[this.player] === this.constructor.sourceRole)
      return this.player;
    // A Philosopher speaking a reading it gained is not relaying — it is
    // the source. Without this the row is handed to whoever claims that
    // character, and the Philosopher's own information ends up judged
    // against a seat that never said it.
    const took = state.philosophies()[this.player];
    // One that took the Drunk reads as the Townsfolk it was shown, claimed
    // or not (24.12.2026). See info.py.
    if (took && (took[0] === this.constructor.sourceRole
                 || took[0] === "Drunk") &&
        phaseIndex(`N${this.night}`) >= phaseIndex(took[1]))
      return this.player;
    const holders = Object.entries(state.claims)
      .filter(([, role]) => role === this.constructor.sourceRole)
      .map(([seat]) => Number(seat));
    return holders.length === 1 ? holders[0] : null;
  }

  /** Is this row's content actually checked?
   *
   * Nearly always. The exceptions are rows that are *kept* rather than
   * solved — a Savant's pair, an Artist's question — and the
   * Mathematician on a script whose droison sources are not all built.
   *
   * It matters because those rows answer `holds` with true by default,
   * and under a Vortox "true" is a claim: it would mean the Vortox was
   * not working. A row that says nothing must go on saying nothing.
   */
  weighed() { return true; }

  /** Is this row a *choice* the seat made, rather than information?
   *
   * A Vortox makes Townsfolk abilities yield false information — and a
   * choice is not information. Nobody told a Philosopher what it took.
   * The consequences still land: a Philosopher that took the Town Crier
   * gets that ability and *that* reading is inverted.
   */
  get isAChoice() { return !!this.constructor.isAChoice; }

  /** Does a Vortox reach this row?
   *
   * **A Vortox falsifies information roles and nothing else.** Asking
   * that character by character got it wrong twice — a Philosopher's
   * choice was inverted when nothing had told it anything, and a Snake
   * Charmer's swap was flipped so a charmer claimed to have swapped with
   * a seat it never touched. So it is one question, answered here.
   */
  /** Seats this reading needed to *misregister* to hold.
   *
   * **A droisoned character cannot misregister.** A Storyteller chooses
   * freely what a droisoned *information* role yields, because the
   * information is arbitrary — but registration is a plain ability, and
   * a plain ability simply does not function. A poisoned Recluse is a
   * Recluse and shows as one.
   *
   * `holds` cannot decide this: whether a seat was droisoned is chosen
   * by the impairment plan, which settles afterwards. So a row says what
   * it leaned on, and those seats are forbidden from being droisoned
   * that night.
   */
  leanedOn() { return []; }

  isInformation(state) {
    return !this.isAChoice && this.weighed(state);
  }

  get sourceRole() { return this.constructor.sourceRole; }

  holds() { throw new Error("not implemented"); }
}

// Every row read at its character's turn (Hatter stage 3b, 23.10.2026):
// while a row is judged, its own night is read at that character's slot,
// so a change later that night no longer reaches back into it. A row
// whose character does not wake that night reads the whole night. See
// `_read_rows_at_their_turn` in worlds.py.
const ROW_METHODS = ["holds", "isTrue", "isTrueWith", "leanedOn", "hard",
                     "weighed", "mustHaveFailed", "instead"];

function atItsTurn(fn) {
  return function atItsTurnOf(...args) {
    const role = this.constructor.sourceRole;
    const c = role ? CHARACTERS[role] : null;
    if (!c || !Number.isInteger(this.night)) return fn.apply(this, args);
    const first = c.first_night || 0, other = c.other_night || 0;
    if (!(this.night === 1 ? first : other)) return fn.apply(this, args);
    return readingAt(`N${this.night}`, first, other,
                     () => fn.apply(this, args));
  };
}

const define = (name, sourceRole, holds, extra = {}) => {
  const cls = class extends Info {};
  Object.defineProperty(cls, "name", {value: name});
  cls.sourceRole = sourceRole;
  cls.prototype.type = name;
  cls.prototype.holds = holds;
  Object.assign(cls.prototype, extra);
  for (const method of ROW_METHODS)
    if (Object.prototype.hasOwnProperty.call(cls.prototype, method)
        && typeof cls.prototype[method] === "function")
      cls.prototype[method] = atItsTurn(cls.prototype[method]);
  return cls;
};

/** Did this seat have to misregister to match what it was shown as?
 *
 * True only when it is *not* that character and could show as one. A
 * seat that really is what it was called leaned on nothing.
 */
const misregistered = (w, seat, phase, claimed) => {
  if (seat === null || seat === undefined) return false;
  const actual = w.roleAt(seat, phase);
  return actual !== claimed && registersHere(w, seat, phase, claimed);
};

/** Whether one of the pair really *is* that character.
 *
 * Legality allows registration; truth does not. A Spy shown as the
 * Slayer is still a Spy, so the reading is false — and a Vortox may
 * produce it freely, because falsifying is exactly its job.
 */
const pairIsTrue = function (w) {
  const phase = `N${this.night}`;
  return [this.a, this.b].some(
    who => who !== null && who !== undefined &&
           w.roleAt(who, phase) === this.role);
};

/** What a two-seat reading leaned on, shared by all three of them. */
const pairLeanedOn = function (w) {
  const phase = `N${this.night}`;
  for (const who of [this.a, this.b])
    if (who !== null && who !== undefined &&
        w.roleAt(who, phase) === this.role) return [];
  return [this.a, this.b].filter(
    who => misregistered(w, who, phase, this.role));
};

// --- the first night ------------------------------------------------

export const Washerwoman = define("Washerwoman", "Washerwoman",
  function (w) {
    return registersHere(w, this.a, "N1", this.role) ||
           registersHere(w, this.b, "N1", this.role);
  }, {leanedOn: pairLeanedOn, isTrue: pairIsTrue});

/** Could this character avoid being counted as an Outsider?
 *
 * True for everybody who is not one, and for an Outsider that may
 * register as another team. The Butler, the Drunk and the Saint have no
 * such option, so one of those in play means the Librarian is shown
 * somebody.
 */
const canShowAsSomethingElse = role =>
  TEAM[role] !== "outsider" ||
  CHARACTERS[role].registers.some(team => team !== "outsider");

export const Librarian = define("Librarian", "Librarian",
  function (w) {
    if (this.a === null || this.a === undefined || this.a === "")
      // Not "there are no Outsiders" — "none of them showed as one". A
      // Recluse registers as a Minion or the Demon whenever the
      // Storyteller likes, so a Librarian can honestly be told nobody
      // with a Recluse sitting right there.
      return w.roles.every((_r, p) =>
        canShowAsSomethingElse(w.roleAt(p, "N1")));
    return registersHere(w, this.a, "N1", this.role) ||
           registersHere(w, this.b, "N1", this.role);
  }, {leanedOn: pairLeanedOn, isTrue: pairIsTrue});

export const Investigator = define("Investigator", "Investigator",
  function (w) {
    return registersHere(w, this.a, "N1", this.role) ||
           registersHere(w, this.b, "N1", this.role);
  }, {leanedOn: pairLeanedOn, isTrue: pairIsTrue});

export const Chef = define("Chef", "Chef",
  function (w, s) {
    const n = w.roles.length;
    const options = [];
    for (let p = 0; p < n; p++)
      options.push(evilOptions(w, s, p, "N1"));
    // Every way the table could read, and how many neighbouring pairs
    // of evil each one gives.
    let combos = [[]];
    for (const opts of options) {
      const grown = [];
      for (const so_far of combos)
        for (const evil of opts) grown.push([...so_far, evil]);
      combos = grown;
    }
    for (const combo of combos) {
      let pairs = 0;
      for (let i = 0; i < n; i++)
        if (combo[i] && combo[(i + 1) % n]) pairs += 1;
      if (pairs === this.count) return true;
    }
    return false;
  }, {
    /** Whether that is how many evil pairs there really are. What is so,
     * not what could have been said: a Recluse beside the Demon makes
     * "one" legal at a table with no evil pair, and it is still false —
     * so a Vortox may give it (table ruling, 07.10.2026). */
    isTrue(w) {
      const n = w.roles.length, phase = `N${this.night}`;
      let pairs = 0;
      for (let i = 0; i < n; i++)
        if (w.evilAt(i, phase) && w.evilAt((i + 1) % n, phase)) pairs += 1;
      return pairs === this.count;
    },
  });

// --- every night ------------------------------------------------------

export const Empath = define("Empath", "Empath",
  function (w, s, _rh, seat = null) {
    const who = seat === null ? this.player : seat;
    // Killed before they could wake: there is no reading to check.
    if (s.diedAt(who).includes(`N${this.night}`)) return true;
    const nb = livingNeighbours(s, this.night, who);
    return possibleEvilCounts(w, nb, `N${this.night}`, s).has(this.count);
  }, {
    /** Whether that many of its neighbours really are evil. What is so,
     * not what could have been said (table ruling, 07.10.2026). */
    isTrue(w, s, seat = null) {
      const who = seat === null ? this.player : seat;
      const phase = `N${this.night}`;
      if (s.diedAt(who).includes(phase)) return false;   // never woke
      const nb = livingNeighbours(s, this.night, who);
      return this.count === nb.filter(p => w.evilAt(p, phase)).length;
    },
  });

export const FortuneTeller = define("FortuneTeller", "FortuneTeller",
  function (w, _s, rh) {
    const pair = [this.a, this.b];
    const phase = `N${this.night}`;
    // Looking for the Demon specifically, not for evil — so a Goon that
    // has turned is nothing to it.
    // Any seat holding a Demon character, dead or alive — a dead Demon
    // still gets the nod. See FortuneTeller in info.py.
    const hardDemon = pair.some(x => TEAM[w.roleAt(x, phase)] === "demon")
      || pair.includes(babysitterAt(w, phase));
    const recluse = pair.some(x => w.roleAt(x, phase) === "Recluse");
    const herring = pair.includes(rh);
    if (this.yes) return hardDemon || recluse || herring;
    // A "no" means no actual Demon and not the red herring. The Recluse
    // *may* register as good, so it does not interfere.
    return !hardDemon && !herring;
  }, {
    /** Whether the answer is what its ability really yields, with the
     * herring on this seat. A yes on a Recluse is legal and false. */
    isTrueWith(w, rh) {
      const pair = [this.a, this.b];
      const phase = `N${this.night}`;
      const really = pair.some(x => TEAM[w.roleAt(x, phase)] === "demon")
        || pair.includes(babysitterAt(w, phase)) || pair.includes(rh);
      return !!this.yes === really;
    },
  });

export const Undertaker = define("Undertaker", "Undertaker",
  function (w, s) {
    // Only an execution that killed somebody gives the Undertaker
    // anything, and the character they held when it happened is not the
    // character they were dealt if the Demon changed hands.
    const day = this.night - 1;
    if (s.executionDeath(day) !== this.target) return false;
    return registersHere(w, this.target, `D${day}`, this.role);
  }, {
    /** Whether the executed seat really was that character. */
    isTrue(w) {
      return w.roleAt(this.target, `D${this.night - 1}`) === this.role;
    },
    /** Read at the day of the execution, when the seat had to be showing
     * as what the Undertaker was told. */
    leanedOn(w) {
      return misregistered(w, this.target, `D${this.night - 1}`, this.role)
        ? [this.target] : [];
    },
  });

export const Ravenkeeper = define("Ravenkeeper", "Ravenkeeper",
  function (w) {
    return registersHere(w, this.target, `N${this.night}`, this.role);
  }, {
    /** Whether that seat really was that character. */
    isTrue(w) {
      return w.roleAt(this.target, `N${this.night}`) === this.role;
    },
    leanedOn(w) {
      return misregistered(w, this.target, `N${this.night}`, this.role)
        ? [this.target] : [];
    },
  });

// --- Sects & Violets ---------------------------------------------------

/** Could this seat have shown as a Minion, if the Storyteller liked? */
const couldBeMinion = (w, seat, phase) =>
  w.teamAt(seat, phase) === "minion" ||
  CHARACTERS[w.roleAt(seat, phase)].registers.includes("minion");

/** Is there no way for this seat to have shown as anything else?
 *
 * A Spy is a Minion that registers as good, so it can nominate without
 * the Town Crier hearing a thing. Nobody else on these scripts can.
 */
const mustBeMinion = (w, seat, phase) =>
  w.teamAt(seat, phase) === "minion" &&
  !registersOf(w, seat, phase).some(t => t !== "minion");

/** Whether the Demon voted during the day just gone.
 *
 * Asked on the night after, so a reading on night three is about day
 * two. Read off the Demon at that day rather than off the deal, because
 * after a handover the question is about whoever held it then.
 */
export const FlowergirlInfo = define("FlowergirlInfo", "Flowergirl",
  function (w, s) {
    const day = this.night - 1;
    if (day < 1) return false;         // there was no day before the first
    if (!this.weighed(s)) return true;
    const demons = w.demonsAt(`D${day}`);
    if (!demons.length) return !this.voted;
    // Either of two living Demons (Hatter stage 2, B Weg 1).
    const who = (s.votes || {})[day];
    const voted = !!who && demons.some(
      d => (who.has ? who.has(d) : who.includes(d)));
    return voted === !!this.voted;
  }, {
    // A day voted with eyes closed left no votes on the board: nothing to
    // check it against (10.10.2026). See info.py.
    weighed(s) {
      return !s.infos.some(info => info.type === "BlindVote"
                           && info.night === this.night - 1);
    },
  });

/** Whether a Minion nominated during the day just gone.
 *
 * A "yes" needs only one nominator who could have shown as a Minion —
 * the Storyteller chooses how anybody registers. A "no" is the harder
 * claim: every nominator has to have been able to show as something
 * else.
 */
export const TownCrierInfo = define("TownCrierInfo", "TownCrier",
  function (w, s) {
    const day = this.night - 1;
    if (day < 1) return false;
    const phase = `D${day}`;
    const raw = (s.nominations || {})[day];
    const who = !raw ? [] : (raw.has ? [...raw] : raw);
    if (this.nominated) return who.some(x => couldBeMinion(w, x, phase));
    return !who.some(x => mustBeMinion(w, x, phase));
  });

/** Whether a Minion really nominated, as against could have.
 *
 * `holds` allows for registration both ways — a Spy may be shown as a
 * Townsfolk, so "no Minion nominated" is a legal thing to say on a day
 * one did. Right for legality, wrong for truth, and a Vortox needs
 * truth: a reading made false by registration is already false.
 */
TownCrierInfo.prototype.isTrue = atItsTurn(function (w, s) {
  const day = this.night - 1;
  if (day < 1) return false;
  const phase = `D${day}`;
  const raw = (s.nominations || {})[day];
  const who = !raw ? [] : (raw.has ? [...raw] : raw);
  const really = who.some(x => TEAM[w.roleAt(x, phase)] === "minion");
  return this.nominated ? really : !really;
});

/** How many of the dead are evil.
 *
 * The Empath's question asked of the other half of the table. Counted by
 * how a seat *registers*, so a dead Recluse may be shown either way.
 */
export const OracleInfo = define("OracleInfo", "Oracle",
  function (w, s) {
    // Including whoever fell tonight. The Oracle reads at slot 59 and a
    // Demon kills at 24, so by the time it counts, tonight's victim is
    // dead — while `aliveSet` reports who was alive at the *start* of
    // the night, which is a different question.
    const phase = `N${this.night}`;
    const alive = s.aliveSet(phase);
    const dead = w.roles.map((_r, p) => p)
      .filter(p => !alive.has(p) || s.diedAt(p).includes(phase));
    return possibleEvilCounts(w, dead, phase, s).has(this.count);
  }, {
    /** Whether that many of the dead really are evil. */
    isTrue(w, s) {
      const phase = `N${this.night}`;
      const alive = s.aliveSet(phase);
      return this.count === w.roles.map((_r, p) => p)
        .filter(p => (!alive.has(p) || s.diedAt(p).includes(phase))
                     && w.evilAt(p, phase)).length;
    },
  });

/** Whether two players are the same side.
 *
 * Once per game, and strong: it splits the table in one reading. By
 * registration, so a Recluse may read either way.
 */
export const SeamstressInfo = define("SeamstressInfo", "Seamstress",
  function (w, s) {
    const phase = `N${this.night}`;
    // By the seat's side as it stands, like the Empath and the Chef.
    for (const first of evilOptions(w, s, this.a, phase))
      for (const second of evilOptions(w, s, this.b, phase))
        if ((first === second) === !!this.same) return true;
    return false;
  }, {
    /** Whether the two really are on the same side. */
    isTrue(w) {
      const phase = `N${this.night}`;
      return (w.evilAt(this.a, phase) === w.evilAt(this.b, phase))
        === !!this.same;
    },
  });

/** How many of the day's guesses were right.
 *
 * Guessed publicly during the day, answered that night, so the row sits
 * on the night the number arrived and carries the guesses with it.
 * Matched by registration, so guessing "Recluse" at a seat the
 * Storyteller was showing as a Minion can be wrong even though the seat
 * really is the Recluse.
 */
export const JugglerInfo = define("JugglerInfo", "Juggler",
  function (w) {
    const phase = `D${this.night - 1}`;
    let right = 0;
    // The page sends {player, role} and the tests hand over [seat, role].
    // Both are read here rather than normalised on the way in, so a row
    // loaded from an old save still means what it meant when it was
    // written.
    for (const guess of this.guesses || []) {
      const [who, role] = Array.isArray(guess)
        ? guess : [guess.player, guess.role];
      if (role && registersHere(w, Number(who), phase, role))
        right += 1;
    }
    return right === this.count;
  }, {
    /** Whether that many guesses named what the seat really was. */
    isTrue(w) {
      const phase = `D${this.night - 1}`;
      let right = 0;
      for (const guess of this.guesses || []) {
        const [who, role] = Array.isArray(guess)
          ? guess : [guess.player, guess.role];
        if (role && w.roleAt(Number(who), phase) === role) right += 1;
      }
      return right === this.count;
    },
  });

/** What a Savant can be told, when it is one of these. Anything else
 * stays words. See info.py. */
export const SAVANT_KINDS = ["evil", "good", "same", "different",
  "demon_among", "in_play", "not_in_play", "outsiders", "is"];
const SAVANT_NEEDS = {
  evil: ["seat"], good: ["seat"], same: ["a", "b"], different: ["a", "b"],
  is: ["seat", "role"], in_play: ["role"], not_in_play: ["role"],
  outsiders: ["count"], demon_among: ["seats"]};

/** One statement in a checkable shape, or null — the same tidying the
 * Python server does on the way in (app.py `_savant_says`). */
export function savantSays(said) {
  if (!said || typeof said !== "object" || !SAVANT_KINDS.includes(said.kind))
    return null;
  const out = {kind: said.kind};
  for (const key of ["seat", "a", "b", "count"])
    if (said[key] !== null && said[key] !== undefined && said[key] !== "")
      out[key] = Number(said[key]);
  if (said.role) out.role = String(said.role);
  if (said.seats !== null && said.seats !== undefined)
    out.seats = said.seats.map(Number);
  return SAVANT_NEEDS[out.kind].every(k => k in out) ? out : null;
}

/** Which answers could this statement have had? A set of booleans,
 * because registration can make one either. With `real`, what the seat
 * actually is — the Vortox's question. */
export function savantTruths(says, w, phase, real = false, s = null) {
  const n = w.roles.length;
  // With the state, a side that moves is read as it may have moved: a
  // Cult Leader's from its neighbours, a Philosopher's Goon. Not the faux
  // paw (Stelle 60, 19.10.2026). See info.py.
  const evil = seat => {
    // Open either way, real or read. See info.py.
    if (s && cultOnScript(s) && actsAsCultLeader(w, s, seat, phase))
      return [...cultSides(w, s, seat, phase)];
    if (s && sideOpen(w, s, seat, phase)) return [true, false];
    if (real) return [!!w.evilAt(seat, phase)];
    return evilRegistrationsHere(w, seat, phase);
  };
  const set = xs => new Set(xs);
  switch (says.kind) {
    case "evil": return set(evil(says.seat));
    case "good": return set(evil(says.seat).map(v => !v));
    case "same": case "different": {
      const wantSame = says.kind === "same", out = [];
      for (const a of evil(says.a)) for (const b of evil(says.b))
        out.push((a === b) === wantSame);
      return set(out);
    }
    case "is": {
      const actual = w.roleAt(says.seat, phase);
      const out = set([actual === says.role]);
      if (!real && registersHere(w, says.seat, phase, says.role)) out.add(true);
      return out;
    }
    case "in_play": case "not_in_play": {
      const held = [];
      for (let p = 0; p < n; p++) held.push(w.roleAt(p, phase));
      const out = set([held.includes(says.role)]);
      if (!real && held.some((_r, p) => registersHere(w, p, phase, says.role)))
        out.add(true);
      return says.kind === "in_play" ? out : set([...out].map(v => !v));
    }
    case "demon_among": {
      const seats = new Set(says.seats);
      const out = set([w.demonsAt(phase).some(d => seats.has(d))]);
      if (!real && [...seats].some(
            p => CHARACTERS[w.roleAt(p, phase)].registers.includes("demon")))
        out.add(true);
      return out;
    }
    case "outsiders": {
      const roles = [];
      for (let p = 0; p < n; p++) roles.push(w.roleAt(p, phase));
      const actual = roles.filter(r => TEAM[r] === "outsider").length;
      if (real) return set([actual === says.count]);
      const lo = roles.filter(r => TEAM[r] === "outsider" &&
        !CHARACTERS[r].registers.some(t => t !== "outsider")).length;
      const hi = actual + roles.filter((r, p) => TEAM[r] !== "outsider" &&
        registersOf(w, p, phase).includes("outsider")).length;
      const out = new Set();
      if (lo <= says.count && says.count <= hi) out.add(true);
      if (!(lo === hi && hi === says.count)) out.add(false);
      return out;
    }
  }
  throw new Error(`not a Savant statement: ${says.kind}`);
}

/** Two statements, one true and one false.
 *
 * Words alone are kept and shown and not weighed. When *both* are entered
 * as one of the shapes in SAVANT_KINDS the row is weighed: exactly one
 * was true; under a Vortox both were false. Read on the day of the visit.
 * See info.py for the whole reasoning.
 */
/** Both statements tidied once per row, since `weighed` and `holds` are
 * asked of it in every story. [first, second], each null if only words. */
function savantPair(row) {
  if (row._pair === undefined ||
      row._pairFrom !== row.first_says || row._pairFrom2 !== row.second_says) {
    Object.defineProperty(row, "_pair", {value: [savantSays(row.first_says),
      savantSays(row.second_says)], writable: true, configurable: true});
    Object.defineProperty(row, "_pairFrom", {value: row.first_says,
      writable: true, configurable: true});
    Object.defineProperty(row, "_pairFrom2", {value: row.second_says,
      writable: true, configurable: true});
  }
  return row._pair;
}

/** The boards a Savant may have asked about: the day as it ended and,
 *  when a Demon was made in daylight, the morning before it. Stelle 60
 *  (b), Weg 2 (19.10.2026). See info.py. */
function savantVisits(row, w) {
  const boards = [w];
  const changes = w.changes;
  if (!changes || !changes.length) return boards;
  const day = phaseIndex(`D${row.night}`);
  const kept = changes.filter(c => !(phaseIndex(c.phase) === day
                                     && TEAM[c.role] === "demon"));
  if (kept.length !== changes.length)
    boards.push(kept.length ? new Timeline(w.world, kept) : w.world);
  return boards;
}

export const SavantInfo = define("SavantInfo", "Savant",
  function (w, s) {
    const [one, two] = savantPair(this);
    if (!one || !two) return true;       // the words are kept, not weighed
    const phase = `D${this.night}`;
    for (const board of savantVisits(this, w)) {
      const a = savantTruths(one, board, phase, false, s);
      const b = savantTruths(two, board, phase, false, s);
      for (const x of a) for (const y of b) if (x !== y) return true;
    }
    return false;
  }, {
    weighed() {
      const [one, two] = savantPair(this);
      return !!one && !!two;
    },
    isTrue(w, s) {
      const [one, two] = savantPair(this);
      if (!one || !two) return false;
      const phase = `D${this.night}`;
      // True unless both could really have been false. See info.py.
      return savantVisits(this, w).every(board =>
        !(savantTruths(one, board, phase, true, s).has(false) &&
          savantTruths(two, board, phase, true, s).has(false)));
    },
  });

/** A yes-or-no question — the question kept, the answer not solved. */
export const ArtistInfo = define("ArtistInfo", "Artist", () => true,
                                 {weighed: () => false});

/** Two seats that know each other, one good and one evil.
 *
 * Set on the first night, so that is where it is read. One of the pair
 * is the Evil Twin itself and the other is good.
 */
export const EvilTwinPair = define("EvilTwinPair", "EvilTwin",
  function (w, s) {
    // On its first night as the Evil Twin: the first, or the night it
    // took the character at a tea party (M Weg 1). See info.py.
    const phase = `N${this.night}`;
    const first = w.roleAt(this.a, phase), second = w.roleAt(this.b, phase);
    // Or an Alchemist with its ability (group 3, I). See info.py.
    for (const [twin, other] of [[this.a, this.b], [this.b, this.a]]) {
      if (first !== "EvilTwin" && second !== "EvilTwin"
          && alchemyHolds(w, s, twin, "EvilTwin", phase)) {
        if (this.night > 1
            && alchemyHolds(w, s, twin, "EvilTwin", `N${this.night - 1}`))
          return false;
        // As the night began, or by its end. See info.py.
        const roles = (w.world || w).roles;
        const start = this.night > 1
          ? w.evilAt(twin, `B${this.night - 1}`) !== w.evilAt(other, `B${this.night - 1}`)
          : isEvil(roles[twin]) !== isEvil(roles[other]);
        return start || w.evilAt(twin, phase) !== w.evilAt(other, phase);
      }
    }
    if (first !== "EvilTwin" && second !== "EvilTwin") return false;
    const twin = first === "EvilTwin" ? this.a : this.b;
    // Or the night the Storyteller's Evil Twin made it (the jinx,
    // Pestdoktor Stufe 2, F Weg 1). See info.py.
    const made = (w.plagueMade ? w.plagueMade(twin) : [])
      .filter(([, role]) => role === "EvilTwin").map(([at]) => at);
    // The sides as the night began: the twin was chosen then. See info.py.
    const began = this.night > 1 ? `B${this.night - 1}` : phase;
    if (made.length)
      return made.some(at => at === phase || at === `D${this.night - 1}`)
        && w.evilAt(this.a, began) !== w.evilAt(this.b, began);
    if (this.night > 1) {
      if (w.roleAt(twin, `D${this.night - 1}`) === "EvilTwin") return false;
    }
    return isEvil(first) !== isEvil(second);
  });

// Four declared choices whose value is entirely in what follows from
// them. None has an answer to be wrong about — the deduction is drawn by
// the death and impairment rules — but recording the choice is the only
// way those rules can know where it landed.
const declaredChoice = (name, role) => define(name, role, () => true);

/** Who the Moonchild pointed at on learning it died.
 *
 * Only a good target dies, so a seat that died the next day reads good
 * and one that did not reads evil.
 */
export const MoonchildChoice = declaredChoice("MoonchildChoice", "Moonchild");

/** Which seat the Exorcist named.
 *
 * Naming the Demon stops it waking, so a quiet night is explained by it
 * — and that makes the named seat likelier to be the Demon.
 */
export const ExorcistChoice = declaredChoice("ExorcistChoice", "Exorcist");

/** The two the Innkeeper protected: both safe, one of them drunk. */
export const InnkeeperChoice = declaredChoice("InnkeeperChoice", "Innkeeper");

/** Who the Sailor chose: one of the two of them is drunk. */
export const SailorChoice = declaredChoice("SailorChoice", "Sailor");

/** Who the Ogre picked on its first night: it takes that side, unknowing. */
export const OgreChoice = declaredChoice("OgreChoice", "Ogre");

/** "The Cerenovus made me mad about being the X", said by the one it
 * chose. Says a Cerenovus is in play and alive that night; the character
 * has to be a good one. See info.py. */
export const CerenovusMadness = define("CerenovusMadness", "Cerenovus",
  function (w, s, rh, seat) {
    if (TEAM[this.role] !== "townsfolk" && TEAM[this.role] !== "outsider")
      return false;
    if (seat === null || seat === undefined ||
        s.aliveSet(`N${this.night}`).has(seat)) return true;
    // Or an Alchemist with its ability, alive then (04.11.2026).
    if (alchemistsWith(w, s, "Cerenovus", `N${this.night}`).length)
      return true;
    // Dead, and maddening people all the same: a Vigormortis's own Minion
    // keeps its ability.
    return killedByAVigormortis(w, s, seat, `N${this.night}`);
  });

/** A seat that became a character it was not dealt.
 *
 * Recorded rather than searched for, and that is the whole design: a
 * Pit-Hag acts on any night, on any seat, for no reason the table sees.
 * But when it *is* known it is known loudly, and from then on that seat
 * answers as something else.
 *
 * The character has to have been **not in play**, read off the true
 * assignment rather than the tokens — a Drunk holding the Fortune Teller
 * token does not stop a real one being made. The **side does not move**:
 * a Townsfolk turned into the Poisoner is a good Poisoner. And the new
 * character starts **that night**, which is why the first-night readings
 * read their own night rather than night one.
 */
export const PitHagChoice = define("PitHagChoice", "PitHag",
  function (w) {
    const phase = `N${this.night}`;
    // The change is in the story, even if a jump later that night
    // overwrote it. See info.py.
    const took = (w.changes || []).some(c => c.phase === phase &&
      c.seat === this.target && c.role === this.role);
    if (!took && w.roleAt(this.target, phase) !== this.role) return false;
    if (this.night > 1) {
      // As the night began, not the night before (seed 1877). See info.py.
      const earlier = `B${this.night - 1}`;
      for (let p = 0; p < w.roles.length; p++)
        if (p !== this.target && w.roleAt(p, earlier) === this.role)
          return false;
    }
    return true;
  });

/** Who the Snake Charmer pointed at, and whether anything happened.
 *
 * Recorded rather than guessed, because the outcome is visible: choose
 * the Demon while working and you swap characters *and* sides with it,
 * which the table finds out about at once. Choose anybody else and
 * nothing happens — which is worth a lot, since it says that seat was
 * not the Demon.
 */
export const SnakeCharmerChoice = define("SnakeCharmerChoice", "SnakeCharmer",
  function (w) {
    const phase = `N${this.night}`;
    if (this.swapped)
      // Checked *after* the swap, and from the day it took effect: the
      // seat pointed at is now holding the Snake Charmer's character.
      // Or at its turn, read at the row's place in the night: a Pit-Hag
      // later that night may have made it something else. See info.py.
      return w.roleAt(this.target, `D${this.night}`) === "SnakeCharmer"
        || w.roleAt(this.target, phase) === "SnakeCharmer";
    // Nothing happened, so either they were not the Demon or the Snake
    // Charmer was not working — and the second is somebody else's excuse.
    // Not the Demon when it chose, as the night began. See info.py.
    const acted = this.night > 1 ? `B${this.night - 1}` : phase;
    return !w.demonsAt(acted).includes(this.target);
  });

/** The night a Philosopher took somebody else's ability.
 *
 * It does not *become* that character — it keeps its own, and the chosen
 * one may be sitting elsewhere at the same time. So this is an overlay:
 * from this night on, that seat also acts as the chosen character.
 *
 * Choosing is the whole of it; there is no answer to be wrong about.
 * What it gained is checked wherever those readings are.
 */
export const PhilosopherChoice = define("PhilosopherChoice", "Philosopher",
  function () { return !isEvil(this.role); });

/** Killed by the Demon, it learns two players, one of them the killer.
 *
 * No misregistration here, unlike almost every other reading: it is
 * shown *the Demon that killed it*, so a Recluse being shown as the
 * Demon cannot fill the pair.
 */
export const SageInfo = define("SageInfo", "Sage",
  function (w) {
    // Of two living Demons the one that killed — which one, the death
    // account settles (theKillerOfTwoWasNamed). See info.py.
    return w.demonsAt(`N${this.night}`).some(
      d => d === this.a || d === this.b);
  });

/** Who the Klutz pointed at on dying.
 *
 * Good loses on the spot if that player is evil, so a board where the
 * game carried on says they were not — while it was working. Same shape
 * as the Saint being executed while poisoned.
 */
// The experimental four, named as the ledger names them.
//
// None of these existed here at all. Three of them shipped, and the
// moment anybody entered one and pressed Solve the whole solve died with
// "Unknown kind of reading" — the Python side had them, the JavaScript
// side did not, and the hosted page runs the JavaScript.
/** Three players, exactly one evil **by registration**. */
export const Noble = define("Noble", "Noble",
  function (w, s) {
    const phase = `N${this.night}`;
    const opts = [this.a, this.b, this.c].map(
      p => evilOptions(w, s, p, phase));
    for (const x of opts[0]) for (const y of opts[1]) for (const z of opts[2])
      if (Number(x) + Number(y) + Number(z) === 1) return true;
    return false;
  }, {
    /** Whether exactly one of the three really is evil. Read strictly
     * until 07.10.2026, the one character that was ("Adlige auch"). */
    isTrue(w) {
      const phase = `N${this.night}`;
      return [this.a, this.b, this.c]
        .filter(p => w.evilAt(p, phase)).length === 1;
    },
  });

export const Acrobat = define("Acrobat", "Acrobat",
  function (w) { return true; });          // the walk judges the death

// Kept, not weighed — and said so, as Python always has. Without it a
// Vortox reached the row: `holds` answers yes to everything, a yes is a
// true reading, and every world with a working Vortox beside a
// Balloonist was thrown out here and kept there (found by the first
// mixed board in the corpus, 07.10.2026).
export const Balloonist = define("Balloonist", "Balloonist",
  function (w) { return true; },           // the chain is judged as a whole
  {weighed: () => false});

export const Alsaahir = define("Alsaahir", "Alsaahir",
  function (w, s) {
    const phase = `D${this.night}`;
    const demons = new Set(), minions = new Set();
    for (let p = 0; p < w.roles.length; p++) {
      const team = TEAM[w.roleAt(p, phase)];
      if (team === "demon") demons.add(p);
      else if (team === "minion") minions.add(p);
    }
    const same = (a, b) => a.size === b.length
      && b.every(x => a.has(x));
    const exact = same(demons, this.demons || [])
               && same(minions, this.minions || []);
    if (this.won)
      return worksAs(w, s, this.player, "Alsaahir", phase) && exact;
    if (!hasIt(w, s, this.player, "Alsaahir", phase)) return true;
    return !exact;
  },
  {
    // A game that ended is not a story anybody can tell (14.10.2026).
    hard() { return !!this.won; },
  });

// Experimental, one at a time (from 05.10.2026). Each is the mirror of
// the class of the same name in info.py, where the reasons are.

/** One player, who is good — by registration, so a Spy may be the one. */
export const StewardInfo = define("StewardInfo", "Steward",
  function (w, s) {
    const phase = `N${this.night}`;
    return evilOptions(w, s, this.target, phase).includes(false);
  }, {
    isTrue(w) { return !w.evilAt(this.target, `N${this.night}`); },
    leanedOn(w, s, seat) {
      return w.evilAt(this.target, `N${this.night}`)
          && this.holds(w, s, null, seat) ? [this.target] : [];
    },
  });

/** Two players, neither of whom is the Demon — that night. */
export const KnightInfo = define("KnightInfo", "Knight",
  function (w) {
    const phase = `N${this.night}`;
    if (this.a === this.b) return false;         // "2 players"
    return [this.a, this.b].every(
      x => TEAM[w.roleAt(x, phase)] !== "demon")
      && ![this.a, this.b].includes(babysitterAt(w, phase));
  });

/** Every other seat as [steps, way, seat]: the shorter way round, and
 * which way that is — 1 clockwise, -1 anticlockwise, 0 exactly opposite. */
function roundTheCircle(n, seat) {
  const out = [];
  for (let gap = 1; gap < n; gap++) {
    const back = n - gap;
    out.push([Math.min(gap, back), gap < back ? 1 : (gap > back ? -1 : 0),
              (seat + gap) % n]);
  }
  return out;
}

/** Which way round its closest evil player sits. By registration, and a
 * tie allows either answer. */
export const ShugenjaInfo = define("ShugenjaInfo", "Shugenja",
  function (w, s, rh, seat) {
    const who = (seat === null || seat === undefined) ? this.player : seat;
    const said = this.clockwise ? 1 : -1;
    const can = this.nearest(w, who, false, s)[said];
    const must = this.nearest(w, who, true, s)[-said];
    if (can === null) return must === null;
    return must === null || can <= must;
  }, {
    /** The nearest seat each way that can — or must — read evil. */
    nearest(w, who, must, s = null) {
      const phase = `N${this.night}`;
      const best = {"1": null, "-1": null};
      for (const [steps, way, other] of roundTheCircle(w.roles.length, who)) {
        const reads = evilOptions(w, s, other, phase);
        const only = reads.length === 1 && reads[0] === true;
        if (must ? !only : !reads.includes(true)) continue;
        for (const side of (way === 0 ? [1, -1] : [way]))
          if (best[side] === null || steps < best[side]) best[side] = steps;
      }
      return best;
    },
    /** Strictly closer that way, by what the seats really are. A tie is
     * arbitrary rather than true, so a Vortox allows either answer. */
    isTrue(w, s, seat) {
      const who = (seat === null || seat === undefined) ? this.player : seat;
      const phase = `N${this.night}`;
      const said = this.clockwise ? 1 : -1;
      let mine = null, other = null;
      for (const [steps, way, there] of roundTheCircle(w.roles.length, who)) {
        if (!w.evilAt(there, phase)) continue;
        if (way === said) mine = mine === null ? steps : Math.min(mine, steps);
        else other = other === null ? steps : Math.min(other, steps);
      }
      return mine !== null && (other === null || mine < other);
    },
  });

/** A character that is alive — or, with no character, that the King
 * learned nothing tonight. */
export const KingInfo = define("KingInfo", "King",
  function (w, s) {
    const met = theDeadOutnumberOrEqual(w, s, this.night);
    if (!this.role) return !met;
    if (!met) return false;
    const phase = `N${this.night}`;
    for (const p of reallyLiving(w, s, this.night))
      if (registersHere(w, p, phase, this.role)) return true;
    return false;
  }, {
    isInformation() { return !!this.role; },
    isTrue(w, s) {
      if (!this.role) return false;
      const phase = `N${this.night}`;
      for (const p of reallyLiving(w, s, this.night))
        if (w.roleAt(p, phase) === this.role) return true;
      return false;
    },
  });

/** Who the Nightwatchman pointed at, said by the Nightwatchman. Kept,
 * and it dates the choice; it proves nothing about the player chosen. */
export const NightwatchmanChoice =
  define("NightwatchmanChoice", "Nightwatchman", () => true);

/** "I was woken and shown that X is the Nightwatchman", said by the
 * player it chose. Never attributed to a claim; a droisoned one wakes
 * nobody, so a row that held needed it working. */
export const NightwatchmanSeen = define("NightwatchmanSeen", "Nightwatchman",
  function (w, s, rh, seat) {
    if (seat === null || seat === undefined || this.shown !== seat)
      return false;
    const phase = `N${this.night}`;
    return s.aliveSet(phase).has(seat) && !s.diedAt(seat).includes(phase);
  }, {
    witnessed: true,
    // Whoever chose them that night, when its row is written down (seed
    // 2126). See info.py.
    sourceSeat(state) {
      const by = state.infos.find(i => i.type === "NightwatchmanChoice"
        && i.night === this.night && i.target === this.player);
      return by ? by.player : null;
    },
    leanedOn(w, s, seat) {
      return (seat === null || seat === undefined) ? [] : [seat];
    },
  });

/** A seat was handed a character it was not dealt, and says so. */
export const Became = define("Became", null,
  function (w) {
    const after = `D${this.night}`;
    return w.roleAt(this.player, after) === this.role
        && w.roles[this.player] !== this.role;
  });

export const KlutzChoice = define("KlutzChoice", "Klutz",
  function (w) {
    return !w.evilAt(this.target, `N${this.night}`);
  });

/** How many seats could have been impaired on this night.
 *
 * A range rather than a number, because the solver never decides where a
 * Poisoner went unless something forces it. What it does know is the
 * shape: whoever is *always* impaired — anybody holding somebody else's
 * token, or a whole table a Minstrel has silenced — plus at most one seat
 * per source that has to land somewhere.
 *
 * Every count between the two is reachable, since a source that can hit
 * a fresh seat can also hit one already taken.
 */
export function possibleImpairmentCounts(world, state, night) {
  const always = new Set();
  const movable = [];
  // Only the living have an ability to go wrong. See info.py.
  const living = state.aliveSet(`N${night}`);
  // Certain or choosing is decided on the whole reach; only then are the
  // living counted. See info.py.
  const tonight = sourcesOn(world, state, night);
  for (const source of tonight) {
    // Its own choice, so not another character's doing (10.10.2026).
    if (source.name === ORGAN_GRINDER_BY_CHOICE) continue;
    // A Pixie refused its ability: nobody's ability went wrong.
    if (source.name === "Pixie, not granted") continue;
    // Free *and* reaching everybody it touches — a Drunk holding
    // somebody else's token, a Minstrel silencing the table. A free
    // source that still has to *pick* is a different thing: a
    // Vigormortis poisons one of the two Townsfolk beside a dead Minion
    // and the Storyteller chooses which. Counting its whole reach as
    // certainly impaired said two where the answer was one.
    // A Preacher, a Xaan, a Courtier — any source with a seat behind it —
    // rests while that seat is off itself (Stelle 65); see info.py.
    if (source.freeForEveryone() && source.capacity >= source.seats.size
        && (source.actor === null || source.actor === undefined)
        && !itsDemonMayBeOff(source, tonight)) {
      for (const seat of source.seats) if (living.has(seat)) always.add(seat);
    } else movable.push(source);
  }
  // The Drunk's jinx with the Mathematician reaches a Hermit that thinks
  // it is a Townsfolk, where the Drunk is on the script (Patrick,
  // 12.11.2026). See info.py.
  if (state.script.keys.includes("Drunk")) {
    const phase = `N${night}`;
    for (const p of living)
      if (world.roleAt(p, phase) === "Hermit"
          && TEAM[world.believes[p]] === "townsfolk") always.add(p);
  }
  let most = always.size;
  for (const source of movable) {
    let fresh = 0;
    for (const seat of source.seats)
      if (!always.has(seat) && living.has(seat)) fresh += 1;
    most += Math.min(source.capacity, fresh);
  }
  return [always.size, Math.min(most, state.nPlayers)];
}

/** How many abilities went wrong tonight.
 *
 * A reading about the solver's own workings rather than about the table,
 * and the only one of its kind.
 *
 * Two approximations, both the permissive kind — they rule out numbers
 * that cannot happen and never rule out a world that could. It checks
 * the count is *reachable* rather than forcing the plan to produce it;
 * and it uses the night's own span, where "since dawn" straddles the day
 * before and tonight.
 */
/** Can something on this script droison that the solver has not built?
 * Asked of every Mathematician reading in every story; the answer
 * belongs to the script, so it is kept there. */
const UNBUILT = new WeakMap();
function scriptHasUnbuiltImpairer(script) {
  let got = UNBUILT.get(script);
  if (got === undefined) UNBUILT.set(script, got = script.keys.some(
    k => CHARACTERS[k].impairs && !CHARACTERS[k].modelled));
  return got;
}

export const MathematicianInfo = define("MathematicianInfo", "Mathematician",
  function (w, s) {
    // It can only count what the solver knows how to break. A script
    // with characters still to be built may have ways to go wrong that
    // nothing here has heard of, and ruling out a number on that basis
    // would throw away worlds that really happened.
    if (scriptHasUnbuiltImpairer(s.script)) return true;
    const [low, high] = possibleImpairmentCounts(w, s, this.night);
    return low <= this.count && this.count <= high;
  }, {
    // Silent on a script it cannot account for, and silence has to
    // survive a Vortox.
    weighed(state) { return !scriptHasUnbuiltImpairer(state.script); },
    // For the Vortox: true only where nothing else could have been the
    // count (Stelle 63, 20.10.2026). See info.py.
    isTrue(w, s) {
      if (scriptHasUnbuiltImpairer(s.script)) return false;
      const [low, high] = possibleImpairmentCounts(w, s, this.night);
      return low === high && high === this.count;
    },
  });

/** How many steps from the Demon to its nearest Minion.
 *
 * Around the circle, the shorter way, and the nearest Minion when there
 * is more than one — so a Minion sitting beside the Demon is 1.
 *
 * First night only, which is why the dead never come into it. Read off
 * the true Demon and the true Minions rather than off how anybody
 * registers: it is the Storyteller counting seats, not a character
 * reading anybody.
 */
export const ClockmakerInfo = define("ClockmakerInfo", "Clockmaker",
  function (w) {
    const phase = `N${this.night}`;
    let demon = w.demonAt(phase);
    // The Summoner registers as the Demon to the Clockmaker (their jinx)
    // while there is none yet; with no other Minion it learns 0 (F,
    // 21.10.2026). See info.py.
    let summoner = null;
    if ((demon === null || demon === undefined)
        && w.roles.includes("Summoner")) {
      summoner = demon = w.findAt("Summoner", phase);
      // An Engineer took its character first: whatever the Storyteller
      // says (26.10.2026). See info.py.
      if (demon === null || demon === undefined) return true;
    }
    // An Alchemist with the Summoner's ability registers as neither: no
    // Demon, always 0 (06.11.2026). See info.py.
    if ((demon === null || demon === undefined)
        && alchemistSummoner(w) !== null) return this.count === 0;
    if (demon === null || demon === undefined) return false;
    const n = w.roles.length;
    let nearest = null;
    for (let m = 0; m < n; m++) {
      // Not itself: a Minion babysitting Lil' Monsta counts to its
      // nearest other Minion (21.10.2026).
      if (m === demon || w.teamAt(m, phase) !== "minion") continue;
      const steps = Math.min((m - demon + n) % n, (demon - m + n) % n);
      if (nearest === null || steps < nearest) nearest = steps;
    }
    if (summoner !== null && nearest === null) return this.count === 0;
    return nearest !== null && nearest === this.count;
  });

/** One good character and one evil one, and the target is one of them.
 *
 * Two constraints rather than one, which is what makes it strong: the
 * pair has to be one of each side, *and* the seat asked about has to be
 * one of the two. The Storyteller picks which is true and never says, so
 * this holds whichever way round it was.
 */
export const DreamerInfo = define("DreamerInfo", "Dreamer",
  function (w) {
    // One of each side, or the reading is not a Dreamer's at all.
    if (isEvil(this.good_role) || !isEvil(this.evil_role)) return false;
    const phase = `N${this.night}`;
    return registersHere(w, this.target, phase, this.good_role) ||
           registersHere(w, this.target, phase, this.evil_role);
  });

/** Whether a Dreamer's reading was *true*, as against merely legal.
 *
 * A Vortox falsifies what an ability yields, and misregistration is the
 * mechanic that lets a Storyteller give false information legally — a
 * Spy shown as the Slayer is still a Spy, so that reading is already
 * false and a Vortox may produce it. `holds` answers "could this have
 * been said"; this answers "was it so".
 */
DreamerInfo.prototype.isTrue = atItsTurn(function (w) {
  const actual = w.roleAt(this.target, `N${this.night}`);
  return isReallyRole(actual, this.good_role) ||
         isReallyRole(actual, this.evil_role);
});

// --- Bad Moon Rising ---------------------------------------------------

/** Shown a good player and the character they hold.
 *
 * That seat is the grandchild from then on — a token the Storyteller puts
 * down, not a character anybody holds. Whether the reading was true or
 * invented, the token goes on the seat she was shown.
 */
export const GrandmotherInfo = define("GrandmotherInfo", "Grandmother",
  function (w) {
    // Read on the night she was shown it: the first, or the night she
    // came back from the dead and was shown a new one.
    const phase = `N${this.night}`;
    const shown = w.roleAt(this.target, phase);
    if (!registersHere(w, this.target, phase, this.role)) return false;
    // She is shown a *good* player, and the Spy can be one of those — a
    // Minion with its ability too (Pestdoktor Stufe 2, H).
    return !w.evilAt(this.target, phase) || shown === "Spy"
      || plagueSpy(w, this.target, phase);
  }, {
    /** Whether that seat really is that character, and good. */
    isTrue(w) {
      const phase = `N${this.night}`;
      return w.roleAt(this.target, phase) === this.role
        && !w.evilAt(this.target, phase);
    },
  });

/** Named a player and guessed their character. Wrong means they die.
 *
 * Which way this cuts depends on whether they are still standing, so the
 * row reads the deaths rather than carrying the answer. A Gambler who
 * died guessed wrong; one who lived guessed right — or was impaired,
 * which the plan can pay for.
 */
export const GamblerGuess = define("GamblerGuess", "Gambler",
  function (w, s, _rh, seat = null) {
    const who = seat === null ? this.player : seat;
    // What the seat held when the guess was made: the Gambler is tenth in
    // the night, ahead of everything that moves a character (07.10.2026).
    // At its turn of the night: after an Engineer at eight (Stelle 94).
    // See info.py.
    const phase = `N${this.night}`;
    const right = readingAt(phase, slotOf("Gambler", 1) || 0,
                            slotOf("Gambler", this.night) || 0,
                            () => registersHere(w, this.target, phase,
                                                this.role));
    // Dead by morning is not the same as guessed wrong: it guesses before
    // the Demon acts, so one that guessed right can be killed all the
    // same. What killed it is the night's business — the guess is only
    // offered as a cause when it was wrong. See info.py.
    if (s.diedAt(who).includes(`N${this.night}`)) return true;
    if (right) return true;
    // Wrong and still standing: impaired, or kept alive by a shield nobody
    // had to aim, or an aimed one the record says landed here. See info.py.
    const aimedHere = by => s.infos.some(info =>
      info.sourceRole === by && info.night === this.night &&
      [info.target, info.a, info.b].includes(who));
    // A Tea Lady who fell later the same night was still standing when the
    // guess was made, so her shield counts here though it is marked aimed.
    return shieldsOn(w, s, this.night, who, OTHER)
      .some(sh => !sh.chosen || aimedHere(sh.by) || sh.by === "Tea Lady");
  });

/** Named a character, not a player. Once per game.
 *
 * Naming a character nobody holds still spends the ability and does
 * nothing at all, which is why this row constrains nothing by itself —
 * its whole effect is the drunkenness it licenses.
 */
export const CourtierChoice = define("CourtierChoice", "Courtier",
  function () { return true; });

// --- things the table watched -----------------------------------------

/** Somebody nominated the seat claiming Virgin. `night` is the day.
 *
 * Both outcomes carry information. A trigger is a death everyone saw: the
 * Virgin is real, sober and healthy, and the nominator registered as a
 * Townsfolk. A quiet nomination only bites in worlds where that seat
 * really is the Virgin — and then the nominator was no Townsfolk, or the
 * Virgin was poisoned.
 */
export const VirginNomination = define("VirginNomination", "Virgin",
  function (w, s) {
    const phase = `D${this.night}`;
    // A Minion with the Spy's ability may show as a Townsfolk too
    // (Pestdoktor Stufe 2, H).
    const spy = plagueSpy(w, this.nominator, phase);
    if (this.triggered)
      return worksAs(w, s, this.player, "Virgin", phase) &&
             (spy || registersTownsfolk(w.roleAt(this.nominator, phase)));
    return spy || !registersTownsfolk(w.roleAt(this.nominator, phase));
  },
  {
    hard() { return this.triggered; },
    sourceSeat() { return this.player; },
  });

/** `night` is the day on which the shot was fired. */
export const SlayerShot = define("SlayerShot", "Slayer",
  function (w, s) {
    const phase = `D${this.night}`;
    const t = w.roleAt(this.target, phase);
    const hidden = s ? s._hidden : null;
    const host = hidden ? hidden[1] : null;
    if (this.died) {
      // Their jinx: the Slayer's shot at the Lleech's host kills the host
      // (11.10.2026).
      const hitHost = host !== null && host >= 0 && this.target === host
        && w.findAt("Lleech", phase) !== null;
      return worksAs(w, s, this.player, "Slayer", phase) &&
             (DEMONS.has(t) || babysitterAt(w, phase) === this.target
              || t === "Recluse" || hitHost);
    }
    // A shot that did nothing is only evidence if a real Slayer fired it,
    // and that is the usual claim gate's business. A Lleech whose host
    // lives cannot die of it.
    if (t === "Lleech") return true;
    return !DEMONS.has(t) && babysitterAt(w, phase) !== this.target;
  },
  {
    // A shot that killed somebody is not a story anyone can tell — a body
    // hit the floor. Nothing but a real, sober, healthy Slayer hitting
    // the Demon can do that, so it binds in every world.
    hard() { return this.died; },
    // A shot happens in the open, so the shooter is never in doubt and
    // there is nothing to relay.
    sourceSeat() { return this.player; },
  });

/** Two living players, and how many of them woke tonight.
 *
 * For their *own* ability. A Demon woken because the Exorcist chose it
 * was woken to be told something, not to do anything, and does not count
 * — which is why the answer can be a range rather than a number.
 */
//
// A drunk or poisoned Wraith is not woken (table ruling, 08.10.2026), so
// a count may need it sober or need it stopped — or the Chambermaid off.
// See `instead` in info.py.
function chambermaidCounts(row, w, s) {
  const seats = [row.a, row.b];
  const wraiths = wokenWraiths(w, s, seats, row.night);
  const awake = possibleCounts(w, s, seats, row.night);
  const asleep = wraiths.size
    ? possibleCounts(w, s, seats, row.night, wraiths) : awake;
  return {awake, asleep, wraiths};
}

export const ChambermaidInfo = define("ChambermaidInfo", "Chambermaid",
  function (w, s) {
    const {awake, asleep} = chambermaidCounts(this, w, s);
    return awake.has(this.count) || asleep.has(this.count);
  }, {
    // Whether the number *has* to be right. Inside a range of two it may
    // still be the wrong one, which is what a Vortox needs (07.10.2026);
    // a Wraith that may have been stopped leaves it open too.
    isTrue(w, s) {
      const {awake, asleep} = chambermaidCounts(this, w, s);
      const could = new Set([...awake, ...asleep]);
      return could.size === 1 && could.has(this.count);
    },
    // What else could explain the number than the Chambermaid failing:
    // [impaired, working], or null. See `instead` in info.py.
    instead(w, s) {
      const {awake, asleep, wraiths} = chambermaidCounts(this, w, s);
      if (awake.has(this.count) && !asleep.has(this.count))
        return [[], [...wraiths]];
      if (asleep.has(this.count) && !awake.has(this.count))
        return [[...wraiths], []];
      return null;
    },
  });


// A Vortox falsifies information, not choices. Nobody told a Philosopher
// what it took, a Courtier which character to name, a Klutz where to
// point or a Gambler what to guess — so there is nothing about these
// rows for a Vortox to make false.
//
// The consequences still land: a Philosopher that took the Town Crier
// gets that ability and *that* reading is inverted, a Gambler that
// guesses wrong still dies, a Snake Charmer that chose the Vortox still
// swaps character and alignment with it.
PhilosopherChoice.isAChoice = true;
SnakeCharmerChoice.isAChoice = true;
PitHagChoice.isAChoice = true;
Became.isAChoice = true;
Acrobat.isAChoice = true;
Alsaahir.isAChoice = true;
// What the town watched, not information (Stelle 59, 14.10.2026).
SlayerShot.isAChoice = true;
VirginNomination.isAChoice = true;
SlayerShot.prototype.inTheOpen = true;
VirginNomination.prototype.inTheOpen = true;
CourtierChoice.isAChoice = true;
KlutzChoice.isAChoice = true;
GamblerGuess.isAChoice = true;
MoonchildChoice.isAChoice = true;
ExorcistChoice.isAChoice = true;
InnkeeperChoice.isAChoice = true;
SailorChoice.isAChoice = true;
OgreChoice.isAChoice = true;
CerenovusMadness.isAChoice = true;
NightwatchmanChoice.isAChoice = true;

// --------------------------------------------------------------------
// The second five experimental characters (07.10.2026). See info.py.
// --------------------------------------------------------------------

/** Did the game carry on past the end of this day? */
export function wentOnAfter(state, day) {
  if (state.daysDone.has(day)) return true;
  return phaseIndex(state.finalPhase()) > phaseIndex(`D${day}`);
}

/** Every seat that could be the Banshee the table was told died. */
function bansheesThatFell(row, w, s) {
  const phase = `N${row.night}`;
  const began = row.night > 1 ? `B${row.night - 1}` : phase;
  const took = s.philosophies() || {};
  const out = [];
  for (let seat = 0; seat < w.roles.length; seat++) {
    if (!s.diedAt(seat).includes(phase)) continue;
    const held = [w.roleAt(seat, began), w.roleAt(seat, phase)];
    const gained = took[seat];
    if (held.includes("Banshee") || (
        gained && gained[0] === "Banshee" && held.includes("Philosopher")
        && phaseIndex(phase) >= phaseIndex(gained[1]))) out.push(seat);
    // Or a Demon the Boffin gave it (26.10.2026).
    else if (hasBoffinAbility(w, s, seat, "Banshee", began)) out.push(seat);
  }
  return out;
}

/** The Storyteller told the table that the Banshee died tonight — not
 * which seat. A fact, and only said for one whose ability worked. */
export const BansheeAnnounced = define("BansheeAnnounced", "Banshee",
  function (w, s) { return bansheesThatFell(this, w, s).length > 0; },
  {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },        // nobody's claim: the world's
    leanedOn(w, s) { return bansheesThatFell(this, w, s).slice(0, 1); },
  });

/** Nominated, a player said "I am the Goblin". `night` is the day.
 * Judged by what the day did: executed, dead of it and the game went on
 * means no working Goblin said it. */
export const GoblinClaim = define("GoblinClaim", "Goblin",
  function (w, s) { return this.mustHaveFailed(w, s).length === 0; },
  {
    event: true,
    sourceSeat() { return this.player; },
    mustHaveFailed(w, s) {
      const day = this.night;
      // Or a Minion the Plague Doctor's death gave it (E Weg 1).
      if (w.roleAt(this.player, `D${day}`) !== "Goblin"
          && !hasPlagueAbility(w, s, this.player, "Goblin", `D${day}`))
        return [];
      // Executed is enough, dead or not (table ruling, 08.10.2026).
      if (s.executedOn(day) !== this.player) return [];
      if (!wentOnAfter(s, day)) return [];
      return [this.player];
    },
  });
GoblinClaim.isAChoice = true;

// The fourth four (10.10.2026). See the same rows in info.py.

/** Is or was a Spy — or a Widow — in play by the end of this day? Either
 * poisons the Damsel (their jinxes; the Widow's 10.10.2026). */
function spyEver(w, day) {
  // As dealt too (24.12.2026). See info.py.
  if (w.findAt("Spy", "N0") !== null || w.findAt("Widow", "N0") !== null)
    return true;
  for (let k = 1; k <= day; k++)
    for (const phase of [`N${k}`, `D${k}`])
      if (w.findAt("Spy", phase) !== null
          || w.findAt("Widow", phase) !== null) return true;
  return false;
}

/** A player publicly guessed who the Damsel is. `night` is the day. The
 * Minions' first guess, landing on a living working Damsel, ends the
 * game; the game going on says she was not working. */
export const DamselGuess = define("DamselGuess", "Damsel",
  function (w, s) { return this.mustHaveFailed(w, s).length === 0; },
  {
    event: true,
    sourceSeat() { return this.player; },
    theMinionsFirst(w, s) {
      const mine = s.infos.indexOf(this);
      return !s.infos.some((info, idx) =>
        info !== this && info.type === "DamselGuess"
        && (info.night < this.night || (info.night === this.night && idx < mine))
        && w.teamAt(info.player, `D${info.night}`) === "minion");
    },
    mustHaveFailed(w, s) {
      const day = this.night, phase = `D${day}`;
      if (w.teamAt(this.player, phase) !== "minion") return [];
      // Or a Philosopher that took her (group 6, O, 14.10.2026).
      if (!hasIt(w, s, this.target, "Damsel", phase)
          || !s.aliveSet(phase).has(this.target)) return [];
      if (!this.theMinionsFirst(w, s)) return [];
      if (spyEver(w, day)) return [];   // poisoned all game: nothing
      if (!wentOnAfter(s, day)) return [];
      return [this.target];
    },
  });
DamselGuess.isAChoice = true;

/** The table was told the Fearmonger chose a new player — not whom. A
 * fact: a Fearmonger with its ability chose that night, drunk or not. */
export const FearmongerChose = define("FearmongerChose", "Fearmonger",
  function (w, s) {
    const phase = `N${this.night}`;
    const seat = w.findAt("Fearmonger", phase);
    if (seat !== null && minionStillActs(w, s, seat, phase)) return true;
    // Or a Minion the Plague Doctor's death gave it (E Weg 1).
    return plagueHolders(w, s, "Fearmonger", phase)
      .some(who => minionStillActs(w, s, who, phase));
  }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
  });

/** The table was told who the Vizier is, on its first day, and only if
 * it had its ability then. `night` is the day. */
export const VizierAnnounced = define("VizierAnnounced", "Vizier",
  function (w, s) {
    const day = this.night;
    // Or an Alchemist with its ability (group 3, G). See info.py.
    const vizier = phase => w.roleAt(this.player, phase) === "Vizier"
      || alchemyHolds(w, s, this.player, "Vizier", phase);
    if (!vizier(`D${day}`)) return false;
    if (!s.aliveSet(`D${day}`).has(this.player)) return false;
    return day === 1 || !vizier(`D${day - 1}`);
  }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
    leanedOn() { return [this.player]; },
  });

/** The table voted with its eyes closed today: an Organ Grinder alive and
 * working. `night` is the day. */
function grinderToday(row, w, s) {
  const phase = `D${row.night}`;
  const seat = w.findAt("OrganGrinder", phase);
  return seat !== null && s.aliveSet(phase).has(seat) ? seat : null;
}
/** The living Alchemists with the Organ Grinder's ability that day
 * (group 4). See info.py `BlindVote._alchemists`. */
function grindingAlchemists(row, w, s) {
  const phase = `D${row.night}`;
  if (!w.plagueAt) return [];
  const alive = s.aliveSet(phase);
  const out = [];
  for (let p = 0; p < w.roles.length; p++)
    if (alive.has(p) && alchemyHolds(w, s, p, "OrganGrinder", phase))
      out.push(p);
  return out;
}
export const BlindVote = define("BlindVote", "OrganGrinder",
  function (w, s) {
    return grinderToday(this, w, s) !== null
      || grindingAlchemists(this, w, s).length > 0;
  }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
    leanedOn(w, s) {
      if (grindingAlchemists(this, w, s).length) return [];
      const got = grinderToday(this, w, s);
      return got === null ? [] : [got];
    },
  });

// The fifth five (10.10.2026). See the same rows in info.py.

const couldRegisterAsDemon = role =>
  TEAM[role] === "demon" || (CHARACTERS[role].registers || []).includes("demon");

/** Something that may have kept this seat alive through a daylight kill:
 * a Sailor, a Fool, a Vizier, a Tea Lady's neighbour. See info.py. */
function cannotDieByDay(w, s, seat, phase) {
  const role = w.roleAt(seat, phase);
  if (["Sailor", "Fool", "Vizier"].includes(role)
      || alchemyHolds(w, s, seat, "Vizier", phase)) return true;
  // Or a Philosopher with one of those, or with the Tea Lady (13.10.2026).
  if (["Sailor", "Fool"].some(taken => tookIt(w, s, seat, taken, phase)))
    return true;
  return w.findAt("TeaLady", phase) !== null
    || takenByAPhilosopher(s, "TeaLady");
}

function kingsFallen(row, w, s) {
  const phase = `N${row.night}`;
  return w.roles.map((_, seat) => seat).filter(seat =>
    s.diedAt(seat).includes(phase) && hasIt(w, s, seat, "King", phase));
}

/** Shown the Demon's player, on the night the Demon killed the King. */
export const ChoirboyInfo = define("ChoirboyInfo", "Choirboy",
  function (w, s) {
    const phase = `N${this.night}`;
    if (!kingsFallen(this, w, s).length) return false;
    if (w.demonsAt(phase).includes(this.target)) return true;
    return w.roleAt(this.target, phase) === "Recluse";
  }, {
    isTrue(w, s) {
      return kingsFallen(this, w, s).length > 0
        && w.demonsAt(`N${this.night}`).includes(this.target);
    },
    leanedOn(w) {
      const phase = `N${this.night}`;
      return !w.demonsAt(phase).includes(this.target)
        && w.roleAt(this.target, phase) === "Recluse" ? [this.target] : [];
    },
  });

/** Whom the player claiming Princess nominated; a fact. What it does is
 * the death machinery's (aPrincessStopsTheDemon). */
export const PrincessNominated = define("PrincessNominated", "Princess",
  function () { return true; }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return this.player; },
  });
PrincessNominated.isAChoice = true;

/** The Golem nominated, and whether the nominee died. */
export const GolemNomination = define("GolemNomination", "Golem",
  function (w, s) {
    const phase = `D${this.night}`;
    const target = w.roleAt(this.target, phase);
    const mine = s.infos.indexOf(this);
    const earlier = s.infos.some((info, idx) => idx < mine
      && info.type === "GolemNomination" && info.player === this.player
      && info.night <= this.night);
    if (this.died)
      return worksAs(w, s, this.player, "Golem", phase)
        && TEAM[target] !== "demon" && babysitterAt(w, phase) !== this.target
        && !earlier;
    if (earlier) return true;          // spent already: nothing happens
    // Dropped dead as it nominated: no ability left (14.10.2026).
    if (s.diedAt(this.player).includes(phase)) return true;
    return couldRegisterAsDemon(target)
      || babysitterAt(w, phase) === this.target
      || cannotDieByDay(w, s, this.target, phase);
  }, {
    hard() { return !!this.died; },
    sourceSeat() { return this.player; },
    leanedOn() { return this.died ? [this.player] : []; },
  });

/** A declared Psychopath chose somebody to die, in the open. */
export const PsychopathKill = define("PsychopathKill", "Psychopath",
  function (w, s) {
    const phase = `D${this.night}`;
    if (this.died)
      return (w.roleAt(this.player, phase) === "Psychopath"
              || alchemyHolds(w, s, this.player, "Psychopath", phase))
        && s.aliveSet(phase).has(this.player);
    return cannotDieByDay(w, s, this.target, phase);
  }, {
    hard() { return !!this.died; },
    sourceSeat() { return this.player; },
    leanedOn() { return this.died ? [this.player] : []; },
  });

/** Roshambo on the gallows: the executed player is the Psychopath,
 * working (table ruling, 10.10.2026). */
export const PsychopathRoshambo = define("PsychopathRoshambo", "Psychopath",
  function (w, s) {
    return s.executedOn(this.night) === this.player
      && (w.roleAt(this.player, `D${this.night}`) === "Psychopath"
          || alchemyHolds(w, s, this.player, "Psychopath",
                          `D${this.night}`));
  }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
    leanedOn() { return [this.player]; },
  });

/** "A Widow is in play", said by the good player who was told. True only
 * on the Widow's first night, and only if it had its ability then. */
export const WidowKnown = define("WidowKnown", "Widow",
  function (w, s, rh, seat) {
    if (seat === null || seat === undefined) return false;
    const phase = `N${this.night}`;
    if (w.roleAt(seat, phase) !== "Widow") return false;
    if (this.night > 1 && w.roleAt(seat, `D${this.night - 1}`) === "Widow")
      return false;                    // not its first night
    return minionStillActs(w, s, seat, phase);
  }, {
    witnessed: true,
    sourceSeat() { return null; },
    isInformation() { return false; },
    // Something acting later that night may have impaired it after it
    // chose — a Pukka whose poison came due on it the night after, a
    // Courtier naming the Widow — so it is not held to have worked.
    leanedOn(w, s, seat) {
      if (seat === null || seat === undefined) return [];
      const phase = `N${this.night}`;
      if (w.findAt("Pukka", phase) !== null
          && s.diedAt(seat).includes(`N${this.night + 1}`)) return [];
      if (s.infos.some((info) => info.type === "CourtierChoice"
                       && info.night === this.night
                       && info.role === "Widow")) return [];
      return [seat];
    },
  });

// The sixth five (10.10.2026). See the same rows in info.py.

const began = night => (night > 1 ? `B${night - 1}` : "N0");

function earlierSame(row, s) {
  const mine = s.infos.indexOf(row);
  return s.infos.some((info, idx) => idx < mine && info.type === row.type
    && info.player === row.player && info.night <= row.night);
}

/** Whom the Preacher chose tonight. What it does is the plan's
 * (aPreacherSilencesItsMinions). */
export const PreacherChoice = define("PreacherChoice", "Preacher",
  () => true);
PreacherChoice.isAChoice = true;

/** Whom the Huntsman chose, once a game. A Damsel it found while working
 * is a Townsfolk from that night (aHuntsmanFindsTheDamsel). */
export const HuntsmanChoice = define("HuntsmanChoice", "Huntsman",
  function (w, s) {
    if (earlierSame(this, s)) return true;   // spent already
    // A Philosopher that took her is found as well (group 6, P).
    if (!hasIt(w, s, this.target, "Damsel", began(this.night))) return true;
    return !hasIt(w, s, this.target, "Damsel", `D${this.night}`);
  });
HuntsmanChoice.isAChoice = true;

/** What the Engineer chose, once a game: Minions of the script, or one
 * Demon (26.10.2026). What follows is anEngineerRebuildsTheEvil's and the
 * plan's (engineerFailed). See info.py. */
export const engineerChosen = (row, s) => {
  const got = [...new Set(row.roles || [])];
  if (!got.length || got.some(k => !s.script.keys.includes(k))) return null;
  const teams = new Set(got.map(k => TEAM[k]));
  if (teams.size === 1 && teams.has("minion")) return got;
  if (teams.size === 1 && teams.has("demon") && got.length === 1) return got;
  return null;
};
export const EngineerChoice = define("EngineerChoice", "Engineer",
  function (w, s) {
    if (earlierSame(this, s)) return true;   // spent already
    return engineerChosen(this, s) !== null;
  });
EngineerChoice.isAChoice = true;

/** Which good character's ability the Boffin gave the Demon, said by the
 * Boffin (26.10.2026): a good character of the script, none of the four
 * its jinxes forbid. What follows is aBoffinGivesTheDemon's. See info.py. */
export const BOFFIN_NEVER_GIVES = new Set(["Drunk", "Heretic", "Ogre",
                                           "Politician",
                                           // Not yet (Eremit, decision 3).
                                           "Hermit"]);
export const boffinGiven = (row, s) => {
  const key = row.role || "";
  if (!s.script.keys.includes(key)) return null;
  if (TEAM[key] !== "townsfolk" && TEAM[key] !== "outsider") return null;
  if (BOFFIN_NEVER_GIVES.has(key)) return null;
  return key;
};
export const BoffinGave = define("BoffinGave", "Boffin",
  function (w, s) { return boffinGiven(this, s) !== null; });

/** Which Minion ability the Storyteller gained when the Plague Doctor
 * died (28.10.2026): a Minion of the script. `night` is the number of the
 * night or day it died. See info.py. */
export const plagueGiven = (row, s) => {
  const key = row.role || "";
  if (!s.script.keys.includes(key) || TEAM[key] !== "minion") return null;
  return key;
};
export const PlagueDoctorGave = define("PlagueDoctorGave", "PlagueDoctor",
  function (w, s) { return plagueGiven(this, s) !== null; }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
  });

/** Which Minion ability the Alchemist has, as it says (04.11.2026, B
 * Weg 1): a Minion of the script. See info.py `AlchemistHas`. */
export const alchemistGiven = plagueGiven;
export const AlchemistHas = define("AlchemistHas", "Alchemist",
  function (w, s) { return alchemistGiven(this, s) !== null; }, {
    isInformation() { return false; },
  });

/** After an execution, a living Alchemist publicly guessed a living
 * player as the Spy, the Widow or the Wraith (group 4, L). Always holds:
 * what it sets off is the Demon's. See info.py `AlchemistGuess`. */
export const AlchemistGuess = define("AlchemistGuess", "Alchemist",
  () => true, {
    event: true,
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
  });
AlchemistGuess.isAChoice = true;

/** The Puzzlemaster's one guess, and whom it was then shown. Shown the
 * Demon: the guess was the drunk player, or it was off itself. */
export const PuzzlemasterGuess = define("PuzzlemasterGuess", "Puzzlemaster",
  () => true, {
    instead(w, s) {
      if (earlierSame(this, s)) return null;
      if (!w.demonsAt(`D${this.night}`).includes(this.shown)) return null;
      return [[this.guess], []];
    },
  });

/** The executed Boomdandy exploded; the Demon is never among the dead
 * but for the pointing. */
export const BoomdandyExploded = define("BoomdandyExploded", "Boomdandy",
  function (w, s) {
    const day = this.night, phase = `D${day}`;
    if (s.executedOn(day) !== this.player
        || !(w.roleAt(this.player, phase) === "Boomdandy"
             || alchemyHolds(w, s, this.player, "Boomdandy", phase)))
      return false;
    const pointed = typeof this.pointed === "number" ? this.pointed : -1;
    if (pointed < 0) return true;
    // Every living Demon among the three left (Hatter stage 2).
    return !w.demonsAt(phase).some(demon => demon !== this.player
      && demon !== pointed && s.diedAt(demon).includes(phase));
  }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
    leanedOn() { return [this.player]; },
  });

// The seventh five (11.10.2026). Each the mirror of its class in info.py.

/** The Townsfolk the Pixie was shown, said by the Pixie itself: in play,
 * or a Spy registering as it. */
export const PixieLearned = define("PixieLearned", "Pixie",
  function (w, s, rh, seat) {
    if (TEAM[this.role] !== "townsfolk") return false;
    const who = (seat === null || seat === undefined) ? this.player : seat;
    const phase = `N${this.night}`;
    for (let p = 0; p < w.roles.length; p++)
      if (p !== who && registersHere(w, p, phase, this.role))
        return true;
    return false;
  }, {
    sourceSeat() { return this.player; },
    isTrue(w, s, seat) {
      const who = (seat === null || seat === undefined) ? this.player : seat;
      const phase = `N${this.night}`;
      for (let p = 0; p < w.roles.length; p++)
        if (p !== who && w.roleAt(p, phase) === this.role) return true;
      return false;
    },
  });

/** One player's side, as a Village Idiot learned it — by registration. */
export const VillageIdiotInfo = define("VillageIdiotInfo", "VillageIdiot",
  function (w, s) {
    return evilOptions(w, s, this.target, `N${this.night}`)
      .includes(!!this.evil);
  }, {
    isTrue(w) {
      return w.evilAt(this.target, `N${this.night}`) === !!this.evil;
    },
    leanedOn(w, s) {
      const phase = `N${this.night}`;
      // A Cult Leader's side is its own (Stelle 71). See info.py.
      if (s && cultOnScript(s) && actsAsCultLeader(w, s, this.target, phase))
        return [];
      if (w.evilAt(this.target, phase) !== !!this.evil &&
          evilRegistrationsHere(w, this.target, phase)
            .includes(!!this.evil))
        return [this.target];
      return [];
    },
  });

/** Whom the Lycanthrope chose. Alive in the morning: it read evil, was
 * the faux paw, was kept alive — or the Lycanthrope was off. */
export const LycanthropeChose = define("LycanthropeChose", "Lycanthrope",
  function (w, s, rh, seat) {
    if (this.open(w, s, seat)) return true;
    return this.shields(w, s).length > 0;
  }, {
    shields(w, s) { return shieldsOn(w, s, this.night, this.target, OTHER); },
    open(w, s, seat) {
      const phase = `N${this.night}`;
      if (this.night < 2 || s.diedAt(this.target).includes(phase))
        return true;
      if (seat === null || seat === undefined || !s.aliveSet(phase).has(seat)
          || !s.aliveSet(phase).has(this.target)) return true;
      const hidden = s._hidden;
      if (hidden && hidden[0] === this.target) return true;
      if (sideOpen(w, s, this.target, phase)) return true;  // a Philosopher's Goon
      return evilRegistrationsHere(w, this.target, phase).includes(true);
    },
    instead(w, s, seat) {
      if (this.open(w, s, seat)) return null;
      const shields = this.shields(w, s);
      if (!shields.length || shields.some(x => x.needs === null
                                             || x.needs === undefined))
        return null;
      return [[], [shields[0].needs]];
    },
  });
LycanthropeChose.isAChoice = true;

/** "The Harpy made me mad that X is evil", said by the one it chose: a
 * Harpy in play and alive that night. Not asked to have worked the whole
 * night, as for the Widow. See info.py. */
export const HarpyMadness = define("HarpyMadness", "Harpy",
  function (w, s, rh, seat) {
    if (seat === null || seat === undefined ||
        s.aliveSet(`N${this.night}`).has(seat)) return true;
    return killedByAVigormortis(w, s, seat, `N${this.night}`);
  });
HarpyMadness.isAChoice = true;

// The eighth five (11.10.2026). Each the mirror of its class in info.py.

/** Has this seat been turned evil, knowingly, by this moment? The Bounty
 * Hunter's evil Townsfolk and whoever a Mezepheles turned. */
/** Could the Demon behind this poison be off itself, and the poison rest
 * (Stelle 2, 24.12.2026)? See info.py. */
function itsDemonMayBeOff(source, tonight) {
  const off = restsWith(source);
  return off !== null && tonight.some(o => o !== source && o.seats.has(off));
}

export function knowsItTurnedEvil(w, seat, phase) {
  const here = phaseIndex(phase);
  if (LISTENING) noteSideRead(seat, phase);
  // And an evil player handed a good character: it kept its side and says
  // what suits it (Stelle 126, 24.12.2026). See info.py.
  if ((w.changes || []).length && isEvil(w.roles[seat])
      && ["townsfolk", "outsider"].includes(TEAM[w.roleAt(seat, phase)])
      && w.evilAt(seat, phase)) return true;
  return (w.changes || []).some(c => c.turned && c.seat === seat
                                     && phaseIndex(c.phase) <= here);
}

/** An evil player, as the Bounty Hunter was shown them: by registration.
 * A later row needs the one before it to have died by then and never
 * names a player it named before. */
export const BountyHunterInfo = define("BountyHunterInfo", "BountyHunter",
  function (w, s, rh, seat) {
    const who = (seat === null || seat === undefined) ? this.player : seat;
    if (this.target === who || !this.follows(s)) return false;
    return evilOptions(w, s, this.target, `N${this.night}`).includes(true);
  }, {
    follows(s) {
      const earlier = s.infos.filter(info => info.type === "BountyHunterInfo"
        && info.player === this.player && info.night < this.night);
      if (!earlier.length) return true;
      if (earlier.some(info => info.target === this.target)) return false;
      let last = earlier[0];
      for (const info of earlier) if (info.night > last.night) last = info;
      const here = phaseIndex(`N${this.night}`);
      return s.diedAt(last.target).some(at => phaseIndex(at) <= here);
    },
    isTrue(w) { return !!w.evilAt(this.target, `N${this.night}`); },
    leanedOn(w, s) {
      const phase = `N${this.night}`;
      if (w.evilAt(this.target, phase)) return [];
      const role = w.roleAt(this.target, phase);
      if (sideOpen(w, s, this.target, phase)) return [];
      // A Cult Leader's side is its own (Stelle 71). See info.py.
      if (cultOnScript(s) && actsAsCultLeader(w, s, this.target, phase))
        return [];
      return evilRegistrations(role, w.alignmentAt(this.target, phase))
        .includes(true) ? [this.target] : [];
    },
  });

/** A player called their cult in the open, and who joined. `night` is
 * the day. Judged by the game going on: then somebody who stayed out is
 * good, or the Cult Leader was not working. */
export const CultCalled = define("CultCalled", "CultLeader",
  function (w, s) { return this.mustHaveFailed(w, s).length === 0; },
  {
    event: true,
    sourceSeat() { return this.player; },
    mustHaveFailed(w, s) {
      const day = this.night, phase = `D${day}`;
      if (!actsAsCultLeader(w, s, this.player, phase)
          || !s.aliveSet(phase).has(this.player)) return [];
      if (!wentOnAfter(s, day)) return [];
      const joined = new Set([...(this.joined || [])].map(Number));
      for (let seat = 0; seat < s.nPlayers; seat++) {
        if (seat === this.player || joined.has(seat)) continue;
        if (sideOpen(w, s, seat, phase)) return [];
        if (!w.evilAt(seat, phase)) return [];
      }
      return [this.player];
    },
  });
CultCalled.isAChoice = true;

function leviathanAnnouncedOf(row, w, s) {
  const day = row.night, phase = `D${day}`;
  for (const seat of s.aliveAt(phase)) {
    if (w.roleAt(seat, phase) !== "Leviathan") continue;
    if (day === 1) return seat;
    let before = false;
    for (let p = 0; p < s.nPlayers; p++)
      if (w.roleAt(p, `D${day - 1}`) === "Leviathan") { before = true; break; }
    if (!before) return seat;
  }
  return null;
}

/** The Storyteller told the table a Leviathan is in play, on its first
 * day and only if it had its ability then. `night` is the day. */
export const LeviathanAnnounced = define("LeviathanAnnounced", "Leviathan",
  function (w, s) { return leviathanAnnouncedOf(this, w, s) !== null; }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
    leanedOn(w, s) {
      const got = leviathanAnnouncedOf(this, w, s);
      return got === null ? [] : [got];
    },
  });

/** The three the Al-Hadikhia chose tonight, announced to everybody
 * (21.10.2026). A fact: an Al-Hadikhia stood to choose — or, the
 * Mastermind's jinx, one executed yesterday with a living Mastermind.
 * See info.py. */
export function alHadikhiaForTheGame(w, s, ah, night) {
  const day = night - 1;
  const died = s.diedAt(ah);
  if (!died.includes(`D${day}`) && !died.includes(`E${day}`)) return false;
  const mastermind = w.findAt("Mastermind", `D${day}`);
  return mastermind !== null && mastermind !== undefined
    && s.aliveSet(`D${day}`).has(mastermind);
}

/** Who babysits Lil' Monsta at this moment and so "is the Demon", or
 * null (21.10.2026). See babysitter_at in info.py. */
export function babysitterAt(w, phase) {
  // Only in a story somebody babysits in: a Pit-Hag that made the Demon
  // something else is no babysitter (21.10.2026). See info.py.
  if (!w.lilMonsta) return null;
  const demon = w.demonAt(phase);
  if (demon === null || demon === undefined
      || TEAM[w.roleAt(demon, phase)] === "demon") return null;
  return demon;
}

/** "I was woken and shown Lil' Monsta", said by a babysitter. Told the
 * truth, good or evil; anybody else made it up (21.10.2026, C).
 * scoring.mjs asks this directly. */
export const LilMonstaBabysat = define("LilMonstaBabysat", "LilMonsta",
  function (w) {
    const phase = `N${this.night}`;
    return babysitterAt(w, phase) === this.player;
  }, {
    isInformation() { return false; },
    sourceSeat() { return this.player; },
  });

export const AlHadikhiaChose = define("AlHadikhiaChose", "AlHadikhia",
  function (w, s) {
    if (this.night < 2) return false;
    const phase = `N${this.night}`;
    const ah = holdingNow(w, s, "AlHadikhia", phase);
    if (ah === null || ah === undefined || w.roleAt(ah, phase) !== "AlHadikhia")
      return false;
    if (s.aliveSet(phase).has(ah)) return true;
    return alHadikhiaForTheGame(w, s, ah, this.night);
  }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
    chosen() {
      return [this.a, this.b, this.c]
        .filter(p => p !== null && p !== undefined && p !== "")
        .map(Number);
    },
  });
AlHadikhiaChose.isAChoice = true;

/** Every seat the Al-Hadikhia's rows name for that night, once each. */
export function alHadikhiaChosen(state, night) {
  const out = new Set();
  for (const info of state.infos)
    if (info.type === "AlHadikhiaChose" && info.night === night)
      for (const p of info.chosen()) out.add(p);
  return [...out].sort((a, b) => a - b);
}
AlHadikhiaChose.prototype.inTheOpen = true;

/** Who nominated the player the town executed today; a fact, and on its
 * own it says nothing (scoring.mjs leviathanDemands). */
export const ExecutionNomination = define("ExecutionNomination", null,
  function () { return true; }, {
    hard() { return true; },
    isInformation() { return false; },
    sourceSeat() { return null; },
  });
ExecutionNomination.isAChoice = true;

// ------------------------------------------------------------------
// The ninth three (12.10.2026): what the Storyteller *believes*. Kept
// like the Artist's question and not weighed (way 1). See botc/info.py.
// ------------------------------------------------------------------

/** The player the High Priestess was pointed at. */
export const HighPriestessInfo = define("HighPriestessInfo", "HighPriestess",
                                        () => true, {weighed: () => false});

/** Which side the Storyteller believes is winning: good, evil, neither. */
export const GeneralInfo = define("GeneralInfo", "General", () => true,
                                  {weighed: () => false});

/** The Fisherman's advice. `night` is the day. */
export const FishermanAdvice = define("FishermanAdvice", "Fisherman",
                                      () => true, {weighed: () => false});

export const KINDS = {
  Washerwoman, Librarian, Investigator, Chef, Empath, FortuneTeller,
  Undertaker, Ravenkeeper, GrandmotherInfo, ChambermaidInfo, GamblerGuess,
  CourtierChoice, VirginNomination, SlayerShot,
  ClockmakerInfo, DreamerInfo, MathematicianInfo,
  FlowergirlInfo, TownCrierInfo,
  OracleInfo, SeamstressInfo, JugglerInfo, SavantInfo, ArtistInfo,
  SageInfo, KlutzChoice, EvilTwinPair, PhilosopherChoice,
  SnakeCharmerChoice, PitHagChoice,
  Noble, Acrobat, Balloonist, Alsaahir, Became,
  StewardInfo, KnightInfo, ShugenjaInfo, KingInfo,
  NightwatchmanChoice, NightwatchmanSeen,
  BansheeAnnounced, GoblinClaim,
  DamselGuess, FearmongerChose, VizierAnnounced, BlindVote,
  ChoirboyInfo, PrincessNominated, GolemNomination, PsychopathKill,
  PsychopathRoshambo, WidowKnown,
  PreacherChoice, HuntsmanChoice, EngineerChoice, BoffinGave, PlagueDoctorGave,
  AlchemistHas, AlchemistGuess,
  PuzzlemasterGuess,
  BoomdandyExploded, MoonchildChoice, ExorcistChoice, InnkeeperChoice, SailorChoice,
  OgreChoice, CerenovusMadness,
  PixieLearned, VillageIdiotInfo, LycanthropeChose, HarpyMadness,
  BountyHunterInfo, CultCalled, LeviathanAnnounced, ExecutionNomination,
  HighPriestessInfo, GeneralInfo, FishermanAdvice, AlHadikhiaChose,
  LilMonstaBabysat,
};

const GENERAL_SAYS = ["good", "evil", "neither"];

/** Build a reading from the shape the page posts. */
export function makeInfo(row) {
  const Kind = KINDS[row.type];
  if (!Kind) throw new Error(`Unknown kind of reading: ${row.type}`);
  const {type, ...fields} = row;
  // A King that says it learned nothing is sent with the tick off, and
  // whatever character the page still shows beside it does not count.
  if (type === "KingInfo" && fields.learned === false) fields.role = "";
  if (type === "GeneralInfo") {
    fields.says = fields.says || "neither";
    if (!GENERAL_SAYS.includes(fields.says))
      throw new Error(`A General is told good, evil or neither, not ` +
                      `'${fields.says}'.`);
  }
  if (type === "FishermanAdvice") fields.advice = String(fields.advice || "");
  return new Kind(fields);
}
