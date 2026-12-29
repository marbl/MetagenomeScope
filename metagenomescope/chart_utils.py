import base64
import matplotlib
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
import wotplot as wp
from io import BytesIO
from statistics import mean
from dash import html
from matplotlib import pyplot
from . import ui_config, seq_utils, tooltips as tt
from .errors import WeirdError, UIError

# turn off matplotlib warning: https://stackoverflow.com/a/74471578
matplotlib.use("agg")


def get_eqn_parts(node_centric):
    if node_centric:
        n = "n"
        objs = "Nodes"
    else:
        n = "e"
        objs = "Edges"
    return n, objs


def get_noun(node_centric):
    return "node" if node_centric else "edge"


def get_total_length_latex(node_centric, incl_dollarsigns=True):
    n, objs = get_eqn_parts(node_centric)
    lenaxislatex_inner = (
        r"\sum_{"
        f"{n} "
        r"\in \text{"
        f"{objs}"
        r"}}\text{Length}("
        f"{n}"
        r")"
    )
    if incl_dollarsigns:
        return "$" + lenaxislatex_inner + "$"
    else:
        return lenaxislatex_inner


def get_weightedavg_cov_latex(node_centric, cov_field):
    n, objs = get_eqn_parts(node_centric)
    coverage = ui_config.COVATTR2TITLE[cov_field]
    totallen = get_total_length_latex(node_centric, False)
    return (
        r"$\dfrac{"
        r"\sum_{"
        f"{n} "
        r"\in \text{"
        f"{objs}"
        r"}}"
        r"\text{"
        f"{coverage}"
        r"}("
        f"{n}"
        r") \times \text{Length}("
        f"{n}"
        r")}{"
        f"{totallen}"
        r"}$"
    )


def get_unweightedavg_cov_latex(node_centric, cov_field):
    # assumes node centric, i.e. nodes have lengths and (if we are resorting
    # to not weighting covs in this plot) that edges have covs
    if not node_centric:
        raise WeirdError("we don't support this yet")
    else:
        coverage = ui_config.COVATTR2TITLE[cov_field]
        return (
            r"$\dfrac{"
            r"\sum_{"
            "e "
            r"\in \text{"
            "Edges"
            r"}}"
            r"\text{"
            f"{coverage}"
            r"}("
            "e"
            r")}{|"
            r"\text{Edges}"
            r"|}$"
        )


def get_total_length_label(node_centric):
    return f"Total {get_noun(node_centric)} length"


def get_weightedavg_cov_label(node_centric, cov_field):
    coverage = ui_config.COVATTR2TITLE_LOWER[cov_field]
    return f"Length-weighted average<br>{get_noun(node_centric)} {coverage}"


def get_unweightedavg_cov_label(node_centric, cov_field):
    if not node_centric:
        raise WeirdError("we don't support this yet")
    else:
        coverage = ui_config.COVATTR2TITLE_LOWER[cov_field]
        return f"Average edge {coverage}"


def get_plot_missing_data_msg(num, den, noun, reason):
    if num > 0:
        # now THIS is obsessive compulsive disorder
        if num == 1:
            s = ""
            are = "is"
        else:
            s = "s"
            are = "are"
        mpct = 100 * (num / den)
        missing_info = [
            html.Span(
                f"{num:,} / {den:,} ({mpct:.2f}%) {noun}{s}",
                className="fw-bold",
            ),
            f" {are} omitted from this plot due to {reason}.",
        ]
    else:
        missing_info = None
    return missing_info


def prettify_go_fig(fig):
    """Adjusts a plotly.graph_objects figure to make it a bit nicer.

    ...at least for our purposes, and in my opinion.
    """
    fig.update_layout(
        font=dict(size=16),
        # By default the title is shoved up really high above
        # the figure; this repositions it to be closer, while
        # still keeping a bit of padding. From
        # https://community.plotly.com/t/margins-around-graphs/11550/6
        title=dict(yanchor="bottom", y=1, yref="paper"),
        title_pad=dict(b=30),
        margin=dict(t=75),
    )
    # Hack to add padding to the right of the y-axis tick labels:
    # https://stackoverflow.com/a/66736119
    fig.update_yaxes(ticksuffix=" ")


def get_nr_cc_option(ag, html_obj_id):
    if ag.orientation_in_name and not ag.is_flye_dot:
        default = ui_config.CHART_SINGLE
        ig_classes = ""
    else:
        # MetaCarvel GML and Flye DOT files don't support decoupling (and
        # MetaCarvel GMLs don't even support the notion of "nonredundant"
        # components), so hide the option for these graphs.
        default = ui_config.CHART_DOUBLE
        ig_classes = " removedEntirely"

    return dbc.InputGroup(
        [
            dbc.InputGroupText(
                [
                    ui_config.get_tooltip(
                        tt.NR_CC,
                        mr=True,
                    ),
                    "Show only nonredundant components, and decouple "
                    "strand-tangled components?",
                ],
                className="input-group-text-next-to-radio-button-group",
            ),
            html.Div(
                dbc.RadioItems(
                    options=[
                        {
                            "label": "Yes",
                            "value": ui_config.CHART_SINGLE,
                        },
                        {
                            "label": "No",
                            "value": ui_config.CHART_DOUBLE,
                        },
                    ],
                    value=default,
                    className="btn-group",
                    inputClassName="btn-check",
                    labelClassName="btn btn-sm btn-outline-dark",
                    labelCheckedClassName="active",
                    id=html_obj_id,
                ),
                className="btn-opt-group",
            ),
        ],
        size="sm",
        className=ig_classes,
    )


def get_num_bins_option(val_id, btn_id):
    return dbc.InputGroup(
        [
            dbc.InputGroupText(
                [
                    ui_config.get_tooltip(tt.MAX_BINS, mr=True),
                    "Desired maximum # bins",
                ],
            ),
            dbc.Input(
                placeholder="# bins", id=val_id, className="long-num-input"
            ),
            dbc.Button("Apply", id=btn_id, color="dark"),
        ],
        size="sm",
    )


def get_max_x_option(val_id, btn_id):
    return dbc.InputGroup(
        [
            dbc.InputGroupText(
                [
                    ui_config.get_tooltip(tt.MAX_X, mr=True),
                    "Maximum x value",
                ],
            ),
            dbc.Input(
                placeholder="max x", id=val_id, className="long-num-input"
            ),
            dbc.Button("Apply", id=btn_id, color="dark"),
        ],
        size="sm",
    )


def get_scale_options(
    html_obj_id,
    desc,
    default=ui_config.SCALE_LINEAR,
    log_name="Logarithmic",
    tooltip=tt.SCALE,
):
    return dbc.InputGroup(
        [
            dbc.InputGroupText(
                [ui_config.get_tooltip(tooltip, mr=True), desc],
                className="input-group-text-next-to-radio-button-group",
            ),
            html.Div(
                dbc.RadioItems(
                    options=[
                        {
                            "label": "Linear",
                            "value": ui_config.SCALE_LINEAR,
                        },
                        {
                            "label": log_name,
                            "value": ui_config.SCALE_LOG,
                        },
                    ],
                    value=default,
                    className="btn-group",
                    inputClassName="btn-check",
                    labelClassName="btn btn-sm btn-outline-dark",
                    labelCheckedClassName="active",
                    id=html_obj_id,
                ),
                className="btn-opt-group",
            ),
        ],
        size="sm",
    )


def get_hist_options(nbins_id, nbins_btn_id, xmax_id, xmax_btn_id, y_scale_id):
    return html.Div(
        [
            get_num_bins_option(nbins_id, nbins_btn_id),
            ui_config.OPTIONS_SEP,
            get_max_x_option(xmax_id, xmax_btn_id),
            ui_config.OPTIONS_SEP,
            get_scale_options(
                y_scale_id, "y-axis scale", default=ui_config.SCALE_LOG
            ),
        ],
    )


def get_node_edge_toggle(html_obj_id):
    return dbc.InputGroup(
        [
            dbc.InputGroupText(
                [
                    ui_config.get_tooltip(tt.NODES_OR_EDGES, mr=True),
                    "Show nodes or edges?",
                ],
                className="input-group-text-next-to-radio-button-group",
            ),
            html.Div(
                dbc.RadioItems(
                    options=[
                        {
                            "label": "Nodes",
                            "value": ui_config.CHART_NODES,
                        },
                        {
                            "label": "Edges",
                            "value": ui_config.CHART_EDGES,
                        },
                    ],
                    value=ui_config.CHART_NODES,
                    className="btn-group",
                    inputClassName="btn-check",
                    labelClassName="btn btn-sm btn-outline-dark",
                    labelCheckedClassName="active",
                    id=html_obj_id,
                ),
                className="btn-opt-group",
            ),
        ],
        size="sm",
    )


def get_scatterplot_options(x_scale_id, y_scale_id):
    return html.Div(
        [
            get_scale_options(
                x_scale_id,
                "x-axis scale",
                default=ui_config.SCALE_LOG,
                log_name="Logarithmic (symmetric)",
                tooltip=tt.SCALE_SYMLOG,
            ),
            ui_config.OPTIONS_SEP,
            get_scale_options(
                y_scale_id,
                "y-axis scale",
                default=ui_config.SCALE_LOG,
                log_name="Logarithmic (symmetric)",
                tooltip=tt.SCALE_SYMLOG,
            ),
            ui_config.OPTIONS_SEP,
        ]
    )


def get_fancy_label_option(html_obj_id):
    return dbc.InputGroup(
        [
            dbc.InputGroupText(
                [
                    ui_config.get_tooltip(tt.FANCY, mr=True),
                    "Show fancy math axis labels?",
                ],
                className="input-group-text-next-to-radio-button-group",
            ),
            html.Div(
                dbc.RadioItems(
                    options=[
                        {
                            "label": "Yes",
                            "value": ui_config.FANCY_LABELS_YES,
                        },
                        {
                            "label": "No",
                            "value": ui_config.FANCY_LABELS_NO,
                        },
                    ],
                    value=ui_config.FANCY_LABELS_YES,
                    className="btn-group",
                    inputClassName="btn-check",
                    labelClassName="btn btn-sm btn-outline-dark",
                    labelCheckedClassName="active",
                    id=html_obj_id,
                ),
                className="btn-opt-group",
            ),
        ],
        size="sm",
    )


def get_treemap_options(ag):
    return get_nr_cc_option(ag, "ccTreemapNRType")


def add_noncc_plot_nr_suffix(ag, title, nr_type):
    if nr_type == ui_config.CHART_SINGLE:
        suff = " (nonredundant and decoupled)"
    else:
        if ag.orientation_in_name:
            suff = " (both + and \u2212 copies)"
        else:
            suff = ""
    return f"{title}{suff}"


def get_cc_plot_nr_suffix(nr_type):
    if nr_type == ui_config.CHART_SINGLE:
        return " (nonredundant and decoupled)"
    else:
        return " (all components)"


def get_cc_plot_title(ele_type, nr_type):
    nr_suffix = get_cc_plot_nr_suffix(nr_type)
    return f"Number of {ele_type} per component{nr_suffix}"


def get_covlen_cc_title(ag, nr_type):
    nr_suffix = get_cc_plot_nr_suffix(nr_type)
    return (
        f"Component lengths and {ag.cov_source} "
        f"{ui_config.COVATTR2PLURAL[ag.cov_field]}{nr_suffix}"
    )


def symlog(vals, base=10, linthresh=2):
    """Applies matplotlib's "symmetric logarithmic" scale to a set of values.

    The reason for doing this here (rather than using Plotly's built-in
    log scale) is that Plotly's log scale doesn't support zero or negative
    values, and it will just silently filter those out. I really don't like
    that! So, we handle this outside of Plotly, which lets us show *all*
    the data.

    Parameters
    ----------
    vals: list of float
        Values to which this scale will be applied.

    base: int > 1
        Logarithmic base.

    linthresh: float > 0
        Values within the range (-linthresh, +linthresh) will be scaled
        linearly instead of logarithmically.

    Returns
    -------
    out, tick_vals, tick_lbls: (list of float, list of int, list of str)

        out is the scaled values, in the same order as they were in vals.

        tick_vals is a sorted-in-ascending-order list of tick values for
        Plotly.

        tick_lbls is a list of tick labels (it has the same dimensions and is
        in the same order as tick_vals).

    Notes
    -----
    At first I wrote this myself based on what matplotlib was doing, but then
    accounting for big linthresh values and weird corner cases was enough for
    me to just say "let's make matplotlib do all the hard stuff."

    See https://github.com/marbl/MetagenomeScope/tree/8d104f3834902078d48ab996089bbe8bce99b139
    for reference -- if nothing else, the logic that computes tick labels that
    match Plotly's style ("10k", "1M", ...) might be nice to bring back.

    References
    ----------
    https://matplotlib.org/stable/gallery/scales/symlog_demo.html

    https://github.com/plotly/plotly.js/issues/221 for the 2016 issue asking
    for this functionality in plotly (as of December 2026, this is still open)
    """
    if len(vals) < 1:
        raise WeirdError("No data given")

    # transform values to the symlog scale
    xform = matplotlib.scale.SymmetricalLogTransform(base, linthresh, 1)
    outs = xform.transform(vals)

    # figure out tick locations
    sll = matplotlib.ticker.SymmetricalLogLocator(transform=xform)
    # The sorted(set()) call is to avoid the silly case where matplotlib for
    # some reason recommends two ticks that would round to the same value --
    # using set() removes any duplicate ticks
    tick_vals = sorted(
        set([round(t) for t in sll.tick_values(min(vals), max(vals))])
    )

    tick_lbls = [f"{t:,}" for t in tick_vals]
    return outs, xform.transform(tick_vals), tick_lbls


def scale_data(vals, scale):
    if scale == ui_config.SCALE_LINEAR:
        return vals, None, None
    elif scale == ui_config.SCALE_LOG:
        return symlog(vals)
    else:
        raise WeirdError(f"Unexpected scale type: {scale}")


def get_covlen_cc_fig(ag, xscale, yscale, nr_type, fancy_labels):
    fig = go.Figure()
    (
        cc_names,
        cc_lens,
        cc_covs,
        cc_scaled_sizes,
        missing_cc_ct,
        aggname,
        xlabel,
        ylabel,
    ) = ag.to_covlen_cc_scatter(nr_type, fancy_labels)
    scaled_lens, xtickvals, xticktext = scale_data(cc_lens, xscale)
    scaled_covs, ytickvals, yticktext = scale_data(cc_covs, yscale)
    fig.add_trace(
        go.Scattergl(
            text=cc_names,
            x=scaled_lens,
            y=scaled_covs,
            # Provide the "original" lens / covs so that they can be easily
            # referenced in the hover templates.
            #
            # Maybe np.stack(..., -1) is the "easy" way to format these lists
            # (see https://stackoverflow.com/a/69290485), but I don't wanna
            # rely on numpy just for that
            customdata=list(zip(cc_lens, cc_covs)),
            mode="markers",
            marker_size=cc_scaled_sizes,
            marker_color="#9c5717",
            marker_line_width=2,
            marker_line_color="#301b06",
            opacity=0.5,
            hovertemplate=(
                # Edge ID / node name
                "<b>Component #"
                "%{text}</b><br>"
                # Length
                "<b>Total Length:</b> %{customdata[0]:,} "
                f"{ag.length_units}<br>"
                # Coverage
                f"<b>{aggname} "
                f"{ui_config.COVATTR2TITLE[ag.cov_field]}:</b> "
                "%{customdata[1]:,.2f}x"
            ),
            # hide "trace 0" msg
            name="",
        )
    )
    title = get_covlen_cc_title(ag, nr_type)
    fig.update_layout(
        title_text=title,
        xaxis_title_text=xlabel,
        yaxis_title_text=ylabel,
    )
    if xtickvals is not None:
        fig.update_layout(
            xaxis=dict(
                tickmode="array",
                tickvals=xtickvals,
                ticktext=xticktext,
            )
        )
    if ytickvals is not None:
        fig.update_layout(
            yaxis=dict(
                tickmode="array",
                tickvals=ytickvals,
                ticktext=yticktext,
            )
        )
    # shift the y-axis title to the left:
    # https://stackoverflow.com/a/75098774
    fig.update_yaxes(title_standoff=40)
    prettify_go_fig(fig)
    missing_info = get_plot_missing_data_msg(
        missing_cc_ct,
        # TODO this is grossss move this logic to chart utils
        (
            len(ag.nr_cc_nums)
            if nr_type == ui_config.CHART_SINGLE
            else len(ag.components)
        ),
        "component",
        (
            "not having any coverage data and/or having a total "
            "length of zero"
        ),
    )
    minfosty = {}
    if missing_info is not None:
        # if this message gets shown, have a small margin between it
        # and the list of selected cc nums
        minfosty = {"margin-bottom": "0.3em"}
    return fig, missing_info, minfosty


def get_covlen_ele_fig(ag, xscale, yscale, nr_type):
    fig = go.Figure()
    title = (
        f"{ag.cov_source.title()} lengths and "
        f"{ui_config.COVATTR2PLURAL[ag.cov_field]}"
    )
    title = add_noncc_plot_nr_suffix(ag, title, nr_type)
    fancycovtitle = ui_config.COVATTR2TITLE[ag.cov_field]
    names, covs, lens, missing_info = ag.to_covlen_ele_scatter(nr_type)
    scaled_lens, xtickvals, xticktext = scale_data(lens, xscale)
    scaled_covs, ytickvals, yticktext = scale_data(covs, yscale)
    fig.add_trace(
        # "whatever. go my scattergls"
        go.Scattergl(
            text=names,
            x=scaled_lens,
            y=scaled_covs,
            customdata=list(zip(lens, covs)),
            mode="markers",
            marker_size=10,
            marker_color="#8843d9",
            marker_line_width=2,
            marker_line_color="#250e40",
            opacity=0.5,
            # keep in mind that we are using f-strings to format stuff
            # and also referring to variables using {}s. Hence why only
            # some of these strings are f-strings
            hovertemplate=(
                # Edge ID / node name
                f"<b>{ag.cov_source.title()} "
                "%{text}</b><br>"
                # Length
                "<b>Length:</b> %{customdata[0]:,} "
                f"{ag.length_units}<br>"
                # Coverage
                f"<b>{fancycovtitle}:</b> "
                # I don't LOVE this because even if covs are ints then
                # this will show them with a ".00" suffix. I am not
                # sure if there is a way to show them as ints if they
                # are "close enough" to an int, at least within the
                # confines of d3-format... so whatever
                "%{customdata[1]:,.2f}x"
            ),
            # Hide the "trace 0" message next to the popup -
            # https://community.plotly.com/t/remove-trace-0-next-to-hover/33731/2
            name="",
        )
    )
    fig.update_layout(
        title_text=title,
        xaxis_title_text=f"Length ({ag.length_units})",
        yaxis_title_text=fancycovtitle,
    )
    if xtickvals is not None:
        fig.update_layout(
            xaxis=dict(
                tickmode="array",
                tickvals=xtickvals,
                ticktext=xticktext,
            )
        )
    if ytickvals is not None:
        fig.update_layout(
            yaxis=dict(
                tickmode="array",
                tickvals=ytickvals,
                ticktext=yticktext,
            )
        )
    prettify_go_fig(fig)
    return fig, missing_info


def trim_seq_name(n, is_seq=False, cutoff=8):
    add_ellipsis = False
    # don't add the ellipsis if it wouldn't actually save space (in terms of
    # number of characters shown)
    if len(n) <= cutoff + 3:
        t = n
    else:
        # note that names with a leading "-" due to representing negative
        # sequences will have the "-" count as a character
        t = n[:cutoff]
        add_ellipsis = True

    if is_seq:
        # to distinguish raw DNA sequences (or whatever, RNA sequences, if
        # we end up supporting that eventually) from ordinary node names or
        # whatever, we format raw sequence names in italics (or, like,
        # technically using $$'s means using math mode in matplotlib, but I've
        # been using this as a way to represent "italics" in my plots for
        # multiple years now and nobody has stopped me yet)
        t = f"${t}$"

    if add_ellipsis:
        t += "..."

    return t


def fmt_internal_spine(s):
    # https://stackoverflow.com/a/12059429
    s.set_color(ui_config.INTERNAL_SPINE_COLOR)
    s.set_zorder(ui_config.INTERNAL_SPINE_ZORDER)


def compute_space_in_cells(cell_sizes, space):
    # compute the space between subplots, mirroring what matplotlib
    # does: https://matplotlib.org/stable/api/_as_gen/matplotlib.gridspec.GridSpec.html
    # If we don't account for this, then this would mean assuming that
    # the amount of space available to draw the plot is bigger than it
    # actually is -- resulting in us drawing markers that are too big.
    if space > 0:
        # If there are N plots along this axis, then there are (N - 1)
        # gaps between them. Just like how you have 5 fingers on one of your
        # hands, but 4 gaps between each of these fingers. Um, probably.
        # Anyway that's why the - 1.
        return space * mean(cell_sizes) * (len(cell_sizes) - 1)
    return 0


def get_dot_plot_axis(seq_num):
    if seq_num == 1:
        return "x"
    elif seq_num == 2:
        return "y"
    else:
        raise WeirdError(
            "yeah of course i'm going to implement 3D dot plots. just "
            "stay right there and don't move, okay? i'm gonna come back "
            "any minute now. just trust me."
        )


def lerp_weird_ppi_factor(dpi):
    # https://en.wikipedia.org/wiki/Linear_interpolation#Linear_interpolation_between_two_known_points
    # # interpolating between (100, 1.3125) and (500, 1.44)
    # return ((1.3125 * (500 - dpi)) + (1.44 * (dpi - 100))) / 400
    # interpolating between (100, 1.3125) and (200, 1.35)
    return max(((1.3125 * (200 - dpi)) + (1.35 * (dpi - 100))) / 100, 1.3125)


def compute_dot_plot_size(wcells, hcells, space, dpi_factor):

    wcelltotal = sum(wcells)
    hcelltotal = sum(hcells)

    # Constrain the longest dimension of the plot to a fixed size, then
    # adjust the other dimension in such a way that keeps the aspect ratio
    # fixed. (Otherwise, the plot looks weird.)
    long_dim_size = 7 / dpi_factor
    if wcelltotal > hcelltotal:
        width = long_dim_size
        height = long_dim_size * (hcelltotal / wcelltotal)
        space_in_cells = compute_space_in_cells(wcells, space)
    else:
        height = long_dim_size
        width = long_dim_size * (wcelltotal / hcelltotal)
        space_in_cells = compute_space_in_cells(hcells, space)

    # when DPI = 500, ppi = 50 seems best (testing on sample1 using contig
    # 1 vs. 2). When DPI = 100, ppi = 54.857 seems best.
    ppi = 72 / lerp_weird_ppi_factor(dpi_factor * 100)
    # ppi = 72 / 1.35
    # (Longest axis length) * (points per inch), divided by total # cells
    # along this axis.
    markersize = (long_dim_size * ppi) / (
        space_in_cells + max(wcelltotal, hcelltotal)
    )
    # When the sequences get really big, these marks can become hard to see;
    # bump them up
    markersize_clamped = False
    if markersize < ui_config.MIN_MARKERSIZE:
        markersize = ui_config.MIN_MARKERSIZE
        markersize_clamped = True
    return width, height, markersize, markersize_clamped


def create_dot_plot(
    seqs1,
    seqs2,
    names1,
    names2,
    k=ui_config.K_DEFAULT,
    autoselect_k=True,
    ms=ui_config.MARKERSIZE_DEFAULT,
    autoselect_ms=True,
    space=ui_config.SPACE_DEFAULT,
    dpi=ui_config.DPI_DEFAULT,
):

    lens1 = [len(s) for s in seqs1]
    lens2 = [len(s) for s in seqs2]
    if autoselect_k:
        k = seq_utils.autoselect_dotplot_k(lens1, lens2)
    else:
        # wotplot would catch this eventually, but best to catch this
        # up front. This way we can (1) show a nice custom error message
        # and (2) use k to compute exact plot sizes without having to worry
        # about "seqlen - k + 1" being less than 1.
        seq_utils.check_seq_lengths_wrt_k(lens1, names1, k)
        seq_utils.check_seq_lengths_wrt_k(lens2, names2, k)

    nonzero_space = space > 0

    # how much we'll need to adjust the plot area and font sizes by in order
    # to keep things roughly in the same space. note that if dpi < 100 this
    # will result in us increasing things (e.g. if dpi = 50 then we'll be
    # dividing by dpi_factor = 0.5, so multiplying stuff by 2x)
    dpi_factor = dpi / 100

    # Figure out how much space, relatively, to allocate per sequence.
    # Especially for small sequences, we need to account for the trailing
    # k here -- otherwise the plots get messed up and things aren't
    # perfectly flush with each other.
    wcells = [seqlen - k + 1 for seqlen in lens1]
    # the y = 0-th subplot is the top one! So we need to reverse the
    # sequences here.
    hcells = [seqlen - k + 1 for seqlen in lens2[::-1]]

    fig, axes = pyplot.subplots(
        len(seqs2),
        len(seqs1),
        gridspec_kw={
            "hspace": space,
            "wspace": space,
            "height_ratios": hcells,
            "width_ratios": wcells,
        },
        # Make subplots() always return a 2D array of Axes objects, even if
        # only one sequence is given the x- and/or y-axis. This makes accessing
        # subplots programmatically easier when we don't know how many
        # sequences there are going to be. https://stackoverflow.com/a/72766334
        squeeze=False,
    )

    w, h, automs, msclamped = compute_dot_plot_size(
        wcells, hcells, space, dpi_factor
    )
    fig.set_size_inches(w, h)
    if autoselect_ms:
        ms = automs
    else:
        # leave ms as what the user specified. this means that it can never be
        # automatically clamped, since um. it was not selected automatically
        msclamped = False

    grid_label_fontsize = 8 / dpi_factor
    solo_label_fontsize = 18 / dpi_factor

    try:
        for xi, xs in enumerate(seqs1):
            for yi, ys in enumerate(seqs2):
                ys = seqs2[yi]
                if len(xs) + len(ys) > 15e6:
                    # see wotplot docs. slower, but uses less memory
                    suff_only = True
                else:
                    # for shorter sequences, this is fine
                    suff_only = False
                m = wp.DotPlotMatrix(xs, ys, k, suff_only=suff_only)

                # When yi = 0, we are working with the first sequence in
                # seqs2 -- which will be drawn on the bottommost row of the
                # grid of plots. However, since matplotlib uses y = 0 for
                # the top row, we have to take this into account in how we
                # access the Axes object for this plot.
                ax = axes[len(seqs2) - 1 - yi, xi]
                wp.viz_spy(
                    m,
                    ax=ax,
                    s1_name=names1[xi],
                    s2_name=names2[yi],
                    markersize=ms,
                )

                # If this is the only plot getting shown (i.e. this is NOT a
                # grid of dot plots), then make sure to adjust the label
                # fontsizes to reflect the DPI.
                if len(seqs1) == 1 and len(seqs2) == 1:
                    ax.set_xlabel(
                        ax.get_xlabel(), fontsize=solo_label_fontsize
                    )
                    ax.set_ylabel(
                        ax.get_ylabel(), fontsize=solo_label_fontsize
                    )

                # Adjust labels, and hide / recolor certain plot boundaries
                # (aka spines)
                if xi == 0:
                    # Get rid of length & arrow in dot plot grids, for now
                    if len(seqs2) > 1:
                        # https://stackoverflow.com/questions/27671748#comment72696121_42743706
                        ax.set_ylabel(
                            names2[yi],
                            fontsize=grid_label_fontsize,
                            rotation=0,
                            ha="right",
                            va="center",
                        )
                else:
                    ax.set_ylabel("")
                    fmt_internal_spine(ax.spines["left"])

                if xi != len(seqs1) - 1:
                    if nonzero_space:
                        fmt_internal_spine(ax.spines["right"])
                    else:
                        ax.spines["right"].set_visible(False)

                if yi == 0:
                    if len(seqs1) > 1:
                        # Align the endpoint of the label with the center of
                        # the subplot: https://stackoverflow.com/a/67459618
                        ax.set_xlabel(
                            names1[xi],
                            fontsize=grid_label_fontsize,
                            rotation=45,
                            ha="right",
                            rotation_mode="anchor",
                        )
                else:
                    ax.set_xlabel("")
                    if nonzero_space:
                        fmt_internal_spine(ax.spines["bottom"])
                    else:
                        ax.spines["bottom"].set_visible(False)

                if yi != len(seqs2) - 1:
                    fmt_internal_spine(ax.spines["top"])
    except ValueError as ei:
        # If wotplot throws an error (e.g. due to a sequence being
        # shorter than a manually selected k-mer size, or containing
        # invalid characters), show it to the user as a toast message.
        raise UIError(str(ei))

    # Convert matplotlib output to a base 64 string so that it can be used
    # as the source of an img tag: https://plotly.com/blog/dash-matplotlib/
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=100 * dpi_factor)
    fig_b64 = base64.b64encode(buf.getbuffer()).decode("ascii")
    fig_b64_s = f"data:image/png;base64,{fig_b64}"
    # Prevent matplotlib from keeping old stuff in memory (if we don't do
    # this, you'll see a warning after creating 20 images -- or at least
    # that is what happens in october 2026 ._.)
    pyplot.close("all")

    mstitle = "Marker size"
    if msclamped:
        mstitle += " (rounded up)"

    param_html = [
        html.H5("Parameters used for this plot"),
        html.Div(
            [
                html.Span(
                    [
                        html.Span(
                            [ui_config.KMER_TEXT, ":"],
                            style={"font-weight": "bold"},
                        ),
                        f" {k:,}",
                    ]
                ),
                ui_config.OPTIONS_SEP,
                html.Span(
                    [
                        html.Span(
                            f"{mstitle}:", style={"font-weight": "bold"}
                        ),
                        f" {ms:.4f}",
                    ]
                ),
                ui_config.OPTIONS_SEP,
                html.Span(
                    [
                        html.Span(
                            "Space between plots:",
                            style={"font-weight": "bold"},
                        ),
                        f" {space:.4f}",
                    ]
                ),
                ui_config.OPTIONS_SEP,
                html.Span(
                    [
                        html.Span(
                            "Resolution (DPI):",
                            style={"font-weight": "bold"},
                        ),
                        f" {dpi:.4f}",
                    ]
                ),
            ],
            className="font-monospace",
        ),
    ]

    return fig_b64_s, param_html
