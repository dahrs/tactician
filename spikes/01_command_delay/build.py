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

# Plain, vivid fills ordered by height: the deeper the water, the darker the blue; the higher the ground,
# the warmer the colour. Structures (bridge, causeway) get colours of their own.
TERRAIN_FILL = {
    "river": "#1259c3",  # deep water
    "ford": "#47a8f5",  # shallow water
    "marsh": "#16a38d",  # lowest, wet ground
    "open": "#7cc843",  # firm ground
    "hill": "#f08c1a",  # high ground
    "causeway": "#f4d23c",  # raised road over the marsh
    "bridge": "#8a4b1f",  # timber
}
DARK_TERRAIN = {"river", "bridge", "marsh"}
ELEVATION_ORDER = ["river", "ford", "marsh", "open", "hill"]
SCOTS_FILL = "#1c2580"
ENGLISH_INK = "#d11f26"

Hex = tuple[int, int]

# Silhouettes from game-icons.net (CC BY 3.0); authors and links are in icons.json and assets/CREDITS.md.
ICONS: dict[str, Any] = json.loads((HERE / "icons.json").read_text(encoding="utf-8"))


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


SVG_DEFS = ""  # flat colours only; kept so the page template needs no change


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
            f'<polygon points="{hex_points(x, y)}" fill="{TERRAIN_FILL[kind]}" stroke="#ffffff" stroke-width="0.35"/>'
        )
    for label in m["labels"]:
        c, r = label["hex"]
        x, y = hex_centre(c, r, ox, oy)
        light = " light" if terrain[(c, r)] in DARK_TERRAIN else ""
        parts.append(f'<text x="{x:.2f}" y="{y + 4.6:.2f}" class="maplabel{light}">{html.escape(label["text"])}</text>')
    # Start positions, so the map needs no hex numbers: each counter is printed faintly where it begins.
    for side_key in ("scots", "english"):
        for u in data["sides"][side_key]["units"]:
            x, y = hex_centre(*u["hex"], ox, oy)
            k = 10.5 / COUNTER_MM
            art = unit_counter(u["type"], side_key, counter_label(u), bool(u.get("optional")))
            parts.append(
                f'<g transform="translate({x - 5.25:.2f},{y - 5.25:.2f}) scale({k:.3f})" opacity="0.55">{art}</g>'
            )
    # A north arrow in the bottom-right hexes, which hold nothing.
    nx, ny = hex_centre(15, 11, ox, oy)
    parts.append(
        f'<g transform="translate({nx:.2f},{ny:.2f})"><path d="M0 -5 L2 1 L0 0 L-2 1 Z" fill="#333"/>'
        f'<text x="0" y="4.5" class="maplabel">N</text></g>'
    )
    parts.append("</svg>")
    return "".join(parts)


def icon(kind: str, size: float, x: float, y: float, fill: str) -> str:
    """A game-icons.net silhouette, scaled from its 512-unit box to `size` mm at (x, y)."""
    k = size / 512
    d = ICONS["icons"][kind]["d"]
    return f'<path transform="translate({x:.2f},{y:.2f}) scale({k:.5f})" d="{d}" fill="{fill}"/>'


def tile(side: str) -> tuple[str, str]:
    """The counter's background, and the colour of what is drawn on it. Scots are filled and English
    outlined, so the sides differ by more than colour (they stay apart in black-and-white print)."""
    if side == "scots":
        return f'<rect width="{COUNTER_MM}" height="{COUNTER_MM}" rx="1.8" fill="{SCOTS_FILL}"/>', "#ffffff"
    return (
        f'<rect x="0.4" y="0.4" width="{COUNTER_MM - 0.8}" height="{COUNTER_MM - 0.8}" rx="1.6" fill="#ffffff" '
        f'stroke="{ENGLISH_INK}" stroke-width="0.8"/>',
        ENGLISH_INK,
    )


def counter_label(u: dict[str, Any]) -> str:
    """The number of a unit (S3 -> 3), or a commander's initial."""
    return str(u["name"][0]) if u["type"] == "cmd" else str(u["id"]).lstrip("SE")


def unit_counter(kind: str, side: str, label: str, optional: bool = False) -> str:
    bg, ink = tile(side)
    opt = f'<text x="10.6" y="11" class="cnt-opt" fill="{ink}">opt</text>' if optional else ""
    return (
        bg
        + icon(kind, 8.2, 3.2, 3.0, ink)
        + f'<text x="1.2" y="3.9" class="cnt-num" fill="{ink}">{html.escape(label)}</text>{opt}'
    )


def render_counters(data: dict[str, Any]) -> str:
    cells: list[str] = []
    cell = COUNTER_MM + 1.5
    per_row = 18
    items: list[str] = []
    for side_key in ("scots", "english"):
        for u in data["sides"][side_key]["units"]:
            items.append(unit_counter(u["type"], side_key, counter_label(u), bool(u.get("optional"))))
    english = data["sides"]["english"]
    for i in range(1, english["messenger"]["count"] + 1):
        items.append(
            f'<rect x="1.5" y="1" width="9" height="10" rx="1.5" fill="{ENGLISH_INK}"/>'
            + icon("rider", 6, 3, 1.5, "#ffffff")
            + f'<text x="6" y="10.2" class="cnt-small-num" text-anchor="middle">R{i}</text>'
        )
    for _ in range(2):
        items.append(
            f'<rect x="0.5" y="0.5" width="11" height="11" rx="5.5" fill="#ffffff" stroke="{SCOTS_FILL}" '
            f'stroke-width="0.7"/>'
            + icon("signal", 6.6, 2.7, 1.6, SCOTS_FILL)
            + f'<text x="6" y="10.1" class="mk" style="font-size:1.8px" fill="{SCOTS_FILL}">ATTACK</text>'
        )
    for _ in range(12):
        items.append(
            '<rect x="1.5" y="1.5" width="9" height="9" rx="1.5" fill="#ffd21f"/>' + icon("disordered", 7, 2.5, 2.5, "#111")
        )
    for _ in range(8):
        items.append(
            '<rect x="1.5" y="1.5" width="9" height="9" rx="1.5" fill="#111"/>' + icon("routing", 7, 2.5, 2.5, "#ffffff")
        )
    for _ in range(2):
        items.append(
            '<rect x="1.5" y="1.5" width="9" height="9" rx="1.5" fill="#fff" stroke="#111" stroke-width="0.5"/>'
            '<text x="6" y="7.2" class="mk">TURN</text>'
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


def render_credits() -> str:
    by = ", ".join(sorted({f"{v['author']} ({v['name']})" for v in ICONS["icons"].values()}))
    return (
        f'<p class="credits">Icons by {html.escape(by)}, from game-icons.net, under CC BY 3.0 '
        "(creativecommons.org/licenses/by/3.0).</p>"
    )


def render_elevation_legend() -> str:
    chips = "".join(
        f'<span class="chip" style="background:{TERRAIN_FILL[k]}"></span>{k}' for k in ELEVATION_ORDER
    )
    return f'<span class="legend">deeper {chips} higher</span>'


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
        kind = next(k for k, v in data["unitTypes"].items() if v is t)
        shapes = "".join(
            f'<svg width="6mm" height="6mm" viewBox="0 0 12 12">{unit_counter(kind, side, "")}</svg>'
            for side in ("scots", "english")
        )
        rows.append(
            f"<tr><td>{shapes}</td><td>{t['name']}</td><td>{t['attack']}</td><td>{t['defence']}</td><td>{t['move']}</td>"
            f"<td>{t['steps']}</td><td>{morale}</td></tr>"
        )
    return (
        '<table class="aid"><tr><th>Scots / English</th><th>unit</th><th>attack</th><th>defence</th><th>move</th><th>steps</th>'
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
            f"<tr><td><b>{html.escape(name)}</b>{opt}</td><td>{t['name']}</td>"
            f"<td>{steps}</td><td>{morale}</td>{crossed}<td class='order'>{start_order}</td></tr>"
        )
    crossed_head = "<th>crossed</th>" if english else ""
    return (
        f'<h2 style="color:{side["colour"]}">{side["name"]}</h2>'
        f'<table class="roster"><tr><th>unit</th><th>type</th><th>steps</th>'
        f"<th>morale</th>{crossed_head}<th>current order (pencil)</th></tr>" + "".join(rows) + "</table>"
    )


def render_tracks(data: dict[str, Any]) -> str:
    turns = "".join(f'<span class="box num">{n}</span>' for n in range(1, data["turnLimit"] + 1))
    total = sum(
        data["unitTypes"][u["type"]]["steps"] for u in data["sides"]["english"]["units"] if u["type"] != "cmd"
    )
    goal = data["victoryValues"]["scotsSteps"]
    lost = "".join(
        f'<span class="box num{" goal" if n == goal else ""}">{n}</span>' for n in range(1, total + 1)
    )
    return (
        f"<p><b>Turn</b> {turns}</p>"
        f"<p><b>Steps lost or routing, English units that crossed</b> (Scots win at {goal}) {lost}</p>"
    )


def render_slips(count: int) -> str:
    slip = (
        '<div class="slip"><b>Rider</b> R__ &nbsp; <b>written in turn</b> ___<br>'
        "<b>to unit</b> ______ &nbsp; <b>order</b> ____________________<br>"
        "<b>where / target</b> ________</div>"
    )
    return '<div class="slips">' + slip * count + "</div>"


RULES = """
<h1>Stirling Bridge: paper prototype, rules</h1>
<div class="cols">
<p class="lead">This prototype tests one question: <b>does waiting for orders make the game tense, or just
annoying?</b> Play it, then fill in the playtest log. All numbers are starting values to be changed.</p>

<h3>You need</h3>
<p>The map, the counters (cut out; card is easier), the rosters, the order slips, one six-sided die and a
pencil.</p>

<h3>1 Setup</h3>
<ul>
<li>Place every unit on its outline on the map. The Scots may instead set up anywhere in the two rows along
the top edge. S7 (Scots cavalry, dashed outline) is optional: leave it out of the first games.</li>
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
spends up to 5 movement points along the cheapest path to its unit's current hex (rider costs: aid sheet).
It passes through friendly units, but it may <b>never</b> enter marsh, river, a hex with an enemy unit,
or a hex next to one (except the hex of its own unit). When it reaches its unit's hex, turn the slip over: the order is delivered. The rider goes
back to Warenne's hex, ready for the next turn.</li>
<li><b>Intercepted</b>: if at Delivery a rider has no legal path at all to its unit (the enemy holds every
way through), the rider and its order are lost. Remove it from the game.</li>
</ul>

<h3>5 Movement</h3>
<ul>
<li>Each unit has movement points (aid sheet); each hex costs its terrain's cost. A unit may always move at
least 1 hex into terrain it is allowed to enter.</li>
<li>One unit per hex at the end of a move. A unit may pass through friendly units, except <b>on the bridge
and the causeway</b>, which are single file.</li>
<li><b>Entering the bridge ends a unit's move.</b> It is narrow: one unit crosses at a time.</li>
<li><b>Zone of control</b>: the 6 hexes next to an enemy unit (commanders have none). A unit that enters
one stops. A unit that starts its move next to an enemy may move away, but stops again if it enters
another.</li>
<li>Cavalry and commanders may not enter marsh.</li>
<li><b>Commanders</b> don't count for stacking: a commander may share a hex with one unit of his side, and
moves through any friendly unit. He never attacks. He retreats with the unit he shares a hex with, and dies
if it is destroyed. Only a commander alone in his hex can be attacked.</li>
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
<p>At the end of each turn: the <b>Scots</b> win if the English units that have crossed to the north bank
(roster: <i>crossed</i>) have lost 16 or more steps, counting the steps of their routing units too. The
<b>English</b> win if 5 or more English units, not disordered or routing, stand on firm ground
north of the marsh (the green and orange hexes inside the river's loop and along the top edge). If both happen in the same turn, or neither by the end of turn
15, it's a draw.</p>

<h3>9 Variants</h3>
<p>Once the base game works, try one change per game: <b>the ford</b> (Lundie's ford is open to cavalry and riders:
cost 4, riders 3); <b>fast riders</b> (7 hexes) or <b>slow riders</b> (3); <b>instant signal</b> (delivered
in the same phase); <b>no signal</b> (Scots use voice only).</p>
</div>
"""

SOLO_PLAN = """
<h3>Playing alone: the English plan</h3>
<p>Play the Scots and run the English with these rules. In the English Command step, in this order:</p>
<ol>
<li>If the Scots attack while fewer than 4 English units have crossed, or once 8 or more steps of the units
that crossed are lost or routing, Warenne calls the attack off for the rest of the game: he sends every
rider he has with <i>withdraw to the south bank</i> to the English units north of the river, nearest to the bridge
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
<tr><td>rider ×4</td><td>English</td><td>anywhere a path exists</td><td>5 movement points per phase</td>
<td>lost if every path is cut</td></tr></table>
<p class="small"><b>Rider costs:</b> open 1, causeway 1, bridge 1, hill 2, ford 3 (variant). Never: marsh,
river, a hex with an enemy unit or next to one, except its own unit's hex.</p>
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
.startlabel { font-size: 2.5px; font-weight: bold; text-anchor: middle; }
.cnt-small-num { font-size: 2.2px; font-weight: bold; fill: #fff; }
.credits { font-size: 2mm; color: #555; margin: 1mm 0; }
.maplabel { font-size: 2.4px; font-weight: bold; fill: #111; text-anchor: middle; }
.maplabel.light { fill: #fff; }
.cnt-num { font-size: 3.2px; font-weight: bold; }
.cnt-opt { font-size: 1.8px; text-anchor: middle; }
.legend { font-size: 2.4mm; white-space: nowrap; }
.chip { display: inline-block; width: 5mm; height: 3mm; margin: 0 0.6mm 0 1.6mm; vertical-align: middle; }
.cnt-small { font-size: 1.7px; fill: #444; }
.msg-id { font-size: 3px; font-weight: bold; text-anchor: middle; fill: #fff; }
.mk { font-size: 2.3px; font-weight: bold; text-anchor: middle; }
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
            f'<div class="title-row"><h1>Stirling Bridge 1297: map</h1>'
            f'<span>1 hex ≈ {scale["metersPerHex"]} m · 1 turn ≈ {scale["minutesPerTurn"]} min · north up · '
            f'{render_elevation_legend()}</span></div>'
            + render_map(data)
        ),
        render_page(
            "<h1>Counters</h1>"
            '<p class="cuthint">Print on card if you can, and cut along the edges. The picture is the unit type: '
            "pikeman for spear foot, swordsman for foot, knight for heavy cavalry, banner for a commander (with "
            "his initial). Scots counters are filled blue, English ones white with a red edge. Values for each "
            "type are on the player aid. Riders (scrolls) and the signal (horn) can share a hex with a unit; "
            "broken-shield (disordered) and fleeing (routing) markers go on top of their unit.</p>"
            + render_counters(data)
            + render_credits()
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
