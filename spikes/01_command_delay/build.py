"""Builds the printable paper prototype (roadmap, Phase 0) from prototype.json.

Run `python3 build.py`; it writes prototype.html next to this file. Print it on A4, landscape, at 100 %
scale ("actual size"), with background graphics on. Standard library only.
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
HEX_W_MM = 16.5  # flat-to-flat width; a 12 mm counter fits inside
HEX_R_MM = HEX_W_MM / math.sqrt(3)
COUNTER_MM = 12.0

TERRAIN_FILL = {
    "open": "#f6f2e4",
    "hill": "url(#hill)",
    "marsh": "url(#marsh)",
    "river": "url(#river)",
    "ford": "url(#ford)",
    "bridge": "url(#bridge)",
    "causeway": "url(#causeway)",
}

Hex = tuple[int, int]


def load_data() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((HERE / "prototype.json").read_text(encoding="utf-8"))
    return data


def build_terrain(data: dict[str, Any]) -> dict[Hex, str]:
    """Return the terrain of every hex. Later layers override earlier ones (marsh, then lists)."""
    m = data["map"]
    terrain: dict[Hex, str] = {(c, r): m["default"] for c in range(m["cols"]) for r in range(m["rows"])}
    marsh = m["terrain"]["marsh"]
    for c in range(marsh["cols"][0], marsh["cols"][1] + 1):
        for r in range(marsh["rows"][0], marsh["rows"][1] + 1):
            terrain[(c, r)] = "marsh"
    for kind in ("hill", "river", "causeway", "bridge", "ford"):
        for c, r in m["terrain"][kind]:
            terrain[(c, r)] = kind
    return terrain


def hex_centre(c: int, r: int, ox: float, oy: float) -> tuple[float, float]:
    # Odd rows are shifted right by half a hex ("odd-r" offset layout, pointy tops).
    x = ox + HEX_W_MM / 2 + c * HEX_W_MM + (HEX_W_MM / 2 if r % 2 else 0.0)
    y = oy + HEX_R_MM + r * 1.5 * HEX_R_MM
    return x, y


def hex_points(x: float, y: float) -> str:
    pts = []
    for k in range(6):
        a = math.radians(-90 + 60 * k)
        pts.append(f"{x + HEX_R_MM * math.cos(a):.2f},{y + HEX_R_MM * math.sin(a):.2f}")
    return " ".join(pts)


def hex_id(c: int, r: int) -> str:
    return f"{c:02d}{r:02d}"


SVG_DEFS = """
<defs>
  <pattern id="hill" width="2.2" height="2.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="2.2" height="2.2" fill="#e3d3ad"/><line x1="0" y1="0" x2="0" y2="2.2" stroke="#b39a64" stroke-width="0.35"/>
  </pattern>
  <pattern id="marsh" width="4" height="3" patternUnits="userSpaceOnUse">
    <rect width="4" height="3" fill="#dbe8d2"/>
    <path d="M0.6 2.2 h1.6 M1.4 2.2 v-1 M0.9 2.2 l-0.3 -0.7 M1.9 2.2 l0.3 -0.7" stroke="#5f8a55" stroke-width="0.25" fill="none"/>
  </pattern>
  <pattern id="river" width="4" height="2" patternUnits="userSpaceOnUse">
    <rect width="4" height="2" fill="#a9cbe6"/>
    <path d="M0 1 q1 -0.6 2 0 t2 0" stroke="#5e93bf" stroke-width="0.3" fill="none"/>
  </pattern>
  <pattern id="ford" width="2.4" height="2.4" patternUnits="userSpaceOnUse">
    <rect width="2.4" height="2.4" fill="#c2dbee"/><circle cx="1.2" cy="1.2" r="0.45" fill="#7a8f9e"/>
  </pattern>
  <pattern id="bridge" width="1.6" height="1.6" patternUnits="userSpaceOnUse">
    <rect width="1.6" height="1.6" fill="#b88a5a"/><line x1="0" y1="0.8" x2="1.6" y2="0.8" stroke="#6b4a2a" stroke-width="0.3"/>
  </pattern>
  <pattern id="causeway" width="2" height="2" patternUnits="userSpaceOnUse">
    <rect width="2" height="2" fill="#e2cfa3"/><circle cx="1" cy="1" r="0.25" fill="#a08550"/>
  </pattern>
</defs>
"""


def render_map(data: dict[str, Any]) -> str:
    terrain = build_terrain(data)
    m = data["map"]
    ox, oy = 1.0, 1.0
    width = ox * 2 + HEX_W_MM * (m["cols"] + 0.5)
    height = oy * 2 + HEX_R_MM * 2 + (m["rows"] - 1) * 1.5 * HEX_R_MM
    parts = [f'<svg class="map" viewBox="0 0 {width:.1f} {height:.1f}" width="{width:.1f}mm" height="{height:.1f}mm">']
    for (c, r), kind in sorted(terrain.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        x, y = hex_centre(c, r, ox, oy)
        parts.append(
            f'<polygon points="{hex_points(x, y)}" fill="{TERRAIN_FILL[kind]}" stroke="#7d7461" stroke-width="0.2"/>'
        )
        parts.append(
            f'<text x="{x:.2f}" y="{y - HEX_R_MM + 2.6:.2f}" class="hexid">{hex_id(c, r)}</text>'
        )
    for label in m["labels"]:
        c, r = label["hex"]
        x, y = hex_centre(c, r, ox, oy)
        parts.append(f'<text x="{x:.2f}" y="{y + 4.6:.2f}" class="maplabel">{html.escape(label["text"])}</text>')
    # A north arrow in the bottom-right hexes, which hold nothing.
    nx, ny = hex_centre(15, 11, ox, oy)
    parts.append(
        f'<g transform="translate({nx:.2f},{ny:.2f})"><path d="M0 -5 L2 1 L0 0 L-2 1 Z" fill="#333"/>'
        f'<text x="0" y="4.5" class="maplabel">N</text></g>'
    )
    parts.append("</svg>")
    return "".join(parts)


def unit_symbol(kind: str) -> str:
    """A small symbol in a 7 x 4.5 box, centred at (0, 0), in the style of military map symbols."""
    box = '<rect x="-3.5" y="-2.25" width="7" height="4.5" fill="none" stroke="#fff" stroke-width="0.35"/>'
    lines = {
        "foot": '<path d="M-3.5 -2.25 L3.5 2.25 M-3.5 2.25 L3.5 -2.25"/>',
        "spear": '<path d="M-3.5 -2.25 L3.5 2.25 M-3.5 2.25 L3.5 -2.25 M0 -3.4 L0 3.4"/>',
        "horse": '<path d="M-3.5 2.25 L3.5 -2.25"/>',
        "cmd": '<path d="M-2.5 2.25 V-3 L2.5 -1.6 L-2.5 -0.2"/>',
    }
    body = f'<g stroke="#fff" stroke-width="0.35" fill="none">{lines[kind]}</g>'
    return body if kind == "cmd" else box + body


def render_counters(data: dict[str, Any]) -> str:
    types = data["unitTypes"]
    cells: list[str] = []
    cell = COUNTER_MM + 1.5
    per_row = 18
    items: list[str] = []
    for side_key in ("scots", "english"):
        side = data["sides"][side_key]
        rounded = 2.2 if side_key == "scots" else 0.0  # sides differ by shape as well as colour
        for u in side["units"]:
            t = types[u["type"]]
            label = u["id"]
            stats = u["name"] if u["type"] == "cmd" else f'{t["attack"]}-{t["defence"]}-{t["move"]}'
            opt = '<text x="11" y="3.2" class="cnt-small" text-anchor="end" fill="#fff" style="fill:#fff">opt</text>' if u.get("optional") else ""
            items.append(
                f'<rect width="{COUNTER_MM}" height="{COUNTER_MM}" rx="{rounded}" fill="{side["colour"]}" '
                f'stroke="#222" stroke-width="0.25"/>'
                f'<text x="1" y="3.2" class="cnt-id">{html.escape(label)}</text>{opt}'
                f'<g transform="translate(6,6.6)">{unit_symbol(t["symbol"])}</g>'
                f'<text x="6" y="11.2" class="{"cnt-name" if u["type"] == "cmd" else "cnt-stats"}">'
                f"{html.escape(stats)}</text>"
            )
    english = data["sides"]["english"]
    for i in range(1, english["messenger"]["count"] + 1):
        items.append(
            f'<circle cx="6" cy="6" r="4.8" fill="#fff" stroke="{english["colour"]}" stroke-width="0.8"/>'
            f'<text x="6" y="6.2" class="msg-id">R{i}</text>'
            f'<text x="6" y="9.1" class="cnt-small" text-anchor="middle">rider {english["messenger"]["speedHexes"]}</text>'
        )
    scots = data["sides"]["scots"]
    for _ in range(2):
        items.append(
            f'<circle cx="6" cy="6" r="5.4" fill="#fff" stroke="{scots["colour"]}" stroke-width="0.8" '
            f'stroke-dasharray="1 0.6"/><text x="6" y="5.6" class="msg-id" fill="{scots["colour"]}">'
            f'{scots["signal"]["name"]}</text><text x="6" y="8.4" class="cnt-small" text-anchor="middle">signal</text>'
        )
    for _ in range(12):
        items.append(
            '<rect x="1.5" y="1.5" width="9" height="9" fill="#f2d34f" stroke="#222" stroke-width="0.25"/>'
            '<text x="6" y="7.2" class="mk">DIS</text>'
        )
    for _ in range(8):
        items.append(
            '<rect x="1.5" y="1.5" width="9" height="9" fill="#fff" stroke="#a8322d" stroke-width="0.7"/>'
            '<text x="6" y="7.2" class="mk" fill="#a8322d">ROUT</text>'
        )
    for _ in range(2):
        items.append(
            '<rect x="1.5" y="1.5" width="9" height="9" fill="#222"/><text x="6" y="7.2" class="mk" fill="#fff">TURN</text>'
        )
    for i, body in enumerate(items):
        x = (i % per_row) * cell
        y = (i // per_row) * cell
        cells.append(f'<g transform="translate({x:.2f},{y:.2f})">{body}</g>')
    rows = math.ceil(len(items) / per_row)
    w = per_row * cell
    h = rows * cell
    return (
        f'<svg viewBox="0 0 {w:.1f} {h:.1f}" width="{w:.1f}mm" height="{h:.1f}mm" class="counters">'
        + "".join(cells)
        + "</svg>"
    )


def render_combat_table(data: dict[str, Any]) -> str:
    ct = data["combatTable"]
    head = "".join(f"<th>{c:+d}</th>" if c else "<th>0</th>" for c in ct["columns"])
    body = "".join(
        f"<tr><th>{roll}</th>" + "".join(f"<td>{html.escape(x)}</td>" for x in row) + "</tr>"
        for roll, row in ct["rows"].items()
    )
    return f'<table class="crt"><tr><th>die</th>{head}</tr>{body}</table>'


def render_terrain_table(data: dict[str, Any]) -> str:
    rows = []
    for name, t in data["terrain"].items():
        cost = "—" if t["cost"] is None else str(t["cost"])
        rows.append(
            f'<tr><td><svg width="6mm" height="4mm" viewBox="0 0 6 4">'
            f'<rect width="6" height="4" fill="{TERRAIN_FILL[name]}" stroke="#7d7461" stroke-width="0.2"/></svg></td>'
            f"<td>{name}</td><td>{cost}</td><td>{html.escape(t['note'])}</td></tr>"
        )
    return '<table class="aid"><tr><th></th><th>terrain</th><th>cost</th><th>effect</th></tr>' + "".join(rows) + "</table>"


def render_unit_table(data: dict[str, Any]) -> str:
    rows = []
    for t in data["unitTypes"].values():
        morale = "—" if t["morale"] is None else str(t["morale"])
        rows.append(
            f"<tr><td>{t['name']}</td><td>{t['attack']}</td><td>{t['defence']}</td><td>{t['move']}</td>"
            f"<td>{t['steps']}</td><td>{morale}</td></tr>"
        )
    return (
        '<table class="aid"><tr><th>unit</th><th>attack</th><th>defence</th><th>move</th><th>steps</th>'
        "<th>morale</th></tr>" + "".join(rows) + "</table>"
    )


def render_roster(data: dict[str, Any], side_key: str) -> str:
    side = data["sides"][side_key]
    types = data["unitTypes"]
    english = side_key == "english"
    rows = []
    for u in side["units"]:
        t = types[u["type"]]
        steps = "".join('<span class="box"></span>' for _ in range(t["steps"]))
        morale = (
            "—"
            if t["morale"] is None
            else "".join(f'<span class="box num">{n}</span>' for n in range(t["morale"], -1, -1))
        )
        start_order = u.get("startOrder", "hold" if english else "")
        name = u.get("name", u["id"])
        opt = " (optional)" if u.get("optional") else ""
        crossed = '<td><span class="box"></span></td>' if english else ""
        rows.append(
            f"<tr><td><b>{html.escape(name)}</b>{opt}</td><td>{t['name']}</td><td>{hex_id(*u['hex'])}</td>"
            f"<td>{steps}</td><td>{morale}</td>{crossed}<td class='order'>{start_order}</td></tr>"
        )
    crossed_head = "<th>crossed</th>" if english else ""
    return (
        f'<h2 style="color:{side["colour"]}">{side["name"]}</h2>'
        f'<table class="roster"><tr><th>unit</th><th>type</th><th>start</th><th>steps</th>'
        f"<th>morale</th>{crossed_head}<th>current order (pencil)</th></tr>" + "".join(rows) + "</table>"
    )


def render_tracks(data: dict[str, Any]) -> str:
    turns = "".join(f'<span class="box num">{n}</span>' for n in range(1, data["turnLimit"] + 1))
    total = sum(
        data["unitTypes"][u["type"]]["steps"] for u in data["sides"]["english"]["units"] if u["type"] != "cmd"
    )
    lost = "".join(
        f'<span class="box num{" goal" if n == 12 else ""}">{n}</span>' for n in range(1, total + 1)
    )
    return (
        f"<p><b>Turn</b> {turns}</p>"
        f"<p><b>English steps destroyed or routing</b> (Scots win at 12) {lost}</p>"
    )


def render_slips(count: int) -> str:
    slip = (
        '<div class="slip"><b>Rider</b> R__ &nbsp; <b>written in turn</b> ___<br>'
        "<b>to unit</b> ______ &nbsp; <b>order</b> ____________________<br>"
        "<b>hex / target</b> ________</div>"
    )
    return '<div class="slips">' + slip * count + "</div>"


RULES = """
<h1>Stirling Bridge: paper prototype, rules</h1>
<div class="cols">
<p class="lead">This prototype tests one question: <b>does waiting for orders make the game tense, or just
annoying?</b> Play it, then fill in the playtest log. All numbers are starting values to be changed.</p>

<h3>You need</h3>
<p>The map, the counters (cut out; card is easier), the rosters, the order slips, one six-sided die and a
pencil. Hexes are named by column then row: <b>0708</b> is column 07, row 08.</p>

<h3>1 Setup</h3>
<ul>
<li>Place every unit on the start hex given on its roster. The Scots may instead set up anywhere in rows
00–01. S7 (Scots cavalry) is optional: leave it out of the first games.</li>
<li>Each side writes a starting order for each of its units on its roster, in pencil, without showing it.
The English start as printed: Cressingham, E1, E2 and E5 on <i>advance</i>, all the others on
<i>hold</i>. The Scots may choose any order, including <i>wait for ATTACK, then …</i></li>
<li>Riders R1–R4 start on Warenne's hex. The TURN marker goes on turn 1 of the roster.</li>
</ul>

<h3>2 The turn</h3>
<p>Each turn the English play their phase, then the Scots play theirs. In your phase, in this order:</p>
<ol>
<li><b>Command</b>: give new orders (section 4).</li>
<li><b>Delivery</b>: move your riders; orders that reach their unit replace its current order.</li>
<li><b>Action</b>: each of your units carries out its current order, one at a time in any order you choose:
it moves, then attacks if its order says so.</li>
<li><b>Morale</b>: every unit, of either side, that lost steps in this phase checks morale (section 7).</li>
</ol>
<p>At the end of each turn, check victory (section 8), then move the TURN marker on.</p>

<h3>3 Orders</h3>
<p>Every unit always has exactly one current order, written on its roster. <b>It keeps doing it until a new
order is delivered</b>, even if the situation has changed.</p>
<ul>
<li><b>Move to</b> [hex]: moves by the cheapest path, then holds.</li>
<li><b>Attack</b> [unit or hex]: moves toward the target, and attacks it when next to it.</li>
<li><b>Advance</b>: attacks the nearest enemy unit, by the cheapest path.</li>
<li><b>Hold</b>: stays put. If it has not moved this phase, attacks on it are at −1.</li>
<li><b>Withdraw to</b> [hex]: moves there, avoiding hexes next to enemy units where it can.</li>
<li><b>Wait for ATTACK, then</b> [order] (Scots only): holds until the signal reaches it, then carries out
the order.</li>
</ul>
<p>An order with nothing left to do (it has arrived, its target is gone) becomes <i>hold</i>. Routing units
ignore all orders.</p>

<h3>4 Giving orders</h3>
<ul>
<li><b>Voice</b> (both sides): a commander gives any number of orders to units 0–1 hex away. Rewrite the
order on the roster; it is delivered in this phase's Delivery step.</li>
<li><b>Signal</b> (Scots): Wallace or Moray announces <b>ATTACK</b>; put the signal marker on him. In the
Scots' <i>next</i> phase, at Delivery, every Scots unit that was within 8 hexes of him when he gave it and
is on <i>wait for ATTACK</i> switches to its <i>then</i> order. The signal carries nothing else.</li>
<li><b>Rider</b> (English): write the order on a slip (rider, unit, order, hex) and put it face down under a
rider on its commander's hex. Riders sent by Cressingham must start on his hex. In Delivery, each rider
moves up to 5 hexes along the cheapest path to its unit's current hex (rider costs: aid sheet). It passes
through friendly units, but it may <b>never</b> enter marsh, river, a hex with an enemy unit or a hex
next to one. When it reaches its unit's hex, turn the slip over: the order is delivered. The rider goes
back to Warenne's hex, ready for the next turn.</li>
<li><b>Intercepted</b>: if at Delivery a rider has no legal path at all to its unit (the enemy holds every
way through), the rider and its order are lost. Remove it from the game.</li>
</ul>

<h3>5 Movement</h3>
<ul>
<li>Each unit has movement points (aid sheet); each hex costs its terrain's cost. A unit may always move at
least 1 hex into terrain it is allowed to enter.</li>
<li>One unit per hex at the end of a move. A unit may pass through friendly units.</li>
<li><b>Zone of control</b>: the 6 hexes next to an enemy unit (commanders have none). A unit that enters
one stops. A unit that starts its move next to an enemy may move away, but stops again if it enters
another.</li>
<li>Cavalry may not enter marsh. Commanders never attack, but count as units and can be attacked.</li>
</ul>

<h3>6 Combat</h3>
<ul>
<li>A unit attacks one enemy unit next to it, at most once per phase. Several units may attack the same
enemy, one after the other.</li>
<li><b>Column</b> = attacker's attack − defender's defence + every shift (aid sheet), kept between −3 and
+3. Roll the die and read the combat table.</li>
<li><b>A1, A2</b>: the attacker loses 1 or 2 steps. <b>D1–D3</b>: the defender loses steps. <b>R</b>: the
defender retreats 1 hex to an empty hex that is not next to the attacker, avoiding other enemy zones of
control if it can. <b>If it can't retreat, it loses 1 more step instead.</b></li>
<li>If the defender's hex is left empty, the attacker may move into it at no cost (cavalry not into marsh).</li>
<li>Tick lost steps off the roster. A unit with no steps left is destroyed: remove it.</li>
</ul>

<h3>7 Morale</h3>
<ul>
<li>Cross off 1 morale for each step lost, and 1 more each time a disordered unit is attacked. When a
commander is destroyed, every unit of his side loses 2 morale.</li>
<li>Morale 3 or less: <b>disordered</b> (DIS marker). Units in marsh are disordered too while they stay
there. A disordered unit attacks at −1 and is attacked at +1.</li>
<li>Morale 0: <b>routing</b> (ROUT marker). In each of its Action steps it moves its full allowance away
from the nearest enemy, whatever its order. A routing unit that reaches a map edge leaves the map, and one
that can't move at all surrenders. Both count as destroyed. Morale never recovers in this prototype.</li>
</ul>

<h3>8 Victory</h3>
<p>At the end of each turn: the <b>Scots</b> win if 12 or more English steps are destroyed or in routing
units. The <b>English</b> win if 3 or more English units, not disordered or routing, stand on firm ground
north of the marsh (north bank, rows 00–02). If both happen in the same turn, or neither by the end of turn
15, it's a draw.</p>

<h3>9 Variants</h3>
<p>Once the base game works, try one change per game: <b>the ford</b> (0102 is open to cavalry and riders:
cost 4, riders 3); <b>fast riders</b> (7 hexes) or <b>slow riders</b> (3); <b>instant signal</b> (delivered
in the same phase); <b>no signal</b> (Scots use voice only).</p>
</div>
"""

SOLO_PLAN = """
<h3>Playing alone: the English plan</h3>
<p>Play the Scots and run the English with these rules. In the English Command step, in this order:</p>
<ol>
<li>If 8 or more English steps north of the river are destroyed or routing, Warenne gives up: he sends every
rider he has with <i>withdraw to 0710</i> to the English units north of the river, nearest to the bridge
first, and gives no more <i>advance</i> orders.</li>
<li>Otherwise Warenne orders <i>advance</i> to 2 units still on <i>hold</i> south of the river, nearest to
the bridge first: by voice if they are next to him, by rider if not.</li>
<li>Cressingham orders <i>advance</i>, by voice, to every unit next to him that is on <i>hold</i>.</li>
</ol>
<p>In combat, an English unit attacks the Scots unit next to it with the lowest defence (if tied, the one with
the fewest steps). It retreats toward the bridge. A rider choosing between paths of equal cost takes the one
nearer the bridge.</p>
"""

COMMAND_TABLE = """
<table class="aid"><tr><th>means</th><th>who</th><th>reach</th><th>arrives</th><th>can fail</th></tr>
<tr><td>voice</td><td>both</td><td>units 0–1 hex from a commander</td><td>this phase</td><td>no</td></tr>
<tr><td>signal ATTACK</td><td>Scots</td><td>8 hexes from Wallace or Moray</td><td>next Scots phase</td>
<td>no; only units on <i>wait for ATTACK</i> react</td></tr>
<tr><td>rider ×4</td><td>English</td><td>anywhere a path exists</td><td>5 hexes per phase</td>
<td>lost if every path is cut</td></tr></table>
<p class="small"><b>Rider costs:</b> open 1, causeway 1, bridge 1, hill 2, ford 3 (variant). Never: marsh,
river, a hex with an enemy unit or next to one.</p>
"""

SHIFTS = """
<table class="aid"><tr><th>shift</th><th>when</th></tr>
<tr><td>−1</td><td>the defender is on a hill</td></tr>
<tr><td>−1</td><td>the defender is on <i>hold</i> and has not moved this phase</td></tr>
<tr><td>−1</td><td>cavalry attacking spear foot</td></tr>
<tr><td>+1</td><td>cavalry that moved 2+ hexes over open ground this phase before attacking (a charge)</td></tr>
<tr><td>−1 / +1</td><td>the attacker / the defender is disordered or in marsh</td></tr>
<tr><td>−1 / +1</td><td>the attacker / the defender is on the bridge</td></tr></table>
<p class="small">Results: <b>A</b> attacker loses steps, <b>D</b> defender loses steps, <b>R</b> defender
retreats 1 hex, or loses 1 more step if it can't.</p>
"""

LOG_ROWS = [
    "date",
    "who played Scots / English (or solo)",
    "variant",
    "turns played",
    "real time taken (minutes)",
    "result, and how",
    "steps lost: Scots / English",
    "turn of the ATTACK signal",
    "English units across when it came",
    "riders sent / delivered / intercepted",
    "times a delay changed a decision (tally)",
    "moments that felt tense",
    "moments that felt frustrating or fiddly",
    "rules that were unclear",
    "one change to try next game",
]

CSS = """
@page { size: A4 landscape; margin: 7mm; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "DejaVu Sans", Arial, sans-serif; color: #1d1d1d; background: #888; }
.page { width: 283mm; height: 196mm; padding: 2mm; overflow: hidden; background: #fff;
        page-break-after: always; break-after: page; position: relative; }
@media screen { .page { margin: 6mm auto; box-shadow: 0 1mm 4mm rgba(0,0,0,.4); } }
@media print { body { background: #fff; } }
h1 { font-size: 4.6mm; margin: 0 0 1.5mm; }
h2 { font-size: 3.8mm; margin: 1mm 0; }
h3 { font-size: 3.1mm; margin: 1.6mm 0 0.6mm; break-after: avoid; }
p, li { font-size: 2.7mm; line-height: 1.3; margin: 0.4mm 0; }
ul, ol { margin: 0.3mm 0; padding-left: 4mm; }
.cols { columns: 3; column-gap: 5mm; }
.lead { background: #f1ede0; padding: 1mm 1.5mm; }
.small { font-size: 2.2mm; }
.hexid { font-size: 1.8px; fill: #6e6655; text-anchor: middle; }
.maplabel { font-size: 2.3px; font-weight: bold; fill: #2a2a2a; text-anchor: middle; font-style: italic; }
.cnt-id { font-size: 2.5px; font-weight: bold; fill: #fff; }
.cnt-stats { font-size: 2.6px; font-weight: bold; fill: #fff; text-anchor: middle; }
.cnt-name { font-size: 1.85px; font-weight: bold; fill: #fff; text-anchor: middle; }
.cnt-small { font-size: 1.7px; fill: #444; }
.msg-id { font-size: 2.8px; font-weight: bold; text-anchor: middle; fill: #a8322d; }
.mk { font-size: 2.4px; font-weight: bold; text-anchor: middle; }
.title-row { display: flex; justify-content: space-between; align-items: baseline; }
.title-row span { font-size: 2.4mm; }
table { border-collapse: collapse; }
td, th { border: 0.2mm solid #999; padding: 0.4mm 1mm; font-size: 2.35mm; text-align: left; vertical-align: middle; }
th { background: #eee; }
.crt td, .crt th { text-align: center; width: 13mm; font-size: 2.6mm; padding: 0.8mm; }
.aid { margin-bottom: 1.5mm; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }
.roster { width: 100%; }
.roster td { height: 6.4mm; }
.roster td { white-space: nowrap; }
.roster td.order { width: 100%; color: #777; font-style: italic; }
.box { display: inline-block; width: 3.2mm; height: 3.2mm; border: 0.25mm solid #444; margin-right: 0.4mm;
       vertical-align: middle; font-size: 1.9mm; text-align: center; line-height: 3mm; }
.box.num { width: 3.6mm; }
.box.goal { background: #f2d34f; }
.slips { display: grid; grid-template-columns: repeat(4, 1fr); }
.slip { border: 0.25mm dashed #777; padding: 1.6mm; font-size: 2.4mm; line-height: 2.2; height: 23.5mm; }
.log td { height: 10.5mm; }
.log td:first-child { width: 62mm; font-weight: bold; }
.cuthint { font-size: 2.3mm; color: #555; margin: 1mm 0 2mm; }
"""


def render_page(inner: str) -> str:
    return f'<section class="page">{inner}</section>'


def build() -> str:
    data = load_data()
    scale = data["scale"]
    pages = [
        render_page(
            f'<div class="title-row"><h1>{html.escape(data["title"])}: map</h1>'
            f'<span>1 hex ≈ {scale["metersPerHex"]} m · 1 turn ≈ {scale["minutesPerTurn"]} min '
            f'({html.escape(scale["note"])}) · north is up</span></div>'
            + render_map(data)
        ),
        render_page(
            "<h1>Counters</h1>"
            '<p class="cuthint">Print on card if you can, and cut along the edges. Scots counters have rounded '
            "corners, English square ones. Unit numbers are attack-defence-move. Riders and the signal can share "
            "a hex with a unit; markers go on top of their unit.</p>"
            + render_counters(data)
            + "<h2>Order slips</h2>"
            + '<p class="cuthint">One slip per rider sent. Put it face down under the rider.</p>'
            + render_slips(16)
        ),
        render_page(RULES),
        render_page(
            "<h1>Player aid</h1>"
            '<div class="grid2"><div><h3>Combat table</h3>'
            + render_combat_table(data)
            + "<h3>Shifts to the column (+ helps the attacker)</h3>"
            + SHIFTS
            + "<h3>Giving orders</h3>"
            + COMMAND_TABLE
            + "</div><div><h3>Units</h3>"
            + render_unit_table(data)
            + "<h3>Terrain</h3>"
            + render_terrain_table(data)
            + SOLO_PLAN
            + "</div></div>"
        ),
        render_page(
            '<h1>Rosters</h1><div class="grid2"><div>'
            + render_roster(data, "scots")
            + "</div><div>"
            + render_roster(data, "english")
            + '<p class="small"><b>crossed</b>: tick when the unit first reaches the north bank.</p>'
            + "</div></div>"
            + render_tracks(data)
        ),
        render_page(
            '<h1>Playtest log</h1><p class="cuthint">One column per game. The goal (roadmap, Phase 0): a game '
            "of 10–15 turns in which the historical plan usually wins without being the only way to win.</p>"
            '<table class="log" style="width:100%"><tr><th></th><th>game 1</th><th>game 2</th><th>game 3</th></tr>'
            + "".join(f"<tr><td>{html.escape(r)}</td><td></td><td></td><td></td></tr>" for r in LOG_ROWS)
            + "</table>"
        ),
    ]
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(data["title"])}'
        f" – paper prototype</title>"
        '<meta name="claude:search" content="A printable paper prototype of a hex-and-counter wargame of the '
        "Battle of Stirling Bridge (1297). Six A4 landscape pages: a hex map of the river, bridge and marsh, "
        'cut-out unit counters, rules, a player aid with a combat table, rosters and a playtest log.">'
        f"<style>{CSS}</style></head><body>"
        # Patterns are defined once, in an invisible SVG, and used by every map and swatch.
        f'<svg width="0" height="0" style="position:absolute">{SVG_DEFS}</svg>' + "".join(pages) + "</body></html>"
    )


def main() -> None:
    out = HERE / "prototype.html"
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
