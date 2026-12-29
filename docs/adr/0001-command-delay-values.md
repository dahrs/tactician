# 0001 Command delay and tutorial values

- Status: proposed (from simulation; to be accepted or amended after the human playtests, roadmap Phase 0)
- Date: 2026-12-28

## Context

The tutorial (spec §12) must teach one idea: let the enemy commit part of its army across a chokepoint,
then strike. Its rules are only right if, with the English following the solo plan:
- the historical plan (wait, then signal at about the right moment) usually wins;
- an obvious mistake (attacking at once, or never attacking) usually doesn't;
- a game lasts about 10–15 turns.

People can't play hundreds of games, so `spikes/01_command_delay/sim.py` plays the paper rules
automatically. The English follow the solo plan, and the Scots follow a fixed strategy. Each figure below
comes from 300 seeded games per strategy, unless marked otherwise.

## Options

**First draft (the first printed prototype).** Attacking at once won 100 % of games, and games lasted
about 4 turns. Two causes:
- Cavalry crossed the bridge and the whole causeway in one turn, passing through friendly units. There
  was never a column to catch.
- Cressingham, a commander, parked at the end of the causeway and blocked everyone behind him.

**Rule changes tried, in order** (100 games each):

| change | early attack wins | best signal wins | turns |
|---|---|---|---|
| first draft | 100 % | 100 % | 4 |
| bridge: entering it ends the move, and no passing on the bridge or causeway | 100 % | 100 % | 7–12, but jams |
| commanders don't count for stacking | 99 % | 100 % | 5–7 |
| Warenne recalls the vanguard if attacked with fewer than 4 across | 100 % | 100 % | 6–7 |
| the Scots count only losses among units that crossed (as first proposed in the spec) | 57 % | 99 % | 6–10 |

**Victory thresholds** (60 games each; Scots win %):

| English need / Scots need | early | signal at 3 | at 4 | at 5 | at 6 | never | turns |
|---|---|---|---|---|---|---|---|
| 3 units / 12 steps | 53 | 96 | 45 | 20 | 1 | 0 | 5–7 |
| 4 units / 12 steps | 53 | 98 | 88 | 68 | 50 | 15 | 7–8 |
| 4 units / 16 steps | 25 | 90 | 80 | 60 | 36 | 11 | 8–9 |
| 5 units / 14 steps | 35 | 91 | 81 | 71 | 51 | 28 | 8–11 |
| **5 units / 16 steps** | **25** | **90** | **80** | **66** | **40** | **23** | **9–13** |

## Decision

1. **The bridge is narrow.** Entering it ends a unit's move, and no unit passes another on the bridge or
   the causeway. Historically the bridge took about two horsemen abreast, and this rule is what makes a
   column that can be caught.
2. **Commanders don't count for stacking.** A commander shares a hex with one unit, retreats with it, and
   dies with it. He can be attacked only when alone.
3. **Riders can always enter their own unit's hex,** even when it's in an enemy zone of control.
   Otherwise a unit in contact could never get new orders.
4. **The English plan reacts.** If the Scots attack while fewer than 4 English units have crossed,
   Warenne calls the attack off (spec §9).
5. **Victory:**
   - the Scots win when the English units that crossed have lost 16 steps;
   - the English win when 5 English units stand in good order on the firm ground north of the marsh.

With all of these, 300 games per strategy:

| Scots strategy | Scots win | English win | draw | turns | riders cut off |
|---|---|---|---|---|---|
| signal when 2 have crossed | 89 % | 0 % | 11 % | 8.7 | 3.2 |
| signal when 3 have crossed | 89 % | 0 % | 11 % | 9.1 | 3.4 |
| signal when 4 have crossed | 80 % | 0 % | 20 % | 9.8 | 2.5 |
| signal when 5 have crossed | 63 % | 3 % | 33 % | 10.8 | 2.4 |
| signal when 6 have crossed | 44 % | 19 % | 37 % | 11.1 | 2.0 |
| signal when 7 have crossed | 36 % | 39 % | 26 % | 10.3 | 1.4 |
| attack at once | 21 % | 0 % | 79 % | 13.6 | 2.2 |
| never attack | 20 % | 55 % | 25 % | 10.6 | 1.3 |

The signal takes effect one Scots phase after it is given. "Signal when 3 have crossed" therefore means
striking when about 4 of the 9 English units are across, close to the historical "about half". Waiting
longer costs more and more, and attacking at once mostly ends in a draw. Riders are cut off 1–3 times a
game, so the order delay is part of most games.

## Consequences

- The tutorial's rules now depend on the bridge rule and on the English plan's recall. The game's AI
  (Phase 4) must reproduce both, or the balance changes.
- Two gaps remain against the Phase 0 targets:
  - games last 9–14 turns, a little under the 10–15 target;
  - the best moment to signal is a little earlier than "half across".

  Both are acceptable for a tutorial, and the playtests may move them.
- The simulation can't tell whether waiting for orders feels tense or annoying. That is still the job of
  the human playtests. Revisit this ADR if they show that:
  - the delay feels frustrating;
  - people find a winning strategy the simulation doesn't try;
  - or the English solo plan feels nothing like a real opponent.
