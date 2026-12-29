# tactician specification

What the game must do: its rules, its data and its invariants. Code cites sections as "spec §n". *How*
the code is written is in `CLAUDE.md`; *what gets built when* is in `docs/ROADMAP.md`.

This version covers only what the tutorial needs (§12). Rules for later battles (ranged fire, facing,
fog of war, fatigue) get their own sections when their battle is built. Each number below is a starting
value to be tuned by the paper prototype (roadmap, Phase 0). Numbers live in `content/rules.json` and
in each battle's `battle.json` (§10). When this file and the content disagree, the content wins and this
file is updated.

## §0 Conventions

- **Map:** hexes with pointy tops and axial coordinates `{q, r}`. Distance is measured in hexes.
- **Scale:** each battle sets `metersPerHex` and `minutesPerTurn`. All rules are written in hexes and
  turns, so they work at any scale. The scale appears in the UI ("1 turn ≈ 10 min").
- **Sides:** a battle has exactly two sides. Each side has one or more commanders and a list of units.
- **Strength** is counted in **steps**, never in men. A battle maps steps to men only for display
  (`menPerStep`), because historical numbers are uncertain (§11).

## §1 State and determinism

- `GameState` holds everything: the map, units, orders in transit, the turn number, the active side, the
  RNG state and the event log. It is plain data that can be serialised to JSON.
- The simulation is a pure function: `step(state, command) → state`. A `Command` is one player or AI
  action (issue an order, end the phase). Nothing else changes the state.
- Randomness comes only from the seeded RNG stored in the state. The same seed and the same commands
  always give the same battle.
- After each turn, the simulation records a hash of the state. Replays (§13) compare these hashes.

## §2 Turn structure

A battle lasts up to `turnLimit` turns. Within each turn, the sides take their phases one after the
other, with the side that has the initiative going first (it's set per battle). A side's phase:

1. **Command:** the side's player or AI issues orders (§5). Orders leave from the commander now. They
   reach units later.
2. **Delivery:** every order of this side that is in transit moves forward. An order that arrives
   replaces the unit's current order.
3. **Action:** each of this side's units carries out its current order: it moves (§3), then attacks if
   the order says so (§6).
4. **Morale:** check every unit on both sides that took losses during this phase (§7).
5. **Victory:** check the battle's conditions (§8). If they are met, the battle ends.

The player can always see which phase it is and which orders are still in transit.

## §3 Map, terrain and movement

Terrain types needed for the tutorial (their costs and effects are in `content/rules.json`):

| terrain | move cost | effect |
|---|---|---|
| open | 1 | none |
| hill | 2 | attacks on a unit here −1 column (§6); blocks line of sight beyond it; a unit on a hill sees over the units around it |
| marsh | 3 for foot, cavalry may not enter | a unit in marsh is disordered while it stays there (§4) |
| river | impassable | none |
| bridge | 1 | narrow: entering it ends a unit's move, and no unit passes another on it; a unit on it attacks at −1 column and is attacked at +1 |
| causeway | 1 | a road across marsh: units on it ignore the marsh; single file, so no unit passes another on it |

- Each unit type has a movement allowance in move points per turn. Entering a hex costs the cost of that
  hex's terrain.
- **Stacking:** one unit per hex. A unit may pass through a friendly unit's hex, except on the bridge and
  the causeway, but may not stop there. Commanders don't count for stacking (§4).
- **Zone of control:** the hexes next to an enemy unit (commanders have none). A unit that enters one
  stops there. A unit that starts its move in one may move away, but stops again if it enters another.
- A unit may always move at least 1 hex into terrain it is allowed to enter.
- Line of sight runs between hex centres. It is blocked by hills, and by units when the observer is not
  higher than them.

## §4 Units

A unit has a `type`, its `side`, `strengthSteps` (current and starting), `morale` (0 to 10), a
`cohesion` state (`ordered`, `disordered` or `routing`) and its current order.

Unit types for the tutorial (values in `content/rules.json`):

| type | move | attack | defence | notes |
|---|---|---|---|---|
| spear foot | 3 | 2 | 3 | cavalry attacking it: −1 column |
| foot | 3 | 2 | 2 | |
| heavy cavalry | 6 | 4 | 2 | +1 column when charging (it moved 2+ hexes over open ground this phase before attacking); may not enter marsh |
| commander | 6 | 0 | 1 | issues orders (§5); never attacks; may share a hex with one unit of its side, retreats with it and dies if it is destroyed; can be attacked only when alone; if destroyed, its side's morale drops (§7) |

A unit is `disordered` while its morale is 3 or less (§7), or while it stands in marsh. A disordered unit
attacks at −1 column and is attacked at +1. In the tutorial, disorder from low morale doesn't recover.

## §5 Orders and command

This is the core of the game. An order is useless until it arrives, and it may arrive too late.

### §5.1 Orders

| order | the unit... |
|---|---|
| move to `hex` | moves toward the hex along the cheapest path, then holds |
| attack `hex` or `unit` | moves toward the target and attacks it when it is next to it |
| advance | attacks the nearest enemy unit, by the cheapest path |
| hold | stays where it is; attacks on it are at −1 column if it hasn't moved this phase |
| withdraw to `hex` | moves away, avoiding enemy zones of control where it can |
| wait for `signal`, then `order` | holds until the named signal reaches it, then carries out the order |

An order with nothing left to do (it has reached its hex, its target is destroyed) becomes `hold`. A
unit keeps its current order until a new one arrives. A routing unit ignores every order (§7).

### §5.2 Means of command

Each side has a set of **means of command**, defined per battle. An order travels from the commander
who issued it to the unit by one of these means. The player chooses the means when they issue it.

| means | range | delay | limits |
|---|---|---|---|
| voice | units 0–1 hex from the commander | arrives in the same phase | none |
| signal (horn, drum, flag) | `signalRangeHexes` from the commander when it is given; flags also need line of sight | at the side's next Delivery step | carries only signals the battle defines in advance (`"attack"`, `"withdraw"`); a unit acts on one only if its order is `wait for signal` |
| messenger | anywhere a path exists | the messenger is a marker that moves along the cheapest path at the speed of its messenger type (§5.3) | lost only if it is cut off (§5.3) |

Later eras add more means (telegraph, field telephone, radio), each with its own range, delay and way
to fail. Every means is defined in data (§10), not in code.

- Orders in transit are drawn on the map: a messenger as a moving marker with the path left to travel,
  and a signal as a ring spreading from the commander.
- A side may set up conditional orders before the battle (`wait for signal`). The tutorial teaches this.
- The AI uses exactly the same rules. It can't see the player's orders in transit; it sees the
  messengers on the map, as the player sees its messengers.

### §5.3 Messengers

A messenger is never lost by chance. It is lost only when the enemy cuts it off.

- **Messenger types are data.** Each side of each battle names its messenger types in `battle.json`
  (§10), according to its era and culture: a runner, a rider, a chariot, a boat, a dispatch rider on a
  motorcycle. Each type sets:
  - `speedHexes`: the movement points it spends per phase;
  - `moveCosts`: what each terrain costs it, with `null` where it can't go (a rider can't cross marsh; a
    runner or a swimmer can cross a river that a rider can't);
  - `passesEnemyZoc`: whether it can slip through hexes next to enemy units (a lone runner by night may;
    a mounted rider may not). It never passes through a hex an enemy unit occupies.
- **Pathfinding:** each phase, before it moves, the messenger recomputes its cheapest path to the
  receiving unit's current hex. It avoids every hex its type can't enter, every hex an enemy unit
  occupies, and, unless its type passes through them, the enemy's zones of control. The receiving unit's
  own hex is always allowed, even when it is in an enemy zone of control.
- **Intercepted:** if no such path exists, the messenger is lost and the order with it, and its
  commander is told one phase later. This happens when the enemy surrounds the receiving unit, or holds
  every crossing between the two. If a path exists, however long, the messenger takes it.
- A messenger is not a unit: it doesn't fight, doesn't block movement, and has no zone of control.

## §6 Combat

When a unit attacks a unit next to it:

1. Start from the column `attack − defence`, using the two unit types' values. Every shift below is
   written from the attacker's side: + helps the attacker, − helps the defender.
2. Apply every column modifier from terrain (§3), unit types (§4), cohesion (§4) and orders (§5.1).
   Modifiers add up. The column is capped between −3 and +3.
3. Roll the seeded RNG: a number from 1 to 6. The results table in `content/rules.json` gives, for each
   column and roll, the steps the attacker loses, the steps the defender loses, and whether the defender
   must retreat 1 hex.
4. A defender that must retreat but cannot (every hex behind it is blocked by an enemy, impassable
   terrain or a zone of control) loses 1 more step instead. **A unit with nowhere to go is destroyed
   bit by bit.** That is the lesson of Stirling Bridge.
5. If the defender leaves its hex, the attacker may advance into it.

Every combat writes an event to the log, with the column, the roll and the result, so the player can see
why it happened.

## §7 Morale and rout

- A unit that loses steps loses the same amount of morale. A unit attacked while `disordered` loses 1
  more.
- When its side's commander is destroyed, each unit of that side loses 2 morale.
- A unit at morale 3 or less becomes `disordered`. At 0 it becomes `routing`. A routing unit moves its
  full allowance away from the nearest enemy each phase, and leaves the map if it reaches an edge
  (it then counts as destroyed for victory, §8). It cannot recover in the tutorial.
- A routing unit that can't move any further surrenders and is destroyed.

## §8 Victory

Each battle sets its conditions in `battle.json`. A condition can be:

- a share of the enemy's starting steps destroyed or routing,
- a hex or area held at the end of a given turn,
- an enemy commander destroyed.

The battle ends when either side meets its condition, or when `turnLimit` is reached. The result is a
win, a draw or a loss, and it includes the steps each side lost, so the debrief can compare them with
history.

## §9 AI

- The AI for each side of each battle is a **plan** defined in `battle.json`: a list of objectives with
  priorities and conditions ("cross the bridge in column", "if more than half our steps are north of
  the river, attack the hill").
- Plans start from what the real commander did. The seed adds small variations (in timing and choice of
  target) so that two playthroughs are not identical.
- The AI issues its orders through §5 like the player, with the same delays.
- A plan reacts as a careful commander would, not only as the real one did. In the tutorial, if the Scots
  attack while fewer than 4 English units have crossed, Warenne calls the attack off. That keeps an early
  attack from winning, so the player learns to wait.

## §10 Battle data

Each battle is a folder `content/battles/NN-slug/`:

```
battle.json    the map, the sides, units, means of command, victory, AI plans, scale
history.json   the historical battle as an order log, played through the same rules (§11)
debrief.md     the text of the debrief, with its decision points tied to turns
sources.md     the sources for every historical claim, with estimates and disagreements
```

`battle.json` holds at least: `id`, `title`, `date`, `place`, the two `sides` (with their names,
cultures, commanders and units with their starting hexes), `map` (its size and one terrain code per
hex), `metersPerHex`, `minutesPerTurn`, `menPerStep`, `turnLimit`, `initiative`, `meansOfCommand` and `messengerTypes` (§5.3) per
side, `signals`, `victory`, `aiPlans`, and `introduces`: the new unit, terrain or means of command that
this battle teaches (`CLAUDE.md`, "Campaign by difficulty").

Every file is parsed with its schema when it loads. A battle that fails validation doesn't start, and
the error names the file and the field.

## §11 Debrief

- The debrief opens only after the battle has ended (`CLAUDE.md`).
- It shows the player's battle and the historical battle side by side, turn by turn. The historical
  battle is `history.json` played through the same rules. That keeps it honest: if history can't be
  reproduced with our rules, the rules are wrong.
- At each decision point the debrief stops and explains what the real commander knew, what they
  decided and why, then shows what the player did at the same moment.
- It ends with a comparison: the result, the losses, and how long the battle took.
- Uncertain facts are shown as uncertain ("estimates range from X to Y").

## §12 Tutorial: Stirling Bridge, 11 September 1297

**Why this battle:** short, few units, one terrain feature, and a plan that is easy to grasp. All
historical details below are to be checked against `sources.md` before the battle is built (roadmap,
Phase 4).

- **Sides:** the Scots, under William Wallace and Andrew Moray, on the high ground north of the River
  Forth (Abbey Craig). The English, under John de Warenne, Earl of Surrey, with Hugh de Cressingham, on
  the south bank.
- **Map:** the River Forth runs across the map. One narrow wooden bridge crosses it. On the north side, a
  causeway runs from the bridge across marshy ground inside a loop of the river to firm ground below
  the hill.
- **Units, roughly 8 to 12 per side:**
  - Scots: spear foot and a commander, plus a few cavalry, which are optional and come later in the
    tutorial.
  - English: heavy cavalry, foot and two commanders. Cressingham crosses with the vanguard, and
    Warenne stays on the south bank.
- **Means of command:**
  - Scots: voice, and one signal, `"attack"`.
  - English: voice and mounted messengers. A rider can't cross the river except by the bridge, so once
    the Scots hold the north end, Warenne can't send orders to the units that have crossed.
- **The plan to win:** set every Scots unit to `wait for signal, then attack` the end of the causeway.
  Wait until about half the English have crossed, then give the signal. The English across the river
  can neither be reinforced nor retreat over the crowded bridge (§3, §6 step 4).
- **The historical English choices the debrief explains:** crossing in column over the bridge, and not
  taking the suggested ford upstream to outflank the Scots. That suggestion is attributed to Sir
  Richard Lundie, which needs to be checked.
- **Steps of the tutorial,** each with one prompt:
  1. Select a unit and move it.
  2. Hold on the hill.
  3. Give an order by voice, then see a messenger take time to arrive.
  4. Set up `wait for signal`.
  5. Choose when to give the signal.
  6. Read the debrief.
- **Victory** (prototype values, `spikes/01_command_delay/prototype.json`), checked at the end of each
  turn:
  - Scots: the English units that crossed to the north bank have lost 16 or more steps, counting routing
    units' steps.
  - English: 5 or more English units, not disordered or routing, on firm ground north of the marsh.
  - Both in the same turn, or neither by the turn limit: a draw.
  - Only crossed units count, and 16 is far more than the vanguard holds (9 steps), so attacking before
    many units have crossed rarely wins. Values chosen by simulation: `docs/adr/0001-command-delay-values.md`.

## §13 Saves and replays

- A save holds `formatVersion`, the battle `id` and its content hash, the seed, and the command log. A
  snapshot of the state can be added to load faster, but the log is the source of truth.
- A save from an older `formatVersion` is migrated. If its battle's content hash has changed, the game
  warns the player and plays the log on the new content.
- A replay is a save plus the expected state hash after each turn and the expected result. Replays live
  in `tests/replays/`. They are recorded by playing, never written by hand (`CLAUDE.md`, "Tests").
