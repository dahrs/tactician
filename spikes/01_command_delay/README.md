# Spike 01: command delay, on paper

Roadmap, Phase 0. A printable version of the tutorial battle (spec §12), to find out whether waiting for
orders makes the game tense or just annoying, and to tune the first values before any code is written.

| file | what it is |
|---|---|
| `prototype.json` | every value: map, terrain, units, riders, signal, combat table, victory |
| `build.py` | turns `prototype.json` into `prototype.html` (Python 3, standard library only) |
| `prototype.html` | the six pages to print |

## Printing

Open `prototype.html` in a browser and print it on A4, **landscape**, at **100 %** ("actual size", not
"fit to page"), with background graphics on. The pages are: the map, the counters and order slips, the
rules, the player aid, the rosters, and the playtest log. Print the counters on card if you can. For a
bigger map, print page 1 on A3 at 141 %.

## Changing a value

Edit `prototype.json`, run `python3 build.py`, and print again. When the playtests settle the values,
record them in `docs/adr/0001-command-delay-values.md` and update spec §5–§7.

## Rulings made for the prototype

The spec left some rules open; the prototype settles them as below, and the spec now says the same:
modifiers are written from the attacker's side; marsh makes a unit disordered; the signal arrives at the
side's next Delivery step; *advance* is a new order; and victory uses fixed step counts.
