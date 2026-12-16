// Weighing worlds, and turning a pile of them into a picture of the table.
//
// Worlds are not counted equally. Two things change a world's weight
// before any explaining is priced: a good player who lied, which is rare
// enough to push those worlds far down, and your own social read, which
// multiplies the odds a seat is evil without ever forcing anything.

import {CHARACTERS, SETUP} from "./catalogue.mjs";
import {explainNight} from "./deaths.mjs";
import {minionStillActs} from "./impairment.mjs";
import {TEAM, believesAnother, believesHere, isEvil, mustHide, show, wakeFits} from "./roles.mjs";
import {SUMMON_SAMPLE, TEA, hatterUnreckoned} from "./scoring.mjs";
import {bestStory, storyShares, explanationCost, forcedRoles, nightDeaths,
        worldConsistent} from "./scoring.mjs";
import {PRIORS} from "./priors.mjs";
import {inBag, madPixie, onBoard} from "./characters.rules.mjs";
import {KINDS, actsAsCultLeader, cultSides} from "./info.mjs";
import {Rng} from "./rng.mjs";
import {phaseIndex} from "./phases.mjs";
import {Timeline, dealtRoles, eachWorld, sampleWorlds} from "./worlds.mjs";

// The tunable priors live in `priors.mjs` and are read from there at the
// moment they are used, so the guesswork sweep can move one and see what
// happens. Re-exported here because that is where they were, and because
// naming them at the point of use reads better than PRIORS.THIS every
// time.

// Above this, sample rather than walk every world.
export const EXACT_LIMIT = 40_000;
// The hard ceiling on enumeration, and much higher. Keeping the two apart
// matters: using one as the other made `solve` quietly return a truncated
// world set, which is worse than sampling — no margins, no warning worth
// the name, and no way to tell which worlds were dropped.
export const DEFAULT_MAX_WORLDS = 300_000;

// A floor rather than a threshold. Waiting until an executed seat looked
// like the Demon with any confidence fired on nothing: the town executing
// the actual Demon is rare enough that even with every other seat vouched
// for, the figure came to about eight percent.
export const MASTERMIND_HINT = 0.02;

/** Is this character on the grimoire at all?
 *
 * A Drunk's token counts: the Storyteller put it on the board, so the
 * Demon was never offered it as a bluff.
 */
export const inPlay = (world, role) =>
  world.roles.includes(role) || world.believes.includes(role);

/** Weight kept by a world in which an early night victim is evil.
 *
 * Counted from night two, the first night anybody can die.
 */
export const nightDeathFactor = night =>
  Math.min(1.0, PRIORS.NIGHT_DEATH_EVIL_PENALTY * Math.max(night - 1, 1));

/** Is this seat saying something they know to be false in this world?
 *
 * Covers both kinds of claim: the character they named, and anything
 * softer they said about waking. Somebody handed the wrong token is not
 * lying either way — they believe it, and they are woken on its schedule.
 * That holds however evil the character underneath turns out to be: a
 * Marionette believes what it says as sincerely as the Drunk does.
 */
export function isLying(world, state, p) {
  const role = world.roles[p];
  const believed = world.believes[p];
  const claim = state.dealtClaims()[p];
  if (claim && !(role === claim ||
                 (believesHere(role, believed) && believed === claim))) return true;
  const said = (state.wakes || {})[p];
  return !!(said && !wakeFits(role, believed, said));
}

/** Everything that makes a world plausible except the poison story. */
/** What the table's confirmations are worth to a world.
 *
 * A reading the players later agreed was *right* is evidence that its
 * source really is that character. It multiplies rather than settling
 * anything: four confirmed rows from one seat compound, and no pile of
 * them reaches certainty, because a Spy reading the grimoire can feed a
 * Minion true information all game.
 */
export function confirmedBoost(world, state) {
  let got = 1.0;
  for (const info of state.infos) {
    if (!info.confirmed) continue;
    const seat = info.sourceSeat(state);
    if (seat === null || seat === undefined) continue;
    const source = info.sourceRole;
    if (source && world.roleAt(seat, `N${info.night}`) === source)
      got *= PRIORS.CONFIRMED_READING_STEP;
  }
  return got;
}

/** How many nights a Cerenovus was alive to make somebody mad. */
function madnessNights(world, state) {
  const last = state.finalPhase();
  const nights = /^\d+$/.test(last.slice(1)) ? Number(last.slice(1)) : 0;
  let got = 0;
  for (let night = 1; night <= nights; night++) {
    const who = world.findAt("Cerenovus", `N${night}`);
    if (who !== null && minionStillActs(world, state, who, `N${night}`))
      got++;
  }
  return got;
}

/** Seats whose claim could be honest because they were handed it: a
 * Farmer that died at night makes a living good player the Farmer, who
 * then says so truthfully. Only the seat that claims it, only when a seat
 * claiming the same character died at night, and never an evil seat. See
 * `_could_have_inherited` in solver.py — missing here until a board of
 * the corpus showed it (23.10.2026, x-changers-played-76). */
function couldHaveInherited(world, state) {
  const handed = new Set(["Farmer"]);
  const claims = state.claims || {};
  const diedAtNight = new Set();
  for (const [seat, at] of Object.entries(state.deaths || {})) {
    const phases = typeof at === "string" ? [at] : (at || []);
    if (phases.some(x => x.startsWith("N"))) diedAtNight.add(Number(seat));
  }
  const out = new Set();
  for (const [key, claim] of Object.entries(claims)) {
    const seat = Number(key);
    if (!handed.has(claim) || diedAtNight.has(seat)) continue;
    if (isEvil(world.roles[seat])) continue;
    if ([...diedAtNight].some(other => claims[other] === claim)) out.add(seat);
  }
  return out;
}

export function priorWeight(world, state) {
  let w = confirmedBoost(world, state);
  const inherited = couldHaveInherited(world, state);
  let madness = madnessNights(world, state);
  const pixies = onBoard(state, "Pixie");
  // Beside a Bounty Hunter one Townsfolk is evil and bluffs like any evil
  // player: one Townsfolk's false claim there is that one's (11.10.2026).
  let evilTownsfolk = inBag(state, "BountyHunter")
    && dealtRoles(world).includes("BountyHunter");
  const reads = state.reads || {};
  const suspects = state.suspects || {};

  const bluffs = {};
  for (let p = 0; p < state.nPlayers; p++) {
    if (isEvil(world.roles[p]) && isLying(world, state, p)) {
      const claimed = state.dealtClaims()[p];
      if (claimed) bluffs[claimed] = (bluffs[claimed] || 0) + 1;
    }
  }

  for (let p = 0; p < state.nPlayers; p++) {
    const evil = isEvil(world.roles[p]);
    // A Mutant's cover story is not a choice, so it costs nothing; nor
    // does a Pixie claiming what it was shown, which is its madness.
    if (isLying(world, state, p) && !inherited.has(p)
        && !mustHide(world.roles[p]) &&
        !(pixies && madPixie(world, state, p))) {
      if (!evil) {
        if (TEAM[world.roles[p]] === "outsider") w *= PRIORS.OUTSIDER_HIDING_PENALTY;
        else if (evilTownsfolk) evilTownsfolk = false;
        else if (madness > 0) { w *= PRIORS.CERENOVUS_MADNESS_PENALTY; madness--; }
        else w *= PRIORS.TOWNSFOLK_LIE_PENALTY;
      } else {
        const claim = state.dealtClaims()[p];
        if (claim && (inPlay(world, claim) || (bluffs[claim] || 0) > 1))
          w *= PRIORS.BLUFF_COLLISION_PENALTY;
        if (claim && TEAM[world.roles[p]] === "demon") {
          const [info, other] = demonBluffOdds(state.script);
          w *= infoCharacters().has(claim) ? info : other;
        }
      }
    }
    const step = reads[p] || 0;
    if (step && evil) w *= Math.pow(PRIORS.READ_ODDS_STEP, step);
    if (suspects[p] && believesHere(world.roles[p], world.believes[p]))
      w *= PRIORS.DRUNK_SUSPICION_STEP;
  }

  for (const [p, phase] of state.deathPhases()) {
    if (!phase || phase[0].toUpperCase() !== "N") continue;  // executions say
    if (isEvil(world.roles[p]))                              // nothing alone
      w *= nightDeathFactor(parseInt(phase.slice(1), 10));
  }
  return w * bagWeight(world, state);
}

let INFO_CHARACTERS = null;

/** Good characters the Storyteller tells something (15.12.2026). See
 * solver.py `info_characters`. */
export function infoCharacters() {
  if (!INFO_CHARACTERS) {
    const out = new Set();
    for (const cls of Object.values(KINDS)) {
      const role = cls.sourceRole;
      if (role && !cls.isAChoice
          && (TEAM[role] === "townsfolk" || TEAM[role] === "outsider"))
        out.add(role);
    }
    for (const r of ["Banshee", "Golem", "PlagueDoctor", "Alchemist"])
      out.delete(r);
    INFO_CHARACTERS = out;
  }
  return INFO_CHARACTERS;
}

/** [info, other]: what a lying Demon's claim multiplies a world by
 * (Patrick, 15.12.2026). See solver.py `demon_bluff_odds`. */
export function demonBluffOdds(script) {
  const good = [...script.townsfolk, ...script.outsiders];
  if (!good.length || !PRIORS.DEMON_TAKES_INFO) return [1.0, 1.0];
  const q = good.filter(g => infoCharacters().has(g)).length / good.length;
  if (!q) return [1.0, 1.0];
  const takes = PRIORS.DEMON_TAKES_INFO * (1 - (1 - q) ** 3);
  return [takes / q + 1 - takes, 1 - takes];
}

const comb = (n, k) => {
  let out = 1;
  for (let i = 1; i <= k; i++) out = out * (n - k + i) / i;
  return out;
};

/** How likely this world's bag was to be drawn (13.11.2026). See
 * solver.py `bag_weight`. */
export function bagWeight(world, state) {
  if (!PRIORS.BAG_PRIOR_POWER) return 1.0;
  const keys = state.script.keys;
  const T = keys.filter(k => TEAM[k] === "townsfolk").length;
  const O = keys.filter(k => TEAM[k] === "outsider").length;
  const bag = new Set(world.roles);
  let t = 0, o = 0;
  for (const r of bag) {
    if (TEAM[r] === "townsfolk") t++;
    else if (TEAM[r] === "outsider") o++;
  }
  let ways = t <= T && o <= O ? comb(T, t) * comb(O, o) : 1;
  for (const role of bag) {
    const options = setupChoices(role, bag, state.nPlayers, T, O);
    if (options > 1) ways *= options;
  }
  return Math.pow(1.0 / ways, PRIORS.BAG_PRIOR_POWER);
}

/** How many of this character's setup options the Storyteller really had
 *  (15.11.2026, D Weg 1): those that leave a bag this table size and this
 *  script can hold, from the standard split moved by every fixed shift in
 *  the bag. Mirrors `setup_choices`. */
export function setupChoices(role, bag, nPlayers, T, O) {
  const options = CHARACTERS[role] ? (CHARACTERS[role].setup || []) : [];
  if (options.length <= 1 || !SETUP[nPlayers]) return options.length;
  let t0 = SETUP[nPlayers][0], o0 = SETUP[nPlayers][1];
  for (const other of bag) {
    const fixed = CHARACTERS[other] ? (CHARACTERS[other].setup || []) : [];
    if (other !== role && fixed.length === 1) {
      t0 += fixed[0].townsfolk || 0;
      o0 += fixed[0].outsider || 0;
    }
  }
  let fits = 0;
  for (const m of options) {
    const t = t0 + (m.townsfolk || 0), o = o0 + (m.outsider || 0);
    if (t >= 0 && t <= T && o >= 0 && o <= O) fits++;
  }
  return Math.max(fits, 1);
}

export function worldWeight(world, state) {
  const cost = explanationCost(world, state);
  return cost === null ? 0.0 : priorWeight(world, state) * cost;
}

/** How the search should be set up for this board. */
const searchOptions = (state, allowGoodLies) => ({
  certainties: state.certainties,
  allowGoodLies,
  forced: forcedRoles(state),
  wakes: state.wakes,
  script: state.script,
  fabled: state.fabled,
});

/** Every legal world, and the ones that survive. */
export function solve(state, allowGoodLies = false,
                      maxWorlds = DEFAULT_MAX_WORLDS) {
  const all = [];
  eachWorld(state.nPlayers, state.dealtClaims(),
            searchOptions(state, allowGoodLies), world => {
    all.push(world);
    return all.length < maxWorlds;
  });
  const valid = all.filter(w => worldConsistent(w, state));
  return {all, valid};
}

/** A weight as a percentage, kept inside nought and a hundred.
 *
 * Adding a few thousand floats and dividing lands on 100.00000000000001
 * often enough to matter, and a figure over a hundred is the kind of
 * thing somebody reasonably stops trusting the rest of the answer over.
 */
const share = (value, denom) =>
  Math.min(100.0, Math.max(0.0, 100 * value / denom));

/** Weighted per-seat picture. Percentages are shares of total weight. */
export function summarize(valid, state) {
  const n = state.nPlayers;
  const weights = valid.map(w => worldWeight(w, state));
  const total = weights.reduce((a, b) => a + b, 0) || 1.0;

  const rows = [];
  for (let p = 0; p < n; p++) {
    let evil = 0, demon = 0, drunk = 0, lying = 0;
    const roles = {};
    valid.forEach((w, i) => {
      const wt = weights[i];
      const role = w.roles[p];
      roles[role] = (roles[role] || 0) + wt;
      if (isEvil(role)) evil += wt;
      if (TEAM[role] === "demon") demon += wt;
      if (believesHere(role, w.believes[p])) drunk += wt;
      if (isLying(w, state, p)) lying += wt;
    });
    rows.push({
      player: p,
      claim: state.claims[p] ?? null,
      evil_pct: share(evil, total),
      demon_pct: share(demon, total),
      drunk_pct: share(drunk, total),
      lying_pct: share(lying, total),
      roles: Object.entries(roles)
        .map(([r, v]) => [r, share(v, total)])
        .sort((a, b) => b[1] - a[1]),
    });
  }
  return rows;
}

/** Blame counts turned into shares. */
function shareOut(blame) {
  const out = {};
  for (const [night, seats] of Object.entries(blame)) {
    out[night] = {};
    for (const [seat, causes] of Object.entries(seats)) {
      const sum = Object.values(causes).reduce((a, b) => a + b, 0) || 1.0;
      out[night][seat] = Object.fromEntries(
        Object.entries(causes).map(([k, v]) => [k, v / sum]));
    }
  }
  return out;
}

/** What became of each reading, as shares of the weight. */
function readingsFrom(state, told) {
  return state.infos.map((info, idx) => {
    const weight = Object.values(told[idx]).reduce((a, b) => a + b, 0);
    return {
      index: idx, type: info.type, night: info.night, player: info.player,
      shares: weight > 0
        ? Object.fromEntries(Object.entries(told[idx])
            .map(([mark, v]) => [mark, v / weight]))
        : {},
    };
  });
}

/** Add one world's account of each night death to the running totals. */
/** The moment the report describes: now, but never before day one —
 * nobody reads the board during the first night, and by day one the Ogre
 * has picked its side. See solver.py. */
function reportPhase(state) {
  const now = state.finalPhase();
  return phaseIndex(now) >= phaseIndex("D1") ? now : "D1";
}

/** One story's share of a world, added to the per-seat totals.
 *
 * Character and side are read from the *timeline* at the moment the game
 * has reached, because after a handover the useful answer to "who is the
 * Demon" is who holds it now, not who was dealt it. Lying is read from
 * the deal, since a claim is about the whole game.
 */
function tallySeats(perSeat, world, view, state, wt, now) {
  const demons = view.demonsAt(now);
  for (let p = 0; p < perSeat.length; p++) {
    const seat = perSeat[p];
    const role = view.roleAt(p, now);
    seat.roles[role] = (seat.roles[role] || 0) + wt;
    if (inBag(state, "CultLeader") && actsAsCultLeader(view, state, p, now)) {
      // On whichever side its neighbours allow, and evenly where they
      // allow both (11.10.2026).
      const sides = cultSides(view, state, p, now);
      if (sides.has(true)) seat.evil += wt / sides.size;
    } else if (view.evilAt(p, now)) seat.evil += wt;
    if (demons.includes(p)) seat.demon += wt;
    if (believesHere(role, world.believes[p])) seat.drunk += wt;
    if (isLying(world, state, p)) seat.lying += wt;
  }
}

function tallyBlame(into, view, state, weight) {
  for (const [nightKey, victims] of Object.entries(nightDeaths(state))) {
    const night = Number(nightKey);
    const accounts = explainNight(view, state, night, new Set(victims), true);
    const total = accounts.reduce((a, b) => a + b.cost, 0);
    if (total <= 0) continue;
    for (const acc of accounts) {
      const slice = weight * acc.cost / total;
      for (const [seat, cause] of Object.entries(acc.who)) {
        into[night] = into[night] || {};
        into[night][seat] = into[night][seat] || {};
        into[night][seat][cause] = (into[night][seat][cause] || 0) + slice;
      }
    }
  }
}

/** Score every legal world.
 *
 * Nothing is stored per world except running sums and a handful of the
 * most plausible examples, so this is limited by time rather than memory.
 *
 * Blame and the Mastermind hint are worked out in the same pass, because
 * each used to walk every world again and that trebled the cost.
 */
/** Roughly how far off a sampled percentage could be, in points.
 *
 * Two standard errors of a proportion, using the effective sample size
 * rather than the number of walks — importance weighting means a thousand
 * uneven samples can carry the weight of a hundred even ones, and
 * pretending otherwise would overstate the precision.
 */
export function margin(pct, ess) {
  if (ess === null || ess === undefined) return 0.0;
  if (ess <= 1) return 50.0;
  const p = Math.min(Math.max(pct / 100.0, 0.0), 1.0);
  return 100 * 2 * Math.sqrt(Math.max(p * (1 - p), 1e-9) / ess);
}

/** A rough count of how many legal worlds are out there.
 *
 * A few hundred random walks tell a search worth walking in full from one
 * that is hopeless, and they cost a fraction of a second — much better
 * than discovering it half a million worlds in.
 */
export function pilotSize(state, allowGoodLies = false, walks = 1500,
                          rng = null) {
  let total = 0.0, walked = 0;
  sampleWorlds(state.nPlayers, state.dealtClaims(), {
    ...searchOptions(state, allowGoodLies),
    dives: walks, rng: rng || new Rng(0),
  }, (_world, standsFor) => { walked += 1; total += standsFor; });
  return walked ? total / walked : 0.0;
}

/** Probabilities from random walks instead of an exhaustive count.
 *
 * Each walk picks among whatever is open at every seat, so a world found
 * down a path stands for the product of how many ways there were to get
 * there. Carrying that weight is what makes the answer an estimate of the
 * real distribution rather than of whichever corner of the search the
 * walk happened to like.
 */
// --------------------------------------------------------------------
// Progress, for a solve running in the background (js/worker.mjs)
// --------------------------------------------------------------------

// One listener at a time: the worker sets it for the length of a job and
// clears it after. Called at most every 150 ms, so reporting costs the
// solve nothing worth measuring. `stage` lets a caller that solves many
// times over — the guesswork check — turn each run's progress into one
// figure for the whole job.
let progressListener = null, progressStage = [0, 1], progressLast = 0;

/** Listen for progress: fn(fraction between 0 and 1). null to stop. */
export function onProgress(fn) {
  progressListener = fn;
  progressStage = [0, 1];
  progressLast = 0;
}

/** Run `i` of `of` in a job that solves several times over. */
export function progressPart(i, of) { progressStage = [i, of]; }

function progress(done, total) {
  if (!progressListener || total <= 0) return;
  const now = Date.now();
  if (now - progressLast < 150) return;
  progressLast = now;
  const within = Math.min(done / total, 0.99);
  progressListener((progressStage[0] + within) / progressStage[1]);
}

export function estimate(state, allowGoodLies = false, dives = 25000,
                         keepSamples = 8, rng = null) {
  // Each world tells only a spread of a tea party's Summoner's ways (Hatter
  // stage 2, Weg 2). See solver.py.
  SUMMON_SAMPLE.k = SUMMON_SAMPLE.size;
  try {
    return estimateWorlds(state, allowGoodLies, dives, keepSamples, rng);
  } finally {
    SUMMON_SAMPLE.k = null;
  }
}

function estimateWorlds(state, allowGoodLies, dives, keepSamples, rng) {
  const n = state.nPlayers;
  const now = reportPhase(state);
  rng = rng || new Rng((Math.random() * 2 ** 32) >>> 0);

  let total = 0.0, sq = 0.0, legalSum = 0.0, validSum = 0.0, walked = 0;
  const best = [];
  // The weight of worlds a case not reckoned yet runs through (the
  // Hatter's Stufe 1). See solver.py.
  const unreckoned = {};
  const blame = {};
  const told = state.infos.map(() => ({}));
  const perSeat = Array.from({length: n}, () => ({
    evil: 0, demon: 0, drunk: 0, lying: 0, roles: {},
  }));

  TEA.told = 0;
  sampleWorlds(n, state.dealtClaims(), {
    ...searchOptions(state, allowGoodLies), dives, rng,
  }, (world, standsFor) => {
    // Enough tea parties told: stop walking (V Weg 1). See solver.py.
    if (TEA.budget !== null && TEA.told > TEA.budget
        && walked >= TEA.minDives) return false;
    walked += 1;
    progress(walked, dives);
    if (world === null) return;           // a dead end still counts as a walk
    legalSum += standsFor;

    const outcome = {};
    const {cost, changes, viable} = bestStory(world, state, outcome);
    if (cost === null) return;
    const view = changes.length ? new Timeline(world, changes) : world;
    validSum += standsFor;

    const wt = standsFor * priorWeight(world, state) * cost;
    total += wt;
    sq += wt * wt;
    const why = hatterUnreckoned(view, state);
    if (why !== null) unreckoned[why] = (unreckoned[why] || 0) + wt;
    for (const [idx, mark] of Object.entries(outcome))
      told[idx][mark] = (told[idx][mark] || 0) + wt;

    for (const [story, part] of storyShares(world, viable, state))
      tallySeats(perSeat, world, story, state, wt * part, now);
    tallyBlame(blame, view, state, wt);

    if (best.length < keepSamples) {
      best.push([wt, world]);
      best.sort((a, b) => a[0] - b[0]);
    } else if (wt > best[0][0]) {
      best[0] = [wt, world];
      best.sort((a, b) => a[0] - b[0]);
    }
  });

  const ess = sq > 0 ? (total * total) / sq : 0.0;
  const denom = total > 0 ? total : 1.0;
  const rows = perSeat.map((seat, p) => {
    const evilPct = share(seat.evil, denom);
    return {
      player: p,
      claim: state.claims[p] ?? null,
      evil_pct: evilPct,
      demon_pct: share(seat.demon, denom),
      drunk_pct: share(seat.drunk, denom),
      lying_pct: share(seat.lying, denom),
      roles: Object.entries(seat.roles).map(([r, v]) => [r, share(v, denom)])
        .sort((a, b) => b[1] - a[1]),
      margin: margin(evilPct, ess),
    };
  });

  best.sort((a, b) => b[0] - a[0]);
  return {
    legal: walked ? Math.round(legalSum / walked) : 0,
    valid: walked ? Math.round(validSum / walked) : 0,
    truncated: false, sampled: true, dives: walked, ess,
    rows, samples: best.map(([, w]) => w),
    blame: shareOut(blame), mastermind: [],
    readings: readingsFrom(state, told),
    unreckoned: unreckonedOut(unreckoned, total),
  };
}

export function analyze(state, allowGoodLies = false,
                        maxWorlds = EXACT_LIMIT, keepSamples = 8,
                        dives = 25000, rng = null) {
  // A few hundred walks say whether walking the whole thing is feasible,
  // which is much better than finding out half a million worlds in.
  const pilot = pilotSize(state, allowGoodLies);
  if (pilot > maxWorlds)
    return estimate(state, allowGoodLies, dives, keepSamples, rng);
  const n = state.nPlayers;
  const now = reportPhase(state);
  let legal = 0, valid = 0, total = 0.0, truncated = false;
  const best = [];
  const blame = {};
  const unreckoned = {};
  TEA.told = 0;
  let overBudget = false;

  const executed = Object.entries(state.executions || {})
    .map(([day, seat]) => [Number(day), seat])
    .filter(([day, seat]) => state.executionDeath(day) === seat)
    .sort((a, b) => a[0] - b[0]);
  const hanged = {};
  for (const [, seat] of executed) hanged[seat] = 0.0;

  // What became of each reading, weighed across every surviving world.
  // Worked out in the same pass, because the story that settles a world's
  // cost is the same story that says which rows held.
  const told = state.infos.map(() => ({}));

  const perSeat = Array.from({length: n}, () => ({
    evil: 0, demon: 0, drunk: 0, lying: 0, roles: {},
  }));

  eachWorld(n, state.dealtClaims(), searchOptions(state, allowGoodLies), world => {
    legal += 1;
    // Against the pilot's estimate of how many worlds there are, which is
    // a guess; held below 100 % until the walk really ends.
    progress(legal, Math.max(pilot, legal * 1.05));
    if (legal > maxWorlds) {
      // Too big to walk. Stop, and throw the partial count away — it is
      // the first corner of the tree and nothing like a fair sample.
      truncated = true;
      return false;
    }
    // The same once the tea parties, at the rate so far, would take more
    // stories than a solve may tell (V Weg 1). See solver.py.
    if (TEA.budget !== null && TEA.told && legal > 50
        && TEA.told * Math.max(pilot, legal) / legal > TEA.exactBudget) {
      overBudget = true;
      return false;
    }
    const outcome = {};
    const {cost, changes, viable} = bestStory(world, state, outcome);
    if (cost === null) return true;
    const view = changes.length ? new Timeline(world, changes) : world;

    valid += 1;
    const wt = priorWeight(world, state) * cost;
    total += wt;
    const why = hatterUnreckoned(view, state);
    if (why !== null) unreckoned[why] = (unreckoned[why] || 0) + wt;
    for (const [idx, mark] of Object.entries(outcome))
      told[idx][mark] = (told[idx][mark] || 0) + wt;

    for (const [story, part] of storyShares(world, viable, state)) {
      tallySeats(perSeat, world, story, state, wt * part, now);
      for (const [day, seat] of executed)
        if (story.demonsAt(`D${day}`).includes(seat))
          hanged[seat] += wt * part;
    }
    // Blame follows the best story, like the readings' outcomes above.
    tallyBlame(blame, view, state, wt);

    if (best.length < keepSamples) {
      best.push([wt, world]);
      best.sort((a, b) => a[0] - b[0]);
    } else if (wt > best[0][0]) {
      best[0] = [wt, world];
      best.sort((a, b) => a[0] - b[0]);
    }
    return true;
  });

  const denom = total > 0 ? total : 1.0;
  const rows = perSeat.map((seat, p) => ({
    player: p,
    claim: state.claims[p] ?? null,
    evil_pct: share(seat.evil, denom),
    demon_pct: share(seat.demon, denom),
    drunk_pct: share(seat.drunk, denom),
    lying_pct: share(seat.lying, denom),
    roles: Object.entries(seat.roles).map(([r, v]) => [r, share(v, denom)])
      .sort((a, b) => b[1] - a[1]),
    margin: 0.0,
  }));

  if (truncated || overBudget)
    return estimate(state, allowGoodLies, dives, keepSamples, rng);

  const shares = shareOut(blame);

  const hints = [];
  if (state.script.keys.includes("Mastermind") && total > 0)
    for (const [day, seat] of executed) {
      const odds = hanged[seat] / total;
      if (odds >= MASTERMIND_HINT)
        hints.push({day: day + 1, seat,
                    demon_pct: Math.round(1000 * odds) / 10});
    }

  const readings = readingsFrom(state, told);

  best.sort((a, b) => b[0] - a[0]);
  return {
    legal, valid, truncated, sampled: false, dives: 0, ess: null,
    rows, samples: best.map(([, w]) => w), blame: shares, mastermind: hints,
    readings, unreckoned: unreckonedOut(unreckoned, total),
  };
}

/** {what is not reckoned yet: its share of the weight in per cent}. */
function unreckonedOut(weights, total) {
  const out = {};
  if (total <= 0) return out;
  for (const [why, value] of Object.entries(weights))
    if (value > 0) out[why] = share(value, total);
  return out;
}

export {show};
