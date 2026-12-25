LB = "\n\n"

DRAW = (
    f"Tools for drawing the graph, or parts of it."
    f"{LB}"
    '"Component(s), by size rank": specify a number (e.g. "1"), '
    'a list (e.g. "1, 2"), a range (e.g. "2 - 4"), or a half-open range '
    '(e.g. "2 -") to draw these components. (Components are sorted from '
    "biggest to smallest, based on node count and breaking ties by edge "
    f"count and total sequence length; #1 is the biggest.)"
    f"{LB}"
    '"Component(s), by node name": specify a node name or list of node '
    f"names to draw the components containing these nodes."
    f"{LB}"
    '"Around certain node(s)": specify a node name or list of node names, '
    "as well as a distance parameter d > 0, to draw the neighborhood of "
    "everything within distance d around these nodes. (Note that, for now, "
    "this will not use decoupling.)"
    f"{LB}"
    '"Entire graph (all components)": draw everything. (Note that this '
    "will still respect the nonredundant / decoupling drawing options, if "
    "those are checked.)"
)
