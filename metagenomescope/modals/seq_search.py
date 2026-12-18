import dash_bootstrap_components as dbc
from dash import html
from . import modal_utils
from .. import aln_config


def get_results_html(inseq2graphseqs):
    paras = []
    if len(inseq2graphseqs) > 0:
        # TODO would be nice to match the ordering in the input FASTA
        for s in sorted(inseq2graphseqs):
            paras.append(
                html.P(
                    [
                        html.Span(f"{s}:", style={"font-weight": "bold"}),
                        " ",
                        ", ".join(inseq2graphseqs[s]),
                    ]
                )
            )
    else:
        paras.append(
            html.P(
                "No sequences in the graph mapped to any of the input "
                "sequence(s).",
                style={"font-weight": "bold"},
            )
        )
    return paras


def get_mm2_preset_options():
    options = []
    for p in aln_config.MM2_PRESETS:
        options.append({"label": p, "value": p})
    return options


def get_modal_body(ag, aligner=aln_config.MINIMAP2):
    fspan = html.Span(ag.fasta_basename, className="font-monospace")
    return html.Div(
        [
            html.Div(
                "Note that this functionality requires that you have "
                f"{aligner} installed and available in your PATH!",
                className="modal-topnote",
            ),
            html.H5("Input sequence(s)"),
            html.P(
                [
                    "Here, you can specify the sequence(s) to search for in ",
                    "the graph (i.e. in the ",
                    fspan,
                    " file you provided).",
                ],
            ),
            html.P("Your input here should be in FASTA format."),
            dbc.Textarea(
                size="md",
                placeholder="FASTA of sequence(s) to search for in the graph",
                style={"min-height": "13em"},
                className="font-monospace",
                spellcheck=False,
                id="seqSearchInput",
            ),
            html.H5("Alignment parameters", style={"margin-top": "1em"}),
            dbc.InputGroup(
                [
                    dbc.InputGroupText(
                        html.Span(
                            [
                                html.A(
                                    "minimap2 preset",
                                    href="https://lh3.github.io/minimap2/minimap2.html",
                                    target="_blank",
                                ),
                                " (",
                                html.Span(
                                    "-x",
                                    className="font-monospace",
                                ),
                                ")",
                            ]
                        )
                    ),
                    dbc.Select(
                        id="seqSearchMinimap2Preset",
                        value=aln_config.MM2_PRESET_DEFAULT,
                        options=get_mm2_preset_options(),
                    ),
                ],
                size="sm",
            ),
            html.Div(
                [
                    html.Span(
                        "(No results yet.)",
                        className="font-monospace",
                        id="seqSearchStatus",
                        style={
                            "margin-right": "1em",
                            "vertical-align": "middle",
                        },
                    ),
                    html.Button(
                        [
                            html.I(className="bi bi-shuffle"),
                            html.Span(
                                "Map graph sequences to the above input sequences",
                                className="iconlbl",
                            ),
                        ],
                        id="seqSearchRunButton",
                        className="btn btn-success",
                        type="button",
                    ),
                ],
                style={
                    "text-align": "right",
                    "margin-top": "1em",
                    "margin-bottom": "1em",
                },
            ),
            html.H5(
                [
                    "Results: input sequences, and the sequences in ",
                    fspan,
                    " that mapped to them",
                ],
            ),
            html.P(
                f"These results indicate cases where {aligner} found at least "
                "one alignment from a sequence in the graph to a sequence you "
                "provided above."
            ),
            html.P(
                "Note that this does not necessarily prove that these are "
                '"meaningful" alignments! They could indicate relatively short '
                "matches, for example. The dot plot functionality could be "
                "helpful for investigating matches of interest."
            ),
            html.P(
                [
                    "And on the other hand, not seeing an alignment here does not "
                    "necessarily that a sequence you searched for is missing from "
                    "the graph; minimap2 does not work well with ",
                    html.A(
                        "very short sequences",
                        href="https://bioinformatics.stackexchange.com/questions/4909/how-to-map-reads-shorter-than-32bp-with-minimap2",
                        target="_blank",
                    ),
                    ", for example.",
                ],
            ),
            html.Div(
                html.P(
                    "super secret placeholder text :)", style={"color": "#fff"}
                ),
                id="seqSearchResults",
                className="font-monospace",
            ),
        ]
    )


def get_modal(ag):
    return modal_utils.get_modal(
        get_modal_body(ag),
        "Search by sequence",
        "bi-filter-left",
        "seqSearchDialog",
    )
