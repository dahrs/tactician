# Spike 01: command delay, on paper

Roadmap, Phase 0. A printable version of the tutorial battle (spec §12), to find out whether waiting for
orders makes the game tense or just annoying, and to tune the first values before any code is written.

| file | what it is |
|---|---|
| `prototype.json` | every value: map, terrain, units, riders, signal, combat table, victory |
| `build.py` | turns `prototype.json` into `prototype.html` (Python 3, standard library only) |
| `prototype.html` | the six pages to print |
| `icons.json` | the icon silhouettes used on the counters, with their authors and licence |
| `sim.py` | plays the same rules automatically, to check balance and length (standard library only) |

## Printing

Open `prototype.html` in a browser and print it on A4, **landscape**, at **100 %** ("actual size", not
"fit to page"), with background graphics on. The pages are: the map, the counters and order slips, the
rules, the player aid, the rosters, and the playtest log. Print the counters on card if you can. For a
bigger map, print page 1 on A3 at 141 %.

## Changing a value

Edit `prototype.json`, run `python3 sim.py` to see what it does to balance (about 10 minutes for 300 games
per strategy on the Pi; `--games 50` for a quick look), then `python3 build.py`, and print again.
`python3 sim.py --trace historical-3` prints one game turn by turn.

## Simulation results

The current values come from simulated games. Signalling when 3–4 English units have crossed wins 80–89 %
of games, attacking at once wins 21 % (it mostly ends in a draw), and games last about 9–11 turns. The
details, and the rule changes that got there, are in `docs/adr/0001-command-delay-values.md`. The
simulation tests balance, not feel: the playtest log is still the real test.

## Rulings made for the prototype

The spec left some rules open. The prototype settles them as below, and the spec now says the same:
- modifiers are written from the attacker's side;
- marsh makes a unit disordered;
- the signal arrives at the side's next Delivery step;
- *advance* is a new order;
- the bridge is single file and ends a move;
- commanders don't count for stacking;
- riders may enter their own unit's hex;
- the English plan recalls an early-attacked vanguard;
- victory uses fixed step and unit counts.

## Look

Flat colours ordered by height: deep blue river, light blue ford, teal marsh, green open ground, orange
hill. The causeway is yellow and the bridge brown. The map has no hex numbers: each counter is printed
faintly on its start hex, and the rules name places (the bridge, the causeway, the south bank) instead.

Counters carry a silhouette of what they are: pikeman (spear foot), swordsman (foot), knight (heavy
cavalry), banner (commander), plus the unit's number or commander's initial. Riders are scrolls, the
signal a horn, disordered a broken shield, routing a fleeing man. Scots counters are filled blue, English
ones white with a red edge, so the sides stay apart in black and white. The icons come from game-icons.net
under CC BY 3.0 (`icons.json`, `assets/CREDITS.md`).
