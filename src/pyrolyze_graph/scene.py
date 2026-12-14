"""Logical coordinates, shared physics, hit testing and drawing commands."""

from collections.abc import Callable
from dataclasses import dataclass, field
from math import cos, hypot, sin, tau
from typing import Literal, Protocol

type Point = tuple[float, float]


@dataclass(frozen=True)
class Node:
    id: str
    label: str
    parents: tuple[str, ...] = ()


@dataclass(frozen=True)
class Palette:
    background: str = "#0e1116"
    surface: str = "#1c232e"
    text: str = "#dde3ee"
    edge: str = "#697c99"
    accent: str = "#e2b04a"
    selected: str = "#243347"


@dataclass(frozen=True)
class Graph:
    nodes: tuple[Node, ...]
    selected: str | None = None
    layout: Literal["hierarchy", "force"] = "hierarchy"
    palette: Palette = field(default_factory=Palette)
    animate: bool = True
    font_size: float = 12

    def __post_init__(self):
        ids = {n.id for n in self.nodes}
        if len(ids) != len(self.nodes) or "" in ids:
            raise ValueError("Graph needs unique nonempty node IDs")
        if self.layout not in ("hierarchy", "force") or self.font_size <= 0:
            raise ValueError("Invalid graph layout or font size")
        if any(p not in ids for n in self.nodes for p in n.parents):
            raise ValueError("Unknown parent")


class Painter(Protocol):
    def line(self, points: list[Point], color: str, width: float) -> None: ...
    def card(
        self,
        center: Point,
        width: float,
        height: float,
        fill: str,
        stroke: str,
        weight: float,
    ) -> None: ...
    def text(self, center: Point, label: str, color: str, size: float) -> None: ...


def levels(nodes):
    # Longest path from a root. Cycles and their descendants share a final band.
    incoming = {n.id: len(n.parents) for n in nodes}
    children = {n.id: [] for n in nodes}
    for n in nodes:
        for p in n.parents:
            children[p].append(n.id)
    queue = [i for i, v in incoming.items() if not v]
    groups = []
    while queue:
        groups.append(queue)
        following = []
        for i in queue:
            for child in children[i]:
                incoming[child] -= 1
                if not incoming[child]:
                    following.append(child)
        queue = following
    rest = [i for i, v in incoming.items() if v]
    if rest:
        groups.append(rest)
    return groups


class Scene:
    def __init__(self):
        self.graph = Graph(())
        self.positions: dict[str, Point] = {}
        self.velocity: dict[str, Point] = {}
        self.targets: dict[str, Point] = {}
        self.size = (1, 1)
        self.scale = 1.0
        self.world = (1, 1)
        self.width, self.height = 82, 32
        self.zoom = 1.0
        self.offset = (0.0, 0.0)
        self.hover = None
        self.focus = None
        self.press = None
        self.remaining = 0
        self.invalidate: Callable[[], None] = lambda: None
        self.choose: Callable[[str], None] = lambda key: None

    def update(self, graph: Graph, choose: Callable[[str], None]):
        self.choose = choose
        old = self.graph
        self.graph = graph
        if (old.nodes, old.layout, old.font_size) != (
            graph.nodes,
            graph.layout,
            graph.font_size,
        ):
            self.press = None
            self.focus = self.hover = None
            self.fit()
        elif old != graph:
            if not graph.animate and self.press is None:
                self.settle()
            self.invalidate()

    def resize(self, w, h):
        if self.size != (w, h) and min(w, h) > 1:
            self.size = w, h
            self.fit()

    def fit(self):
        self.zoom = 1.0
        self.press = None
        self.offset = (0.0, 0.0)
        w, h = self.size
        nodes = self.graph.nodes
        groups = levels(nodes)
        size = self.graph.font_size
        self.width = max(
            78, max((len(n.label) for n in nodes), default=0) * size * 0.66 + 17
        )
        self.height = max(32, size + 18)
        min_w = max(map(len, groups), default=1) * (self.width + 12) + 8
        min_h = len(groups) * (self.height + 30)
        fit = max(1, min_w / w, min_h / h)
        self.world = w * fit, h * fit
        W, H = self.world
        self.scale = 1 / fit
        self.targets = {}
        for j, group in enumerate(groups):
            for k, i in enumerate(group):
                self.targets[i] = (
                    W * (k + 0.5) / len(group),
                    H * (j + 0.5) / len(groups),
                )
        if self.graph.layout == "force" and len(groups) == 1:
            for j, n in enumerate(nodes):
                angle = tau * j / len(nodes)
                self.targets[n.id] = (
                    W * (0.5 + 0.32 * sin(angle)),
                    H * (0.5 - 0.32 * cos(angle)),
                )
        self.positions = dict(self.targets)
        self.velocity = {i: (0.0, 0.0) for i in self.positions}
        self.wake()

    def wake(self):
        self.remaining = 180 if self.positions else 0
        if not self.graph.animate and self.press is None:
            self.settle()
        self.invalidate()

    def settle(self):
        while self.remaining:
            self.step()

    def step(self):
        if not self.remaining:
            return
        self.remaining -= 1
        pos = self.positions
        hierarchical = self.graph.layout == "hierarchy"
        W, H = self.world
        forces = {
            i: [(x - pos[i][0]) * 0.08, (y - pos[i][1]) * 0.12]
            if hierarchical
            else [
                (W / 2 - pos[i][0]) * 0.006 + (x - pos[i][0]) * 0.008,
                (H / 2 - pos[i][1]) * 0.006 + (y - pos[i][1]) * 0.018,
            ]
            for i, (x, y) in self.targets.items()
        }

        def pull(a, b, f):
            dx, dy = pos[b][0] - pos[a][0], pos[b][1] - pos[a][1]
            forces[a][0] += dx * f
            forces[a][1] += dy * f
            forces[b][0] -= dx * f
            forces[b][1] -= dy * f

        if not hierarchical:
            length = max(self.width + 12, min(W, H) * 0.32)
            for n in self.graph.nodes:
                for p in n.parents:
                    dist = max(
                        1, hypot(pos[p][0] - pos[n.id][0], pos[p][1] - pos[n.id][1])
                    )
                    pull(n.id, p, 0.022 * (1 - length / dist))
            ids = list(pos)
            for j, a in enumerate(ids):
                for b in ids[j + 1 :]:
                    dx, dy = pos[b][0] - pos[a][0], pos[b][1] - pos[a][1]
                    pull(a, b, -(length**2 * 0.85) / max(25, hypot(dx, dy)) ** 3)
                    overlaps = (self.width + 12 - abs(dx), self.height + 14 - abs(dy))
                    if min(overlaps) > 0:
                        axis = 0 if overlaps[0] < overlaps[1] else 1
                        push = overlaps[axis] * (0.35 if (dx, dy)[axis] >= 0 else -0.35)
                        forces[a][axis] -= push
                        forces[b][axis] += push
        speed = 0
        for i, (x, y) in pos.items():
            if self.press and self.press[0] == i:
                continue
            vx, vy = self.velocity[i]
            fx, fy = forces[i]
            vx, vy = (vx + fx) * 0.76, (vy + fy) * 0.76
            mx, my = self.width / 2 + 4, self.height / 2 + 4
            nx, ny = max(mx, min(W - mx, x + vx)), max(my, min(H - my, y + vy))
            self.velocity[i] = nx - x, ny - y
            speed = max(speed, hypot(nx - x, ny - y))
            pos[i] = nx, ny
        if speed < 0.05:
            self.remaining = 0

    @property
    def factor(self):
        return self.scale * self.zoom

    def screen(self, i):
        return tuple(
            (p - s / 2) * self.factor + v / 2 + d
            for p, s, v, d in zip(self.positions[i], self.world, self.size, self.offset)
        )

    def hit(self, x, y):
        for i in reversed(self.positions):
            a, b = self.screen(i)
            if (
                abs(x - a) <= self.width * self.factor / 2
                and abs(y - b) <= self.height * self.factor / 2
            ):
                return i
        return None

    def down(self, x, y):
        i = self.hit(x, y)
        self.press = (i, x, y, self.positions.get(i, self.offset), False)
        self.focus = i
        self.invalidate()

    def move(self, x, y):
        if not self.press:
            i = self.hit(x, y)
            if self.hover != i:
                self.hover = i
                self.invalidate()
            return
        i, a, b, (u, v), drag = self.press
        if not drag and hypot(x - a, y - b) < 4:
            return
        self.press = (i, a, b, (u, v), True)
        if i is None:
            self.offset = (u + x - a, v + y - b)
        else:
            self.positions[i] = (u + (x - a) / self.factor, v + (y - b) / self.factor)
            self.velocity[i] = (0, 0)
            if self.graph.animate:
                self.remaining = 90
        self.invalidate()

    def up(self, x, y):
        if not self.press:
            return
        self.move(x, y)
        i, _, _, _, drag = self.press
        self.press = None
        if drag and i is not None:
            self.wake()
        elif i is not None and self.hit(x, y) == i:
            self.choose(i)

    def wheel(self, x, y, delta):
        if not delta or self.press:
            return
        old = self.zoom
        self.zoom = max(0.35, min(8, old * (1.15 if delta > 0 else 1 / 1.15)))
        self.offset = tuple(
            (q - v / 2) * (1 - self.zoom / old) + d * self.zoom / old
            for q, v, d in zip((x, y), self.size, self.offset)
        )
        self.invalidate()

    def key(self, key):
        ids = list(self.positions)
        if key in ("Home", "0"):
            self.fit()
        elif key == "Escape":
            if self.press:
                i, _, _, original, _ = self.press
                self.press = None
                if i is None:
                    self.offset = original
                else:
                    self.positions[i] = original
            self.focus = self.hover = None
        elif ids and key in ("Left", "Up", "Right", "Down"):
            i = self.focus or self.graph.selected
            j = ids.index(i) if i in ids else -1
            self.focus = ids[(j + (-1 if key in ("Left", "Up") else 1)) % len(ids)]
        elif key in ("Return", "space") and self.focus:
            self.choose(self.focus)
        else:
            return False
        self.invalidate()
        return True

    def paint(self, p: Painter):
        t = self.graph.palette
        z = self.factor
        w, h = self.width * z, self.height * z
        for node in self.graph.nodes:
            for parent in node.parents:
                x, y = self.screen(parent)
                a, b = self.screen(node.id)
                color = t.accent if self.graph.selected in (parent, node.id) else t.edge
                # Routes leave the parent and enter the child perpendicular to the cards.
                vertical = abs(b - y) > h + 6
                if vertical:
                    sign = 1 if b > y else -1
                    y += sign * h / 2
                    b -= sign * h / 2
                else:
                    sign = 1 if a > x else -1
                    x += sign * w / 2
                    a -= sign * w / 2
                points = []
                for k in range(25):
                    f = k / 24
                    u = f * f * (3 - 2 * f)
                    v = f * (1.5 - 1.5 * f + f * f)
                    dx, dy = (u, v) if vertical else (v, u)
                    points.append((x + (a - x) * dx, y + (b - y) * dy))
                p.line(points, color, 1.8)
                if vertical:
                    p.line(
                        [(a - 3, b - sign * 5), (a, b), (a + 3, b - sign * 5)],
                        color,
                        1.6,
                    )
                else:
                    p.line(
                        [(a - sign * 5, b - 3), (a, b), (a - sign * 5, b + 3)],
                        color,
                        1.6,
                    )
        for n in self.graph.nodes:
            selected = n.id == self.graph.selected
            hot = n.id in (self.hover, self.focus)
            xy = self.screen(n.id)
            p.card(
                xy,
                w,
                h,
                t.selected if selected else t.surface,
                t.accent if hot or selected else t.edge,
                2 if hot or selected else 1,
            )
            p.text(
                xy, n.label, t.accent if selected else t.text, self.graph.font_size * z
            )
