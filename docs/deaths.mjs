// What killed somebody, not merely that they died.
//
// Trouble Brewing only ever kills at night one way, so "died at night"
// and "died by the Demon" were the same sentence. They are not the same
// sentence. A Soldier cannot be killed by the Demon and can be killed by
// a Gossip, an Assassin or a Godfather without any trouble at all. So a
// death is attributed to a *cause*, and what a character is safe from is
// a question about the cause rather than about the night.
//
// Protection is not a property of the night either. The Monk guards
// against the Demon; the Innkeeper guards against everything, so a
// Grandmother's grief and a Gambler's bad guess are stopped by one and
// not the other.

import {readingAt} from "./worlds.mjs";

export const DEMON = "demon";     // the Demon's own kill
export const OTHER = "other";     // anything else that kills at night
// A Moonchild's pick, written down: the one death that names its victim in
// public beforehand, so that player living is something to explain.
export const PICKED = "picked";

/** Something that can kill on a given night.
 *
 * `kind` is what sort of death it is — the Soldier's protection reads
 * "safe from the Demon", so it turns on this and not on the character
 * doing the killing. `mustFire` is whether it happens whether or not
 * anybody wants it to: the Demon kills every night, so a night where
 * nobody died is a night something stopped it, while a Gossip only kills
 * when it said something true and a quiet night owes it nothing.
 */
export class Cause {
  constructor(name, kind, seats, {
    capacity = 1, cost = 1.0, mustFire = false, unstoppable = false,
    victimImpairedAt = null, alsoImpaired = [], actor = null,
    actorCost = 1.0, actorKillsWorking = true, excuses = [],
    quietsDemon = false, demon = null, arbitrary = false,
    eachKillOwed = false, victimPoisoned = false, victimWorking = false,
  } = {}) {
    this.name = name;
    this.kind = kind;
    // "Deaths tonight are arbitrary": nothing else has to fire tonight
    // (Stelle 83). See deaths.py.
    this.arbitrary = arbitrary;
    this.seats = seats instanceof Set ? seats : new Set(seats);
    this.capacity = capacity;
    this.cost = cost;
    this.mustFire = mustFire;
    // Does anything stop it? An Assassin kills "even if they could not",
    // which overrides every shield there is. Nothing else in the game
    // does this, and a seat killed this way tells you nothing about
    // whether its protection was working.
    this.unstoppable = unstoppable;
    // Some kills are the far end of something that started earlier. A
    // Pukka poisons on one night and the poison kills on the next, so
    // the victim has to have been the one it poisoned — a demand on a
    // night that has already been explained.
    this.victimImpairedAt = victimImpairedAt;
    // And some need more than the victim to have been impaired back then.
    // A Pukka that was itself drunk for a night kept its poison waiting
    // and killed a night late: [span, seat] pairs that also had to be
    // impaired, on nights already explained.
    this.alsoImpaired = alsoImpaired;
    // The seat whose ability this is. A must-fire cause that killed nobody
    // may have been stopped at its source — a poisoned Imp kills nobody —
    // and one that did kill had a working source. See deaths.py.
    this.actor = actor;
    this.actorCost = actorCost;
    // Does a kill say the actor was working? For an Imp it does. For the
    // Demons of Bad Moon Rising the actor only explains a quiet night
    // (table decision, 04.10.2026: add the missing explanation, take
    // none away). See deaths.py.
    this.actorKillsWorking = actorKillsWorking;
    // Other ways it can have killed nobody, each a demand on nights
    // already explained: [seats or null, [[span, seat], ...]]. A Pukka
    // that was drunk last night poisoned nobody. See deaths.py.
    this.excuses = excuses;
    // A kill by this one means the Demon kills nobody tonight: the
    // Lycanthrope's (11.10.2026). See deaths.py.
    this.quietsDemon = quietsDemon;
    // Which Demon's kill this is, where two live (Hatter stage 2). See
    // deaths.py.
    this.demon = demon;
    // Every kill it does not make needs its own reason, and its victim's
    // own ability does not save one it poisoned: the strict reading of
    // quiet nights, the Shabaloth's and the Pukka's (13.12.2026). See
    // deaths.py.
    this.eachKillOwed = eachKillOwed;
    this.victimPoisoned = victimPoisoned;
    // The victim dies of its own ability, so it had to be working: a drunk
    // Tinker does not simply go (24.12.2026). See deaths.py.
    this.victimWorking = victimWorking;
  }
}

/** A reason somebody could not have died that way.
 *
 * `needs` is the seat whose ability had to be working — a Soldier
 * protects itself, a Monk protects somebody else. The plan is then asked
 * to leave that seat unimpaired, and if it cannot, the protection did not
 * happen and the death is back on the table.
 *
 * `chosen` marks a shield somebody had to aim. A Soldier is safe every
 * night whether anybody likes it or not, so a Soldier who died must have
 * been impaired. A Monk picks one player a night, so a death only ever
 * means it guarded somebody else — it implies nothing about the victim.
 */
export const shield = (by, {needs = null, cost = 1.0, chosen = false,
                            against = null, barsOnly = false,
                            liftedBy = new Set()} = {}) =>
  // `liftedBy`: seats whose fall earlier tonight, to a kill nothing stops,
  // ended this protection (24.12.2026). See deaths.py.
  ({by, needs, cost, chosen, against, barsOnly, liftedBy});

/** A death that follows from another one.
 *
 * `seat` is who else goes; `needs` is the seat whose ability makes it
 * happen, which has to have been working — a poisoned Grandmother
 * grieves nobody.
 *
 * What makes this awkward is that the thing linking them is usually a
 * marker rather than a character. The grandchild is not a character
 * anybody holds; it is a token the Storyteller put on a seat. So a rule
 * reads the board, including the ledger, rather than the roles.
 */
export const implication = (seat, needs) => ({seat, needs});

export const CAUSE_RULES = [];
export const IMMUNITY_RULES = [];
export const IMPLICATION_RULES = [];

export const causeRule = fn => (CAUSE_RULES.push(fn), fn);
export const immunityRule = fn => (IMMUNITY_RULES.push(fn), fn);
export const implicationRule = fn => (IMPLICATION_RULES.push(fn), fn);

// The slot each cause reads the board at (Hatter stage 3b, 23.10.2026),
// by rule name; filled in by characters.rules.mjs. See deaths.py.
export const CAUSE_TURNS = {};

export function causesOn(world, state, night) {
  const out = [];
  const phase = `N${night}`;
  for (const rule of CAUSE_RULES) {
    const slot = CAUSE_TURNS[rule.name];
    let got = slot ? readingAt(phase, slot, slot,
                               () => rule(world, state, night))
      : rule(world, state, night);
    // Two living Demons (Hatter stage 2): a name another rule already
    // used for a Demon's kill is another Demon's, counted apart. See
    // deaths.py.
    const names = new Set(out.map(c => c.name));
    const clash = new Set(got.filter(c => c.kind === DEMON && names.has(c.name))
      .map(c => c.name));
    for (const name of clash) {
      let k = 2;
      while (names.has(`${name} ${k}`)) k++;
      got = got.map(c => c.name !== name ? c
        : Object.assign(Object.create(Object.getPrototypeOf(c)), c,
                        {name: `${name} ${k}`}));
    }
    out.push(...got);
  }
  // An arbitrary night: nothing has to fire (Stelle 83). See deaths.py.
  if (out.some(c => c.arbitrary))
    return out.map(c => !c.mustFire ? c
      : Object.assign(Object.create(Object.getPrototypeOf(c)), c,
                      {mustFire: false}));
  return out;
}

/** Every reason this seat could have survived that kind of death. */
export function shieldsOn(world, state, night, seat, kind, cause = null) {
  let out = [];
  for (const rule of IMMUNITY_RULES) {
    const got = rule(world, state, night, seat, kind);
    if (got && got.length) out.push(...got);
  }
  // A shield against one Demon only holds against that Demon's kill
  // (Hatter stage 2). See deaths.py.
  if (out.some(s => s.against))
    out = out.filter(s => !s.against
                     || (cause !== null && s.against.has(cause.demon)));
  return out;
}

export function implicationsOf(world, state, night, victim, kind) {
  const out = [];
  for (const rule of IMPLICATION_RULES)
    out.push(...rule(world, state, night, victim, kind));
  return out;
}

/** Every way of splitting the bodies into aimed-at and consequent. */
function subsets(items) {
  let out = [new Set()];
  for (const item of items)
    out = out.concat(out.map(chosen => new Set([...chosen, item])));
  return out;
}

const setKey = s => [...s].sort((a, b) => a - b).join(",");

/** How the night's deaths could have come about.
 *
 * Returns accounts of {cost, impaired, working, earlier} — what each
 * costs, which seats it needs impaired, which working, and any demand it
 * makes on a night already explained. Empty means no account fits and the
 * world is impossible.
 *
 * Not every body needs a cause of its own. A Grandmother dies because
 * her grandchild was killed, so one Demon kill can leave two bodies — and
 * the same link runs the other way, which is where the deduction is.
 */
export function explainNight(world, state, night, died, blame = false) {
  const causes = causesOn(world, state, night);
  const bodies = [...died].sort((a, b) => a - b);
  if (!causes.length)
    return bodies.length ? []
      : [{cost: 1.0, impaired: new Set(), working: new Set(), earlier: {}}];

  const out = [];
  // With nothing on the script that drags a second death along, every
  // body was aimed at and there is only the one split to try.
  const splits = IMPLICATION_RULES.length ? subsets(bodies)
                                          : [new Set(bodies)];
  for (const picked of splits) {
    const directly = bodies.filter(v => picked.has(v));
    const followed = bodies.filter(v => !picked.has(v));
    out.push(...accountFor(world, state, night, causes, directly, followed,
                           blame));
  }
  if (blame) return out;

  const seen = new Set(), unique = [];
  for (const got of out) {
    const key = [
      got.cost.toFixed(9), setKey(got.impaired), setKey(got.working),
      Object.keys(got.earlier).sort()
        .map(n => `${n}:${setKey(got.earlier[n])}`).join(";"),
    ].join("|");
    if (seen.has(key)) continue;
    seen.add(key);
    unique.push(got);
  }
  unique.sort((a, b) => b.cost - a.cost);
  return unique;
}

/** One split: these were aimed at, those followed from them. */
/** The protections that would have held but for one that fell first had to
 * have failed, unless that one fell to a kill nothing stops. See
 * deaths.py `_the_protections_that_ended`. */
function theProtectionsThatEnded(world, state, night, causes, acc) {
  const sure = new Set(causes.filter(c => c.unstoppable).map(c => c.name));
  const held = acc.chain.length < 2 ? []
    : acc.chain.filter(([, , name]) => sure.has(name)).map(([v]) => v);
  const failed = new Set();
  for (const [victim, kind, name] of acc.chain) {
    const cause = causes.find(c => c.name === name);
    if (kind === DEMON || cause.unstoppable) continue;
    for (const s of shieldsOn(world, state, night, victim, kind, cause))
      if (s.liftedBy.size && !s.chosen && !held.some(v => s.liftedBy.has(v)))
        failed.add(s.needs);
  }
  if (!failed.size) return acc;
  return {...acc, impaired: new Set([...acc.impaired, ...failed])};
}

function accountFor(world, state, night, causes, directly, followed, blame) {
  const zero = {};
  for (const c of causes) zero[c.name] = 0;
  let accounts = [{cost: 1.0, impaired: new Set(), working: new Set(),
                   used: zero, chain: [], earlier: {}}];

  for (const victim of directly) {
    const grown = [];
    for (const acc of accounts) {
      for (const cause of causes) {
        if (!cause.seats.has(victim)) continue;
        if (acc.used[cause.name] >= cause.capacity) continue;
        // A shield that was always there has to have failed, and that
        // means whatever provided it was impaired. A shield somebody had
        // to aim says nothing: they aimed elsewhere. Unless nothing could
        // have stopped this at all — in which case no shield has anything
        // to answer for, including the one saying you cannot kill a
        // corpse, which still holds because a corpse is not a kill.
        const blocked = shieldsOn(world, state, night, victim, cause.kind,
                                  cause)
          .filter(s => !s.chosen && (!cause.unstoppable || s.needs === null)
                       && !(s.liftedBy.size && cause.kind !== DEMON));
        if (blocked.some(s => s.needs === null)) continue;

        const earlier = {};
        for (const [k, v] of Object.entries(acc.earlier)) earlier[k] = new Set(v);
        if (cause.victimImpairedAt !== null) {
          const at = cause.victimImpairedAt;
          if (!earlier[at]) earlier[at] = new Set();
          earlier[at].add(victim);
        }
        for (const [span, who] of cause.alsoImpaired) {
          if (!earlier[span]) earlier[span] = new Set();
          earlier[span].add(who);
        }
        const impaired = new Set(acc.impaired);
        for (const s of blocked) impaired.add(s.needs);
        grown.push({
          cost: acc.cost * cause.cost,
          impaired,
          working: cause.victimWorking ? new Set([...acc.working, victim])
            : new Set(acc.working),
          used: {...acc.used, [cause.name]: acc.used[cause.name] + 1},
          chain: [...acc.chain, [victim, cause.kind, cause.name]],
          earlier,
        });
      }
    }
    accounts = grown;
    if (!accounts.length) return [];
  }

  accounts = accounts.map(acc =>
    theProtectionsThatEnded(world, state, night, causes, acc));

  // What follows from those deaths, and whether the board agrees.
  let settled = [];
  for (const acc of accounts) {
    const implied = [];
    for (const [victim, kind] of acc.chain)
      implied.push(...implicationsOf(world, state, night, victim, kind));

    let options = [{cost: acc.cost, impaired: new Set(acc.impaired),
                    working: new Set(acc.working)}];
    for (const hit of implied) {
      const grown = [];
      // A death that follows is still a death, and what keeps a seat
      // alive keeps it alive from this too: a Grandmother beside a
      // working Tea Lady, or in the Innkeeper's pair, does not die of
      // grief. Not the Demon's own kill, so a Monk is no help. None of
      // that was asked — she lived, so she "was not working", and with
      // nothing able to impair her the world that happened was thrown
      // out (03.10.2026).
      const shields = shieldsOn(world, state, night, hit.seat, OTHER);
      for (const o of options) {
        if (followed.includes(hit.seat)) {
          // It happened: whatever caused it was working, and anything
          // always-on that should have stopped it was not.
          const blocked = shields.filter(s => !s.chosen);
          if (blocked.some(s => s.needs === null)) continue;
          grown.push({cost: o.cost,
                      impaired: new Set([...o.impaired,
                                         ...blocked.map(s => s.needs)]),
                      working: new Set([...o.working, hit.needs])});
        } else if (directly.includes(hit.seat)) {
          // It died anyway, by a cause of its own: nothing is asked of
          // the ability that would have killed it too (13.12.2026).
          grown.push({cost: o.cost, impaired: new Set(o.impaired),
                      working: new Set(o.working)});
        } else if (o.impaired.has(hit.seat)) {
          grown.push({cost: o.cost, impaired: o.impaired,
                      working: new Set([...o.working, hit.needs])});
        } else {
          // It did not happen. Whatever would have caused it was not
          // working —
          grown.push({cost: o.cost,
                      impaired: new Set([...o.impaired, hit.needs]),
                      working: new Set(o.working)});
          // — or something kept them alive, and *that* was.
          for (const s of shields) {
            if (s.needs !== null && o.impaired.has(s.needs)) continue;
            grown.push({cost: o.cost * s.cost,
                        impaired: new Set(o.impaired),
                        working: s.needs === null
                          ? new Set(o.working)
                          : new Set([...o.working, s.needs])});
          }
        }
      }
      options = grown;
    }

    for (const o of options) {
      const covered = new Set(implied.filter(h => !o.impaired.has(h.needs))
                                     .map(h => h.seat));
      if (followed.some(v => !covered.has(v))) continue;  // a body unaccounted
      if ([...o.impaired].some(s => o.working.has(s))) continue;  // both at once
      if (blame) {
        const who = {};
        for (const [victim, , name] of acc.chain) who[victim] = name;
        for (const v of followed) who[v] = "followed on";
        settled.push({...o, used: acc.used, who});
      } else {
        settled.push({...o, used: acc.used, earlier: acc.earlier});
      }
    }
  }

  // A kill that stops the Demon: no Demon kill beside it, and whoever
  // made it was working (the Lycanthrope, 11.10.2026).
  const quieting = causes.filter(c => c.quietsDemon);
  if (quieting.length) {
    const kept = [];
    for (const acc of settled) {
      const fired = quieting.filter(q => acc.used[q.name] > 0);
      if (fired.length) {
        if (causes.some(x => x.kind === DEMON && acc.used[x.name] > 0))
          continue;
        const actors = fired.map(q => q.actor).filter(a => a !== null);
        if (actors.some(a => acc.impaired.has(a))) continue;
        kept.push({...acc, working: new Set([...acc.working, ...actors])});
      } else {
        kept.push(acc);
      }
    }
    settled = kept;
  }

  if (blame)
    return settled.map(({cost, impaired, working, who}) =>
      ({cost, impaired, working, who}));

  // Anything that fires whether or not it is wanted, and killed nobody,
  // was stopped — and something had to do the stopping.
  for (const cause of causes) {
    if (!cause.mustFire) continue;
    const grown = [];
    for (const acc of settled) {
      if (!(acc.used[cause.name] > 0) && cause.kind === DEMON
          && quieting.some(q => acc.used[q.name] > 0)) {
        grown.push(acc);                  // the Lycanthrope killed
        continue;
      }
      if (acc.used[cause.name] > 0) {
        // It did the killing, so there is nothing to explain — except
        // that whoever did it was working.
        let done = acc;
        if (cause.actor !== null && cause.actorKillsWorking) {
          if (acc.impaired.has(cause.actor)) continue;
          done = {...acc, working: new Set([...acc.working, cause.actor])};
        }
        // Or one kill of two, and the other needs its reason.
        if (cause.eachKillOwed && acc.used[cause.name] < cause.capacity) {
          const gone = new Set([...directly, ...followed]);
          for (const [c2, wk2] of theKillItDidNotMake(world, state, night,
                                                       cause, acc.impaired,
                                                       gone))
            grown.push({...done, cost: done.cost * c2,
                        impaired: new Set(done.impaired),
                        working: new Set([...done.working, ...wk2])});
          continue;
        }
        grown.push(done);
        continue;
      }
      if (cause.excuses.some(([seats, demands]) =>
            seats === null && !demands.length)) {
        // Nothing was due and nothing is asked for it: a Yaggababble
        // that said nothing (11.10.2026). See deaths.py.
        grown.push(acc);
        continue;
      }
      if (cause.actor !== null && !acc.working.has(cause.actor)) {
        // Stopped at its source: the killer was droisoned.
        grown.push({...acc, cost: acc.cost * cause.actorCost,
                    impaired: new Set([...acc.impaired, cause.actor])});
      }
      for (const [c2, wk2] of killsItDidNotMake(world, state, night, cause,
                                                 acc.impaired, cause.seats))
        grown.push({cost: acc.cost * c2, impaired: new Set(acc.impaired),
                    working: new Set([...acc.working, ...wk2]),
                    used: acc.used, earlier: acc.earlier});
      // Or it was stopped on an earlier night, and tonight is only where
      // that shows.
      for (const [seats, demands] of cause.excuses) {
        const earlier = {};
        for (const [k, v] of Object.entries(acc.earlier)) earlier[k] = new Set(v);
        for (const [span, who] of demands) {
          if (!earlier[span]) earlier[span] = new Set();
          earlier[span].add(who);
        }
        if (seats === null) {
          grown.push({cost: acc.cost, impaired: new Set(acc.impaired),
                      working: new Set(acc.working), used: acc.used, earlier});
          continue;
        }
        for (const [c2, wk2] of killsItDidNotMake(world, state, night,
                                                   cause, acc.impaired, seats))
          grown.push({cost: acc.cost * c2, impaired: new Set(acc.impaired),
                      working: new Set([...acc.working, ...wk2]),
                      used: acc.used, earlier});
      }
    }
    settled = grown;
    if (!settled.length) return [];
  }

  return settled.map(({cost, impaired, working, earlier}) =>
    ({cost, impaired, working, earlier}));
}

/** The shields on this seat that could have kept it alive from this
 * cause. See `_held` in deaths.py. */
function held(world, state, night, cause, impaired, target) {
  return shieldsOn(world, state, night, target, cause.kind, cause)
    .filter(s => !s.barsOnly
                 && !(s.needs !== null && impaired.has(s.needs))
                 && !(cause.victimPoisoned && s.needs === target));
}

const needsOf = s => (s.needs === null ? [] : [s.needs]);

/** A cause that had to fire and killed nobody: [cost, working] for each
 * way it was kept off. See `_kills_it_did_not_make` in deaths.py. */
function killsItDidNotMake(world, state, night, cause, impaired, seats) {
  const pairs = [];
  for (const t of [...seats].sort((a, b) => a - b))
    for (const s of held(world, state, night, cause, impaired, t))
      pairs.push([t, s]);
  if (!cause.eachKillOwed || cause.capacity < 2)
    return pairs.map(([, s]) => [s.cost, needsOf(s)]);
  const out = pairs.filter(([, s]) => s.by === "Exorcist")
                   .map(([, s]) => [s.cost, needsOf(s)]);
  const rest = pairs.filter(([, s]) => s.by !== "Exorcist");
  for (let i = 0; i < rest.length; i++)
    for (let j = i + 1; j < rest.length; j++)
      if (rest[i][0] !== rest[j][0])
        out.push([rest[i][1].cost * rest[j][1].cost,
                  [...needsOf(rest[i][1]), ...needsOf(rest[j][1])]]);
  return out;
}

/** One kill of two made: the other was kept off somebody still alive.
 * See `_the_kill_it_did_not_make` in deaths.py. */
function theKillItDidNotMake(world, state, night, cause, impaired, gone) {
  const phase = `N${night}`;
  const out = [];
  for (const t of [...cause.seats].sort((a, b) => a - b)) {
    if (gone.has(t)) continue;
    if (world.roleAt(t, phase) === "Goon" && state.aliveSet(phase).has(t)
        && !impaired.has(t))
      out.push([1.0, [t]]);
    for (const s of held(world, state, night, cause, impaired, t))
      if (s.by !== "Exorcist") out.push([s.cost, needsOf(s)]);
  }
  return out;
}
