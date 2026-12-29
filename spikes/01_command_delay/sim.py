"""Plays the paper prototype's rules automatically, to check balance and timing before people play it.

The English follow the solo plan on the player aid; the Scots follow one of a few fixed strategies. It
answers questions such as "does the historical plan usually win?" and "how long is a game?". It can't
answer "is it fun?": that still needs people at a table.

    python3 sim.py              # 300 games per Scots strategy, summary table
    python3 sim.py --games 50 --seed 7
    python3 sim.py --trace historical-5   # one game, turn by turn

Standard library only. Reads prototype.json, the same file build.py prints from.
"""

from __future__ import annotations

import argparse
import heapq
import random
import statistics
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from build import Hex, build_terrain, load_data

INF = 10**9
BRIDGE: Hex = (7, 8)
WITHDRAW_HEX: Hex = (7, 10)
SINGLE_FILE = ("bridge", "causeway")


def neighbours(h: Hex) -> list[Hex]:
    c, r = h
    if r % 2 == 0:
        deltas = [(1, 0), (-1, 0), (0, -1), (-1, -1), (0, 1), (-1, 1)]
    else:
        deltas = [(1, 0), (-1, 0), (1, -1), (0, -1), (1, 1), (0, 1)]
    return [(c + dc, r + dr) for dc, dr in deltas]


def to_cube(h: Hex) -> tuple[int, int, int]:
    c, r = h
    q = c - (r - (r & 1)) // 2
    return q, r, -q - r


def distance(a: Hex, b: Hex) -> int:
    qa, ra, sa = to_cube(a)
    qb, rb, sb = to_cube(b)
    return max(abs(qa - qb), abs(ra - rb), abs(sa - sb))


@dataclass
class Unit:
    id: str
    side: str
    kind: str
    hex: Hex
    steps: int
    start_steps: int
    morale: int
    order: tuple[str, Any]
    alive: bool = True
    disordered: bool = False
    routing: bool = False
    crossed: bool = False
    open_hexes_moved: int = 0
    moved: bool = False

    @property
    def is_cmd(self) -> bool:
        return self.kind == "cmd"


@dataclass
class Rider:
    id: int
    hex: Hex
    target: str
    order: tuple[str, Any]


@dataclass
class Stats:
    winner: str = "draw"
    turns: int = 0
    signal_turn: int | None = None
    crossed_at_signal: int | None = None
    riders_sent: int = 0
    riders_delivered: int = 0
    riders_lost: int = 0
    scots_steps_lost: int = 0
    english_steps_lost: int = 0
    log: list[str] = field(default_factory=list)


class Game:
    def __init__(self, data: dict[str, Any], seed: int, scots_plan: str, signal_at: int) -> None:
        self.data = data
        self.rng = random.Random(seed)
        self.terrain = build_terrain(data)
        self.terrain[(1, 2)] = "river"  # the ford is a variant; off by default
        self.types = data["unitTypes"]
        self.cols, self.rows = data["map"]["cols"], data["map"]["rows"]
        self.scots_plan = scots_plan
        self.signal_at = signal_at
        self.signal_pending: list[str] | None = None
        self.signal_given = False
        self.stats = Stats()
        self.scots_attacked = False
        self.recalled = False
        bot = data["soloPlan"]
        self.caution_below: int = bot["recallIfAttackedWithFewerAcross"]
        self.give_up_at: int = bot["giveUpAtStepsLostNorth"]
        self.units: list[Unit] = []
        english = data["sides"]["english"]
        self.rider_pool = list(range(1, english["messenger"]["count"] + 1))
        self.rider_speed: int = english["messenger"]["speedHexes"]
        self.rider_costs: dict[str, int | None] = english["messenger"]["costs"]
        self.riders: list[Rider] = []
        self.signal_range: int = data["sides"]["scots"]["signal"]["rangeHexes"]
        self.north = self._north_bank()
        self.firm_north = {h for h in self.north if self.terrain[h] not in ("marsh", "causeway")}
        for side_key in ("scots", "english"):
            for u in data["sides"][side_key]["units"]:
                if u.get("optional"):
                    continue
                t = self.types[u["type"]]
                order: tuple[str, Any] = ("hold", None)
                if side_key == "english" and u.get("startOrder") == "advance":
                    order = ("advance", None)
                if side_key == "scots" and u["type"] != "cmd":
                    if scots_plan == "historical":
                        order = ("wait", ("advance", None))
                    elif scots_plan == "early":
                        order = ("advance", None)
                self.units.append(
                    Unit(u["id"], side_key, u["type"], tuple(u["hex"]), t["steps"], t["steps"],
                         t["morale"] if t["morale"] is not None else 99, order)
                )

    # ---- map helpers -------------------------------------------------------------------------------

    def _north_bank(self) -> set[Hex]:
        """Every land hex reachable from row 0 without crossing the river or the bridge."""
        seen: set[Hex] = set()
        todo = [(c, 0) for c in range(self.cols)]
        while todo:
            h = todo.pop()
            if h in seen or not self.on_map(h) or self.terrain[h] in ("river", "bridge", "ford"):
                continue
            seen.add(h)
            todo.extend(neighbours(h))
        return seen

    def on_map(self, h: Hex) -> bool:
        return 0 <= h[0] < self.cols and 0 <= h[1] < self.rows

    def on_edge(self, h: Hex) -> bool:
        return h[0] in (0, self.cols - 1) or h[1] in (0, self.rows - 1)

    def cost(self, kind: str, h: Hex) -> int | None:
        t = self.terrain[h]
        if kind in ("horse", "cmd") and t == "marsh":
            return None
        c: int | None = self.data["terrain"][t]["cost"]
        return c if t != "ford" else None

    def alive(self, side: str | None = None) -> list[Unit]:
        return [u for u in self.units if u.alive and (side is None or u.side == side)]

    def unit_at(self, h: Hex) -> Unit | None:
        """The unit in a hex, ignoring commanders: they don't count for stacking."""
        for u in self.units:
            if u.alive and u.hex == h and not u.is_cmd:
                return u
        return None

    def anyone_at(self, h: Hex) -> list[Unit]:
        return [u for u in self.units if u.alive and u.hex == h]

    def can_end(self, u: Unit, h: Hex) -> bool:
        others = [o for o in self.anyone_at(h) if o is not u]
        if any(o.side != u.side for o in others):
            return False
        if u.is_cmd:
            return not any(o.is_cmd for o in others)
        return not any(not o.is_cmd for o in others)

    def enemy_of(self, side: str) -> str:
        return "english" if side == "scots" else "scots"

    def zoc(self, side: str) -> set[Hex]:
        """Hexes in the zone of control of `side`'s enemies."""
        z: set[Hex] = set()
        for e in self.alive(self.enemy_of(side)):
            if not e.is_cmd:
                z.update(neighbours(e.hex))
        return z

    def field(self, kind: str, goals: Iterable[Hex]) -> dict[Hex, int]:
        """Terrain-only cost to reach any goal hex, for a unit of this kind (ignores units)."""
        dist: dict[Hex, int] = {}
        heap = [(0, g) for g in goals if self.on_map(g) and self.cost(kind, g) is not None]
        heapq.heapify(heap)
        while heap:
            d, h = heapq.heappop(heap)
            if h in dist:
                continue
            dist[h] = d
            c_here = self.cost(kind, h) or 1
            for n in neighbours(h):
                if self.on_map(n) and n not in dist and self.cost(kind, n) is not None:
                    heapq.heappush(heap, (d + c_here, n))
        return dist

    def reachable(self, u: Unit, avoid_zoc: bool = False) -> dict[Hex, int]:
        """Hexes the unit can end its move in this phase, with the points spent (rules section 5)."""
        allowance: int = self.types[u.kind]["move"]
        zoc = self.zoc(u.side)
        spent: dict[Hex, int] = {u.hex: 0}
        heap = [(0, u.hex)]
        while heap:
            d, h = heapq.heappop(heap)
            if d > spent.get(h, INF):
                continue
            if h != u.hex and (h in zoc or self.terrain[h] == "bridge"):
                continue  # entering a zone of control, or the narrow bridge, ends the move
            for n in neighbours(h):
                if not self.on_map(n):
                    continue
                c = self.cost(u.kind, n)
                if c is None:
                    continue
                here = [o for o in self.anyone_at(n) if o is not u]
                if any(o.side != u.side for o in here):
                    continue  # no passing an enemy
                if not u.is_cmd and self.terrain[n] in SINGLE_FILE and any(not o.is_cmd for o in here):
                    continue  # nor a friendly unit on the bridge or the causeway
                if avoid_zoc and n in zoc:
                    continue
                nd = d + c
                if nd > allowance and not (h == u.hex):
                    continue
                if nd > allowance:
                    nd = allowance  # a unit may always move at least 1 hex
                if nd < spent.get(n, INF):
                    spent[n] = nd
                    heapq.heappush(heap, (nd, n))
        return {h: d for h, d in spent.items() if h == u.hex or self.can_end(u, h)}

    def move_toward(self, u: Unit, goals: set[Hex], avoid_zoc: bool = False) -> None:
        if u.hex in goals:
            return
        f = self.field(u.kind, goals)
        options = self.reachable(u, avoid_zoc)
        best = min(options, key=lambda h: (f.get(h, INF), options[h]))
        if f.get(best, INF) >= f.get(u.hex, INF):
            return
        self.relocate(u, best)

    def relocate(self, u: Unit, h: Hex) -> None:
        if h == u.hex:
            return
        # A charge needs 2+ hexes over open ground; count the open hexes along a straight-ish line.
        if self.terrain[h] == "open":
            u.open_hexes_moved += distance(u.hex, h)
        u.hex = h
        u.moved = True
        if h in self.north:
            u.crossed = True

    # ---- combat ------------------------------------------------------------------------------------

    def column(self, a: Unit, d: Unit) -> int:
        ta, td = self.types[a.kind], self.types[d.kind]
        col: int = ta["attack"] - td["defence"]
        if self.terrain[d.hex] == "hill":
            col -= 1
        if d.order[0] in ("hold", "wait") and not d.moved:
            col -= 1
        if a.kind == "horse" and d.kind == "spear":
            col -= 1
        if a.kind == "horse" and a.open_hexes_moved >= 2:
            col += 1
        if a.disordered or self.terrain[a.hex] == "marsh":
            col -= 1
        if d.disordered or self.terrain[d.hex] == "marsh":
            col += 1
        if self.terrain[a.hex] == "bridge":
            col -= 1
        if self.terrain[d.hex] == "bridge":
            col += 1
        return max(-3, min(3, col))

    def lose(self, u: Unit, n: int) -> None:
        if n <= 0 or not u.alive:
            return
        n = min(n, u.steps)
        u.steps -= n
        u.morale -= n
        if u.side == "scots":
            self.stats.scots_steps_lost += n
        else:
            self.stats.english_steps_lost += n
        if u.steps == 0:
            self.destroy(u)

    def destroy(self, u: Unit) -> None:
        u.alive = False
        if not u.is_cmd:
            for c in self.anyone_at(u.hex):
                if c.is_cmd and c.side == u.side and c.alive:
                    self.stats.log.append(f"  {c.id} dies with {u.id}")
                    self.destroy(c)
        if u.is_cmd:
            for o in self.alive(u.side):
                o.morale -= 2

    def attack(self, a: Unit, d: Unit) -> None:
        if a.side == "scots":
            self.scots_attacked = True
        col = self.column(a, d)
        roll = self.rng.randint(1, 6)
        result = self.data["combatTable"]["rows"][str(roll)][self.data["combatTable"]["columns"].index(col)]
        a_loss = d_loss = 0
        retreat = False
        for part in result.split():
            if part.startswith("A"):
                a_loss = int(part[1:])
            elif part.startswith("D"):
                d_loss = int(part[1:])
            elif part == "R":
                retreat = True
        if d.disordered:
            d.morale -= 1
        start = d.hex
        self.lose(a, a_loss)
        self.lose(d, d_loss)
        if retreat and d.alive:
            spots = [
                n for n in neighbours(d.hex)
                if self.on_map(n) and self.cost(d.kind, n) is not None and self.can_end(d, n)
                and distance(n, a.hex) > 1
            ]
            if spots:
                zoc = self.zoc(d.side)
                spots.sort(key=lambda n: (n in zoc, -distance(n, a.hex)))
                for c in self.anyone_at(d.hex):
                    if c.is_cmd and c is not d and c.side == d.side:
                        c.hex = spots[0]  # a commander retreats with his unit
                d.hex = spots[0]
            else:
                self.lose(d, 1)
        self.stats.log.append(f"  {a.id} attacks {d.id} col {col:+d} roll {roll}: {result}")
        if a.alive and not a.is_cmd and (not d.alive or d.hex != start) and self.cost(a.kind, start) is not None:
            if self.can_end(a, start):
                self.relocate(a, start)

    def choose_target(self, u: Unit) -> Unit | None:
        foes = [
            e for e in self.alive(self.enemy_of(u.side))
            if distance(e.hex, u.hex) == 1 and (not e.is_cmd or self.unit_at(e.hex) is None)
        ]
        if not foes:
            return None
        if u.side == "english":
            return min(foes, key=lambda e: (self.types[e.kind]["defence"], e.steps))
        return max(foes, key=lambda e: (self.column(u, e), -e.steps))

    # ---- the turn ----------------------------------------------------------------------------------

    def english_command(self, turn: int) -> None:
        war = next((u for u in self.alive("english") if u.id == "WAR"), None)
        cre = next((u for u in self.alive("english") if u.id == "CRE"), None)
        pending = {r.target for r in self.riders}
        north_lost = sum(
            u.start_steps - u.steps + (u.steps if u.routing else 0)
            for u in self.units if u.side == "english" and u.crossed and not u.is_cmd
        )
        if war is None:
            return
        crossed = sum(1 for u in self.units if u.side == "english" and u.crossed and not u.is_cmd)
        if self.scots_attacked and crossed < self.caution_below and not self.recalled:
            self.recalled = True
            self.stats.log.append(f"  Warenne recalls the vanguard: attacked with only {crossed} across")
        if north_lost >= self.give_up_at:
            self.recalled = True
        if self.recalled:
            targets = [
                u for u in self.alive("english")
                if u.hex in self.north and not u.routing and u.order[0] != "withdraw" and u.id not in pending
            ]
            for u in sorted(targets, key=lambda u: distance(u.hex, BRIDGE)):
                if not self.rider_pool:
                    break
                self.send_rider(war, u, ("withdraw", WITHDRAW_HEX))
            return
        waiting = [
            u for u in self.alive("english")
            if not u.is_cmd and u.order[0] == "hold" and u.hex not in self.north and u.id not in pending
        ]
        given = 0
        for u in sorted(waiting, key=lambda u: distance(u.hex, BRIDGE)):
            if given == 2:
                break
            if distance(u.hex, war.hex) <= 1:
                u.order = ("advance", None)
                given += 1
            elif self.rider_pool:
                self.send_rider(war, u, ("advance", None))
                given += 1
        if cre is not None:
            for u in self.alive("english"):
                if not u.is_cmd and u.order[0] == "hold" and distance(u.hex, cre.hex) <= 1:
                    u.order = ("advance", None)

    def send_rider(self, cmd: Unit, u: Unit, order: tuple[str, Any]) -> None:
        rid = self.rider_pool.pop(0)
        self.riders.append(Rider(rid, cmd.hex, u.id, order))
        self.stats.riders_sent += 1

    def scots_command(self, turn: int) -> None:
        if self.scots_plan != "historical" or self.signal_given:
            return
        crossed = sum(1 for u in self.units if u.side == "english" and not u.is_cmd and u.crossed)
        if crossed >= self.signal_at:
            wal = next((u for u in self.alive("scots") if u.id == "WAL"), None)
            if wal is None:
                return
            self.signal_given = True
            self.signal_pending = [
                u.id for u in self.alive("scots") if distance(u.hex, wal.hex) <= self.signal_range
            ]
            self.stats.signal_turn = turn
            self.stats.crossed_at_signal = crossed
            self.stats.log.append(f"  Wallace signals ATTACK ({crossed} English units across)")

    def deliver(self, side: str) -> None:
        if side == "scots":
            if self.signal_pending is not None:
                for u in self.alive("scots"):
                    if u.id in self.signal_pending and u.order[0] == "wait":
                        u.order = u.order[1]
                self.signal_pending = None
            return
        zoc = self.zoc("english")
        for r in list(self.riders):
            target = next((u for u in self.alive("english") if u.id == r.target), None)
            path = self.rider_path(r.hex, target.hex, zoc) if target is not None else None
            if target is None or path is None:
                self.riders.remove(r)
                self.stats.riders_lost += 1
                self.stats.log.append(f"  rider R{r.id} to {r.target} is cut off")
                continue
            budget = self.rider_speed
            pos = r.hex
            for h, step_cost in path:
                if step_cost > budget:
                    break
                budget -= step_cost
                pos = h
            r.hex = pos
            if pos == target.hex:
                target.order = r.order
                self.riders.remove(r)
                self.rider_pool.append(r.id)
                self.stats.riders_delivered += 1

    def rider_path(self, start: Hex, goal: Hex, zoc: set[Hex]) -> list[tuple[Hex, int]] | None:
        best: dict[Hex, int] = {start: 0}
        prev: dict[Hex, Hex] = {}
        heap = [(0, start)]
        while heap:
            d, h = heapq.heappop(heap)
            if h == goal:
                break
            if d > best.get(h, INF):
                continue
            for n in neighbours(h):
                if not self.on_map(n):
                    continue
                c = self.rider_costs.get(self.terrain[n])
                if c is None:
                    continue
                if any(o.side != "english" for o in self.anyone_at(n)):
                    continue
                if n in zoc and n != goal:
                    continue  # riders don't pass enemy lines; only their own unit's hex is allowed
                if d + c < best.get(n, INF):
                    best[n] = d + c
                    prev[n] = h
                    heapq.heappush(heap, (d + c, n))
        if goal not in best:
            return None
        steps: list[tuple[Hex, int]] = []
        h = goal
        while h != start:
            p = prev[h]
            steps.append((h, self.rider_costs[self.terrain[h]] or 1))
            h = p
        return list(reversed(steps))

    def act(self, side: str) -> None:
        foes = self.alive(self.enemy_of(side))
        order = sorted(
            self.alive(side), key=lambda u: min((distance(u.hex, e.hex) for e in foes), default=0)
        )
        for u in order:
            if not u.alive:
                continue
            u.moved = False
            u.open_hexes_moved = 0
            if u.routing:
                self.rout_move(u)
                continue
            kind, arg = u.order
            if kind == "advance":
                if u.id == "WAR":
                    continue
                foes = self.alive(self.enemy_of(side))
                if not foes:
                    continue
                if not any(distance(e.hex, u.hex) == 1 for e in foes if not e.is_cmd):
                    f = self.field(u.kind, {u.hex})
                    nearest = min(
                        foes, key=lambda e: min((f.get(n, INF) for n in neighbours(e.hex)), default=INF)
                    )
                    goals = {n for n in neighbours(nearest.hex) if self.on_map(n)}
                    self.move_toward(u, goals, avoid_zoc=u.is_cmd)
                if not u.is_cmd:
                    t = self.choose_target(u)
                    if t is not None:
                        self.attack(u, t)
            elif kind == "withdraw":
                goals = {h for h in self.terrain if h[1] >= 9 and self.cost(u.kind, h) is not None}
                self.move_toward(u, goals)
                if u.hex in goals:
                    u.order = ("hold", None)

    def rout_move(self, u: Unit) -> None:
        options = self.reachable(u)
        if any(self.on_edge(h) for h in options):
            u.alive = False
            self.stats.log.append(f"  {u.id} routs off the map")
            return
        if len(options) == 1:
            u.alive = False
            self.stats.log.append(f"  {u.id} surrenders")
            return
        foes = self.alive(self.enemy_of(u.side))
        best = max(options, key=lambda h: min((distance(h, e.hex) for e in foes), default=0))
        self.relocate(u, best)

    def morale_step(self) -> None:
        for u in self.alive():
            if u.is_cmd:
                continue
            if u.morale <= 0:
                u.routing = True
            u.disordered = u.morale <= 3

    def english_lost(self) -> int:
        return sum(
            u.start_steps - (u.steps if u.alive and not u.routing else 0)
            for u in self.units if u.side == "english" and not u.is_cmd and u.crossed
        )

    def check_victory(self) -> str | None:
        scots = self.english_lost() >= self.data["victoryValues"]["scotsSteps"]
        on_firm = sum(
            1 for u in self.alive("english")
            if not u.is_cmd and not u.disordered and not u.routing and u.hex in self.firm_north
        )
        english = on_firm >= self.data["victoryValues"]["englishUnits"]
        if scots and english:
            return "draw"
        if scots:
            return "scots"
        if english:
            return "english"
        return None

    def play(self, turn_limit: int) -> Stats:
        for turn in range(1, turn_limit + 1):
            self.stats.turns = turn
            self.stats.log.append(f"turn {turn}")
            for side in ("english", "scots"):
                if side == "english":
                    self.english_command(turn)
                else:
                    self.scots_command(turn)
                self.deliver(side)
                self.act(side)
                self.morale_step()
            result = self.check_victory()
            crossed = sum(1 for u in self.units if u.side == "english" and u.crossed and not u.is_cmd)
            self.stats.log.append(
                f"  end of turn: English across {crossed}, English steps lost or routing {self.english_lost()}"
            )
            if result is not None:
                self.stats.winner = result
                break
        return self.stats


STRATEGIES: dict[str, tuple[str, int]] = {
    **{f"historical-{k}": ("historical", k) for k in (2, 3, 4, 5, 6, 7)},
    "early": ("early", 0),
    "passive": ("passive", 0),
}


def summarise(name: str, results: list[Stats]) -> str:
    n = len(results)

    def pct(pred: Callable[[Stats], bool]) -> str:
        return f"{100 * sum(1 for r in results if pred(r)) / n:4.0f}%"

    turns = statistics.mean(r.turns for r in results)
    sent = statistics.mean(r.riders_sent for r in results)
    lost = statistics.mean(r.riders_lost for r in results)
    return (
        f"{name:14} Scots {pct(lambda r: r.winner == 'scots')}  English {pct(lambda r: r.winner == 'english')}"
        f"  draw {pct(lambda r: r.winner == 'draw')}   turns {turns:4.1f}   riders sent {sent:3.1f} cut off {lost:3.1f}"
        f"   steps lost S/E {statistics.mean(r.scots_steps_lost for r in results):4.1f}"
        f"/{statistics.mean(r.english_steps_lost for r in results):4.1f}"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=300)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--trace", choices=sorted(STRATEGIES))
    args = ap.parse_args()
    data = load_data()
    if args.trace:
        plan, k = STRATEGIES[args.trace]
        stats = Game(data, args.seed, plan, k).play(data["turnLimit"])
        print("\n".join(stats.log))
        print(f"winner: {stats.winner} after {stats.turns} turns")
        return
    for name, (plan, k) in STRATEGIES.items():
        results = [Game(data, args.seed + i, plan, k).play(data["turnLimit"]) for i in range(args.games)]
        print(summarise(name, results))


if __name__ == "__main__":
    main()
