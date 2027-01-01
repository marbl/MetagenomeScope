from dash import html
from . import tooltips as tt

################################################################################
# Tooltips
###############################################################################


def get_tooltip(text, mr=False):
    attrs = {
        "data-bs-toggle": "tooltip",
        "data-bs-title": text,
    }
    # Basically, if the tooltip text is super long, allow the tooltip to get
    # wider than usual. But if the tooltip text is not that long then keep it
    # as the default. This is obviously just a silly heuristic
    if len(text) > 500:
        attrs["data-bs-custom-class"] = "big-tooltip"
    elif len(text) > 200:
        attrs["data-bs-custom-class"] = "medium-tooltip"
    if mr:
        margin_right = "0.5em"
    else:
        margin_right = "0.3em"
    return html.Span(
        className="bi bi-question-circle-fill",
        style={"padding": "0", "margin-right": margin_right},
        **attrs,
    )


###############################################################################
# Default drawing settings
###############################################################################

NR_CCS = "nr"
DECOUPLE = "decouple"
SHOW_PATTERNS = "patterns"
DEFAULT_SCOPE_SETTINGS = [NR_CCS, DECOUPLE, SHOW_PATTERNS]

DOT_TEXT = html.Span("dot", style={"font-style": "italic"})

SCOPE_SETTINGS_OPTIONS = [
    {
        "label": html.Span(
            [get_tooltip(tt.NR), "Just nonredundant components"]
        ),
        "value": NR_CCS,
    },
    {
        "label": html.Span(
            [get_tooltip(tt.DC), "Decouple strand-tangled components"]
        ),
        "value": DECOUPLE,
    },
    {
        "label": html.Span([get_tooltip(tt.PATTS), "Show patterns"]),
        "value": SHOW_PATTERNS,
    },
]

RECURSIVE = "recursive"
USE_GV_PORTS = "ports"
QUAD_BEZIER = "quadbezier"
HCENTER = "hcenter"
DO_LAYOUT_ANIMATION = "animate"

MODIFIER_SETTINGS_OPTIONS = [
    {
        "label": html.Span(
            [
                get_tooltip(tt.RECURSIVE),
                "Lay out patterns recursively (",
                DOT_TEXT,
                " only)",
            ]
        ),
        "value": RECURSIVE,
    },
    {
        "label": html.Span(
            [
                get_tooltip(tt.PORTS),
                "Fix edges' headports and tailports (",
                DOT_TEXT,
                " only)",
            ]
        ),
        "value": USE_GV_PORTS,
    },
    {
        "label": html.Span(
            [
                get_tooltip(tt.QUAD_BEZIER),
                "Reduce cubic Béziers to quadratic (",
                DOT_TEXT,
                " only)",
            ]
        ),
        "value": QUAD_BEZIER,
    },
    {
        "label": html.Span(
            [
                get_tooltip(tt.HCENTER),
                "Horizontally center rows (",
                DOT_TEXT,
                " & sfdp only)",
            ]
        ),
        "value": HCENTER,
    },
    {
        "label": html.Span(
            [get_tooltip(tt.ANIMATE), "Animate layout (Dagre & fCoSE only)"]
        ),
        "value": DO_LAYOUT_ANIMATION,
    },
]
DEFAULT_MODIFIER_SETTINGS = [
    HCENTER,
    USE_GV_PORTS,
    QUAD_BEZIER,
    DO_LAYOUT_ANIMATION,
]


COLORING_RANDOM = "random"
COLORING_UNIFORM = "uniform"
COLORING_GRAPH = "graph"

DEFAULT_NODE_COLORING = COLORING_RANDOM
DEFAULT_EDGE_COLORING = COLORING_RANDOM

NODE_LABELS = "nodelbls"
EDGE_LABELS = "edgelbls"
PATTERN_LABELS = "pattlbls"
DEFAULT_LABELS_NODE_CENTRIC = [NODE_LABELS]
DEFAULT_LABELS_EDGE_CENTRIC = [EDGE_LABELS]

LABEL_OFFSET = "offsetlbls"
LABEL_OUTLINE = "outlinelbls"
LABEL_AUTOROTATE_EDGE = "autorotedgelbls"
DEFAULT_NODE_LABEL_SETTINGS = []
DEFAULT_EDGE_LABEL_SETTINGS = [LABEL_OFFSET]
DEFAULT_PATTERN_LABEL_SETTINGS = []

LABELS_EXPAND_PATTERNS = "lblexpandpatt"
DEFAULT_EXPAND_SETTINGS = []

SELECTED_NODE_DARKEN = "darken"
SELECTED_NODE_BORDER = "border"
SELECTED_NODE_COLOR = "color"
DEFAULT_SELECTED_NODE_SETTINGS = [SELECTED_NODE_DARKEN]

SCREENSHOT_PNG = "png"
SCREENSHOT_JPG = "jpg"
SCREENSHOT_SVG = "svg"
DEFAULT_SCREENSHOT_FILETYPE = SCREENSHOT_PNG

LAYOUT_DOT = "dot"
LAYOUT_SFDP = "sfdp"
LAYOUT_DAGRE = "dagre"
LAYOUT_FCOSE = "fcose"
DEFAULT_LAYOUT_ALG = LAYOUT_DOT
LAYOUT2GVPROG = {LAYOUT_DOT: "dot", LAYOUT_SFDP: "sfdp"}
# basically, we don't want to support these settings with sfdp, so encode that
# here
GVLAYOUT2RECURSIVE = {LAYOUT_DOT: True, LAYOUT_SFDP: False}
GVLAYOUT2GV_PORTS = {LAYOUT_DOT: True, LAYOUT_SFDP: False}
GVLAYOUT2RECORD_EDGE_CTRL_PTS = {LAYOUT_DOT: True, LAYOUT_SFDP: False}

# node-centric graphs have bigger nodes and don't (usually) have long edge
# labels, so we can squish the ranks closer together. for edge-centric graphs
# though we have smaller nodes and longer edge labels, so space things further
# apart. (We COULD specify edge labels in dot to make this impact the layout
# but that makes layout take longer)
NODECENTRIC_2_DEFAULT_DOT_RANKSEP = {True: 0.5, False: 1}

# values are in em
NODECENTRIC_2_DEFAULT_LABELFONTSIZE = {True: 1, False: 0.5}

# values are in px, per cy.edges()[0].numericStyleUnits("width")
NODECENTRIC_2_REAL_DEFAULT_EDGEWIDTH = {True: 7, False: 3}
NODECENTRIC_2_REAL_SELECTED_EDGEWIDTH = {True: 13, False: 8}
NODECENTRIC_2_FAKE_DEFAULT_EDGEWIDTH = {True: 13, False: 8}
NODECENTRIC_2_FAKE_SELECTED_EDGEWIDTH = {True: 18, False: 10}

###############################################################################
# Coloring UI
###############################################################################

COLORFUL_RANDOM_TEXT = html.Span(
    [
        html.Span(
            "R",
            style={"color": "#e00"},
        ),
        html.Span(
            "a",
            style={"color": "#e70"},
        ),
        html.Span(
            "n",
            style={"color": "#aa8822"},
        ),
        html.Span(
            "d",
            style={"color": "#22aa11"},
        ),
        html.Span(
            "o",
            style={"color": "#0bf"},
        ),
        html.Span(
            "m",
            style={"color": "#d3d"},
        ),
    ]
)

###############################################################################
# Default path settings
###############################################################################

PATH_SETTINGS_ZOOM = "zoom"
PATH_SETTINGS_TOAST = "toast"

PATH_SETTINGS_OPTIONS = [
    {
        "label": html.Span(
            [
                get_tooltip(tt.PATHS_ZOOM),
                "Zoom in on selected paths",
            ]
        ),
        "value": PATH_SETTINGS_ZOOM,
    },
    {
        "label": html.Span(
            [
                get_tooltip(tt.PATHS_TOAST),
                "Show selected paths' details",
            ]
        ),
        "value": PATH_SETTINGS_TOAST,
    },
]

DEFAULT_PATH_SETTINGS = [PATH_SETTINGS_ZOOM, PATH_SETTINGS_TOAST]

###############################################################################
# HTML separators
###############################################################################

PARAM_LIST_SEP = html.Span(" / ")
OPTIONS_SEP = html.Div(style={"margin-top": "0.3em"})
MEDIUM_SEP = html.Div(style={"margin-top": "0.7em"})
BIGGER_SEP = html.Div(style={"margin-top": "1em"})

###############################################################################
# Charts in the info dialog
###############################################################################

# axis scales (correspond to yaxis_type plotly go.Histogram settings)
SCALE_LINEAR = "linear"
SCALE_LOG = "log"

# should a chart show nodes or edges?
# Note that these strings are literally used in chart titles / etc
CHART_NODES = "nodes"
CHART_EDGES = "edges"

# use different colors for the histogram of #nodes per cc vs. #edges per cc
ELE_TYPE_TO_HIST_BAR_COLOR = {CHART_NODES: "#0a0", CHART_EDGES: "#7a0"}

# single means "only show NR components and decouple strand-tangled components"
# double means "show all components, and do not take into account decoupling"
CHART_SINGLE = "single"
CHART_DOUBLE = "double"

# yes means show fancy LaTeX math labels; no means don't.
# matters because some browsers / environments* mess up the y-axis label so this
# gives us a bail out option *(e.g. firefox on macos)
FANCY_LABELS_YES = "yes"
FANCY_LABELS_NO = "no"

# if a graph has < this many components, then don't bother aggregating its
# components in the treemap
MIN_LARGE_CC_COUNT = 100

# Used for the cov / len component scatterplot
NO_COMPONENTS_SELECTED_MSG = html.Span(
    [
        "No components selected. You can use the ",
        html.Span("Box / Lasso Select", style={"font-weight": "bold"}),
        " tools in the plot above to select components, which will show "
        "their size ranks here. You could then copy and paste them into "
        "the controls for drawing components.",
    ]
)


###############################################################################
# Dot plot UI
###############################################################################

# html used to represent this parameter, because of course i gotta italicize
# the "k" who do you think i am
K_TEXT = html.Span("k", style={"font-style": "italic"})
KMER_TEXT = html.Span([K_TEXT, "-mer size"])

# Is the user specifying a sequence name in the FASTA file, or giving an
# arbitrary sequence?
GRAPH_SEQ = "graph"
OTHER_SEQ = "other"

# Should we automatically select the k-mer size, or let the user specify it
# manually?
K_AUTO = "auto"
K_MANUAL = "manual"

# same deal for marker size
MARKERSIZE_AUTO = "auto"
MARKERSIZE_MANUAL = "manual"

# whether or not to show seq lengths in the axis labels of the dot plot
SHOW_LENGTHS_YES = "yes"
SHOW_LENGTHS_NO = "no"

# whether or not to colorcode node labels in the dot plot
COLORCODE_YES = "yes"
COLORCODE_NO = "no"
# used when colorcoding is off, or for "other" sequences
DEFAULT_LABEL_COLOR = "#000000"

K_DEFAULT = 21
MARKERSIZE_DEFAULT = 0.1
SPACE_DEFAULT = 0
SHOW_LENGTHS_DEFAULT = SHOW_LENGTHS_YES
COLORCODE_DEFAULT = COLORCODE_YES

# There is some witchcraft associated with this; see the commit message for
# https://github.com/marbl/MetagenomeScope/commit/89678c470b58facb8ac69a9824a8654730128dcb
POINTS_PER_INCH_MATPLOTLIB = 72 / 1.3125

# If the automatically-set marker size would be less than this, then bump it
# up to this. Seems to be necessary for drawing e.g. the E. coli K-12 vs. O157
# dot plot from the wotplot docs (at least at default DPIs).
MIN_MARKERSIZE = 0.01

# Make the internal spines of subplots appear colored gray
INTERNAL_SPINE_COLOR = "#bbb"

# We want the internal spines of subplots to be below the other spines (i.e.
# the ones on the boundary of the ENTIRE plot, that remain colored black), but
# we also want these spines to be above the markers drawn by spy(). As of
# writing matplotlib reports the z-order of the outer spines as 2.5, so this
# value seems to work well.
INTERNAL_SPINE_ZORDER = 2.2

# font sizes of axis labels
LABEL_FONTSIZE_GRID = 8
LABEL_FONTSIZE_SOLO = 15

###############################################################################
# Component size rank selection
###############################################################################

# In theory we could support "--" without too much work, but ... that gives
# me the heebie jeebies
RANGE_DASHES = ("-", "\u2013", "\u2014")

###############################################################################
# General table stuff (both paths and selected nodes/edges/patterns)
###############################################################################
DASH_GRID_OPTIONS = {
    "theme": "legacy",
    # We need to include this, or column names that include periods (e.g.
    # "mult." in Flye output) will completely explode the tables and make me
    # spend like an hour debugging it. https://stackoverflow.com/q/58772051
    # https://dash.plotly.com/dash-ag-grid/column-definitions#suppressing-field-dot-notation
    "suppressFieldDotNotation": True,
    # Both of these are needed to allow selecting/copying text from the tables
    # (at least using the ordinary browser text selection controls):
    # https://dash.plotly.com/dash-ag-grid/clipboard#regular-text-selection
    "enableCellTextSelection": True,
    "ensureDomOrder": True,
    # Custom column type, for formatting sorted lists of connected component #s
    "dataTypeDefinitions": {
        "sortedNumList": {
            "extendsDataType": "object",
            "baseDataType": "object",
            "valueFormatter": {
                "function": "sortedNumListValueFormatter(params.value)"
            },
        }
    },
}

###############################################################################
# Table of paths
###############################################################################

# these are just the IDs of the columns, we'll come up with something fancier
# for the UI. Since these apparently need to be repeated once for every row in
# rowData, let's use shorter strings to reduce the amount of space we need...?
# probably won't matter tho
PATH_TBL_NAME_COL = "N"
PATH_TBL_COUNT_COL = "C"
PATH_TBL_CC_COL = "O"

###############################################################################
# Tables of selected elements, and other things involving "metadata" like covs
###############################################################################

NODE_TBL_NAME_COL = "N"

EDGE_TBL_SRC_COL = "S"
EDGE_TBL_TGT_COL = "T"

PATT_TBL_ID_COL = "I"
PATT_TBL_TYPE_COL = "T"
PATT_TBL_NCT_COL = "N"
PATT_TBL_ECT_COL = "E"
PATT_TBL_PCT_COL = "P"

FLYE_INFO_COLS_TO_RENAME = {"cov.": "cov"}

# Lists of recognized coverage fields. At least as of writing, earlier fields
# take precedence over later ones when determining what to use as the
# coverage field for all nodes / edges in the graph.
#
# NOTE: as of jan 2026 no parsers currently output "depth" info for
# nodes. let's include it anyway just to be safe
NODE_COV_ATTRS = ("cov", "depth")
EDGE_COV_ATTRS = ("bsize", "cov", "kp1mer_cov", "multiplicity")

# Maps "internal" names for node / edge properties to human-readable names, and
# AG Grid cellDataType parameters.
# (As we add on more filetype parsers, feel free to extend these structures.)
NODEATTR2HRT = {
    "name": ("ID", "text"),
    "length": ("Length", "text"),
    "orientation": ("+/-", "text"),
    "cov": ("Cov.", "number"),
    "circ.": ("Circular?", "text"),
    "repeat": ("Repeat?", "text"),
    # To whoever is reading this: figuring out why column names with periods
    # were breaking the tables took like an hour out of my life. I really hope
    # you appreciate this information about multiplicity, because I sold a part
    # of my soul in order to make it viewable
    "mult.": ("Mult.", "number"),
    "gc": ("GC %", "number"),
    "gc_content": ("GC %", "number"),
}

EDGEATTR2HRT = {
    # Ideally we'd be more precise about what exactly these are the mean and
    # standard deviation of, but i am not completely sure. I think they
    # represent the "mean and standard deviation for the implied distance
    # between a pair of contigs," to quote the MetaCarvel paper? But they could
    # also represent "the library size (mean and standard deviation)," maybe,
    # so for the sake of avoiding being wrong I am being conservative for now
    "mean": ("\u03bc", "number"),
    "stdev": ("\u03c3", "number"),
    "orientation": ("Orient.", "text"),
    "bsize": ("bsize", "number"),
    "multiplicity": ("Multiplicity", "number"),
    "id": ("ID", "text"),
    "approx_length": ("~Length", "number"),
    "length": ("Length", "number"),
    "cov": ("Cov.", "number"),
    "color": ("Color", "text"),
    "first_nt": ("First nt", "text"),
    "kp1mer_cov": ("(K+1)-mer cov.", "number"),
    "containment": ("Containment?", "text"),
}

COVATTR2SINGLE = {
    "cov": "coverage",
    "kp1mer_cov": "(K+1)-mer coverage",
    "bsize": "bundle size",
    "multiplicity": "multiplicity",
}

COVATTR2PLURAL = {
    "cov": "coverages",
    "kp1mer_cov": "(K+1)-mer coverages",
    "bsize": "bundle sizes",
    "multiplicity": "multiplicities",
}

COVATTR2TITLE = {
    "cov": "Coverage",
    "kp1mer_cov": "(K+1)-mer cov",
    "bsize": "Bundle Size",
    "multiplicity": "Multiplicity",
}

# like COVATTR2TITLE, but in lowercase. Except I wanna keep K uppercase because
# k vs. K is an important distinction in LJA
COVATTR2TITLE_LOWER = {
    "cov": "coverage",
    "kp1mer_cov": "(K+1)-mer cov",
    "bsize": "bundle size",
    "multiplicity": "multiplicity",
}

# some attributes are obvious and/or not worth showing in the selected element
# tables, since there is not a lot of space. Record these here.
NODEATTRS_SKIP = [
    # Flye (... at least in my opinion. like you're already looking at the
    # graph right?)
    "circ.",
]
EDGEATTRS_SKIP = [
    # Flye
    "color",
    "dir",
    # LJA
    "label",
    "labeltooltip",
]

# Showing unformatted numbers to the user looks a bit gross -- e.g.
# "12345.123213" might be better shown as "12,345.12" or something. we can use
# column-specific valueFormatters to enable this:
# https://dash.plotly.com/dash-ag-grid/value-formatters
# https://community.plotly.com/t/dash-ag-grid-format-values/72145/2
FMT_THOUSANDS_SEP = {
    "function": "params.value !== null ? params.value.toLocaleString() : null"
}
FMT_PERCENT = {
    "function": "params.value !== null ? (params.value * 100).toFixed(2) + '%' : null"
}
# See https://github.com/marbl/MetagenomeScope/issues/290
FMT_APPROX_LENGTH = {
    "function": "params.value !== null ? (params.value / 1000).toLocaleString() + 'k' : null"
}

NODEATTR2FMT = {
    "length": FMT_THOUSANDS_SEP,
    "cov": FMT_THOUSANDS_SEP,
    "gc": FMT_PERCENT,
    "mult.": FMT_THOUSANDS_SEP,
    "gc_content": FMT_PERCENT,
}

EDGEATTR2FMT = {
    "mean": FMT_THOUSANDS_SEP,
    "stdev": FMT_THOUSANDS_SEP,
    "bsize": FMT_THOUSANDS_SEP,
    "multiplicity": FMT_THOUSANDS_SEP,
    "length": FMT_THOUSANDS_SEP,
    "approx_length": FMT_APPROX_LENGTH,
    "cov": FMT_THOUSANDS_SEP,
    "kp1mer_cov": FMT_THOUSANDS_SEP,
}
