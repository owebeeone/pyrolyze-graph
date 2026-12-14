from dataclasses import replace

import pytest
from pyrolyze_graph import Graph, Node, Scene

NODES = (
    Node("main", "Root"),
    Node("a", "A", ("main",)),
    Node("b", "B", ("main",)),
    Node("c", "Both", ("a", "b")),
)


def mounted(**options):
    scene = Scene()
    scene.resize(211, 245)
    selected = []
    scene.update(Graph(NODES, **options), selected.append)
    return scene, selected


def test_hierarchy_and_multiple_parents():
    scene, _ = mounted()
    assert scene.screen("main")[1] < scene.screen("a")[1] < scene.screen("c")[1]
    assert scene.screen("b")[1] == scene.screen("a")[1]

    class Recorder:
        def __init__(self):
            self.routes = []

        def line(self, points, *args):
            if len(points) > 3:
                self.routes.append(points)

        def card(self, *args):
            pass

        def text(self, *args):
            pass

    p = Recorder()
    scene.paint(p)
    assert len(p.routes) == 4
    assert p.routes[-1][-1] == p.routes[-2][-1]
    assert p.routes[-1][0] != p.routes[-2][0]


@pytest.mark.parametrize("layout", ["hierarchy", "force"])
def test_hit_drag_and_zoom(layout):
    scene, selected = mounted(layout=layout, animate=False)
    for node in NODES:
        x, y = scene.screen(node.id)
        assert scene.hit(x, y) == node.id
        scene.down(x, y)
        scene.up(x, y)
    assert selected == [n.id for n in NODES]
    scene.wheel(x, y, 120)
    assert scene.screen("c") == pytest.approx((x, y))
    scene.down(x, y)
    scene.move(x + 20, y + 20)
    assert scene.hit(x + 20, y + 20) == "c"
    scene.up(x + 20, y + 20)
    assert len(selected) == 4 and not scene.remaining
    scene.key("Home")
    assert scene.zoom == 1 and scene.offset == (0, 0)
    scene.key("Right")
    scene.key("Return")
    assert selected[-1] == "main"


def test_simulation_stops_and_selection_does_not_restart_it():
    scene, selected = mounted(layout="force")
    for _ in range(200):
        scene.step()
    assert not scene.remaining
    positions = scene.positions.copy()
    scene.update(replace(scene.graph, selected="c"), selected.append)
    assert scene.positions == positions and not scene.remaining
    x, y = scene.screen("a")
    scene.down(x, y)
    scene.move(x + 12, y)
    scene.key("Escape")
    assert scene.positions["a"] == positions["a"]
    scene.update(Graph(()), selected.append)
    scene.up(x, y)
    assert not selected


def test_invalid_edges_and_nodes():
    with pytest.raises(ValueError):
        Graph((NODES[1],))
    with pytest.raises(ValueError):
        Graph((NODES[0],) * 2)
    scene = Scene()
    scene.resize(200, 200)
    scene.update(
        Graph((Node("a", "A", ("b",)), Node("b", "B", ("a",)))), lambda _: None
    )
    assert len(scene.positions) == 2
