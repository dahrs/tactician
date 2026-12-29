# tactician roadmap

What gets built, in what order, and why. The rules are in `docs/SPEC.md`; working rules are in
`CLAUDE.md`. Tick each item off as it lands. When a decision here is settled, record it in `docs/adr/`
and link the ADR from this file.

## Principle: test the risky idea first, build one battle completely

The idea most likely to fail is **command delay** (spec §5): waiting for a messenger could feel tense or
it could feel annoying. So the first thing built is a cheap prototype of it, before any tooling. After
that, the tutorial is built completely (rules, screen, AI, debrief, tests, packaging) before a second
battle is started. It proves the whole pipeline and becomes the template for every other battle.

## Phase 0: Paper prototype of command delay (spec §2, §5, §12)

No install, no code.

- [x] A printable prototype: `spikes/01_command_delay/` (map, counters, rules, player aid, rosters,
      order slips, playtest log, and a solo plan for the English). Its values are in `prototype.json`.
- [x] Simulate the rules first (`spikes/01_command_delay/sim.py`): the English solo plan against fixed
      Scots strategies, hundreds of seeded games each, to tune balance and length before anyone plays.
- [x] Adjust the values until a game takes about 10 turns and the historical plan usually wins without
      being the only way to win. Recorded in `docs/adr/0001-command-delay-values.md` (proposed).
- [ ] Play it at least 3 times, with each side played once by a person, or solo against the English plan.
- [ ] Note for each game: how many turns it lasted, how long it took, how many times a delay changed a
      decision, and every moment that felt frustrating rather than tense. The simulation can't tell
      whether the delay *feels* tense; only these games can.
- [ ] Accept or amend ADR 0001 from the playtests, and update spec §5–§7 to match.

## Phase 1: Skeleton (ask before installing)

- [ ] Install Node.js on `/media/dahrs/My_passport/tactician-node`, and symlink `node_modules/` and
      `~/.npm` to My_passport. Estimated 150–250 MB in all.
- [ ] `package.json`, `package-lock.json`, TypeScript (strict), ESLint, Prettier, Vitest, Vite.
- [ ] `.pre-commit-config.yaml` and `.github/workflows/lint-and-test.yml`.
- [ ] An empty app that opens in a browser on the Pi and on the phone over the LAN.
- [ ] Update `README.md` with the setup steps.

## Phase 2: The simulation (spec §1–§8, §13)

All in `src/sim/` and `src/content/`, with no screen yet. Tested from the start.

- [ ] Zod schemas for `rules.json` and `battle.json` (spec §10), with `content/rules.json` filled in
      from the paper prototype.
- [ ] Hex maths: distance, neighbours, line of sight, cheapest path.
- [ ] `GameState`, `Command` and `step()`, with the seeded RNG and the state hash (spec §1).
- [ ] The turn structure, movement, orders and the means of command (spec §2, §3, §5).
- [ ] Combat, morale and victory (spec §6–§8).
- [ ] Saves and the replay format (spec §13), and a command-line tool that plays a battle from a
      command log, to record the first replays.

## Phase 3: Screen and controls (spec §5.2 display rules)

- [ ] **Spike `spikes/02_renderer/`:** draw the Stirling Bridge map with 25 units and moving messengers
      in plain Canvas 2D, PixiJS and Phaser. Measure frames per second and load time on a mid-range
      Android phone, and the bundle size. Result: `docs/adr/0002-renderer.md`.
- [ ] Drawing the map, units, orders in transit and the combat log.
- [ ] Touch controls (tap to select, drag to order, pinch to zoom) and mouse controls. Touch targets at
      least 44 px. Sides told apart by shape as well as colour.
- [ ] Portrait layout first, landscape and desktop after.

## Phase 4: The tutorial, complete (spec §9, §11, §12)

- [ ] Check every historical claim in spec §12 against sources, and write
      `content/battles/00-stirling-bridge/sources.md`.
- [ ] `battle.json`, `history.json`, `debrief.md`.
- [ ] The English AI plan, starting from what Warenne and Cressingham did.
- [ ] The tutorial prompts (spec §12, "steps of the tutorial").
- [ ] The debrief screen.
- [ ] Replays: the historical plan wins; attacking before the English cross loses (`CLAUDE.md`,
      "Tests").
- [ ] Play-test with someone who has never seen the game, and note where they got stuck.

## Phase 5: Packaging, Android first

- [ ] **Spike `spikes/03_packaging/`:** build the tutorial as an Android app with Capacitor and with
      Tauri 2. Compare the app size, start-up time, the CI build time and how much each needs to
      install. Result: `docs/adr/0003-app-packaging.md`.
- [ ] An Android build in CI (the Android build tools don't officially run on linux-arm64), installed
      on the phone.
- [ ] Saves kept in the app's storage, and working offline.

## Phase 6: The campaign, one battle at a time

The order of each new battle: research and sources, the spec section for whatever it introduces, the
data, the AI plan, the debrief, the replays, then a play-test.

### Campaign list (draft)

Each level adds one new thing (`CLAUDE.md`, "Campaign by difficulty"). The list is ordered by difficulty
and chosen to cover many cultures and eras. Every entry is to be checked: are the sources good enough,
and does the battle actually teach its idea at this scale?

| # | battle | year | sides | introduces | the lesson |
|---|---|---|---|---|---|
| 0 | Stirling Bridge | 1297 | Scotland, England | basics: move, hold, attack; bridge and marsh; voice, signal, messenger | strike when the enemy is split by a chokepoint |
| 1 | Marathon | 490 BC | Athens and Plataea, Persia | ranged units (archers) | cross the zone of fire fast; strong wings |
| 2 | Cannae | 216 BC | Carthage, Rome | facing and flanks | let the centre give way, close the wings |
| 3 | Ain Jalut | 1260 | Mamluks, Mongols | hidden units (ambush in hills) | lure the enemy with a false retreat |
| 4 | Agincourt | 1415 | England, France | fatigue (armour in mud) | let the ground fight for you |
| 5 | Nagashino | 1575 | Oda–Tokugawa, Takeda | firearms and field fortifications | volleys from behind cover |
| 6 | Austerlitz | 1805 | France, Austria and Russia | subordinate commanders (corps) | offer a weak point, strike the centre |
| 7 | Isandlwana | 1879 | Zulu Kingdom, Britain | wide encirclement over long distances | the horns of the buffalo |
| 8 | Adwa | 1896 | Ethiopia, Italy | night march and mountains | defeat columns that have lost contact |
| 9 | Tannenberg | 1914 | Germany, Russia | telegraph and radio, and intercepted messages | use what the enemy tells you by mistake |

To consider as well: Kadesh (1274 BC, chariots), the Red Cliffs (208, fire), Hastings (1066, a false
retreat, which overlaps with Ain Jalut), Otumba (1520), Panipat (1526, artillery and wagons).

## Open questions

- **Q1 Fog of war.** Should the tutorial hide enemy units that can't be seen? It would make orders and
  messengers matter more, but it is harder to learn. Proposal: none in the tutorial, introduced with
  hidden units at level 3.
- **Q2 Facing in the tutorial.** Not needed at Stirling Bridge. Proposal: introduce it at Cannae.
- ~~**Q3 Lost messengers.**~~ Settled 2026-12-28: a messenger is lost only when the enemy cuts off
  every path; its type (speed, terrain, passing enemy lines) depends on era and culture. See spec §5.3.
- **Q4 Languages.** For now everything is in English (decided 2026-12-28). Revisit before Phase 3, when
  the first screen text is written.
- **Q5 Difficulty settings.** One difficulty per level, or a choice (more time, slower enemy messengers)?
- **Q6 Who plays the other side.** Only the AI, or also two players on one phone (hot seat)?
- **Q7 Capacitor or Tauri 2 for everything.** Settled by spike 03 (Phase 5).
- **Q8 Art style.** A map like an old engraving, flat modern icons, or classic wargame counters? Decide
  before Phase 3.
