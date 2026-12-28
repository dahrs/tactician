# tactician

A turn-based, top-down tactics game set in real battles. You play a battle first; the debrief then shows
what the real commander decided and why the battle was won or lost. Orders are not instant: they travel
by the means of the era (a general in the front line, a messenger, horns, flags, the telegraph, radio),
so a unit can take turns to receive an order and react.

This file says *how* to work here. Two more documents go with it, and each has one job:
- `docs/SPEC.md`: *what* the game must do: the rules, the command delay, the battle data format.
  Cited as "spec §n". If the code and the spec disagree, either the code has a bug or the spec gets a
  deliberate amendment. Neither drifts silently.
- `docs/ROADMAP.md`: *what gets built, in what order*: the campaign list, the build phases, the open
  questions.

Decisions that took real investigation are recorded in `docs/adr/NNNN-title.md`.

## Decisions so far

- **Campaign by difficulty.** Each level adds at most one new unit type, one new terrain type or one
  new means of command. The battles cover as many cultures and eras as possible, ordered by
  difficulty rather than by date.
- **Tutorial: Stirling Bridge (1297).** It is short, has few units and one terrain feature (a narrow
  bridge), the plan behind the win is simple (attack when only half the enemy has crossed), and
  the Scots' signal to attack at the right moment introduces the command system. The rest of the list is in the roadmap.
- **Play first, history after.** The player commands freely from the historical deployment, forces and
  terrain. The debrief replays the real battle and explains the commander's decisions. The debrief
  never appears before the battle is over.
- **Turn-based with command delay.** An order travels from the commander to the unit, and the time it
  takes depends on the means of command, the distance and the terrain. While an order is travelling it
  is drawn on the map. Until it arrives, the unit keeps following the last order it received.
- **Offline app, phone first, then desktop.** A TypeScript web game with no server, packaged with
  Capacitor (Android first, then iOS) and Tauri (desktop). The same code runs in a local browser during
  development.

## Rules that are easy to break

- **The simulation is pure and deterministic.** `src/sim/` never touches the DOM, the clock, the network
  or `Math.random`. Pass the seeded RNG in. The same start state and the same orders always give the
  same battle, which is what makes saves, replays and tests work.
- **Rendering never changes game state.** The render and UI layers read the state and send commands.
  Only `sim/` applies them.
- **The AI follows the player's rules.** It uses the same command delay and sees only what its side
  could know. It never acts on an order before that order arrives.
- **Content is data, not code.** Battles, units, terrain and means of command are JSON files under
  `content/`, validated against a schema when they load. Balancing a battle needs no code change.
- **Every historical claim cites a source.** Each battle has a `sources.md`. Numbers we are unsure of
  (army sizes, losses) are marked as estimates with their range. If the sources disagree, say so in the
  debrief.
- **Original art and sound only**, or assets under a licence that allows it, each listed with its
  author and licence in `assets/CREDITS.md`. Nothing taken from existing games.

## Running the checks

```bash
npm run typecheck   # tsc --noEmit, strict
npm run lint        # eslint, then prettier --check
npm test            # vitest
npm run dev         # local dev server; open it on the phone over the LAN
```

These run in pre-commit and in CI (`.github/workflows/lint-and-test.yml`). A change that fails any of
them doesn't merge. Native builds (APK, desktop installers) are made in CI, not on the Pi: Google
doesn't officially publish the Android build tools for linux-arm64.

## Environment & dependencies

- Node.js and npm are **not installed yet**. Once you approve, Node goes on
  `/media/dahrs/My_passport/tactician-node`. `node_modules/` and `~/.npm` are symlinks to My_passport
  as well. Set this up before the first `npm install`.
- Every dependency is pinned in `package-lock.json`, which is committed. Before adding one, check how
  big it is, and ask. Keep the runtime small: a schema library (zod), a renderer (to be chosen by
  spike 01), Capacitor and Tauri. No game engine unless an ADR says why.
- Performance budget: a steady 60 fps on a mid-range Android phone, and a first load under 3 s from
  local files. Measure both before saying a change is done.

## Code

- TypeScript `strict`, plus `noUncheckedIndexedAccess`. No `any`: use `unknown` and narrow it. Line
  length 120.
- Every file loaded from disk (a battle, a save) is parsed with its zod schema before use. A save
  records its format version, and old saves get a migration, never a silent reset.
- Hex grid with axial coordinates `{q, r}`. Units go in names (`distanceHexes`, `delayTurns`).
- Catch broad errors only at the boundary (`src/app/`): show an error screen, log the error, and offer
  to reload the last save. `sim/` lets errors propagate. Never use an empty `catch`.
- Naming: functions are `camelCase` and start with a verb (`resolveCombat`, `deliverOrders`). Types and
  classes are `PascalCase`, constants `UPPER_SNAKE_CASE`, files `kebab-case.ts`.
- Comments explain *why*, especially the history behind a rule ("pikes: no charge bonus against them
  from the front").

## Tests

- `tests/unit/` mirrors `src/` one-to-one. Name each test after the behaviour it checks
  (`deliverOrders keeps the old order until the messenger arrives`).
- `tests/replays/`: whole battles replayed from a recorded start state and order log, checked against
  the recorded outcome. Record a replay by playing the battle; never write one by hand. A rules change
  that alters a replay's outcome must explain why in the commit message.
- Every battle has at least one replay where its historical plan wins and one where an obvious mistake
  loses.

## Project layout

```
src/
  sim/       rules: map, units, orders, command delay, combat, victory, AI. Pure.
  content/   zod schemas and loaders
  render/    drawing the map, units and orders in flight
  ui/        touch and mouse input, HUD, menus, debrief screen
  app/       start-up, saves, error boundary
content/battles/NN-slug/   battle.json, debrief.md, sources.md
assets/      art and sound, with CREDITS.md
tests/unit/, tests/replays/
spikes/      experiments, never imported by src/
docs/        SPEC.md, ROADMAP.md, adr/
```

- `sim/` imports nothing from `render/`, `ui/` or `app/`.
- A new battle means a folder in `content/battles/`, its replays, its sources and its line in the
  roadmap's campaign list. Build the tutorial completely before starting a second battle.
- Changing the structure, the tooling or the setup steps means updating `README.md` in the same change.
