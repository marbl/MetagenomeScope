#!/usr/bin/env python3

import click
from . import __version__, defaults, descs, config


@click.command(
    context_settings={
        # Make mgsc -h (or just mgsc by itself) show the help text
        "help_option_names": ["-h", "--help"],
        # I'm extremely petty and I want the CLI options to take up at most
        # one line each if possible, and this is necessary to get some options
        # to take up just one line. Click's default of 80 is probably way too
        # short for most modern displays anyway.
        "max_content_width": 87,
    },
    no_args_is_help=True,
)
@click.option(
    "-g",
    "--graph",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    required=True,
    help=descs.GRAPH,
)
@click.option(
    "-f",
    "--fasta",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    required=False,
    help=descs.FASTA,
)
@click.option(
    "-n",
    "--node-data",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    default=None,
    required=False,
    help=descs.NODE_DATA,
)
@click.option(
    "-e",
    "--edge-data",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    default=None,
    required=False,
    help=descs.EDGE_DATA,
)
@click.option(
    "-a",
    "--agp",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    default=None,
    required=False,
    help=descs.AGP,
)
@click.option(
    "-t",
    "--vtsv",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    default=None,
    required=False,
    help=descs.VERKKO_PATH_TSV,
)
@click.option(
    "-i",
    "--info",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    default=None,
    required=False,
    help=descs.FLYE_ASM_INFO,
)
@click.option(
    "-p",
    "--port",
    type=click.IntRange(min=config.MIN_PORT, max=config.MAX_PORT),
    default=defaults.PORT,
    show_default=True,
    help=descs.PORT,
)
@click.option(
    "--rmdup",
    type=click.Choice(config.RMDUP_OPTIONS, case_sensitive=False),
    default=defaults.RMDUP,
    show_default=True,
    help=descs.RMDUP,
)
@click.option(
    "--decomp/--no-decomp",
    is_flag=True,
    default=defaults.DECOMP,
    show_default=True,
    help=descs.DECOMP,
)
@click.option(
    "--dtsv/--no-dtsv",
    is_flag=True,
    default=defaults.DTSV,
    show_default=True,
    help=descs.DTSV,
)
@click.option(
    "--dcheck/--no-dcheck",
    is_flag=True,
    default=defaults.DCHECK,
    show_default=True,
    help=descs.DCHECK,
)
@click.option(
    "--debug/--no-debug",
    is_flag=True,
    default=defaults.DEBUG,
    show_default=True,
    help=descs.DEBUG,
)
@click.option(
    "--verbose/--no-verbose",
    is_flag=True,
    default=defaults.VERBOSE,
    show_default=True,
    help=descs.VERBOSE,
)
@click.option(
    "--quiet/--no-quiet",
    is_flag=True,
    default=defaults.QUIET,
    show_default=True,
    help=descs.QUIET,
)
@click.option(
    "--dry/--no-dry",
    is_flag=True,
    default=defaults.DRY,
    show_default=True,
    help=descs.DRY,
)
@click.version_option(__version__, "-v", "--version")
def run_script(
    graph: str,
    fasta: str,
    node_data: str,
    edge_data: str,
    agp: str,
    vtsv: str,
    info: str,
    port: int,
    rmdup: str,
    decomp: bool,
    dtsv: bool,
    dcheck: bool,
    debug: bool,
    verbose: bool,
    quiet: bool,
    dry: bool,
) -> None:
    """Visualizes an assembly graph.

    Please visit https://github.com/marbl/MetagenomeScope for more information.
    """
    # NOTE: we purposefully delay importing stuff here until we need to do so.
    # This makes the CLI much snappier.
    # When we get to the point of importing main.run(), we hit the wall of
    # needing to import a bunch of stuff at once. (It is probably possible to
    # do more "import deferring" after that point, but that doesn't seem worth
    # it.) Anyway, for this reason, let's hold off on importing main.run() as
    # long as possible.
    from . import log_utils
    from .ui_utils import b2y

    log_utils.start_log(verbose=verbose, quiet=quiet)
    log_utils.log_lines_with_sep(
        [
            "Settings:",
            f"Graph file: {graph}",
            f"FASTA file: {fasta}",
            f"Node data file: {node_data}",
            f"Edge data file: {edge_data}",
            f"AGP file: {agp}",
            f"Verkko paths TSV file: {vtsv}",
            f"Flye info file: {info}",
            f"Port: {port}",
            f"Remove parallel edges?: {config.RMDUP2HR[rmdup]}",
            f"Decomp?: {b2y(decomp)}",
            f"Treat data files as TSV?: {b2y(dtsv)}",
            f"Post-decomp check?: {b2y(dcheck)}",
            f"Debug mode?: {b2y(debug)}",
            f"Verbose?: {b2y(verbose)}",
            f"Quiet?: {b2y(quiet)}",
            f"Dry run?: {b2y(dry)}",
        ],
        endsepline=True,
    )

    from .main import run

    run(
        graph=graph,
        fasta=fasta,
        node_data=node_data,
        edge_data=edge_data,
        agp=agp,
        vtsv=vtsv,
        flye_info=info,
        port=port,
        rmdup=rmdup,
        dtsv=dtsv,
        debug=debug,
        decomp=decomp,
        dcheck=dcheck,
        dry=dry,
    )


if __name__ == "__main__":
    run_script()
