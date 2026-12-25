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

SEARCH = (
    'Specify a node name (e.g. "6") or list of node names (e.g. "6, 7") to '
    "search for these nodes."
)

SELECTED = (
    "These tables show info about all selected nodes, edges, and " "patterns."
)

SEQUENCES = "Tools for analyzing sequences in the graph."

COLORS = (
    "These buttons change how nodes and edges are colored. "
    '"Random" means we use random colors (making sure to keep '
    "reverse-complementary nodes the same color -- same for "
    'reverse-complementary edges), and "Uniform" '
    "means we use the same colors for each. "
    "We'll probably add more options here later..."
)

LABELS = (
    "Tools for adjusting node, edge, and pattern labels."
    f"{LB}"
    "You can use the top buttons to adjust which, if any, of {nodes / "
    "edges / patterns} are labeled. You can use the buttons below that to "
    "change the appearance of these elements' labels:"
    f"{LB}"
    '"Offset": labels will go a bit above elements. (Pattern labels are '
    "offset by default, so this will just increase how far away they are.)"
    f"{LB}"
    '"Outline": labels will get an outline.'
    f"{LB}"
    '"Rotate": edge labels will get rotated to try to match edge direction.'
)

LABEL_OPTIONS = (
    '"Font size": adjusts how big labels are.'
    f"{LB}"
    '"Expand patterns to fit labels": if this is checked, patterns\' '
    "boundaries will be expanded based on the sizes of their descendants' "
    "labels."
)

SCREENSHOTS = (
    "Tools for configuring and taking screenshots of the graph. You can use "
    "the top buttons to select the output filetype."
    f"{LB}"
    '"Scaling factor": scales up the screenshot by this much. If you want a '
    "really high quality screenshot, this can be useful (but making it too "
    "big can result in super large output image files, so be careful...)"
)
