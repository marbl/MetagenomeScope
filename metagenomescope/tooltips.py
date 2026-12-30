LB = "\n\n"
PLACEHOLDER = "$$$"

###############################################################################
# Control panel
###############################################################################

DRAW = (
    f"Tools for drawing the graph, or parts of it."
    f"{LB}"
    '"Component(s), by size rank": specify a number (e.g. "1"), '
    'a list (e.g. "1, 2"), a range (e.g. "2 - 4"), or a half-open range '
    '(e.g. "2 -") to draw these components. (Components are sorted from '
    "biggest to smallest [before decoupling], based on node count and "
    "breaking ties by edge count and total sequence length; #1 is the "
    "biggest.)"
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
    f"{LB}"
    "This is an exact search; you need to specify the node name(s) as they "
    "were given in your input graph."
)

SELECTED = (
    "These tables show info about all selected nodes, edges, and patterns."
)

SEQUENCES = "Tools for analyzing sequences in the graph."

PATHS = (
    'This table shows info about all "available" paths. '
    'We say that a path is "available" if all nodes or edges in this path are '
    "currently drawn."
    f"{LB}"
    "(Note that, for now, the reverse-complementary version of a node or "
    'edge does not count as "available" for paths spanning that node or edge. '
    'Drawing all components, with the "just nonredundant" and "decoupling" '
    "options turned off, should result in all paths being available.)"
)

PATHS_ZOOM = (
    "If checked: when a path is selected, zoom to show the elements within it."
)

PATHS_TOAST = (
    "If checked: when a path is selected, show a dialog message with some "
    "details about it."
)

COLORS = (
    "These buttons change how nodes and edges are colored. "
    f"{LB}"
    '"Random": we will use random colors (making sure to keep '
    "reverse-complementary nodes X and -X the same color; we'll do the "
    "same thing for reverse-complementary edges)."
    f"{LB}"
    '"Uniform": we will use the same colors for each node, and '
    "the same colors for each edge."
    f"{LB}"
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
    '"Rotate": edge labels will be rotated to try to match edge direction.'
)

FONT_SIZE = "Adjusts how big labels are."

EXPAND_PATTERNS = (
    "If checked: patterns' boundaries will be expanded based on the sizes of "
    "their descendant nodes' or patterns' labels."
)

SCREENSHOTS = (
    "Tools for configuring and taking screenshots of the graph. You can use "
    "the top buttons to select the output filetype."
)

SCALING_FACTOR = (
    "Scales up the screenshot by this much. If you want a "
    "really high quality screenshot, this can be useful (but making it too "
    "big can result in super large output image files, so be careful...)"
)

###############################################################################
# Drawing options modal
###############################################################################

# scope settings

NR = (
    "If checked: when drawing multiple components at once, don't show "
    '"redundant" components. That is, if two components are perfect mirror '
    'images of each other (e.g. "-2 \u2192 -1 \u2192 3" and '
    '"-3 \u2192 1 \u2192 2"), then '
    "only draw one of them. (We draw the component with more + nodes.)"
)

DC = (
    'If checked: when drawing "strand-tangled" components, i.e. components '
    "that contain both a node X and its reverse-complementary node -X, "
    "filter these components to only show one copy (+ or \u2212) of each node "
    "and edge."
    f"{LB}"
    "This will make some pairs of edges (those that connect a shown and "
    "unshown node) "
    "impossible to draw in either orientation: we refer to these edges as "
    '"invalidated." For each pair of invalidated edges, we will pick one '
    "copy of this edge and draw it as being connected to the "
    "reverse-complement of its unshown node (which *will* be shown). This "
    "edge will connect to that node on the opposite side (left or right) as "
    "usual, and will be drawn with a special slightly-dashed style."
)

PATTS = (
    "If checked: show patterns. If unchecked: don't show patterns. Note that, "
    "for now, we still show split nodes and fake edges even if we "
    "are not showing patterns."
)

# modifier settings

RECURSIVE = (
    "If checked: lay out descendant patterns first, then use their layouts' "
    "boundaries to fill in the layout of their ancestor patterns. This "
    "prevents edges from being routed through the boundaries of unrelated "
    "patterns, and can make the layout look more linear. This is at the cost "
    "of making the layout generally take longer."
    f"{LB}"
    "Note that, for now, this option is disabled if decoupling is checked."
)

PORTS = (
    "If checked: tell dot (the layout engine) to make edges enter nodes on "
    "the left side, and exit nodes from the right side."
)

QUAD_BEZIER = (
    "If checked: try to reduce cubic Bézier curves (defining the path taken "
    "by edges) to quadratic Bézier curves. This should make the "
    "visualization look a bit nicer, since dot produces edges that are "
    "series of cubic Béziers but Cytoscape.js expects edges to be "
    "series of quadratic Béziers."
    f"{LB}"
    "Note that we currently do this reduction in a lazy way (just averaging "
    "the middle two points of each cubic Bézier). It seems to work "
    "fine, though."
)

HCENTER = (
    "If checked: when laying out multiple components at once, "
    "horizontally center each row."
)

ANIMATE = (
    "If checked: when using these client-side layout algorithms, "
    "animate the layout / drawing process."
)

# layout parameters

RANKSEP = (
    'Distance between "ranks" of nodes. Higher values stretch the graph out '
    "to the right."
)

K = "Spring constant. Higher values should increase edge length."

OVERLAP_SCALING = (
    "Scale layout by this much. Bigger magnitudes should increase scaling."
)

# Style tab

NODE_SELECTED = (
    "These options control what visual changes, if any, are given to the "
    "node(s) that you select."
    f"{LB}"
    "If you want selected nodes to stand out even more, it may be helpful to "
    'set node colors to "Uniform".'
)

EDGE_THICKNESS = (
    "These options control the thicknesses of various types of edges."
    f"{LB}"
    "These values are given in pixels."
)

REAL_EDGES = (
    'By "real edges," we mean the actual edges that were defined in your '
    "graph file. This is in distinction to the fake edges that "
    "MetagenomeScope creates between split boundary nodes (see below)."
    f"{LB}"
    'Note that "invalidated edges" caused by decoupling (see the tooltip for '
    "that in the Layout tab of this dialog) are still real edges."
)

FAKE_EDGES = (
    '"Fake edges" are created when a node X is split into two boundary nodes, '
    '"X-L \u21e2 X-R".'
    f"{LB}"
    "By default these are drawn with a thick, sparsely-dashed style."
)

###############################################################################
# Search by sequence modal
###############################################################################

# headers

IN_SEQS = (
    "Here, you can specify sequence(s) to search for in the graph (i.e. in "
    f"the {PLACEHOLDER} file you provided)."
    f"{LB}"
    "Your input here should be in FASTA format."
)

ALN_RESULTS = (
    f"These results indicate cases where {PLACEHOLDER} found at least "
    "one alignment from a sequence in the graph to a sequence you "
    "provided above."
    f"{LB}"
    "Note that this does not necessarily prove that these are "
    '"meaningful" alignments! They could indicate relatively short '
    "matches, for example. The dot plot functionality could be "
    "helpful for investigating matches of interest."
    f"{LB}"
    "And on the other hand, not seeing an alignment here does not "
    "necessarily that a sequence you searched for is missing from "
    f"the graph; {PLACEHOLDER} does not work well with very short sequences, "
    "for example."
)

# alignment parameters

MM2_PRESET = (
    'Set a bunch of alignment parameters at once. The default, "sr", is '
    "intended for aligning short input sequences. See minimap2's "
    "documentation for info about the various available presets."
)

###############################################################################
# Dot plot modal
###############################################################################

AUTOFILL_1_2 = (
    'If 1 node is selected: show a "self dot plot" comparing this node\'s '
    "sequence with itself."
    f"{LB}"
    "If 2 nodes are selected: show a dot plot comparing their sequences. By "
    "default, the longer sequence goes on the x-axis."
)

AUTOFILL_BUBBLE = (
    "If a bubble is selected: show a dot plot comparing the two longest paths "
    "through this bubble. By default, the longest path goes on the x-axis, "
    "and the second-longest path goes on the y-axis."
)

AUTOFILL_PATH = (
    "If a path of nodes is selected: put this path on the specified axis."
    f"{LB}"
    '"But wait," you may be saying, "how do you determine if a path exists '
    "between the nodes I've selected?\""
    f"{LB}"
    f"Great question! Basically, what we do (at least for now) is try to find "
    "an Eulerian path of the "
    "induced subgraph of your selected nodes. That is, we try to find "
    "a path that visits each of the edges between these nodes once, "
    "allowing our path to visit a node multiple times if needed. (Note that "
    "we ignore loop edges, i.e. edges from a node to itself, when doing this.)"
)

DP_NODE_NAMES = (
    'Node name (e.g. "6") or ordered list of node names (e.g. "6, 7").'
)

KMER_SIZE = (
    'We\'ll show a dot for every pair of matching substrings (aka "k-mers") '
    "of this length."
    f"{LB}"
    "Smaller values can reveal more details, at the cost of showing more "
    "random matches between the sequences (resulting in more memory being "
    "needed)."
    f"{LB}"
    '"Autoselect" means that we will try to select a reasonable k-mer size '
    "based on the lengths of your input sequences."
)

MARKER_SIZE = (
    "Each dot (representing a match) will be drawn with this size. "
    "Bigger sizes make the dots more visually obvious, but big enough sizes "
    "can cause dots to overlap with each other."
    f"{LB}"
    '"Autoselect" means that we will try to pick the biggest '
    "size possible that will not cause overlap. (There might still be some "
    "overlap.) "
    "If the dot plot matrix between two sequences is very big, then this "
    "autoselected marker size may be small enough that matplotlib will not "
    "be able to show it. To avoid such cases, we round up the autoselected "
    f"marker size to {PLACEHOLDER} (even if this may cause some overlap)."
)

SPACE = (
    "If showing multiple dot plots at once, we'll use this much space between "
    "the plots."
    f"{LB}"
    "This should be a value from 0 - 1, representing a fraction of the "
    "average plot width / height."
)

SHOW_LENGTHS = (
    "Controls whether or not sequence lengths are shown in the plot's "
    "axis labels."
)

COLORCODE = (
    "Controls whether or not node names / lengths in the axis labels are "
    "given their assigned random color."
    f"{LB}"
    "(The goal of this is to make it easier to see at a glance which nodes "
    "are which, but if you don't like how that looks then you can turn this "
    "off.)"
)

###############################################################################
# Graph info modal
###############################################################################

NR_CC = (
    '"Yes": Represents each pair of reverse-complementary nodes / edges / '
    "components once, instead of twice."
    f"{LB}"
    '"No": Represents the full graph, even including reverse-complementary '
    "copies of things."
)

NODES_OR_EDGES = "Controls whether the plot shows node counts or edge counts."

MAX_BINS = (
    "Number of bins to use in the histogram. Note that this is not guaranteed "
    "to be followed perfectly; Plotly may choose a different number of bins."
)

MAX_X = (
    "Truncates the x-axis of the histogram to "
    "contain only values that are less than or equal to this value."
    f"{LB}"
    "This can be useful if there are big outlier(s) that you want to ignore."
)

SCALE = "Controls whether this axis' scale is linear or logarithmic."

SCALE_SYMLOG = (
    f"{SCALE}{LB}The logarithmic scale used here is symmetric, so it "
    "supports zero and negative values."
)

FANCY = (
    "Controls whether or not the plot uses fancy LaTeX equations in the axis "
    "labels."
)
