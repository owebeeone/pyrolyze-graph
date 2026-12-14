# PyRolyze Graph

An interactive graph for small desktop networks. Install the wheel with the
`qt6`, `tk` or `appkit` extra. The default install contains the model and
simulation and imports no GUI toolkit. Gryth and Gyldan are optional consumers.

```python
#@pyrolyze
from pyrolyze.api import pyrolyze, use_state
from pyrolyze_graph import Graph, Node, graph_view

GraphView = graph_view("qt6")
nodes = (Node("base", "Root"), Node("draft", "Draft", ("base",)))

@pyrolyze
def Diagram():
    selected, select = use_state("base")
    GraphView(Graph(nodes, selected, layout="hierarchy"), select)
```

Mount the component in a PyRolyze window or an expanding parent. Import PyRolyze
before loading the component module. Pass a new immutable graph when the data
changes. The selection callback receives the node ID. Node IDs must be unique
and each parent must exist. Use short labels. The hierarchy uses longest-path
levels, with unresolved cycles in a final band. Force mode uses attraction,
repulsion, friction and collision handling. It has quadratic pairwise cost.
Set `animate=False` to compute the resting layout without displaying intermediate
frames. The application supplies the palette and motion preference.

Click to select, drag a node to reposition it, drag the background to pan,
and scroll to zoom about the pointer. Home or 0 fits the graph. Arrow keys
move keyboard focus. Enter or Space selects. Escape cancels a drag.
The graph is a single native surface. Provide a list alternative for users
who need per-node accessibility semantics.

Run the tests with `python -m pytest` after installing the test extra.
