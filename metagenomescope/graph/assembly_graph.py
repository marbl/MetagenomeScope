import math
import random
import logging
import pandas as pd
from copy import deepcopy
from collections import defaultdict
import networkx as nx
from .. import (
    parsers,
    config,
    cy_config,
    ui_config,
    color_utils,
    ui_utils,
    seq_utils,
    path_utils,
    data_utils,
    name_utils,
    misc_utils,
    chart_utils,
    log_utils,
)
from ..gap import Gap
from ..errors import WeirdError, GraphParsingError, UIError
from . import validators, graph_utils
from .seq_holder import SeqHolder
from .draw_results import draw_and_merge
from .subgraph import Subgraph
from .component import Component
from .pattern import Pattern
from .node import Node
from .edge import Edge


class AssemblyGraph(object):
    """Representation of an assembly graph.

    In fancy object-oriented programming terminology, this class is a
    "composition" with a NetworkX MultiDiGraph. This really just means that,
    rather than subclassing nx.MultiDiGraph, this class contains & relies on a
    few instances of nx.MultiDiGraph (the most important of which is .graph).

    The .graph object describes the input assembly graph structure. As we split
    the boundary nodes of certain patterns (replacing a node N with the "fake
    edge" N-L ==> N-R), we will update the .graph object to add in the new node
    and edge. However, the .graph object will only include nodes and edges --
    it will not include pattern nodes. The .graph object, after decomposition
    is done, thus represents the "original" / "fully uncollapsed" graph.

    The .decomposed_graph object describes the "top-level" / "fully collapsed"
    assembly graph structure. As we identify patterns in the graph, we will
    remove these nodes and edges from the .decomposed_graph object, replacing
    them with their parent pattern node. (2026 update: we also delete this
    after decomposition to avoid keeping it in memory.)

    NEW: As of February 2026 we also may create a .original_graph object, which
    is just used for sanity-checking. It should remain identical to the .graph
    object's structure, if you were to ignore the results of node splitting
    during the decomposition. (2026 update: we delete this after sanity
    checking, too.)

    References
    ----------
    This "composition" paradigm was based on this post:
    https://www.thedigitalcatonline.com/blog/2014/08/20/python-3-oop-part-3-delegation-composition-and-inheritance/
    """

    def __init__(
        self,
        graph_fp,
        fasta_fp=None,
        node_data_fp=None,
        edge_data_fp=None,
        agp_fp=None,
        verkko_tsv_fp=None,
        flye_info_fp=None,
        rmdup=config.RMDUP_GFAONLY,
        dtsv=False,
        run_decomposition=True,
        sanity_check_post_decomposition=True,
    ):
        """Parses the input graph file and initializes the AssemblyGraph.

        Parameters
        ----------
        graph_fp: str
            Path to the assembly graph to be visualized.

        fasta_fp: str or None
            If specified, this should be a path to a FASTA file describing the
            sequences of nodes in the graph.

        node_data_fp: str or None
            If specified, this should be a path to a CSV file of node metadata.

        edge_data_fp: str or None
            If specified, this should be a path to a CSV file of edge metadata.

        agp_fp: str or None
            If specified, this should be a path to an AGP file describing paths
            in the graph.

        verkko_tsv_fp: str or None
            If specified, this should be a path to a Verkko-style TSV file
            describing paths in the graph.

        flye_info_fp: str or None
            If specified, this should be a path to a Flye assembly_info.txt
            file describing contigs/scaffolds in the graph.

        rmdup: str
            Indicates whether or not to remove parallel edges. See
            config.RMDUP_OPTIONS for a list of possible values.

            By default, "gfaonly" indicates that we will only remove parallel
            edges if the input graph is in GFA format. There are a lot of GFA
            files out there that explicitly list both A -> B and, separately,
            -B -> -A. So if we draw these entire graphs (treating each L/E line
            as a definition of both an edge AND its reverse complement) then
            this will result in like every single edge having a parallel edge.
            That's probably not the desired behavior!

            Tools like Bandage and Gfapy seem to silently remove duplicate
            edges by default, so I GUESS we should mirror them here.

        dtsv: bool
            If True, treat node / edge data files as TSV. If False, treat them
            as CSV.

        run_decomposition: bool
            If True, run decomposition. If False, skip it.

        sanity_check_post_decomposition: bool
            If True, makes an additional copy of the graph structure before
            decomposition and runs some additional checks afterwards. This
            can require a decent amount of extra memory and time. If False,
            doesn't do that.

            I think leaving this to default to True makes sense - this way
            all of the tests keep using this by default. Actual users can
            control this through the CLI.

        References
        ----------
        For details about AGP files, see
        https://www.ncbi.nlm.nih.gov/genbank/genome_agp_specification/

        For details about the Flye info files, see
        https://github.com/mikolmogorov/Flye/blob/flye/docs/USAGE.md
        """
        logger = logging.getLogger(__name__)

        self.filename = graph_fp
        self.basename = misc_utils.get_basename_if_fp(graph_fp)

        self.fasta_filename = fasta_fp
        self.fasta_basename = misc_utils.get_basename_if_fp(fasta_fp)
        self.seq_holder = None
        self.has_seqs = False

        self.node_data_filename = node_data_fp
        self.node_data_basename = misc_utils.get_basename_if_fp(node_data_fp)
        self.node_data_df = None

        self.edge_data_filename = edge_data_fp
        self.edge_data_basename = misc_utils.get_basename_if_fp(edge_data_fp)
        self.edge_data_df = None

        self.data_files_are_tsv = dtsv

        self.agp_filename = agp_fp
        self.agp_basename = misc_utils.get_basename_if_fp(agp_fp)
        self.verkko_tsv_filename = verkko_tsv_fp
        self.verkko_tsv_basename = misc_utils.get_basename_if_fp(verkko_tsv_fp)
        self.flye_info_filename = flye_info_fp
        self.flye_info_basename = misc_utils.get_basename_if_fp(flye_info_fp)

        self.rmdup = rmdup
        self.run_decomposition = run_decomposition
        self.sanity_check_post_decomposition = sanity_check_post_decomposition

        logger.info(f'Loading input graph "{self.basename}"...')
        self.filetype = parsers.FILETYPE2HR[
            parsers.sniff_filetype(self.filename)
        ]

        graph_paths = None
        self.is_flye_dot = False
        parser_output = parsers.parse(self.filename)
        if self.filetype == "GFA":
            self.graph = parser_output[0]
            graph_paths = parser_output[1]
        elif self.filetype == "DOT":
            self.graph = parser_output[0]
            # The additional boolean output from parse_dot() tells us whether
            # or not this is a Flye DOT file, specifically. If so, then the
            # node names are "meaningless": we need to look at edge IDs in
            # order to figure out e.g. which edge is the reverse-complement of
            # another. See https://github.com/marbl/MetagenomeScope/issues/401
            self.is_flye_dot = parser_output[1]
        else:
            self.graph = parser_output

        self.orientation_in_name = parsers.HRFILETYPE2ORIENTATION_IN_NAME[
            self.filetype
        ]
        self.node_centric = parsers.HRFILETYPE2NODECENTRIC[self.filetype]
        if self.node_centric:
            self.seq_noun = "node"
        else:
            self.seq_noun = "edge"
        logger.info(f'...Loaded graph. Filetype: "{self.filetype}".')

        if self.rmdup == config.RMDUP_YES or (
            self.filetype == "GFA" and self.rmdup == config.RMDUP_GFAONLY
        ):
            logger.info(
                "Detecting and removing parallel edges, since --rmdup is "
                f'"{self.rmdup}"...'
            )
            num_removed_edges = 0
            # https://networkx.org/documentation/stable/reference/classes/multidigraph.html
            for srcnode, tgtnode2edges in self.graph.adjacency():
                for tgtnode, key2edge in tgtnode2edges.items():
                    num_srctgt_edges = len(key2edge)
                    if num_srctgt_edges > 0:
                        # There are multiple edges from srcnode -> tgtnode;
                        # we'll remove all but one of them. Pick arbitrarily.
                        #
                        # This should have the effect of removing more recently
                        # added edges first, which makes sense (first edge
                        # listed in the file wins). But there is no guarantee
                        # that every parser adds edges to the graph in the
                        # order they were listed in the file, so this is still
                        # functionally arbitrary.
                        #
                        # TODO: For Flye / LJA DOT files, edges can have
                        # lengths and coverages; it would be nice to filter to
                        # the highest-coverage (or longest, etc) edge. But I am
                        # writing this code for GFA files, where typically
                        # edges do not have these things. So, not worth it r/n.
                        # (Figuring out which coverage field to use, handling
                        # cases where only SOME edges have coverages, etc would
                        # make this complicated...)
                        for i in range(num_srctgt_edges - 1):
                            self.graph.remove_edge(srcnode, tgtnode)
                            num_removed_edges += 1
            logger.info(
                f"...Done. Removed "
                f"{ui_utils.pluralize(num_removed_edges, 'parallel edge')}."
            )

        if self.flye_info_filename is not None:
            if self.filetype == "GFA":
                self._store_flye_info_for_gfa_nodes()
            elif self.filetype != "DOT":
                # we'll record paths later for DOT files
                logger.warning(
                    "Flye assembly info file provided. Since the input graph "
                    "is not a DOT or GFA file, we are ignoring the info file."
                )
                self.flye_info_filename = None
                self.flye_info_basename = None

        # These are the "raw" counts, before adding split nodes / fake edges
        # / etc during decomposition
        self.node_ct = len(self.graph.nodes)
        self.edge_ct = len(self.graph.edges)

        logger.info(
            f"Graph has {ui_utils.pluralize(self.node_ct, 'node')} and "
            f"{ui_utils.pluralize(self.edge_ct, 'edge')} (including both "
            "+ and -)."
        )
        graph_utils.validate_nonempty(self)

        logger.info("Processing the graph to prep for visualization...")

        # These store Node, Edge, and Pattern objects. We still use the
        # NetworkX graph objects to do things like identify connected
        # components, find all edges incident on a node, etc., but data about
        # these objects (both user-provided [e.g. "length"] and internal [e.g.
        # "width"] data) will primarily be stored in these objects.
        self.nodeid2obj = {}
        self.edgeid2obj = {}
        self.pattid2obj = {}

        # Splitting a node with ID "x" creates another node with a different
        # ID "y". Both of these nodes might stick around after the
        # decomposition, or one of them might be deemed "unnecessary" and
        # removed (with the other becoming the main version of this node).
        #
        # If we sanity-check self.graph after the decomposition (compared to
        # self.original_graph), we might no longer see an ID "x" -- if it was
        # deemed unnecessary. To be able to reconcile node ID "y" with the
        # "x" in self.original_graph, we create this simple mapping of each
        # deleted node ID to its counterpart ID.
        #
        # (If we are not doing post-decomposition sanity-checking, then we will
        # not bother populating this dict...)
        self.deletednodeid2counterpartid = {}

        # This is just used for debugging, at the moment. Every time we call
        # self._add_pattern() this increases by 1. This does not go down if a
        # pattern is removed due to chain merging or something!
        self.num_patterns_created = 0

        # "Extra" data for nodes / edges -- e.g. length, GC content, coverage,
        # multiplicity, ... -- will be updated based on what we see in
        # self._init_graph_objs().
        self.extra_node_attrs = set()
        self.extra_edge_attrs = set()

        # Number of nodes, edges, and patterns in the graph, including things
        # like fake edges and split nodes. This number is used when generating
        # new unique node IDs.
        self.num_objs = 0

        # Populate self.nodeid2obj and self.edgeid2obj, re-label nodes in
        # the graph, and add an "uid" attribute for edges in the graph. This
        # way, we can easily associate nodes and edges with their corresponding
        # objects' unique IDs. (Also do some sanity checking about the graph.)
        logger.debug("  Initializing node and edge graph objects...")
        self._init_graph_objs()
        logger.debug("  ...Done.")

        logger.debug("  Recording information about coverages...")
        self._record_coverages_and_lengths()
        if self.has_covs:
            total = len(self.covs) + self.missing_cov_ct
            logger.debug(
                f"  ...Done. Found {self.cov_source} coverage info! "
                f"{len(self.covs):,} / {total:,} {self.cov_source}s have a "
                f"{ui_config.COVATTR2SINGLE[self.cov_field]} given."
            )
        else:
            logger.debug(
                "  ...Done. Didn't find any node or edge coverage data, at "
                "least in a format we expect."
            )

        if self.lengths_are_approx:
            prefix = "approx. "
        else:
            prefix = ""
        logger.debug(
            f"  Computing some stats about {prefix}{self.seq_noun} "
            "sequence lengths..."
        )
        self.n50 = seq_utils.n50(self.lengths)
        self.total_seq_len = sum(self.lengths)
        logger.debug(
            "  ...Done. N50 is "
            f"{ui_utils.fmt_qty(self.n50, self.length_units)}."
        )

        # Each entry in these structures will be a Pattern (or subclass).
        self.bubbles = []
        self.chains = []
        self.cyclic_chains = []
        self.frayed_ropes = []
        self.bipartites = []
        self.ptype2collection = {
            config.PT_BUBBLE: self.bubbles,
            config.PT_CHAIN: self.chains,
            config.PT_CYCLICCHAIN: self.cyclic_chains,
            config.PT_FRAYEDROPE: self.frayed_ropes,
            config.PT_BIPARTITE: self.bipartites,
        }

        if self.run_decomposition:
            logger.debug("  Decomposing the assembly graph...")
            ctext = (
                "copies" if self.sanity_check_post_decomposition else "a copy"
            )
            logger.debug(f"    Creating {ctext} of the graph...")
            self.decomposed_graph = deepcopy(self.graph)
            if self.sanity_check_post_decomposition:
                self.original_graph = deepcopy(self.graph)
            else:
                self.original_graph = None
            logger.debug("    ...Done.")

            logger.debug(
                "    Hierarchically identifying patterns in the graph..."
            )
            self._hierarchically_identify_patterns()
            logger.debug(
                "    ...Done. Found "
                f"{ui_utils.pluralize(len(self.bubbles), 'bubble')}, "
                f"{ui_utils.pluralize(len(self.chains), 'chain')}, "
                f"{ui_utils.pluralize(len(self.cyclic_chains), 'cyclic chain')}, "
                f"{ui_utils.pluralize(len(self.frayed_ropes), 'frayed rope')}, and "
                f"{ui_utils.pluralize(len(self.bipartites), 'bipartite')}."
            )
            # We don't need to keep the .decomposed_graph object around after the
            # fact: https://github.com/marbl/MetagenomeScope/issues/514
            del self.decomposed_graph
            logger.debug("  ...Done.")
        else:
            logger.debug("  (Skipping decomposition, as requested.)")

        # Initialize self.components, a sorted list of Component objects. See
        # this method's docstring for details.
        logger.debug("  Recording information about the graph's components...")
        self._record_connected_components()
        self.multiple_ccs = len(self.components) > 1
        logger.debug(
            "  ...Done. The graph has "
            f"{ui_utils.pluralize(len(self.components), 'component')}."
        )

        # To make various lookup operations (e.g. searching) easier, just map
        # node names to lists of objects as well. A nonsplit node is mapped to
        # a list containing just one Node object; a split node (e.g. "40-L")
        # is mapped to a list containing just this Node object; and the
        # basename of a split node (e.g. "40") is mapped to a list containing
        # both its split Node objects, for convenience's sake.
        logger.debug("  Creating a node name mapping for later use...")
        self.nodename2objs = defaultdict(list)
        for n in self.nodeid2obj.values():
            self.nodename2objs[n.name].append(n)
            if n.is_split():
                self.nodename2objs[n.basename].append(n)
        logger.debug("  ...Done.")

        # If this is the kind of graph where we expect to see node A and -A,
        # then detect pairs of redundant components
        # (https://github.com/marbl/MetagenomeScope/issues/67) as well as
        # strand-tangled components
        # (https://github.com/marbl/MetagenomeScope/issues/449).
        # For things like MetaCarvel GML files, though, don't bother (leave
        # these as None)
        self.nr_cc_nums = None
        self.st_cc_nums = None
        # If we detect nonredundant components, then update this dict: maps
        # component size rank to the size rank of the twin component.
        self.ccnum2twinccnum = {}
        if self.orientation_in_name:
            logger.debug(
                "  Detecting pairs of redundant components, since this is a "
                f"{self.filetype} file..."
            )
            self._record_redundant_components()
            logger.debug(
                "  ...Done. The graph has "
                f"{ui_utils.pluralize(len(self.nr_cc_nums), 'nonredundant component')}."
            )
            # Because node names in Flye DOT files do not have orientations,
            # decoupling these components becomes tricky. You could still do it
            # but I don't think it's worth the trouble (yet)
            if self.is_flye_dot:
                logger.debug(
                    "  Skipping decoupling step, since the input graph is a "
                    "Flye DOT file."
                )
            else:
                logger.debug(
                    "  Detecting and decoupling strand-tangled components..."
                )
                self._decouple_components()
                logger.debug(
                    "  ...Done. Decoupled "
                    f"{ui_utils.pluralize(len(self.st_cc_nums), 'strand-tangled component')}."
                )

        # Process sequences, if given.
        if self.fasta_filename is not None:
            logger.info(
                "  Loading and (if needed) indexing input FASTA file "
                f'"{self.fasta_basename}"...'
            )
            self.seq_holder = SeqHolder(
                self.fasta_filename, self.nodename2objs.keys()
            )
            self.has_seqs = True
            logger.info(
                "  ...Done. It contained "
                f"{ui_utils.pluralize(len(self.seq_holder), 'sequence')}."
            )

        if self.node_data_filename is not None:
            logger.info(
                f'  Loading input node data file "{self.node_data_basename}"'
                "..."
            )
            self.node_data_df = data_utils.load(
                self.node_data_filename,
                dtsv=self.data_files_are_tsv,
                node=True,
            )
            logger.info(self.node_data_df.columns)
            logger.info("  ... j/k not implemented yet")

        if self.edge_data_filename is not None:
            logger.info(
                f'  Loading input edge data file "{self.edge_data_basename}"'
                "..."
            )
            self.edge_data_df = data_utils.load(
                self.edge_data_filename,
                dtsv=self.data_files_are_tsv,
                node=False,
            )
            logger.info(self.edge_data_df.columns)
            logger.info("  ... j/k not implemented yet")

        # Process paths, if given.
        #
        # Maps path names -> list of node or edge names in path
        # (whether we think these are nodes or edges is determined by
        # self.node_centric). Note that the list may also contain Gap objects
        # representing gaps specified in the path.
        self.pathname2objnamesandgaps = {}
        # Like the above, but with gaps filtered out. This is kind of silly
        # to store as its own thing but doing so avoids needing to constantly
        # recompute this sooooo
        self.pathname2objnames = {}
        # Other mappings that are useful for determining available paths, etc.
        self.pathname2ccnums = None
        self.objname2pathnames = None

        input_paths = {}

        # process the paths, if given
        if graph_paths is not None:
            logger.debug(
                f"  Detected {ui_utils.pluralize(len(graph_paths), 'path')} "
                f"in the input {self.filetype} file."
            )
            input_paths = graph_paths

        if self.agp_filename is not None:
            logger.debug(f'  Loading input AGP file "{self.agp_basename}"...')
            agp_paths = path_utils.get_paths_from_agp(
                self.agp_filename, self.orientation_in_name
            )
            logger.debug(
                "  ...Done. It contained "
                f"{ui_utils.pluralize(len(agp_paths), 'path')}."
            )
            path_utils.merge_paths(input_paths, agp_paths)

        if self.verkko_tsv_filename is not None:
            logger.debug(
                f'  Loading input Verkko TSV file "{self.verkko_tsv_basename}"'
                "..."
            )
            vtsv_paths = path_utils.get_paths_from_verkko_tsv(
                self.verkko_tsv_filename, self.orientation_in_name
            )
            logger.debug(
                "  ...Done. It contained "
                f"{ui_utils.pluralize(len(vtsv_paths), 'path')}."
            )
            path_utils.merge_paths(input_paths, vtsv_paths)

        if self.flye_info_filename is not None and self.filetype == "DOT":
            logger.debug(
                f'  Loading input Flye info file "{self.flye_info_basename}"'
                "..."
            )
            fi_paths = path_utils.get_paths_from_flye_info(
                self.flye_info_filename
            )
            noun = (
                "contigs/scaffolds"
                if len(fi_paths) != 1
                else "contig/scaffold"
            )
            logger.debug(f"  ...Done. It contained {len(fi_paths):,} {noun}.")
            path_utils.merge_paths(input_paths, fi_paths)

        # If there were any paths at all, record info about them (and filter
        # out paths containing stuff not in the graph)
        if len(input_paths) > 0:
            logger.info("  Matching up paths to the graph...")
            # TODO can update path lookup stuff to use nodename2objs - faster
            id2obj = self.nodeid2obj if self.node_centric else self.edgeid2obj
            self.objname2pathnames, self.pathname2ccnums = (
                path_utils.get_path_maps(
                    id2obj, input_paths, self.node_centric
                )
            )
            # Filter to just the paths that were available in the graph.
            ccs_with_a_path = set()
            for p, ccnums in self.pathname2ccnums.items():
                self.pathname2objnamesandgaps[p] = input_paths[p]
                self.pathname2objnames[p] = [
                    n for n in input_paths[p] if type(n) is not Gap
                ]
                ccs_with_a_path |= ccnums
            logger.info(
                "  ...Done. Found "
                f"{ui_utils.pluralize(len(self.pathname2objnames), 'path')} "
                "across "
                f"{ui_utils.pluralize(len(ccs_with_a_path), 'component')}."
            )
        logger.info("...Done.")

    def _store_flye_info_for_gfa_nodes(self):
        df = pd.read_csv(self.flye_info_filename, sep="\t", index_col=0)
        df.rename(columns=ui_config.FLYE_INFO_COLS_TO_RENAME, inplace=True)
        fields = set(df.columns) - {"length", "graph_path"}
        # at this point, node IDs in the graph are still names - we haven't
        # called self._init_graph_objs() yet
        for n in self.graph.nodes:
            row_name = None
            if n in df.index:
                row_name = n
            elif name_utils.negate(n) in df.index:
                row_name = name_utils.negate(n)
            if row_name is not None:
                row = df.loc[row_name]
                for f in fields:
                    if (
                        f in self.graph.nodes[n]
                        and self.graph.nodes[n][f] is not None
                    ):
                        raise GraphParsingError(
                            f"Field {f} defined twice for node {n}?"
                        )
                    self.graph.nodes[n][f] = row[f]
            else:
                for f in fields:
                    self.graph.nodes[n][f] = None

    def _init_graph_objs(self):
        """Initializes Node and Edge objects for the original graph.

        This clears the NetworkX data stored for each node and edge in the
        graph (don't worry, this data isn't lost -- it's saved in the
        corresponding Node and Edge objects' .data attributes). Information
        about which of these data fields are specified for the nodes/edges is
        stored in the .extra_node_attrs and .extra_edge_attrs collections.

        Also sanity checks node names.

        And updates self.length_field, self.lengths_are_approx, and
        self.length_units.

        And assigns each node and edge a random integer in the range
        [0, |cy_config.RANDOM_COLORS| - 1]. This makes it simpler to assign
        consistent random colors later on (also, it makes it simpler to ensure
        that +/- copies of nodes/edges have the same or similar random colors).

        Finally, this relabels nodes in the graph to match their corresponding
        Node object's unique_id; and adds an "uid" attribute to edges' NetworkX
        data that matches their corresponding Edge object's unique_id.

        Raises
        ------
        WeirdError
            If not all Nodes or Edges (for a given definition of
            self.node_centric) have a defined length. This should already have
            been validated by the graph parser, so we should never encounter
            this situation. (I mean EVENTUALLY we could support graphs without
            defined lengths but that doesn't really sound all that useful...?)

        GraphParsingError
            If any of the node name sanity checking fails.

        Notes
        -----
        We may add more Node and Edge objects as we perform pattern detection
        and node splitting. That will be done separately; this method just
        establishes a "baseline."
        """
        # Ensure consistent random color choices
        random.seed(333)

        rand_idx_generator = color_utils.get_rand_idx(
            len(cy_config.RANDOM_COLORS)
        )

        extra_node_attrs_with_atleastone_entry = set()
        extra_edge_attrs_with_atleastone_entry = set()

        oldid2uniqueid = {}
        self.length_field = None
        self.lengths_are_approx = False
        self.length_units = "bp"
        for node_name in self.graph.nodes:
            str_node_name = str(node_name)
            name_utils.sanity_check_node_name(str_node_name)
            node_id = self._get_unique_id()
            data = deepcopy(self.graph.nodes[node_name])
            # for edge-centric graphs, we don't care about which nodes are
            # "isolated circles" -- the edge is the real thing we care about
            is_isocirc = False
            if self.node_centric:
                is_isocirc = graph_utils.is_isolated_circle(
                    self.graph, node_name
                )
            new_node = Node(
                node_id, str_node_name, data, is_isolated_circle=is_isocirc
            )
            self.nodeid2obj[node_id] = new_node

            self.extra_node_attrs |= set(data.keys())
            for a in self.extra_node_attrs:
                if a in data and data[a] is not None:
                    extra_node_attrs_with_atleastone_entry.add(a)

            # Remove node data from the graph (we've already saved it in the
            # Node object's .data attribute).
            self.graph.nodes[node_name].clear()
            # We'll re-label nodes in the graph, to make it easy to associate
            # them with their corresponding Node objects. (Don't worry -- we
            # already passed str_node_name to the corresponding Node object for
            # this node, so the user will still see it in the visualization.)
            oldid2uniqueid[node_name] = node_id

            if self.node_centric and "length" not in data:
                # at least one node doesn't have a length given, bail out
                raise WeirdError(f"Node {str_node_name} has no length?")

            # If we've already seen the RC of this node, then we'll just copy
            # its random index to this node (in order to assign it the same
            # random color as its RC).
            #
            # If we have not seen the RC of this node yet (or if that RC does
            # not exist in this graph at all), then assign this node a new
            # random index for coloring.
            #
            # Note that this does not consider whether the graph is node- or
            # edge-centric, and does not consider whether nodes/edges have
            # orientations in their names. This is because we want to make sure
            # node colors match even for some edge-centric graphs (LJA DOT
            # graphs, where nodes have orientations in names). Really the only
            # two types of graphs where this is unnecessary (because nodes
            # shouldn't have RCs) are Flye DOT files and MetaCarvel GML files.
            rc_name = name_utils.negate(str_node_name)
            if rc_name in oldid2uniqueid:
                new_node.rand_idx = self.nodeid2obj[
                    oldid2uniqueid[rc_name]
                ].rand_idx
            else:
                new_node.rand_idx = next(rand_idx_generator)

        # if this is a node-centric graph and we've made it here unscathed then
        # we know for sure that all nodes have lengths, and that these are
        # stored in a data field called "length".
        if self.node_centric:
            self.length_field = "length"

        nx.relabel_nodes(self.graph, oldid2uniqueid, copy=False)

        # For Flye DOT files, the keys in this mapping will be the edge IDs
        # provided in the DOT file (e.g. "-4").
        # For all other graphs (including LJA DOT files!), the keys in this
        # mapping will instead be edge name pairs (e.g. ("-5", "3").
        edgeinfo2rand_idx = {}

        for e in self.graph.edges(data=True, keys=True):
            edge_id = self._get_unique_id()
            # e is a 4-tuple of (source ID, sink ID, key, data dict)
            data = deepcopy(e[3])
            new_edge = Edge(edge_id, e[0], e[1], data)
            self.edgeid2obj[edge_id] = new_edge
            if new_edge.has_userspecified_id():
                name_utils.sanity_check_edge_id(
                    new_edge.get_userspecified_id()
                )

            self.extra_edge_attrs |= set(data.keys())
            for a in self.extra_edge_attrs:
                if a in data and data[a] is not None:
                    extra_edge_attrs_with_atleastone_entry.add(a)

            # Remove edge data from the graph.
            self.graph.edges[e[0], e[1], e[2]].clear()
            # Edges in NetworkX don't really have "IDs," but we can use the
            # (now-cleared) data dict in the graph to store their ID. This will
            # make it easy to associate this edge with its Edge object.
            self.graph.edges[e[0], e[1], e[2]]["uid"] = edge_id

            # If this is an edge-centric graph, then the very first iteration
            # of this for loop will see an edge while we still have
            # self.length_field set to None. Use this first edge to determine
            # what the length field should be. Then, in all later iterations
            # of this loop, check to ensure that the other edges have this same
            # length field.
            if not self.node_centric:
                if self.length_field is None:
                    if "length" in data:
                        self.length_field = "length"
                    elif "approx_length" in data:
                        # for flye graphs that write edge lengths as e.g. "6k"
                        self.length_field = "approx_length"
                        self.lengths_are_approx = True
                    else:
                        # at least one edge doesn't have a length given, bail
                        raise WeirdError(
                            f"Edge {e[0]} -> {e[1]} has no length?"
                        )
                elif self.length_field not in data:
                    raise WeirdError(f"Edge {e[0]} -> {e[1]} has no length?")

            src = self.nodeid2obj[e[0]]
            tgt = self.nodeid2obj[e[1]]
            if self.is_flye_dot:
                # An edge with ID X and the RC edge -X get the same color.
                # I mean we COULD also do the parallel edge thing like before
                # but IMO this is better
                # https://github.com/marbl/MetagenomeScope/issues/401
                edgeinfo = new_edge.get_userspecified_id()
                rcinfo = name_utils.negate(edgeinfo)
            else:
                # An edge X -> Y and the RC -Y -> -X, as well as all parallel
                # edges to both, get the same random color.
                # This applies to all node-centric graphs, as well as LJA DOT
                # files. (The reason we don't lump LJA DOT files in with Flye
                # DOT files in random color assignment is that LJA edge IDs
                # are not guaranteed to even exist, and when they do exist they
                # do not clearly indicate reverse-complementarity like with
                # Flye edge IDs. It is possible to associate pairs of RC edges
                # in a LJA DOT file but it is probably not worth the work atm.)
                edgeinfo = (src.name, tgt.name)
                rcinfo = name_utils.negate_edge_tuple(src.name, tgt.name)

            # If we have already seen the RC of this edge, or -- for node-
            # centric graphs, if we have already seen a parallel edge to this
            # one -- then copy that other edge's random index to this one (so
            # that they are assigned the same random color). (We check the RC
            # case first since parallel edges are relatively rare -- I expect
            # the average graph to have many more RC edges than parallel edges)
            if rcinfo in edgeinfo2rand_idx:
                new_edge.rand_idx = edgeinfo2rand_idx[rcinfo]
            elif edgeinfo in edgeinfo2rand_idx:
                new_edge.rand_idx = edgeinfo2rand_idx[edgeinfo]
            else:
                ri = next(rand_idx_generator)

                # To avoid confusion, ensure that edges do not share the
                # random color of their source or target node. This is
                # especially important for loop edges, which -- depending on
                # Cytoscape.js styling -- can pass through the node body.
                #
                # NOTE: in Flye DOT files, since nodes do not have
                # orientations, there is no guarantee that the nodes on which
                # edge E is incident will have the same colors as the nodes
                # on which edge -E is incident. Thus, an edge in one of these
                # graphs might have the same random color as its source or
                # target node. Not much we can do about that beyond trying
                # to sniff out which nodes are the RCs of which other nodes...
                while ri == src.rand_idx or ri == tgt.rand_idx:
                    ri = next(rand_idx_generator)

                new_edge.rand_idx = ri
                edgeinfo2rand_idx[edgeinfo] = ri

        if not self.node_centric and not self.lengths_are_approx:
            # At least for now, this particular combination of things means
            # that this is an LJA DOT file, where lengths are given in
            # (K+1)-mers. See https://github.com/fedarko/metaLJA/issues/31
            self.length_units = "(K+1)-mers"

        # Now that we've seen all of these attributes, turn them from sets to
        # lists so that they have a consistent ordering. This is useful for
        # showing tables of nodes/edges in the visualization.
        # (Also, ignore attributes where the entries were all None.)
        self.extra_node_attrs = sorted(extra_node_attrs_with_atleastone_entry)
        self.extra_edge_attrs = sorted(extra_edge_attrs_with_atleastone_entry)

        # ... And, just to be extra fancy: if this is a LJA / Flye graph where
        # the edges have their own defined IDs, move these to the start of the
        # list so they're shown as the leftmost extra attr in the table.
        # Lengths should go after IDs, if present.
        misc_utils.move_to_start_if_in(self.extra_edge_attrs, "approx_length")
        misc_utils.move_to_start_if_in(self.extra_edge_attrs, "length")
        misc_utils.move_to_start_if_in(self.extra_edge_attrs, "id")

        # same deal for metacarvel edges - bsize then mean then ...
        # this is a really lazy way of doing this but i want to be safe!!!
        # plus there is no way this becomes a bottleneck lmao
        misc_utils.move_to_start_if_in(self.extra_edge_attrs, "stdev")
        misc_utils.move_to_start_if_in(self.extra_edge_attrs, "mean")
        misc_utils.move_to_start_if_in(self.extra_edge_attrs, "bsize")

        # Same deal for nodes - put the lengths as early as possible if given
        misc_utils.move_to_start_if_in(self.extra_node_attrs, "length")

        # Orientation is obvious enough that it should go last
        misc_utils.move_to_end_if_in(self.extra_node_attrs, "orientation")
        misc_utils.move_to_end_if_in(self.extra_edge_attrs, "orientation")

    def _record_coverages_and_lengths(self):
        """Stores coverage info (if given) and length info (must be given).

        You should already have called self._init_graph_objs() to have set
        self.length_field before calling this function.

        Attributes set after calling this
        ---------------------------------
        self.lengths: list of int
            List of node lengths (if self.node_centric) or edge lengths (if
            not self.node_centric).

        self.has_covs: bool
            True if there are coverages in the graph, False otherwise.
            If this is False then you should probably just ignore the remaining
            attributes described in this docstring.

        self.cov_source: str or None
            Either "node", "edge", or None, depending on where coverages are
            available in the graph. Note that this does not always match up
            with node-centricity! e.g. MetaCarvel GML graphs are node-centric
            (nodes have lengths, etc) but coverages are stored on edges as
            bundle sizes.

        self.cov_field: str or None
            This describes the node / edge (depends on self.cov_source)
            data field containing coverages.

        self.covs: list of int
            List of available coverages, analogous to self.lengths (but not
            necessarily of the same size as self.lengths, since length is a
            required field but coverage is not).

        self.has_covlens: bool
            True if there are coverages in the graph AND self.cov_source
            matches up with where lengths are available -- that is, "can
            we associate all coverage values with corresponding length
            values?" This does NOT mean that every node or edge has to have
            a defined coverage, but it does mean that all coverages can be
            related to some length. If that makes sense.

        self.name2covlen: dict of str -> (int, int)
            Maps node names or user-specified edge IDs to a (cov, len) tuple.
            Notes:
            - This excludes nodes or edges that don't have defined coverages.
            - If the input graph included two copies of each sequence (e.g.
              node 123 and node -123) then both copies will be represented here
              (assuming that both had a defined coverage). That said, remember
              that we are calling this function BEFORE the graph decomposition
              stuff, so we don't have to worry about fake edges or split nodes
              messing with the values here.

        self.missing_cov_ct: int
            Lists the number of nodes or edges (depending on self.cov_source)
            that do not have a defined coverage. As before, this is computed
            before the decomposition, so like yeah of course fake edges don't
            have a coverage but also they won't be described in this count
            because that would be silly.

        self.possible_cov_ct: int
            Number of available coverages + number of missing coverages.
            Basically, this is a way of saying "if every possible node or edge
            in the input graph had an associated coverage, how big would
            self.covs be?"

            This should ALWAYS (?) be the same as self.possible_covlen_ct,
            at least given the types of graphs we accept in December 2026:
            for GFA / FASTG / LastGraph files nodes have both length & cov,
            and for DOT files edges have both length & cov. This means that
            the only filetype where length & cov are separate is GML, and in
            those graphs we strictly enforce that all edges must have a cov
            (bsize) given.

            ... But we track this anyway just out of paranoia + future proofing

        self.possible_covlen_ct: int
            Equal to len(self.lengths). Basically, this is a way of saying
            "if every possible node or edge in the input graph had an
            associated coverage, how big would self.name2covlen be?"

        Anyway if there are coverages then we can show coverage plots! yay.

        Notes
        -----
        - This prioritizes node coverages over edge coverages, if both are
          given. As of writing that should only happen in Velvet output, among
          all the graph filetypes we support, so I think that's fine. (Like we
          totally COULD add support for switching between plots of node and
          edge coverages but is the juice worth the squeeze? eh.)

        - In theory GFA files can have RC/FC/KC tags for links*, but i don't
          think i've ever seen that in a GFA file. Gfapy doesn't even seem to
          support this (segments have a .coverage() method, links don't, even
          if you add in a link with an RC tag). Anyway if desired we can add
          support for this.
          * https://github.com/GFA-spec/GFA-spec/blob/master/GFA1.md

        - We COULD do this in the for-loops in self._init_graph_objs(), which
          would save us the time spent iterating through the nodes / edges
          again, but that would be tricky and annoying and it's easier to split
          things up this way. self._init_graph_objs() probably does too much as
          it is.

        - Similarly, storing self.name2covlen is kind of memory inefficient,
          right? But I am willing to trade a bit of inefficiency for a lot of
          safety in not having to repeatedly scan through the graph after
          decomposition and be like ummm is this a split node or is it a ...
        """
        self.lengths = []
        self.has_covs = False
        self.cov_source = None
        self.cov_field = None
        self.covs = []
        self.has_covlens = False
        self.name2covlen = {}
        self.missing_cov_ct = 0
        self.possible_cov_ct = 0

        # Do the nodes have coverages?
        for ncfield in ui_config.NODE_COV_ATTRS:
            if ncfield in self.extra_node_attrs:
                self.cov_source = "node"
                self.cov_field = ncfield
                break

        # Or... do the edges have coverages?
        if self.cov_source is None:
            for ecfield in ui_config.EDGE_COV_ATTRS:
                if ecfield in self.extra_edge_attrs:
                    self.cov_source = "edge"
                    self.cov_field = ecfield
                    break

        # If there are coverages, record them!
        if self.cov_source is not None:
            if self.cov_source == "node":
                id2obj = self.nodeid2obj
            else:
                id2obj = self.edgeid2obj

            for obj in id2obj.values():
                self.possible_cov_ct += 1
                has_cov, cov = self.get_cov_if_given(obj)
                if has_cov:
                    self.covs.append(cov)
                else:
                    self.missing_cov_ct += 1
            if len(self.covs) > 0:
                self.has_covs = True

        # We know that all nodes or edges (depending on the input filetype)
        # should have lengths. So, we can figure out if we can pair coverage x
        # length info in a scatterplot by comparing the graph's node-centricity
        # (not a word) with where the coverages are coming from. (I think the
        # only time self.has_covs will be True but self.has_covlens will be
        # False is for MetaCarvel GMLs, where edges have bsizes but no
        # "lengths".
        if self.has_covs:
            if self.cov_source == "node":
                self.has_covlens = self.node_centric
            else:
                self.has_covlens = not self.node_centric

        if self.has_covlens:
            for obj in id2obj.values():
                covlen = self.get_covlen(obj)
                if covlen is not None:
                    self.name2covlen[covlen[0]] = (covlen[1], covlen[2])

        if self.node_centric:
            id2obj = self.nodeid2obj
        else:
            id2obj = self.edgeid2obj
        for obj in id2obj.values():
            self.lengths.append(obj.data[self.length_field])
        self.possible_covlen_ct = len(self.lengths)

    def _get_unique_id(self):
        """Returns an int guaranteed to be usable as a unique new ID.

        We assign these unique IDs to nodes, edges, patterns, and components.
        We could probably get away with letting there be some overlap between
        node and edge IDs, or between component IDs and other IDs, but it's
        easiest to just give all of these objects unique IDs.
        """
        # this is what they pay me the big bucks for, folks. this is home-grown
        # organic computer science right here
        new_id = self.num_objs
        self.num_objs += 1
        return new_id

    def _make_new_split_node(self, counterpart_node_id, split):
        """Creates a new "split" node based on another node.

        Parameters
        ----------
        counterpart_node_id: int
            ID of the original node from which we'll create this split node.
            This should correspond to an entry in self.nodeid2obj. When we
            create the new Node, its constructor will take care to convert this
            node to the opposite split type as "split" (so, if split is LEFT,
            then the counterpart will become a RIGHT split node, and vice
            versa). (Of course, if the counterpart node is already split for
            some perverse reason, the Node constructor will throw an error.)

        split: str
            Should be either config.SPLIT_LEFT or config.SPLIT_RIGHT.

        Returns
        -------
        new_node_id: int
            The ID of the split node we created.
        """
        counterpart_node = self.nodeid2obj[counterpart_node_id]
        new_node_id = self._get_unique_id()
        # NOTE: Deep copying the data here is probably unnecessary, since I
        # don't think we'll ever *want* it to be different between a node and
        # its split copy. Ideally we'd restructure things so that we could
        # just pass the new node ID, the split, and just the counterpart Node
        # to the Node constructor, and the constructor would extract the name
        # and data accordingly. But whatever, this approach is simple.
        new_node = Node(
            new_node_id,
            counterpart_node.name,
            deepcopy(counterpart_node.data),
            split=split,
            counterpart_node=counterpart_node,
        )
        new_node.rand_idx = counterpart_node.rand_idx
        self.nodeid2obj[new_node_id] = new_node
        return new_node_id

    def _should_split(self, boundary_node_id, exterior_nodes):
        return (
            len(exterior_nodes) > 0
            and boundary_node_id in self.nodeid2obj
            and self.nodeid2obj[boundary_node_id].is_not_split()
        )

    def _add_pattern(self, validation_results):
        """Adds a pattern to the decomposed graph.

        Parameters
        ----------
        validation_results: validators.ValidationResults
            Results from validating this pattern in the assembly graph. We
            assume that this is the result of a *successful* validation, i.e.
            the is_valid attribute of this is True.

        Returns
        -------
        (Pattern, list, list): (pattern, left split IDs, right split IDs)
            pattern: object describing the newly created pattern.

            left split IDs: list of IDs of new left split nodes created
            (located just outside this pattern, each with an outgoing edge to
            their corresponding start Node).

            right split IDs: list of IDs of new right split nodes created
            (located just outside this pattern, each with an incoming edge from
            their corresponding end Node).
        """
        pattern_id = self._get_unique_id()
        self.decomposed_graph.add_node(pattern_id)
        patt_node_ids = set(validation_results.node_ids)
        self.num_patterns_created += 1
        # NOTE: Log detailed information about every pattern we add. Useful for
        # debugging, but should otherwise be turned off. There does not seem
        # to be an easy and recommended way to add a logging level below debug
        # (see https://stackoverflow.com/q/9042919), so for now i think keeping
        # this turned off unless you uncomment this makes sense
        # print(
        #     f"{self.num_patterns_created:,}. Adding pattern",
        #     validation_results.pretty_print(self.nodeid2obj, self.pattid2obj),
        # )

        # We will need to create new Node(s) if we split the start and/or end
        # Node(s) of the pattern. If we create any new Nodes, we'll store their
        # IDs in these variables.
        #
        # NOTE that these new Nodes, if created, will be located OUTSIDE of
        # this pattern (see the diagrams below). The Node IDs in
        # validation_results.node_ids (aka patt_node_ids) will thus remain a
        # "complete" description of all Nodes in this pattern, even if we do
        # splitting.
        left_split_ids = []
        right_split_ids = []

        # Do we need to split the start nodes of this pattern?
        for start_id in validation_results.start_node_ids:
            start_incoming_nodes_outside_pattern = (
                set(self.decomposed_graph.pred[start_id]) - patt_node_ids
            )

            if self._should_split(
                start_id, start_incoming_nodes_outside_pattern
            ):
                # Since this start node has incoming edge(s) from outside the
                # pattern, and since it already isn't a split node, we need to
                # split it.
                # We'll create a new Node for the left split (in the diagram
                # below, "1-L"), and change the existing Node into the right
                # split (in the diagram below, "1-R").

                #    BEFORE     |          AFTER
                #         2     |                     2
                #        / \    |                    / \
                # 0 --> 1   4   |   0 --> 1-L ==> 1-R   4
                #        \ /    |                    \ /
                #         3     |                     3
                left_node_id = self._make_new_split_node(
                    start_id, config.SPLIT_LEFT
                )
                for g in (self.graph, self.decomposed_graph):
                    g.add_node(left_node_id)

                # Route incoming edges on this start node from outside the
                # pattern to the newly created left split node.
                #
                # We go through self.graph and self.decomposed_graph separately
                # -- this way we don't have to worry about edge keys matching
                # up between the graphs.
                for incoming_node_id, _, key, data in list(
                    self.decomposed_graph.in_edges(
                        start_id, keys=True, data=True
                    )
                ):
                    graph_utils.check_not_splitting_a_loop(
                        incoming_node_id, start_id, self.nodeid2obj
                    )
                    if incoming_node_id not in patt_node_ids:
                        uid = data["uid"]
                        # When we collapse this pattern into a single node in
                        # the decomposed graph, the new split node will still
                        # be located outside of the pattern. Therefore, the
                        # incoming edges of the start node should be rerouted
                        # (in both the uncollapsed and collapsed graph) to
                        # point to the new split node, *not* the collapsed
                        # pattern.
                        self.edgeid2obj[uid].reroute_tgt(left_node_id)
                        self.edgeid2obj[uid].reroute_dec_tgt(left_node_id)
                        # We keep the edge ID the same, so ... even though we
                        # reroute it in the graphs, this is still the same edge.
                        self.decomposed_graph.add_edge(
                            incoming_node_id, left_node_id, uid=uid
                        )
                        self.decomposed_graph.remove_edge(
                            incoming_node_id, start_id, key
                        )

                for incoming_node_id, _, key, data in list(
                    self.graph.in_edges(start_id, keys=True, data=True)
                ):
                    if incoming_node_id not in patt_node_ids:
                        uid = data["uid"]
                        self.graph.add_edge(
                            incoming_node_id, left_node_id, uid=uid
                        )
                        self.graph.remove_edge(incoming_node_id, start_id, key)

                # All other edges (mostly outgoing edges, but maybe incoming
                # edges from within the pattern) will be routed by default to
                # the right node. Because... the right node is just the
                # original node, but renamed! Cool.

                # Add a fake edge between the left and right node
                fake_edge_id = self._get_unique_id()
                fake_edge = Edge(
                    fake_edge_id, left_node_id, start_id, {}, is_fake=True
                )
                # if we color nodes/edges random colors, then the color of the
                # fake edge should match that of the nodes it is sandwiched
                # between
                fake_edge.rand_idx = self.nodeid2obj[left_node_id].rand_idx
                # If we collapse the pattern we just identified, then the edge
                # points from the new left node (outside of the pattern) to the
                # pattern itself. (If the left node gets added to another
                # pattern later, then we will call reroute_dec_src() on this
                # edge.)
                fake_edge.reroute_dec_tgt(pattern_id)
                self.edgeid2obj[fake_edge_id] = fake_edge
                self.graph.add_edge(left_node_id, start_id, uid=fake_edge_id)
                self.decomposed_graph.add_edge(
                    left_node_id, pattern_id, uid=fake_edge_id
                )
                left_split_ids.append(left_node_id)

        # Do we need to split the end nodes of this pattern?
        for end_id in validation_results.end_node_ids:
            end_outgoing_nodes_outside_pattern = (
                set(self.decomposed_graph.adj[end_id]) - patt_node_ids
            )

            if self._should_split(end_id, end_outgoing_nodes_outside_pattern):
                # Since this end node has outgoing edge(s) to outside the
                # pattern, we need to split it.
                # We'll create a new Node for the right split (in the diagram
                # below, "4-R"), and change the existing Node into the left
                # split (in the diagram below, "4-L").

                #     BEFORE    |          AFTER
                #   2           |     2
                #  / \          |    / \
                # 1   4 --> 5   |   1   4-L ==> 4-R --> 5
                #  \ /          |    \ /
                #   3           |     3
                right_node_id = self._make_new_split_node(
                    end_id, config.SPLIT_RIGHT
                )
                for g in (self.graph, self.decomposed_graph):
                    g.add_node(right_node_id)
                # Route outgoing edges of this end node to nodes outside the
                # pattern to now come from the newly created right split node.
                for _, outgoing_node_id, key, data in list(
                    self.decomposed_graph.out_edges(
                        end_id, keys=True, data=True
                    )
                ):
                    graph_utils.check_not_splitting_a_loop(
                        outgoing_node_id, end_id, self.nodeid2obj
                    )
                    if outgoing_node_id not in patt_node_ids:
                        uid = data["uid"]
                        self.edgeid2obj[uid].reroute_src(right_node_id)
                        self.edgeid2obj[uid].reroute_dec_src(right_node_id)
                        self.decomposed_graph.add_edge(
                            right_node_id, outgoing_node_id, uid=uid
                        )
                        self.decomposed_graph.remove_edge(
                            end_id, outgoing_node_id, key
                        )

                for _, outgoing_node_id, key, data in list(
                    self.graph.out_edges(end_id, keys=True, data=True)
                ):
                    if outgoing_node_id not in patt_node_ids:
                        uid = data["uid"]
                        self.graph.add_edge(
                            right_node_id, outgoing_node_id, uid=uid
                        )
                        self.graph.remove_edge(end_id, outgoing_node_id, key)

                # Add a fake edge between the left and right node
                fake_edge_id = self._get_unique_id()
                fake_edge = Edge(
                    fake_edge_id, end_id, right_node_id, {}, is_fake=True
                )
                fake_edge.rand_idx = self.nodeid2obj[right_node_id].rand_idx
                fake_edge.reroute_dec_src(pattern_id)
                self.edgeid2obj[fake_edge_id] = fake_edge
                self.graph.add_edge(end_id, right_node_id, uid=fake_edge_id)
                self.decomposed_graph.add_edge(
                    pattern_id, right_node_id, uid=fake_edge_id
                )
                right_split_ids.append(right_node_id)

        # For every edge from outside this pattern to a node within this
        # pattern: route this edge to just point (in the decomposed graph)
        # to the new pattern node.
        #
        # If all of the pattern's boundary nodes were newly split in this
        # function, then I do not think this will change the graph. But often
        # there are lingering edges incident to the pattern node in the
        # decomposed graph (maybe because of not splitting a boundary node,
        # maybe because of weird edges between other stuff in the graph and
        # the middle nodes of a pattern -- not that that should happen with
        # the current kinds of pattern identified by MgSc). So, we have to do
        # this.
        in_edges = self.decomposed_graph.in_edges(patt_node_ids, keys=True)
        p_in_edges = list(
            filter(lambda e: e[0] not in patt_node_ids, in_edges)
        )
        for e in p_in_edges:
            e_uid = self.decomposed_graph.edges[e]["uid"]
            self.edgeid2obj[e_uid].reroute_dec_tgt(pattern_id)
            # We will remove the edge that this is replacing (e) soon, when we
            # call self.decomposed_graph.remove_nodes_from(patt_node_ids).
            self.decomposed_graph.add_edge(e[0], pattern_id, uid=e_uid)

        # For every edge from inside this pattern to a node outside this
        # pattern: route this edge to originate from (in the decomposed
        # graph) the new pattern node. Like above.
        out_edges = self.decomposed_graph.out_edges(patt_node_ids, keys=True)
        p_out_edges = list(
            filter(lambda e: e[1] not in patt_node_ids, out_edges)
        )
        for e in p_out_edges:
            e_uid = self.decomposed_graph.edges[e]["uid"]
            self.edgeid2obj[e_uid].reroute_dec_src(pattern_id)
            # again, don't worry, we'll remove the edge this is replacing soon
            self.decomposed_graph.add_edge(pattern_id, e[1], uid=e_uid)

        # Extract the actual Node and Edge objects in this Pattern, so we can
        # pass references to these objects to the Pattern
        child_nodes = []
        for uid in patt_node_ids:
            if uid in self.nodeid2obj:
                child_nodes.append(self.nodeid2obj[uid])
            else:
                # Implicitly, this will cause an error if uid is not a Node
                # *or* Pattern ID.
                child_nodes.append(self.pattid2obj[uid])
        subgraph = self.decomposed_graph.subgraph(patt_node_ids).copy()
        child_edges = [
            self.edgeid2obj[uid] for _, _, uid in subgraph.edges(data="uid")
        ]

        p = Pattern(
            pattern_id,
            validation_results,
            child_nodes,
            child_edges,
        )

        # If this Pattern was a chain or cyclic chain, and any of its child
        # nodes were collapsed chains, then these child chains will be merged
        # into this Pattern when we call Pattern(). Although the Pattern
        # constructor updates the nodes and edges that this new Pattern has
        # accordingly, we still need to re-route edges and update the
        # decomposed assembly graph's topology here.
        #
        # NOTE: there is the chance that we might need to merge multiple
        # child chains in at once. In this case, there may be edges between
        # these child chains -- so, we include the IDs of these child chains in
        # patt_node_ids_post_merging. (if we don't do this, it screws with the
        # edge dec src/tgt IDs, which then screws with unnecessary split node
        # removal.) See test_chr21mat_minus653300458_splits_merged() in the
        # hierarchical decomposition tests.
        patt_node_ids_post_merging = p.get_node_ids() + [
            t.unique_id for t in p.merged_child_chains
        ]
        # Go through each thing within this Pattern (p) that used to be a
        # chain but has now been merged into p
        for mcc in p.merged_child_chains:
            if mcc.pattern_type != config.PT_CHAIN:
                raise WeirdError(f"Can't merge {mcc} into {p}?")

            # Look at the nodes / collapsed patterns that have edges TO mcc
            pred = self.decomposed_graph.pred[mcc.unique_id]
            for incoming_node in pred:
                # chains shouldn't point to themselves...
                if incoming_node == mcc.unique_id:
                    raise WeirdError(f"mcc {mcc} has a loop edge?")
                # Is this node pointing to mcc also within the pattern p?
                if incoming_node in patt_node_ids_post_merging:
                    # Yes! So, route it in the dec graph to point to the start
                    # node of mcc. Since mcc is a chain we know it has exactly
                    # one start node, so this is safe.
                    # See https://github.com/marbl/MetagenomeScope/issues/383.
                    for e in pred[incoming_node]:
                        self.edgeid2obj[
                            pred[incoming_node][e]["uid"]
                        ].reroute_dec_tgt(mcc.start_node_ids[0])
                else:
                    # No! Since incoming_node is outside of p, just route it
                    # in the dec graph to point to p.
                    for e in pred[incoming_node]:
                        self.edgeid2obj[
                            pred[incoming_node][e]["uid"]
                        ].reroute_dec_tgt(pattern_id)

            # Look at the nodes / collapsed patterns that have edges FROM mcc
            adj = self.decomposed_graph.adj[mcc.unique_id]
            for outgoing_node in adj:
                # chains shouldn't point to themselves...
                if outgoing_node == mcc.unique_id:
                    raise WeirdError(f"mcc {mcc} has a loop edge?")
                # Is this node that mcc points to also within p?
                if outgoing_node in patt_node_ids_post_merging:
                    # Yes! Route it in the dec graph to come from the last node
                    # of mcc.
                    for e in adj[outgoing_node]:
                        self.edgeid2obj[
                            adj[outgoing_node][e]["uid"]
                        ].reroute_dec_src(mcc.end_node_ids[0])
                else:
                    # No! Route it in the dec graph to just come from p.
                    for e in adj[outgoing_node]:
                        self.edgeid2obj[
                            adj[outgoing_node][e]["uid"]
                        ].reroute_dec_src(pattern_id)
            self.chains.remove(mcc)
            del self.pattid2obj[mcc.unique_id]

        # Remove the children of this pattern (and any edges incident on them,
        # which should be limited -- after the splitting and rerouting steps
        # above -- to edges in child_edges) from the decomposed DiGraph.
        #
        # NOTE that we use patt_node_ids instead of patt_node_ids_post_merging
        # because, although the contents of the merged chain(s) (if any) have
        # already been removed from the decomposed graph, these merged chain(s)
        # themselves have not.
        self.decomposed_graph.remove_nodes_from(patt_node_ids)

        self.pattid2obj[pattern_id] = p
        self.ptype2collection[validation_results.pattern_type].append(p)
        return p, left_split_ids, right_split_ids

    def _hierarchically_identify_patterns(self):
        """Run all of our pattern detection algorithms on the graph repeatedly.

        TODOs: code
        -----------
        6. See if we can move the splitting code in _add_pattern() to another
           helper function (that takes as input the graph and decomposed
           graph?), or something? if feasible.
        """
        logger = logging.getLogger(__name__)
        logger.debug("      Finding bubbles and (cyclic) chains...")
        iteration_ct = 0
        while True:
            iteration_ct += 1
            something_collapsed_in_this_iteration = False
            # The use of set here means that the order in which we go through
            # nodes is technically arbitrary. However, I don't think this makes
            # a big difference, if any...?
            candidate_nodes = set(self.decomposed_graph.nodes)
            while len(candidate_nodes) > 0:
                # NOTE that, in uncommon cases, we could -- while using n as
                # the starting node -- identify a pattern that does not include
                # n (for example, if n is the start of a bubble that contains
                # another bubble within it). In this case, we will still pop n
                # from the set of candidate nodes here; n will remain in the
                # decomposed graph, so we'll still revisit it in the next
                # iteration of the outer while loop. (We could avoid popping
                # and keep n in candidate_nodes just so we can revisit it
                # within this iteration of the outer while loop, but that makes
                # this code uglier for maaaaybe a rare slight performance
                # benefit.)
                n = candidate_nodes.pop()

                # You could switch the order of this tuple up in order to
                # change the "precedence" of pattern detection, if desired.
                # I don't thiiiiink this should make a difference, due to (1)
                # automatic boundary duplication and (2) the guarantee of
                # minimality (each bulge, chain, bubble, and cyclic chain
                # are guaranteed not to contain any undetected smaller patterns
                # within them).
                #
                # However, maybe the order could matter in a way that I'm not
                # thinking of right now -- I mean, I haven't written out a
                # formal proof or anything. Leave a comment at
                # https://github.com/marbl/MetagenomeScope/issues/13 if you
                # have opinions. If you don't have opinions but you're reading
                # this anyway, please react to issue 13 with the :eyes: emoji
                # because I think that would be funny.
                for pass_objs, validator in (
                    (False, validators.is_valid_bulge),
                    (True, validators.is_valid_chain_trimmed_etfes),
                    (True, validators.is_valid_bubble),
                    (False, validators.is_valid_cyclic_chain),
                ):
                    # Does this type of pattern start at this node?
                    # (pass_objs just controls whether or not we need to pass
                    # the nodeid2obj and edgeid2obj variables to the validator;
                    # mainly need as of writing due to the ETFE-trimming stuff
                    # with chains)
                    if pass_objs:
                        validation_results = validator(
                            self.decomposed_graph,
                            n,
                            self.nodeid2obj,
                            self.edgeid2obj,
                        )
                    else:
                        validation_results = validator(
                            self.decomposed_graph, n
                        )

                    if validation_results:
                        # Seems like we found a pattern!

                        # Avoid jank cases like cyclic chains that will contain
                        # only a bubble after chain merging: see
                        # https://github.com/marbl/MetagenomeScope/issues/241
                        if graph_utils.counterparts_in_same_2node_chain(
                            validation_results,
                            self.nodeid2obj,
                            self.pattid2obj,
                        ):
                            continue

                        pobj, left_splits, right_splits = self._add_pattern(
                            validation_results
                        )

                        # Remove child nodes of this pattern from consideration as
                        # future start nodes of other patterns. (Don't worry,
                        # self._add_pattern() already takes care of removing them
                        # from the decomposed graph.)
                        for pn in pobj.nodes:
                            # We use .discard() rather than .remove() since we
                            # already popped n from candidate_nodes (and .remove()
                            # throws an error if we try to remove an element that
                            # isn't present in the set)
                            candidate_nodes.discard(pn.unique_id)

                        # If the creation of pobj involved merging child
                        # chain(s) into it, we should remove these child chains
                        # from consideration as candidate nodes.
                        for pn in pobj.merged_child_chains:
                            candidate_nodes.discard(pn.unique_id)

                        # We don't need to add the new pattern object itself (or the
                        # left split nodes) to candidate_nodes, but we add
                        #
                        # (1) the right split nodes, and
                        # (2) the incoming nodes [located outside of the newly-
                        #     identified pattern] of the left split nodes
                        #
                        # The reason for only adding these nodes: we know that
                        # the left split nodes and the new pattern node can't
                        # be the start of a chain, cyclic chain, bulge, bubble,
                        # frayed rope, or bipartite. (The use of
                        # is_valid_chain_trimmed_etfes() prevents us from
                        # identifying these as the start of "chains.") They
                        # could be located *within* a pattern that starts at
                        # another node, though, which is why we add the
                        # incoming nodes of the left splits.
                        for rs in right_splits:
                            candidate_nodes.add(rs)
                        for ls in left_splits:
                            for incoming_node in self.decomposed_graph.pred[
                                ls
                            ]:
                                # thinking about this later, I'm not sure any
                                # of the patterns we identify will have
                                # outgoing edges to a left split node at this
                                # point. may as well be safe tho
                                if incoming_node not in pobj.get_node_ids():
                                    candidate_nodes.add(incoming_node)

                        something_collapsed_in_this_iteration = True

                        # Don't bother trying to identify the start of any other
                        # patterns at n, since n is no longer present in the
                        # decomposed graph.
                        break

            if not something_collapsed_in_this_iteration:
                # We just went through every top-level node in the decomposed
                # graph and didn't collapse anything -- we can exit the outer
                # while loop.
                break

        logger.debug(
            f"      ...Done in {ui_utils.pluralize(iteration_ct, 'iteration')}."
        )
        logger.debug("      Finding frayed ropes and bipartites...")
        # Now, identify frayed ropes and bipartites ("top-level only" patterns)
        top_level_candidate_nodes = set(self.decomposed_graph.nodes)
        while len(top_level_candidate_nodes) > 0:
            n = top_level_candidate_nodes.pop()
            for validator in (
                validators.is_valid_frayed_rope_tl_only,
                validators.is_valid_bipartite_tl_only,
            ):
                validation_results = validator(
                    self.decomposed_graph, n, self.pattid2obj
                )
                if validation_results:
                    # Mostly the same logic as for when we found a pattern above.
                    pobj, left_splits, right_splits = self._add_pattern(
                        validation_results
                    )
                    for pn in pobj.nodes:
                        top_level_candidate_nodes.discard(pn.unique_id)
                    for rs in right_splits:
                        top_level_candidate_nodes.add(rs)
                    for ls in left_splits:
                        for incoming_node in self.decomposed_graph.pred[ls]:
                            if incoming_node not in pobj.get_node_ids():
                                top_level_candidate_nodes.add(incoming_node)
                    if len(pobj.merged_child_chains) > 0:
                        raise WeirdError(
                            f"Shouldn't have done chain merging on {pobj}?"
                        )
                    break
        logger.debug("      ...Done.")

        logger.debug("      Removing unnecessary split nodes...")
        self._remove_unnecessary_split_nodes()
        logger.debug("      ...Done.")

        if self.sanity_check_post_decomposition:
            logger.debug(
                "      Sanity-checking the graph structure out of paranoia..."
            )
            self._sanity_check_graph()
            # NOTE: not going to delete self.original_graph after this point,
            # just so that some tests can make use of it. I assume that doing
            # this sanity check means that performance isn't the biggest
            # concern anyway
            logger.debug("      ...Done.")

        # No need to go through the nodes and edges in the top level of the
        # graph and record that they don't have a parent pattern -- their
        # parent_id attrs default to None

    def _sanity_check_graph(self):
        """Checks that decomposition didn't break the graph structure.

        (This should only be run if self.sanity_check_post_decomposition is
        True. Otherwise, this will crash, because it assumes that
        self.original_graph has been populated.)
        """

        # Create a mapping of node name -> Node object, and count how many
        # times we see a node basename.
        #
        # We'll create a full version of the node name -> object mapping later,
        # after decomposition, but for now this is a simpler thing that uses
        # exact node names (i.e. if a node with name XYZ is split then XYZ-L
        # and XYZ-R map to separate things, and XYZ doesn't map to anything)
        nodename2obj = {}
        basename2ct = defaultdict(int)
        for nid in self.graph.nodes:
            nobj = self.nodeid2obj[nid]
            # Node names should be unique
            # (even for split nodes, which should show up as XYZ-L and XYZ-R)
            if nobj.name in nodename2obj:
                raise WeirdError(
                    f'Name "{nobj.name}" occurs twice in the graph?'
                )
            nodename2obj[nobj.name] = nobj
            basename2ct[nobj.basename] += 1
            # ... and node *basenames* should occur at most twice (XYZ, XYZ)
            if basename2ct[nobj.basename] > 2:
                raise WeirdError(
                    f'Basename "{nobj.basename}" occurs > 2x in the graph?'
                )

        # Verify that basenames make sense and nodes are split properly
        for bn in basename2ct.keys():
            if basename2ct[bn] == 2:
                # Both XYZ-L and XYZ-R should be present in the graph
                graph_utils.check_node_split_properly(
                    self.graph, bn, nodename2obj, self.edgeid2obj
                )
            else:
                # Just XYZ should be in the graph
                # (if we see e.g. just XYZ-L, then something is very wrong)
                if bn not in nodename2obj:
                    raise WeirdError(f'Basename "{bn}" not in the graph?')

        # Verify that the original graph's nodes agree with the new graph
        for original_node_id in self.original_graph.nodes:
            # NOTE: There is the chance that a node ID (like, ID as in MgSc's
            # internal ID of a node) from the original graph might not be
            # in the graph after decomposition. This can happen if we split
            # a node (creating an extra node with a new ID) and we decided
            # that the original node was unecessary (in which case its
            # counterpart, with a different ID but otherwise identical data,
            # becomes the "canonical" version of this node).
            #
            # ... So let's check the basenames.
            new_node_id = original_node_id
            if original_node_id not in self.nodeid2obj:
                if original_node_id not in self.deletednodeid2counterpartid:
                    raise WeirdError(f'Node ID "{original_node_id}" missing?')
                new_node_id = self.deletednodeid2counterpartid[
                    original_node_id
                ]
            bn = self.nodeid2obj[new_node_id].basename
            if bn not in basename2ct:
                raise WeirdError(f'Node "{bn}" is no longer in the graph?')
            elif basename2ct[bn] == 1:
                # this node is unsplit
                graph_utils.check_surrounding_edge_ids_unchanged(
                    self.original_graph,
                    self.graph,
                    original_node_id,
                    new_node_id,
                )
            else:
                # this node is split
                graph_utils.check_surrounding_edge_ids_of_split(
                    self.original_graph,
                    self.graph,
                    bn,
                    original_node_id,
                    nodename2obj,
                    self.edgeid2obj,
                )

        # Verify that the original graph's edges agree with the new graph
        # I think this may be redundant in light of the checks above so maybe
        # this can be removed if for some reason it becomes a bottleneck
        for orig_src_id, orig_tgt_id, data in self.original_graph.edges(
            data=True
        ):
            eid = data["uid"]
            if eid not in self.edgeid2obj:
                raise WeirdError(
                    f'Edge "{eid}" btwn. IDs "{orig_src_id}" -> '
                    f'"{orig_tgt_id}" is no longer in the graph?'
                )
            graph_utils.check_surrounding_node_basenames_unchanged(
                self.edgeid2obj[eid],
                self.nodeid2obj,
                self.deletednodeid2counterpartid,
                orig_src_id,
                orig_tgt_id,
            )

    def _remove_unnecessary_split_nodes(self):
        """Removes "unnecessary" split nodes from the graph.

        The purpose of creating split nodes is to allow the same node to
        serve as the start and end of two separate patterns, but this will
        not be the fate of all split nodes. After we have finished pattern
        identification, we say that a split node S (with a counterpart node of
        C) is "unnecessary" if, in the hierarchical decomposition, the parent
        of S is an ancestor of C (allowing None to count as a parent/ancestor).

        Here, we identify and remove unnecessary split nodes in order to
        simplify the visualization.
        """
        for node in list(self.nodeid2obj.values()):
            node_id = node.unique_id
            if node.counterpart_node_id is not None:
                counterpart = self.nodeid2obj[node.counterpart_node_id]
                if counterpart.parent_id is None:
                    # If "counterpart" is not located within a pattern, then we
                    # should be trying to deem "counterpart" as unnecessary
                    # (rather than trying to deem "node" as unnecessary). We'll
                    # get to it later.
                    if node.parent_id is None:
                        # This should never happen: at least one of (node,
                        # counterpart) must be located within a pattern. Due to
                        # chain merging stuff, they might actually be siblings
                        # within a pattern (see below), but if splitting has
                        # been done then at least one of them must be a child
                        # of SOME pattern. (If this case happens, bail out with
                        # an error so we can debug it.)
                        raise WeirdError(
                            f"Split node {node} and counterpart {counterpart} "
                            "both have no parent pattern?"
                        )
                    # Okay, since the above horrible WeirdError didn't trigger,
                    # we know that "node" is actually the child of a pattern.
                    # We'll leave "node" around and remove "counterpart" later.
                    continue

                # "node"'s counterpart has a parent, so check is_unnecessary()
                if graph_utils.is_unnecessary(
                    counterpart, node, self.pattid2obj
                ):
                    if node.split == config.SPLIT_LEFT:
                        fe_id = graph_utils.get_only_connecting_edge_uid(
                            self.graph, node_id, counterpart.unique_id
                        )
                        counterpart_dec_id = self.edgeid2obj[fe_id].dec_tgt_id
                        # remove the fake edge
                        self.graph.remove_edge(
                            node_id, counterpart.unique_id, 0
                        )

                        # In the uncollapsed graph, route incoming edges to now
                        # have a target of the original node (in the graph).
                        # Also update Edges' dec_tgt_id info, which is useful
                        # to have around for layout purposes later.
                        for in_edge in list(
                            self.graph.in_edges(node_id, keys=True, data=True)
                        ):
                            e_uid = in_edge[3]["uid"]
                            edge = self.edgeid2obj[e_uid]
                            inn = self.get_nodepatt_obj(in_edge[0])
                            edge.reroute_tgt(counterpart.unique_id)
                            edge.reroute_dec_tgt(
                                graph_utils.one_below_lca_id(
                                    counterpart, inn, self.pattid2obj
                                )
                            )
                            self.graph.add_edge(
                                in_edge[0],
                                counterpart.unique_id,
                                uid=e_uid,
                            )
                            self.graph.remove_edge(
                                in_edge[0], node_id, in_edge[2]
                            )

                    elif node.split == config.SPLIT_RIGHT:
                        fe_id = graph_utils.get_only_connecting_edge_uid(
                            self.graph, counterpart.unique_id, node_id
                        )
                        counterpart_dec_id = self.edgeid2obj[fe_id].dec_src_id
                        self.graph.remove_edge(
                            counterpart.unique_id, node_id, 0
                        )

                        for out_edge in list(
                            self.graph.out_edges(node_id, keys=True, data=True)
                        ):
                            e_uid = out_edge[3]["uid"]
                            edge = self.edgeid2obj[e_uid]
                            outn = self.get_nodepatt_obj(out_edge[1])
                            edge.reroute_src(counterpart.unique_id)
                            edge.reroute_dec_src(
                                graph_utils.one_below_lca_id(
                                    counterpart, outn, self.pattid2obj
                                )
                            )
                            self.graph.add_edge(
                                counterpart.unique_id,
                                out_edge[1],
                                uid=e_uid,
                            )
                            self.graph.remove_edge(
                                node_id, out_edge[1], out_edge[2]
                            )
                    else:
                        raise WeirdError(
                            f"{node} has a split attribute of {node.split}?"
                        )
                    self.graph.remove_node(node_id)
                    if node.parent_id is not None:
                        # remove this node, and the associated fake edge, from
                        # the children of this parent pattern (pp).
                        pp = self.pattid2obj[node.parent_id]
                        # This removal may require that we re-assign the start
                        # and/or end node of this parent pattern.
                        # Keeping this info up to date for each pattern is
                        # somewhat important, for things later on like creating
                        # dot plots of bubbles or identifying "back edges."
                        #
                        # Since we are removing "node", we know that "node" is
                        # a sibling of an ancestor of its counterpart. Thus,
                        # we can safely replace "node" as a start / end node
                        # with that ancestor node, which is counterpart_dec_id,
                        # since it should share a parent node with "node". Phew
                        if node_id in pp.start_node_ids:
                            pp.start_node_ids.remove(node_id)
                            pp.start_node_ids.append(counterpart_dec_id)
                        if node_id in pp.end_node_ids:
                            pp.end_node_ids.remove(node_id)
                            pp.end_node_ids.append(counterpart_dec_id)
                        pp.nodes.remove(node)
                        pp.edges.remove(self.edgeid2obj[fe_id])
                    counterpart.unsplit()
                    if self.sanity_check_post_decomposition:
                        # Recording this info is only necessary if we are going
                        # to be doing the slow sanity-checking -- otherwise we
                        # can skip it.
                        self.deletednodeid2counterpartid[node_id] = (
                            counterpart.unique_id
                        )
                    del self.nodeid2obj[node_id]
                    del self.edgeid2obj[fe_id]

    def get_ccs(self, nr_type=ui_config.CHART_DOUBLE):
        if nr_type == ui_config.CHART_SINGLE:
            if self.nr_cc_nums is not None:
                return [self.get_cc_by_num(i) for i in self.nr_cc_nums]
            else:
                raise WeirdError("Can't get 'single' ccs for this graph")
        else:
            return self.components

    def get_cc_ele_cts(self, ele_type, nr_type=ui_config.CHART_DOUBLE):
        """Returns a list of full node / real edge counts in each component.

        This is used to create the histogram of components in the info dialog.

        Parameters
        ----------
        ele_type: str
            One of {ui_config.CHART_NODES, ui_config.CHART_EDGES}.

        nr_type: str
            ui_config.CHART_DOUBLE is the old way of doing this: get the full
            counts from all components, ignoring whether or not a
            component counts as "redundant" or has been decoupled.

            ui_config.CHART_SINGLE is the new way of doing this: only get
            counts from nonredundant components, and if a component has been
            decoupled then just use its info from the decoupling. For nodes,
            this means that we'll just use the number of shown full nodes in
            the decoupled version of this component; for edges, this means
            we'll use the number of real shown edges + invalidated edges.

        Returns
        -------
        list of int
            List of node or edge counts (one entry per component).
        """
        graph_utils.validate_multiple_ccs(self)
        graph_utils.validate_nr_type(self, nr_type)

        nodes = ele_type == ui_config.CHART_NODES
        ccs = self.get_ccs(nr_type)

        cts = []
        for cc in ccs:
            if nr_type == ui_config.CHART_SINGLE and cc.decoupling_done:
                if nodes:
                    x = cc.dc_shown_num_full_nodes
                else:
                    x = cc.dc_drawn_num_real_edges
            else:
                if nodes:
                    x = cc.num_full_nodes
                else:
                    x = cc.num_real_edges
            cts.append(x)
        return cts

    def get_nodepatt_obj(self, node_id):
        """Returns the Node or Pattern object for a node ID.

        In the decomposed graph, we may see a node coming from somewhere,
        but not know if it is a node or a pattern. This method takes care of
        figuring that out.
        """
        if self.is_pattern(node_id):
            return self.pattid2obj[node_id]
        else:
            # if this isn't in self.nodeid2obj then it'll fail, which is fine
            return self.nodeid2obj[node_id]

    def is_pattern(self, node_id):
        """Returns True if a node ID is for a pattern, False otherwise.

        The node ID should be a nonnegative integer. If it seems invalid,
        this'll throw an error -- mostly to prevent me from messing things
        up and this silently returning False or whatever. Programming is hard!
        """
        if node_id >= self.num_objs or node_id < 0:
            raise WeirdError(f"Node ID {node_id} seems out of range.")
        return node_id in self.pattid2obj

    def _record_connected_components(self):
        """Stores information about weakly connected components in the graph.

        This initializes self.components, a list of Components that is sorted
        by various criteria (see graph_utils.get_sorted_subgraphs()).
        """
        components = []
        for cc in nx.weakly_connected_components(self.graph):
            nodes = []
            edges = []
            patt_ids_to_check = set()
            for nid in cc:
                n = self.nodeid2obj[nid]
                nodes.append(n)
                if n.parent_id is not None:
                    patt_ids_to_check.add(n.parent_id)
                for src_id, tgt_id, data in self.graph.out_edges(
                    nid, data=True
                ):
                    edges.append(self.edgeid2obj[data["uid"]])

            # Determine all ancestor patterns by moving upwards
            patt_ids = set()
            while len(patt_ids_to_check) > 0:
                pid = patt_ids_to_check.pop()
                p = self.pattid2obj[pid]
                if p.parent_id is not None:
                    patt_ids_to_check.add(p.parent_id)
                patt_ids.add(pid)
            patts = [self.pattid2obj[pid] for pid in patt_ids]

            components.append(
                Component(
                    self._get_unique_id(),
                    nodes,
                    edges,
                    patts,
                    node_centric=self.node_centric,
                    length_field=self.length_field,
                    record_node_names=not self.is_flye_dot,
                    count_positive_names=self.orientation_in_name,
                )
            )

        self.components = graph_utils.get_sorted_subgraphs(components)
        # Label each component with a "cc_num" indicating how relatively large
        # it is. Useful for searching later on.
        for i, cc in enumerate(self.components, 1):
            cc.set_cc_num(i)

    def get_cc_by_num(self, cc_num):
        """Returns the Component object corresponding to a component size rank.

        These size ranks (aka "component numbers") are just 1-indexed indices
        into self.components, so the lookup is very straightforward. I just
        wanted to abstract this here just in case we end up changing things
        later on.

        Notes
        -----
        If you call this before self._record_connected_components() has been
        called during initialization, then self.components won't exist and this
        will crash. so, don't do that lol
        """
        # self.components is an ordinary 0-indexed python list, but
        # the component numbers are 1-indexed
        return self.components[cc_num - 1]

    def _record_redundant_components(self):
        """Identifies pairs of redundant weakly connected components.

        Notes
        -----
        We define components C1 and C2 as redundant if they are completely
        reverse-complementary. That is:

          - C1 and C2 have the same number of nodes

          - C1 and C2 have the same number of edges

          - For every node X in C1, there exists a node -X in C2
            - This is NOT checked if self.is_flye_dot. See
              https://github.com/marbl/MetagenomeScope/issues/401.

          - For every edge E in C1, there exists an edge -E in C2

        Note that this does not check data fields. So, for example, if node
        X and node -X have different lengths, coverages, etc. for some reason
        (they really shouldn't???) then this will ignore that and still allow
        them to be in redundant components from each other.
        """
        self.nr_cc_nums = set()
        for cc in self.components:

            if cc.cc_num in self.nr_cc_nums:
                # We may have already ran into this cc and discovered that it
                # was not redundant, in which case we can move on
                continue

            # Phase 1: figure out a candidate twin component by looking at
            # either nodes (given node X, where is -X?) or edges (given edge E,
            # where is -E?)
            if self.is_flye_dot:
                # We can't rely on node orientations, so just look at edge IDs
                # NOTE: When we implement searching by edge ID, we should
                # probably move the creation of this up to __init__()
                userspecifiededgeid2obj = {}
                for e in self.edgeid2obj.values():
                    if not e.is_fake:
                        userspecifiededgeid2obj[e.get_userspecified_id()] = e
                cc2_num = graph_utils.get_candidate_twin_cc_num_from_edges(
                    cc, userspecifiededgeid2obj
                )
            else:
                # Look at the nodes!
                cc2_num = graph_utils.get_candidate_twin_cc_num_from_nodes(
                    cc, self.nodename2objs
                )

            # Phase 2: check to see if this candidate twin is really a twin
            # of this component.
            if cc2_num is not None:
                cc2 = self.get_cc_by_num(cc2_num)
                if graph_utils.components_are_twins(
                    cc,
                    cc2,
                    define_edges_by_nodenames=not self.is_flye_dot,
                ):
                    # These components really are twins! Choose one of them
                    # to be drawn as the "nonredundant" / "canonical" version;
                    # figure it out based on the # of positive node/edge names.
                    nnct = cc.num_positive_names
                    nnct2 = cc2.num_positive_names
                    if nnct > nnct2:
                        self.nr_cc_nums.add(cc.cc_num)
                    elif nnct == nnct2:
                        # If these twins have the same exact number of positive
                        # names, then arbitrarily decide that the smaller size
                        # rank is the canonical component. This is a nice
                        # property to have
                        # (https://github.com/marbl/MetagenomeScope/issues/451)
                        self.nr_cc_nums.add(min(cc.cc_num, cc2_num))
                    else:
                        self.nr_cc_nums.add(cc2_num)
                    self.ccnum2twinccnum[cc.cc_num] = cc2_num
                    self.ccnum2twinccnum[cc2_num] = cc.cc_num
                    continue

            # If we're still here, then these components weren't twins.
            self.nr_cc_nums.add(cc.cc_num)
            self.ccnum2twinccnum[cc.cc_num] = None
            if cc2_num is not None:
                self.nr_cc_nums.add(cc2_num)
                self.ccnum2twinccnum[cc2_num] = None

    def _decouple_components(self):
        """Figures out how to split up strand-tangled components.

        This way, we only need to draw each node and edge once in these
        components -- no need to draw both the + and - versions of each node
        and edge.

        This assumes that we've already called _record_redundant_components(),
        and that self.orientation_in_name is True and self.is_flye_dot is
        False.

        Notes
        -----
        - Here, we consider all components that do not have a twin as possible
          strand-tangled components. In theory, a component could have no twin
          but still NOT be strand-tangled (if for some reason you like, already
          removed twin components from an "explicit" graph file like FASTG/DOT)
          ... but the odds of that happening in real graphs seem low, and even
          if we try to decouple such a component we just wouldn't do anything.

        - It should be POSSIBLE to generalize this to Flye DOT files by
          removing the reliance on node orientations (or, like, inferring
          node names or something) but I really don't think that is worth it rn
        """
        self.st_cc_nums = set()
        for cc in self.components:
            # Only consider components that do not have a twin (and that have
            # multiple nodes)
            if self.ccnum2twinccnum[cc.cc_num] is None and len(cc.nodes) > 1:
                dc_results = cc.decouple(self.graph, self.nodename2objs)
                if dc_results:
                    self.st_cc_nums.add(cc.cc_num)

    def get_nr_cc_nums(self):
        """Returns the size ranks of all nonredundant components."""
        if self.nr_cc_nums is not None:
            return self.nr_cc_nums
        else:
            # kind of an awkward error message but nobody's going to read
            # it so who cares. well, expect for you, you're reading it, hi <3
            raise WeirdError(
                "Nonredundant component information not set. Either you "
                "called this too early OR this graph does not have "
                "reverse-complementary versions of things."
            )

    def get_st_cc_nums(self):
        """Returns the size ranks of all strand-tangled components."""
        if self.st_cc_nums is not None:
            return self.st_cc_nums
        else:
            raise WeirdError("Strand-tangled component information not set.")

    def __repr__(self):
        return (
            f"AssemblyGraph: {len(self.nodeid2obj):,} Node(s), "
            f"{len(self.edgeid2obj):,} Edge(s), "
            f"{len(self.pattid2obj):,} Pattern(s), "
            f"{len(self.components):,} Component(s)"
        )

    def to_tsv(self, output_fp=None):
        """Writes out a TSV file describing connected component statistics.

        Parameters
        ----------
        output_fp: str or None
            Filepath to which we'll write out this TSV file.
            If this is None, just return the content of the TSV file.
        """
        output_stats = (
            "Component\tNodes\tEdges\t"
            "Bubbles\tChains\tCyclicChains\tFrayedRopes\tBipartites\n"
        )
        for cc in self.components:
            output_stats += (
                f"{cc.cc_num}\t{cc.num_full_nodes}\t{cc.num_real_edges}\t"
                f"{cc.pattern_stats.num_bubbles}\t"
                f"{cc.pattern_stats.num_chains}\t"
                f"{cc.pattern_stats.num_cyclicchains}\t"
                f"{cc.pattern_stats.num_frayedropes}\t"
                f"{cc.pattern_stats.num_bipartites}\n"
            )
        if output_fp is None:
            return output_stats
        else:
            with open(output_fp, "w") as fh:
                fh.write(output_stats)

    def find_nodes(self, names_to_search):
        """Generates information about Nodes matching a collection of names.

        Parameters
        ----------
        names_to_search: set of str
            Node names to search through self.nodename2objs for.

        Yields
        ------
        (bool, Node or str)
            If a node name was in self.nodename2objs, then we will yield a
            (True, Node) for each of the Node objects to which this name maps.
            (A node can map to multiple names if it is split.)

            If a node name was NOT in self.nodename2objs, then we will yield
            (False, str), where the str is the missing node name. This way,
            the caller can raise an error if desired.
        """
        for name in names_to_search:
            if name in self.nodename2objs:
                for obj in self.nodename2objs[name]:
                    yield (True, obj)
            else:
                yield (False, name)

    def _search(self, node_name_text, get_cc_map=False, get_ids=False):
        """Searches through the graph and accumulates info about certain nodes.

        Parameters
        ----------
        node_name_text: str
            User-specified comma-separated list of node names (or, like, just a
            single node name I guess) for which we will search the graph. See
            ui_utils.get_node_names(), which handles parsing this stuff.

        get_cc_map: bool
            If True, include the key "cc_map" in the output dict. This will
            point to a dict that maps node name -> component size rank.

        get_ids: bool
            If True, include the key "ids" in the output dict. This will point
            to a list of node IDs.

        Returns
        -------
        dict of str -> dict | list
            Includes some combination of the outputs specified above, for the
            node(s) that were searched for.

            IDK, is this too confusing? Should I just make a SearchResults
            class or something to store this stuff? Probably not worth it.
            Let me know if you're reading this and you have an opinion.

        Raises
        ------
        WeirdError
            If none of the get_* parameters were set to True (because then
            why are you calling this?)

        UIError
            If any of the node names described in node_name_text are not
            present in the graph at all.

        Notes
        -----
        - This will "expand" split nodes' basenames -- searching for a split
          node X will result in two entries (for X-L and X-R) in the cc map and
          ID lists.
        """
        if not get_cc_map and not get_ids:
            raise WeirdError("just running a search for the love of the game?")

        nodename2ccnum = {}
        ids = set()
        node_names_to_search = ui_utils.get_node_names(node_name_text)

        unfound_node_names = set()
        for found, n in self.find_nodes(node_names_to_search):
            if found:
                if get_ids:
                    ids.add(n.unique_id)
                if get_cc_map:
                    nodename2ccnum[n.name] = n.cc_num
            else:
                # Okay, this node just straight up isn't in the graph.
                # This means that "n" is actually a str, not a Node
                unfound_node_names.add(n)
        ui_utils.fail_if_unfound_nodes(unfound_node_names)

        out = {}
        if nodename2ccnum:
            out["cc_map"] = nodename2ccnum
        if get_ids:
            out["ids"] = list(ids)
        return out

    def get_nodename2ccnum(self, node_name_text):
        """Returns a mapping of node names -> cc nums, given user-input text.

        Parameters
        ----------
        node_name_text: str
            Text input by the user. This should be a comma-separated list of
            node names. (But it can just be user-specified junk -- we do some
            validation to make sure it seems sane.)

        Returns
        -------
        dict
            Maps node names (strings) to their corresponding component numbers
            (ints). Note that split nodes' basenames will be "expanded" -- e.g.
            searching for a split node "40" will result in both "40-L" and
            "40-R" having entries in this. (But searching for just "40-L" will
            only give it an entry.)

        Raises
        ------
        UIError
            If the input text is malformed in some way (see
            ui_utils.get_node_names()).

            If the input text contains at least one name that does not
            correspond to a node in the graph (see
            ui_utils.fail_if_unfound_nodes()).

        Notes
        -----
        - In the future, we may want to start putting the node names included
          in these error messages in monospace (this will require fussing with
          how we create the error message toasts). One concern is that
          Bootstrap (?)'s formatting is collapsing spaces... but also, node
          names really shouldn't have spaces anyway, so probably nbd.
        """
        return self._search(node_name_text, get_cc_map=True)["cc_map"]

    def get_node_ids(self, node_name_text):
        """Returns a list of node IDs, given user-input text.

        Parameters
        ----------
        node_name_text: str
            Text input by the user. Should be a comma-separated list of node
            names.

        Returns
        -------
        ids: list
            List of corresponding node IDs. Note that if you specify the
            basename of a split node then both its split nodes' IDs will be
            included. (However, referring directly to a single split node,
            e.g. "40-L", will only result in its ID being included.)

        Raises
        ------
        UIError
            For the same reasons as get_nodename2ccnum().
        """
        return self._search(node_name_text, get_ids=True)["ids"]

    def get_only_node(self, name):
        """Returns the only node in the graph with a given name.

        This can be useful for testing, if we know that only one node with a
        name should exist in the graph. This will fail if you look up the
        basename of a split node (i.e. "7" will map to both "7-L" and "7-R").
        """
        if name in self.nodename2objs:
            objs = self.nodename2objs[name]
            if len(objs) == 1:
                return objs[0]
            else:
                raise WeirdError(f"{name} maps to multiple nodes")
        raise WeirdError(f"{name} maps to no nodes")

    def get_node_ids_and_cc_map(self, node_name_text):
        s = self._search(node_name_text, get_ids=True, get_cc_map=True)
        return s["ids"], s["cc_map"]

    def get_node_names_from_ids(self, node_ids):
        # include both A-L and A-R, if both IDs are in the input
        names = []
        for i in node_ids:
            names.append(self.nodeid2obj[i].name)
        return names

    def get_rc_nodes(self, node_id):
        """Generates Node(s) with reverse-complementary basenames.

        Parameters
        ----------
        node_id: int
            The unique ID of a Node in the graph.

        Yields
        ------
        Node
            Each yielded Node object will have a basename that is reverse-
            complementary to (the basename of the node with ID node_id).
        """
        rcname = name_utils.negate(self.nodeid2obj[node_id].basename)
        for found, rn in self.find_nodes({rcname}):
            if found:
                yield rn

    def get_avail_paths(self, curr_drawn_ids):
        """Returns a list of names of "available" paths."""
        id_field = (
            config.CDI_DRAWN_NODE_IDS
            if self.node_centric
            else config.CDI_DRAWN_EDGE_IDS
        )
        if id_field not in curr_drawn_ids:
            raise WeirdError(f"{id_field} not in {curr_drawn_ids}?")

        avail_paths = []
        touched_paths = set()
        drawn_names = set()
        for i in curr_drawn_ids[id_field]:
            if self.node_centric:
                name = self.nodeid2obj[i].basename
            else:
                name = self.edgeid2obj[i].get_userspecified_id()
            touched_paths |= self.objname2pathnames[name]
            drawn_names.add(name)

        for p in touched_paths:
            # remember that self.pathname2objnames[p] does not contain Gaps,
            # so no need to worry about those here
            if set(self.pathname2objnames[p]).issubset(drawn_names):
                avail_paths.append(p)

        return avail_paths

    def _get_neighborhood(self, node_ids, dist):
        """Returns the induced subgraph within a given distance of some nodes.

        Parameters
        ----------
        node_ids: collection of int
            IDs of nodes around which to search.

        dist: int
            We will induce the subgraph of all nodes within this many "hops"
            of any of the node_ids. So, if dist == 0, then we will just induce
            the subgraph of node_ids; if dist == 1, then we will also include
            all of their direct neighbors; and so on. Note that we ignore edge
            directionality, and treat the graph as if it were undirected.

        Returns
        -------
        nx.MultiDiGraph
            The induced subgraph, computed as described above.
        """
        # There may be more efficient ways to do this (avoiding creating an
        # an undirected view of the graph, and instead just operating directly
        # on the digraph) but this should be fine
        u = self.graph.to_undirected(as_view=True)

        # Select all nodes within distance "dist" of "node_ids"
        # NOTE: this will count split nodes towards this distance. may want to
        # change this. (https://github.com/marbl/MetagenomeScope/issues/296)
        subgraph_node_ids = set()
        for layer, ids in enumerate(nx.bfs_layers(u, node_ids)):
            if layer > dist:
                break
            subgraph_node_ids.update(ids)

        return nx.induced_subgraph(self.graph, subgraph_node_ids)

    def get_neighborhood_ccs(self, node_ids, dist, scope_settings):
        """Returns Subgraph objects representing a neighborhood's components.

        Parameters
        ----------
        node_ids: collection of int
            IDs of nodes around which to search.

        dist: int
            BFS distance; see _get_neighborhood() docs.

        scope_settings: list of str
            Settings controlling what to draw (e.g. to show patterns or not).

        Returns
        -------
        list of Subgraph
            Each entry is a MetagenomeScope Subgraph object representing a
            weakly-connected component in the graph from _get_neighborhood().
        """
        # Get the induced subgraph. Because node_ids can describe multiple
        # nodes, this subgraph is not necessarily connected.
        subgraph = self._get_neighborhood(node_ids, dist)

        incl_patterns = ui_utils.show_patterns(scope_settings)

        sgs = []
        for wcc_node_ids in nx.weakly_connected_components(subgraph):
            # calling induced_subgraph() AGAIN is kind of inefficient but I
            # really don't think this will be a bottleneck
            wcc_subgraph = nx.induced_subgraph(subgraph, wcc_node_ids)

            # get edges
            wcc_edge_ids = set()
            for _, _, uid in wcc_subgraph.edges(data="uid"):
                wcc_edge_ids.add(uid)

            # get patterns, maybe
            if incl_patterns:
                wcc_patt_ids = graph_utils.get_avail_pattern_ids(
                    self.pattid2obj.values(),
                    wcc_node_ids,
                    wcc_edge_ids,
                )
            else:
                wcc_patt_ids = set()

            # Create a Subgraph object
            #
            # NOTE: in theory, if a user draws around nodes multiple times then
            # we will just keep creating new IDs here. However, since diff
            # versions versions of mgsc on diff workers may not share memory,
            # we may reuse IDs here. I think this is fine, but if we really
            # want to keep things 100% stateless we can just use a constant id
            # here, or create a uuid, etc
            sid = self._get_unique_id()
            sgs.append(
                Subgraph(
                    sid,
                    f"Subgraph{sid}",
                    [self.nodeid2obj[i] for i in wcc_node_ids],
                    [self.edgeid2obj[i] for i in wcc_edge_ids],
                    [self.pattid2obj[i] for i in wcc_patt_ids],
                    node_centric=self.node_centric,
                    length_field=self.length_field,
                    record_node_names=not self.is_flye_dot,
                    count_positive_names=self.orientation_in_name,
                )
            )
        return sgs

    def to_cyjs(self, done_flushing):
        """Converts the graph's elements to a Cytoscape.js-compatible format.

        Note that, if the "just nonredundant components" setting is checked,
        then that should already be reflected in done_flushing. (That is, if
        the draw type was DRAW_CCS, then done_flushing["cc_nums"] should
        already have been filtered; and if the draw type was DRAW_ALL, then
        it should have been changed to DRAW_NR.)

        Parameters
        ----------
        done_flushing: dict
            Describes the draw request. The output of flush() in main.py.
            See that function for details.

        Returns
        -------
        dr: DrawResults
            Describes the stuff to be drawn. Call .pack() on this to retrieve
            the Cytoscape.js JSON for the elements.

        References
        ----------
        https://dash.plotly.com/cytoscape/elements
        https://js.cytoscape.org/#notation/elements-json
        """
        draw_type = done_flushing["draw_type"]
        scope_settings = done_flushing["scope_settings"]
        modifier_settings = done_flushing["modifier_settings"]
        layout_alg = done_flushing["layout_alg"]
        layout_params = done_flushing["layout_params"]

        doing_layout = layout_alg in ui_config.LAYOUT2GVPROG
        if doing_layout:
            log_utils.log_layout_start(done_flushing, self)

        if draw_type == config.DRAW_ALL:
            # draw all component(s)
            sgs = self.components

        elif draw_type == config.DRAW_NR:
            # draw all component(s), but only the nonredundant ones (so for
            # each pair of perfectly reverse-complementary components,
            # we'll just draw one of these)
            sgs = [self.get_cc_by_num(n) for n in self.get_nr_cc_nums()]

        elif draw_type == config.DRAW_CCS:
            # draw certain component(s)
            sgs = [self.get_cc_by_num(n) for n in done_flushing["cc_nums"]]

        elif draw_type == config.DRAW_AROUND:
            # draw around certain node(s)
            #
            # NOTE: For now, we do not perform decoupling on these subgraphs.
            # See https://github.com/marbl/MetagenomeScope/issues/459.
            sgs = self.get_neighborhood_ccs(
                done_flushing["around_node_ids"],
                done_flushing["around_dist"],
                scope_settings,
            )

        else:
            # believe it or not, straight to jail
            raise WeirdError(f"Unrecognized draw type: {draw_type}")

        # Actually call .to_cyjs() on each Subgraph, and combine the results
        # into a single DrawResults object
        dr = draw_and_merge(
            sgs,
            scope_settings,
            modifier_settings,
            layout_alg,
            layout_params,
        )

        if doing_layout:
            logging.debug("  ...Done with layout!")

        return dr

    def to_treemap(
        self,
        nr_type=ui_config.CHART_DOUBLE,
        min_large_cc_ct=ui_config.MIN_LARGE_CC_COUNT,
    ):
        """Creates data describing the graph's components for use in a treemap.

        Parameters
        ----------
        nr_type: str
            ui_config.CHART_DOUBLE is the old way of doing this: get the full
            node counts from all components, ignoring nonredundant components
            and decoupling.

            ui_config.CHART_SINGLE is the new way of doing this: only get
            counts from nonredundant components, and if a component has been
            decoupled then just use its number of shown full nodes in the
            decoupling. (Of course, not all graphs will support this - hence
            why this function defaults to DOUBLE.)

        min_large_cc_ct: int
            We will aggregate components with the same number of nodes together
            only if the graph contains at least this many components.
            (Or, stated another way: if the graph is small, then aggregation is
            unnecessary, so just show the full treemap to the user.)

        Returns
        -------
        names, parents, sizes, aggs: lists of (str, str, int, bool)
            The first three lists describe the names, parent names, and sizes
            (in terms of node count) of each rectangle in the treemap.

            The fourth list, aggs, describes whether or not each rectangle
            represents an aggregate of multiple components. It's useful if you
            want to apply special styles to these aggregate rectangles.

            The orders of all these lists are consistent: names[i], parents[i],
            sizes[i], and aggs[i] all describe the same i-th rectangle in the
            treemap.

            Note that the first entry of each list represents "Components", a
            rectangle describing all components in the graph. It will have no
            parent, a size equal to the total number of nodes in the graph, and
            is not considered to be an aggregate.
        """
        graph_utils.validate_multiple_ccs(self)
        graph_utils.validate_nr_type(self, nr_type)

        cc_names = ["Components"]
        cc_parents = [""]
        cc_sizes = []
        cc_aggs = [False]

        ccs = self.get_ccs(nr_type)

        node_ct2cc_nums = defaultdict(list)
        for cc in ccs:
            if nr_type == ui_config.CHART_SINGLE and cc.decoupling_done:
                nct = cc.dc_shown_num_full_nodes
            else:
                nct = cc.num_full_nodes
            node_ct2cc_nums[nct].append(cc.cc_num)

        # If the graph contains a relatively small number of components,
        # don't bother aggregating same-size components' rectangles together
        aggregate = len(ccs) >= min_large_cc_ct

        # Go in descending order of node counts: so, consider the biggest
        # component first, then the second biggest, etc.
        for node_ct in sorted(node_ct2cc_nums.keys(), reverse=True):
            cc_nums = node_ct2cc_nums[node_ct]
            names, sizes = graph_utils.get_treemap_rectangles(
                cc_nums, node_ct, aggregate=aggregate
            )
            cc_names.extend(names)
            cc_sizes.extend(sizes)
            cc_parents.extend(["Components"] * len(names))
            if len(cc_nums) > 1:
                if len(names) == 1:
                    cc_aggs.append(True)
                else:
                    cc_aggs.extend([False] * len(names))
            else:
                cc_aggs.append(False)

        cc_sizes.insert(0, sum(cc_sizes))
        return cc_names, cc_parents, cc_sizes, cc_aggs

    def get_cov_if_given(self, obj):
        if self.cov_field in obj.data:
            cov = obj.data[self.cov_field]
            if cov is not None:
                return (True, cov)
        return (False, None)

    def get_covlen(self, obj):
        has_cov, ocov = self.get_cov_if_given(obj)
        if has_cov:
            olen = obj.data[self.length_field]
            if olen is None:
                # should never happen, since we already should have
                # verified that all nodes or all edges have lengths
                raise WeirdError(f"{obj} has no {self.length_field}")
            if self.node_centric:
                key = obj.basename
            else:
                key = obj.get_userspecified_id()
            return (key, ocov, olen)
        return None

    def get_covs(self, nr_type):
        """Returns coverage values for a histogram, and some other info.

        Parameters
        ----------
        nr_type: str
            One of {ui_config.CHART_DOUBLE, ui_config.CHART_SINGLE}.

        Returns
        -------
        covs, missing_cov_ct, possible_cov_ct: list of float, int, int
            covs is the main thing -- it is a list of coverage values to be
            plotted in a histogram.

            missing_cov_ct indicates the number of coverage values that were
            not present in the graph, causing some nodes or edges to be
            unrepresented in the histogram.

            possible_cov_ct indicates the total number of possible coverage
            values in the graph. This should be equal to
            len(covs) + missing_cov_ct.

        Notes
        -----
        In theory, we could run into the situation where a graph HAS coverages
        (hence why we would be showing the coverage histogram in the first
        place) but where, after filtering to NR components and decoupling the
        graph (due to a CHART_SINGLE nr_type), none of these coverages are
        included in the corresponding part of the graph.

        This hypothetical situation would result in covs being [], and
        missing_cov_ct == possible_cov_ct.

        So, first off, this is fine -- passing a [] to Plotly for the histogram
        seems to work as expected (it just shows an empty plot, so -- in
        conjunction with the message about missing coverage data -- the user
        can figure it out).

        Beyond that! I think this situation might be impossible given the
        current inputs we accept, because the only types of graphs that can
        be asymmetric like this are FASTG and DOT -- and we require that all
        nodes or edges (respectively) in those types of graphs have coverages
        given. So, whatever.
        """
        graph_utils.validate_nr_type(self, nr_type)
        if nr_type == ui_config.CHART_SINGLE:
            covs = []
            missing_cov_ct = 0
            possible_cov_ct = 0
            for cc in self.get_ccs(nr_type):
                if self.cov_source == "node":
                    objfunc = cc.gen_unique_nodes
                else:
                    objfunc = cc.gen_real_edges
                for obj in objfunc(nr_type):
                    possible_cov_ct += 1
                    has_cov, cov = self.get_cov_if_given(obj)
                    if has_cov:
                        covs.append(cov)
                    else:
                        missing_cov_ct += 1
            if len(covs) == 0:
                logger = logging.getLogger(__name__)
                logger.warning(
                    "No coverage data available to plot. This suggests that "
                    "your graph is asymmetric in a weird way we didn't expect?"
                )
            return covs, missing_cov_ct, possible_cov_ct
        else:
            return self.covs, self.missing_cov_ct, self.possible_cov_ct

    def get_lengths(self, nr_type):
        graph_utils.validate_nr_type(self, nr_type)
        if nr_type == ui_config.CHART_SINGLE:
            lengths = []
            for cc in self.get_ccs(nr_type):
                if self.node_centric:
                    objfunc = cc.gen_unique_nodes
                else:
                    objfunc = cc.gen_real_edges
                for obj in objfunc(nr_type):
                    lengths.append(obj.data[self.length_field])
            return lengths
        else:
            return self.lengths

    def to_covlen_ele_scatter(self, nr_type):
        graph_utils.validate_nr_type(self, nr_type)
        lens = []
        covs = []
        names = []
        if nr_type == ui_config.CHART_SINGLE:
            missing_cov_ct = 0
            possible_covlen_ct = 0
            for cc in self.get_ccs(nr_type):
                if self.node_centric:
                    objfunc = cc.gen_unique_nodes
                else:
                    objfunc = cc.gen_real_edges
                for obj in objfunc(nr_type):
                    possible_covlen_ct += 1
                    covlen = self.get_covlen(obj)
                    if covlen is None:
                        missing_cov_ct += 1
                    else:
                        lens.append(covlen[2])
                        covs.append(covlen[1])
                        names.append(covlen[0])
        else:
            for objname, (ocov, olen) in self.name2covlen.items():
                lens.append(olen)
                covs.append(ocov)
                names.append(objname)
            missing_cov_ct = self.missing_cov_ct
            possible_covlen_ct = self.possible_covlen_ct

        missing_info = chart_utils.get_plot_missing_data_msg(
            missing_cov_ct,
            possible_covlen_ct,
            self.cov_source,
            "not having coverage data",
        )
        return names, covs, lens, missing_info

    def to_covlen_cc_scatter(self, nr_type, fancy_labels):
        """Returns info for a scatterplot of component coverage x length.

        Parameters
        ----------
        nr_type: str
            One of {ui_config.CHART_DOUBLE, ui_config.CHART_SINGLE}.

        fancy_labels: str
            One of {ui_config.FANCY_LABELS_YES, ui_config.FANCY_LABELS_NO}.
        """
        graph_utils.validate_multiple_ccs(self)
        graph_utils.validate_nr_type(self, nr_type)

        cc_names = []
        cc_lens = []
        cc_covs = []
        cc_scaled_sizes = []
        missing_cc_ct = 0
        for cc in self.get_ccs(nr_type):
            cc_total_len = 0
            cc_agg_cov = 0
            covs_given_in_cc = False
            # this counts the number of coverages we've seen for a cc
            # (i.e. the number of nodes or edges with a defined coverage
            # that we use for this plot). Used to scale components in
            # the scatterplot by size
            cc_cov_ct = 0
            if self.has_covlens:
                cc_total_weighted_cov = 0

                # We'll be computing *weighted* coverages (for nodes or for
                # edges). Note that Component objects should already have
                # .total_length attributes, but we care about this on a per-
                # node / per-edge basis so we have to go through stuff again.
                # (I mean we could compute this in Subgraph initialization ig
                # but i don't wanna do that ._.)
                if self.node_centric:
                    # NODES have lengths and covs.
                    for n in cc.gen_unique_nodes(nr_type):
                        if n.basename in self.name2covlen:
                            # TODO can merge this code with edge case below
                            ncov, nlen = self.name2covlen[n.basename]
                            cc_total_len += nlen
                            cc_total_weighted_cov += nlen * ncov
                            covs_given_in_cc = True
                            cc_cov_ct += 1
                else:
                    # EDGES have lengths and covs.
                    for e in cc.gen_real_edges(nr_type):
                        eid = e.get_userspecified_id()
                        if eid in self.name2covlen:
                            ecov, elen = self.name2covlen[eid]
                            cc_total_len += elen
                            cc_total_weighted_cov += elen * ecov
                            covs_given_in_cc = True
                            cc_cov_ct += 1
                # avoid division by zero issues. not that any node or
                # edge should have a length of zero lol. anyway if
                # cc_total_len is 0 we'll detect it below and not include
                # this cc in the plot anyway
                if cc_total_len != 0:
                    cc_agg_cov = cc_total_weighted_cov / cc_total_len
            else:
                cc_total_unweighted_cov = 0
                num_seen_covs = 0
                if nr_type == ui_config.CHART_DOUBLE and self.node_centric:
                    # NODES have lengths, EDGES have covs.
                    # This is the case for MetaCarvel GML graphs. Note that
                    # this means that nr_type cannot be CHART_SINGLE!
                    # x-axis = total node length
                    # y-axis = average edge cov
                    cc_total_len = cc.total_length
                    for e in cc.gen_real_edges(nr_type):
                        cc_total_unweighted_cov += e.data[self.cov_field]
                        num_seen_covs += 1
                        covs_given_in_cc = True
                        cc_cov_ct += 1
                else:
                    # edges have lengths, nodes have coverages. We don't
                    # currently support any graphs that are formatted like
                    # this (but we totally could if needed)
                    raise WeirdError("Unexpected graph format?")
                if covs_given_in_cc:
                    cc_agg_cov = cc_total_unweighted_cov / num_seen_covs

            if cc_total_len == 0 or not covs_given_in_cc:
                missing_cc_ct += 1
            else:
                cc_lens.append(cc_total_len)
                cc_covs.append(cc_agg_cov)
                # subject to change, but this looks good on various
                # graphs so i'm happy w/ it for now
                scaled_size = math.log(max(cc_cov_ct, 5), 10) * 15
                cc_scaled_sizes.append(scaled_size)
                if nr_type == ui_config.CHART_SINGLE and cc.decoupling_done:
                    node_ct = cc.dc_shown_num_full_nodes
                    edge_ct = cc.dc_drawn_num_real_edges
                    dc = " (decoupled)"
                else:
                    node_ct = cc.num_full_nodes
                    edge_ct = cc.num_real_edges
                    dc = ""
                nct = ui_utils.pluralize(node_ct, "node")
                ect = ui_utils.pluralize(edge_ct, "edge")
                cc_names.append(f"{cc.cc_num:,}{dc} ({nct}, {ect})")

        if self.has_covlens:
            aggname = "Weighted Average"
        else:
            aggname = "Average"

        if fancy_labels == ui_config.FANCY_LABELS_YES:
            xlblfunc = chart_utils.get_total_length_latex
            if self.has_covlens:
                ylblfunc = chart_utils.get_weightedavg_cov_latex
            else:
                ylblfunc = chart_utils.get_unweightedavg_cov_latex
        else:
            xlblfunc = chart_utils.get_total_length_label
            if self.has_covlens:
                ylblfunc = chart_utils.get_weightedavg_cov_label
            else:
                ylblfunc = chart_utils.get_unweightedavg_cov_label

        xlabel = xlblfunc(self.node_centric)
        ylabel = ylblfunc(self.node_centric, self.cov_field)

        return (
            cc_names,
            cc_lens,
            cc_covs,
            cc_scaled_sizes,
            missing_cc_ct,
            aggname,
            xlabel,
            ylabel,
        )

    def run_seq_search(self, in_fasta, mm2_preset):
        if self.has_seqs:
            return self.seq_holder.run_search(in_fasta, mm2_preset=mm2_preset)
        else:
            # if no seqs given, the UI elements for this should be hidden
            raise WeirdError("No sequences given")

    def _get_seqs(
        self,
        seq_type,
        graph_seq,
        other_seq,
        seq_num,
        showlens=True,
        colorcode=True,
    ):
        """Returns sequences for a dot plot.

        Parameters
        ----------
        seq_type: str
            One of {ui_config.GRAPH_SEQ, ui_config.OTHER_SEQ}.

        graph_seq: str or None
            If seq_type is GRAPH_SEQ, then we assume that this contains one or
            more names of sequences in the graph. We'll extract these sequences
            and return them and their names.

        other_seq: str or None
            If seq_type is OTHER_SEQ, then we assume that this contains an
            arbitrary sequence. We'll remove whitespace from this sequence and
            return it and a "name" for it.

        seq_num: int
            1 (x-axis) or 2 (y-axis). Currently just used for error messages.

        showlens: bool
            If True, include lengths in sequence names; if False, don't.

        colorcode: bool
            If True, colorcode graph sequence names; if False, don't. (Doesn't
            have any effect if seq_type is OTHER_SEQ.)

        Returns
        -------
        seqs, names, colors: list of str, list of str, list of str
            seqs is a list of sequences to plot along an axis.

            names is a list of names of these sequences, with the same length
            as seqs.

            colors is a list of hex colors of these sequences' labels, with the
            same length as seqs.

            All lists should have a length of at least 1.

        Raises
        ------
        UIError
            If something is wrong with the inputs.
        """
        axis = chart_utils.get_dot_plot_axis(seq_num)
        if seq_type == ui_config.GRAPH_SEQ:
            if graph_seq is None or len(graph_seq) == 0:
                raise UIError(f"{axis}-axis: No node name(s) specified.")
            # If the user specified a list of node names (e.g. "1,2,3"), split
            # them up
            untrimmed_names = ui_utils.get_node_names(
                graph_seq, preserve_order=True
            )
            seqs = [self.seq_holder.get_seq(n) for n in untrimmed_names]
            # if there are multiple seqs along this axis of the plot, lengths
            # are separated by a newline. if just one seq, use a normal space
            if len(seqs) > 1:
                len_whitespace = "\n"
            else:
                len_whitespace = " "
            names = []
            colors = []
            for un in untrimmed_names:
                # Lazy way to remove split node suffixes
                obj = self.nodename2objs[un][0]
                n = chart_utils.trim_seq_name(obj.basename)
                # show sequence lengths if asked for
                if showlens:
                    if "length" in obj.data:
                        t = f'{obj.data["length"]:,}'
                    else:
                        # shouldn't happen, but...
                        t = "???"
                    n += f"{len_whitespace}({t} nt)"
                names.append(n)
                if colorcode:
                    colors.append(cy_config.RANDOM_COLORS[obj.rand_idx])
                else:
                    colors.append(ui_config.DEFAULT_LABEL_COLOR)
        else:
            if other_seq is None:
                raise UIError(f"{axis}-axis: No sequence given.")
            # remove whitespace: https://stackoverflow.com/a/8270146
            s = "".join(other_seq.split())
            if len(s) == 0:
                raise UIError(f"{axis}-axis: No sequence given.")
            n = chart_utils.trim_seq_name(s, is_seq=True)
            if showlens:
                n += f" ({len(s):,} nt)"
            seqs = [s]
            names = [n]
            colors = [ui_config.DEFAULT_LABEL_COLOR]

        return seqs, names, colors

    def create_dot_plot(
        self,
        type1,
        type2,
        graphseq1,
        otherseq1,
        graphseq2,
        otherseq2,
        ktype=ui_config.K_AUTO,
        k=ui_config.K_DEFAULT,
        space=ui_config.SPACE_DEFAULT,
        mstype=ui_config.MARKERSIZE_AUTO,
        ms=ui_config.MARKERSIZE_DEFAULT,
        showlens=ui_config.SHOW_LENGTHS_DEFAULT,
        colorcode=ui_config.COLORCODE_DEFAULT,
    ):
        """Creates a dot plot of two sequences.

        Parameters
        ----------
        type1: str
        type2: str
            Indicates what type of sequence we are using for sequences 1
            and 2, respectively. Used in conjunction with the graphseq*
            and otherseq* parameters below by self._get_seqs().

        graphseq1: str
        graphseq2: str
            Value of the node name text input for sequences 1 and 2.

        otherseq1: str
        otherseq2: str
            Value of the "other sequence" text input for sequences 1 and 2.

        ktype: str
            Indicates if we should determine k-mer size automatically, or
            if the user specified it manually.

        k: str
            Value of the manual k-mer size input.

        space: str
            Value of the space input. (For now I'm consolidating hspace and
            wspace into a single "space" UI element. Might change eventually.)

        mstype: str
            Like ktype, but for marker size.

        ms: str
            Value of the manual marker size input.

        showlens: str
            Indicates whether or not to show sequence lengths in the axis
            labels. Should be one of {SHOW_LENGTHS_YES, SHOW_LENGTHS_NO}.

        colorcode: str
            Indicates whether or not to colorcode node labels. SHould be one of
            {COLORCODE_YES, COLORCODE_NO}.

        Returns
        -------
        (fig_b64_s, param_html): (str, html)
            fig_b64_s is a string base 64 representation of the dot plot image.

            param_html describes some parameters that may have been
            automatically set during dot plot creation (it is useful to show
            these to the user).

        Raises
        ------
        UIError
            If something is wrong with the inputs (the user specifies
            a node name that isn't in the graph, the k-mer size isn't
            a number, ...)
        """
        autoselect_k = False
        autoselect_ms = False

        logging.debug("  Reading parameters...")

        if ktype == ui_config.K_MANUAL:
            k = ui_utils.get_num(
                k, "k-mer size", integer=True, min_val=1, min_incl=True
            )
        else:
            autoselect_k = True

        space = ui_utils.get_num(
            space,
            "Space between plots",
            integer=False,
            min_val=0,
            min_incl=True,
            max_val=1,
            max_incl=True,
        )

        if mstype == ui_config.MARKERSIZE_MANUAL:
            ms = ui_utils.get_num(
                ms, "Marker size", integer=False, min_val=0, min_incl=False
            )
        else:
            autoselect_ms = True

        # just turn YES / NO things into bools
        showlens = True if showlens == ui_config.SHOW_LENGTHS_YES else False
        colorcode = True if colorcode == ui_config.COLORCODE_YES else False

        logging.debug("  ...Done. Getting sequences...")

        seqs1, names1, colors1 = self._get_seqs(
            type1,
            graphseq1,
            otherseq1,
            1,
            showlens=showlens,
            colorcode=colorcode,
        )
        seqs2, names2, colors2 = self._get_seqs(
            type2,
            graphseq2,
            otherseq2,
            2,
            showlens=showlens,
            colorcode=colorcode,
        )

        logging.debug("  ...Done. Creating and drawing plot(s)...")

        fig_b64_s, param_html = chart_utils.create_dot_plot(
            seqs1,
            seqs2,
            names1,
            names2,
            colors1,
            colors2,
            k=k,
            autoselect_k=autoselect_k,
            ms=ms,
            autoselect_ms=autoselect_ms,
            space=space,
            showlens=showlens,
            colorcode=colorcode,
        )
        logging.debug("  ...Done.")
        return fig_b64_s, param_html

    def order_nodes_for_dot_plot(self, i0, i1):
        """Attempts to determine which axes two nodes go on in a dot plot.

        Parameters
        ----------
        i0: int
        i1: int
            IDs of nodes in the graph.

        Returns
        -------
        str, str
            These are node basenames. The first node should go on the x-axis,
            and the second node should go on the y-axis. The order of these
            node basenames does not necessarily match the order of their
            corresponding input node IDs.

        Notes
        -----
        The criteria used here are kind of ad hoc -- stuff like split nodes
        and invalidated edges will mess with get_order() a bit. But this is
        fine; this ordering functionality is just for user convenience.
        """
        # If there exist direct edge(s) in only a single direction between
        # these nodes, then the "source" goes on the x-axis and the "target"
        # goes on the y-axis
        order = graph_utils.get_order(self.graph, i0, i1)
        if order == 0:
            # 0 -> 1
            x, y = i0, i1
        elif order == 1:
            # 1 -> 0
            x, y = i1, i0
        else:
            # Either there are edges in both directions, or these nodes are
            # not directly connected. Try to put longest node on x-axis.
            n0 = self.nodeid2obj[i0]
            n1 = self.nodeid2obj[i1]
            if "length" in n0.data and "length" in n1.data:
                if n0.data["length"] >= n1.data["length"]:
                    x, y = i0, i1
                else:
                    x, y = i1, i0
            else:
                # If for some reason the user provided sequences for nodes
                # that don't have lengths in the graph (???) then just default
                # to this. shouldn't happen unless someone does something weird
                x, y = i0, i1
        return self.nodeid2obj[x].basename, self.nodeid2obj[y].basename

    def get_basenames_from_ids(self, id_list):
        """Returns a comma-separated list of basenames from a list of node IDs.

        This was initially designed to be useful for dot plots, but I guess it
        could be useful for other things later.

        Note that this will "condense" adjacent counterpart nodes. If a user
        selected a path that goes, like, 1 --> 2-L --> 2-R --> 3 --> 4-L, then
        this will return the basenames {1, 2, 3, 4}.

        Parameters
        ----------
        id_list: list of int
            Node IDs that represent an ordered path. (We don't CHECK that these
            are a path in this function, but like come on.)

        Returns
        -------
        str
            Comma-separated list of the input list of nodes' basenames, with
            adjacent counterpart nodes (e.g. X-L, X-R) merged together.
        """
        basenames = []
        for i, nid in enumerate(id_list):
            node = self.nodeid2obj[nid]
            if (
                i > 0
                and node.counterpart_node_id is not None
                and id_list[i - 1] == node.counterpart_node_id
            ):
                continue
            else:
                basenames.append(node.basename)
        return ", ".join(basenames)

    def order_bubble_for_dot_plot(self, b):
        """Extracts two paths from a bubble to show in a dot plot.

        Parameters
        ----------
        b: Pattern
            A bubble pattern. (I guess in theory this could be any pattern
            that has exactly one start node and exactly one end node, though.)

        Returns
        -------
        str, str, int: pathx, pathy, num_paths
            The first two return values are comma-separated lists of node
            basenames. The first corresponds to a path of nodes to be shown on
            the x-axis, and the second corresponds to a path of nodes to be
            shown on the y-axis.

            The third return value corresponds to the number of simple paths
            detected through this bubble. This could be displayed to the user
            in a warning, if the bubble had more than two such paths.

        Notes
        -----
        If a bubble has more than two paths through it, this selects the two
        longest such paths (longest path goes on x-axis, second longest goes
        on y-axis).

        For now, this is only designed for node-centric graphs; if you use
        this on a bubble in an edge-centric graph then this will just pick two
        arbitrary paths through the bubble (since nodes in an edge-centric
        graph don't have lengths). But also the whole dot plot interface
        shouldn't be available for edge-centric graphs anyway??? Unless the
        user provides a FASTA file of node sequences, in which case sure
        whatever the arbitrary paths are fine.
        """
        # NOTE: for now, this only works for node-centric graphs, since the
        # sequence stuff only supports those also
        s, e = b.get_only_boundary_nodes()

        # In theory this can take a while for big graphs, but since we are
        # running this on bubbles I think it will be fine
        bubble_paths = nx.all_simple_paths(self.graph, s, e)

        lens_and_paths = []
        for i, p in enumerate(bubble_paths):
            plen = 0
            for nid in p:
                n = self.nodeid2obj[nid]
                if "length" in n.data:
                    plen += n.data["length"]
                else:
                    logging.warning(
                        f"{n} has no length given, but it is in a bubble you "
                        "are trying to draw the dot plot of? Please note that "
                        "MetagenomeScope's sequence functionality only "
                        "supports node-centric graphs as of now."
                    )
                # If a node doesn't have a length then plen isn't updated -- so
                # it is as if the node had a length of zero. Again, this should
                # never happen (at least for node-centric graphs)
            lens_and_paths.append((plen, p))
        # Sort bubble paths by their lengths. (for now, break ties arbitrarily)
        lens_and_paths = sorted(lens_and_paths, key=lambda t: t[0])

        num_paths = len(lens_and_paths)
        if num_paths < 1:
            raise WeirdError(f"No paths found through {b}")
        elif num_paths == 1:
            # this could happen with bulges, and maybe weird jank bubbles in
            # node-centric graphs could trigger this (but probably not). in
            # this case, show a self dot plot for this bubble path
            p = self.get_basenames_from_ids(lens_and_paths[0][1])
            return p, p, 1
        else:
            return (
                self.get_basenames_from_ids(lens_and_paths[-1][1]),
                self.get_basenames_from_ids(lens_and_paths[-2][1]),
                num_paths,
            )

    def order_nodes_in_path(self, nids):
        """Figures out how to order a collection of selected nodes on a path.

        Parameters
        ----------
        nids: list of int
            Node IDs in the graph.

        Returns
        -------
        str
            Comma-separated list of the ordered nodes' basenames.

        Notes
        -----
        - Currently we do this by computing the induced subgraph of these
          nodes, then finding an Eulerian path through this subgraph. We then
          report the nodes as they occur in order on this path.

        - If a node occurs multiple times in a row on the Eulerian path due to
          self-loop edges, then we will merge these occurrences together. So,

                            |-|        |-|
                            V |        V |
          for example, 1 -> 2 +-> 3 -> 4-+ has an Eulerian path of
          [1, 2, 2, 3, 4, 4], but we would just report [1, 2, 3, 4].

        - This doesn't take invalidated edges into account, because that is
          complicated and ...maybe not worth the trouble? This just works with
          respect to what's in self.graph.
        """
        ordered_nids = None
        if len(nids) == 1:
            ordered_nids = nids
        elif len(nids) > 1:
            # Induce subgraph (no need to convert to undirected first)
            subg = nx.induced_subgraph(self.graph, nids)

            # This is a bit inefficient, because eulerian_path() is as of
            # writing also calling has_eulerian_path().
            #
            # We COULD just catch the error eulerian_path() throws if the input
            # graph has no Eulerian path, but ... I really don't trust that
            # exact error to not change over time or whatever -- seems safest
            # to just do the validation ourselves.
            #
            # (And I doubt this will be a bottleneck -- I expect most induced
            # subgraphs of user-specified paths will be relatively small)
            if nx.has_eulerian_path(subg):
                ordered_nids = []
                # The output of eulerian_path() is a list of (src ID, tgt ID)
                for e in nx.eulerian_path(subg):
                    if len(ordered_nids) == 0:
                        ordered_nids.append(e[0])
                    # Don't let self-loop edges cause a node to occur twice
                    # consecutively in one of these paths, since that doesn't
                    # really add any info to the dot plot. See
                    # https://github.com/marbl/MetagenomeScope/issues/507
                    if e[1] != ordered_nids[-1]:
                        ordered_nids.append(e[1])
            else:
                raise UIError(
                    "There is not a clear single path through the selected "
                    "nodes. More specifically, the induced subgraph of these "
                    "nodes does not contain an Eulerian path. "
                    '(Note that this ignores "invalidated" edges in decoupled '
                    "strand-tangled components.)"
                )
        else:
            raise UIError("No nodes selected.")
        return self.get_basenames_from_ids(ordered_nids)
