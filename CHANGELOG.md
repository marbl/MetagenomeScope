# Changelog

All notable changes to this project will be documented in this file.

As inspired by [Pyrodigal](https://github.com/althonos/pyrodigal),
this format is adapted from [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]
[Unreleased]: https://github.com/marbl/MetagenomeScope/compare/v1.4.0...HEAD

### Added

- Show tooltips -- the little icons that look like (?) -- throughout the
  application, in order to explain various parts of the interface
  ([#29](https://github.com/marbl/MetagenomeScope/issues/29)).

- Add the option `Show lengths in axis labels?` to the dot plot dialog, and
  turn it on by default
  ([#529](https://github.com/marbl/MetagenomeScope/issues/529)).

  - Previously, sequence lengths were not shown when there were multiple
    sequences drawn along an axis; now, they are always shown by default (but
    you can toggle this behavior as desired).

- Add the option `Color-code node names?` to the dot plot dialog, and turn it
  on by default
  ([#532](https://github.com/marbl/MetagenomeScope/issues/532)).

### Changed

- Better abbreviations of sequence names in dot plot labels
  ([#511](https://github.com/marbl/MetagenomeScope/issues/511)).

- Use clearer default filenames when using the `Download plot` buttons for the
  plots in the `Graph info` dialog
  ([#377](https://github.com/marbl/MetagenomeScope/issues/377)).

- Slightly smaller font size for axis labels in the dot plots (for axes that
  have only one sequence), and smaller font size for the
  `Parameters used for this plot` values.

- When starting MetagenomeScope's command-line program, refer to flag values
  using `Yes`/`No` instead of `True`/`False`.

- Since it is included in the Bootstrap JS bundle, link to Popper.js from the
  README and add its license to `metagenomescope/assets/vendor/licenses/`.

- Various improvements to the documentation and code.

### Fixed

- Better error handling when specifying an empty sequence in the dot plot
  dialog.


## [v1.4.0] - 2026-12-16 - Sequences, decoupling, styles, speed
[v1.4.0]: https://github.com/marbl/MetagenomeScope/releases/tag/v1.4.0

### Added

- Add the `-f`/`--fasta` command-line option. Providing a FASTA file describing
  the sequences of nodes in your assembly graph now enables basic functionality
  for searching by sequence and drawing dot plots of sequences
  ([#44](https://github.com/marbl/MetagenomeScope/issues/44),
  [#484](https://github.com/marbl/MetagenomeScope/issues/484),
  [#486](https://github.com/marbl/MetagenomeScope/issues/486),
  [#492](https://github.com/marbl/MetagenomeScope/issues/492),
  [#499](https://github.com/marbl/MetagenomeScope/issues/499),
  [#504](https://github.com/marbl/MetagenomeScope/issues/504),
  [#507](https://github.com/marbl/MetagenomeScope/issues/507)).

- Add new options to the the drawing options dialog (all selected by default):

  - `Decouple strand-tangled components`
    ([#449](https://github.com/marbl/MetagenomeScope/issues/449))

    - If this option is selected, then -- for the `Component(s), by size rank`,
      `Component(s), by node name`, and `Entire graph (all components)` drawing
      methods -- all "strand-tangled" components (containing both node `X` and
      `-X` at once) will be decoupled, so that just one copy of each node is
      shown.

    - This is similar to
      ["single" mode](https://github.com/rrwick/Bandage/wiki/Single-vs-double-node-style)
      in Bandage.

  - `Horizontally center rows`

    - If this option is selected, then -- when we are drawing multiple
      components at once, when using the _dot_ or sfdp layout
      algorithms -- we will horizontally center each row of components.

  - `Reduce cubic Béziers to quadratic`
    ([#465](https://github.com/marbl/MetagenomeScope/issues/465))

    - If this option is selected, then we will try to convert the cubic
      Bézier curves that make up Graphviz edges to quadratic Bézier curves
      (since Cytoscape.js currently expects that edge control points are
      quadratic). This is currently done by just averaging the middle two
      points of each cubic Bézier curve.

- Add a new section, "Style," in the drawing options dialog.

  - Currently, this contains controls that can be used to change how selected
    nodes are represented, and how wide various types of edges should be.

- Add some basic pattern label options (`Offset` and `Outline`).

- Add the option
  `Show only nonredundant components, and decouple strand-tangled components?`
  to all plots in the `Graph info` dialog
  ([#332](https://github.com/marbl/MetagenomeScope/issues/332),
  [#524](https://github.com/marbl/MetagenomeScope/issues/524)).

  - This is selected by default for all graphs where possible (currently, the
    only graphs where this is not selected by default are MetaCarvel GML and
    Flye DOT files).

  - This makes these plots more useful in most cases, because it will just
    represent each pair of nodes {`X`, `-X`} once instead of twice. (Same for
    edges.)

- Add the option to use logarithmic scales for the length × coverage
  scatterplots
  ([#474](https://github.com/marbl/MetagenomeScope/issues/474)).

- For the component length × coverage scatterplot: using Plotly's box / lasso
  selection tools in this plot now shows a list of all selected components
  ([#448](https://github.com/marbl/MetagenomeScope/issues/448)).

  - This list can be copy-and-pasted directly into the controls for drawing
    components.

  - This makes some workflows noticeably easier. For example, the long and
    high-coverage components in a graph could represent putative MAGs -- this
    functionality simplifies the process of selecting and drawing these
    components specifically.

- Add the option `Show fancy math axis labels?` to the component
  length × coverage scatterplot.

  - This is selected by default (matching the existing behavior); turning it
    off will replace the fancy LaTeX axis label with a simpler plain-text
    description.

  - I mainly added this because some browsers / environments cut off part of
    the fancy y-axis labels, but the simpler descriptions could also make the
    plots more interpretable.

- More features for copying information about selected elements:

  - You can now select and copy text from the node/edge/pattern/path tables
    ([#298](https://github.com/marbl/MetagenomeScope/issues/298)).

  - Because the above functionality can be clunky if you want to copy the
    names of multiple selected nodes at once, without all of the other data
    in the table: add a small UI element underneath the table of selected nodes
    that you can use to copy the names of selected nodes to the clipboard
    ([#481](https://github.com/marbl/MetagenomeScope/issues/481)).

- Add the `--dry` command-line option. If specified, this will quit before
  starting a server with Dash. (Useful for benchmarking.)

- Add the `--quiet` command-line option. If specified, this will limit logging
  from within MetagenomeScope to just warnings and more severe things (e.g.
  errors). (External tools are not impacted by this flag, so you should still
  see a log message when the Dash server starts up.)

- Change the website title to show the name of the input assembly graph (e.g.
  "mygraph.gfa"), rather than just "MgSc". This is useful if you have multiple
  tabs for different MetagenomeScope instances open at the same time :)

### Performance

- Dramatically speed up pattern decomposition, mostly by addressing a
  bottleneck in the bipartite-finding code
  ([#431](https://github.com/marbl/MetagenomeScope/issues/431),
  [#433](https://github.com/marbl/MetagenomeScope/issues/433)).

- Dramatically speed up drawing multiple subgraphs at once by adjusting how
  the drawing results are merged
  ([#497](https://github.com/marbl/MetagenomeScope/issues/497)).

- Dramatically speed up GC content computation
  ([#510](https://github.com/marbl/MetagenomeScope/issues/510)).

- Speed up searching
  ([#502](https://github.com/marbl/MetagenomeScope/issues/502)).

- Speed up highlighting paths that traverse the same node/edge many times
  ([commit `2aa15b4`](https://github.com/marbl/MetagenomeScope/commit/2aa15b488e19b0af233f96ae298e9511b3c31203)).

- Clear `pygraphviz.AGraph` objects created during the layout process after
  they are no longer needed; this seems to improve performance when drawing
  many components
  ([NetworkX PR 4070](https://github.com/networkx/networkx/pull/4070)).

- Remove the copy of the graph created for pattern decomposition after it is
  no longer needed, to reduce memory use
  ([#514](https://github.com/marbl/MetagenomeScope/issues/514)).

- For now, don't pass edge parent IDs to Cytoscape.js, since that doesn't
  actually seem to be necessary. This should very slightly reduce memory use.

### Changed

- Disallow the identification of cyclic bulges, for the sake of simplicity
  ([#439](https://github.com/marbl/MetagenomeScope/issues/439)).

- Allow bipartites with parallel edges, to be consistent with frayed ropes.

- Adjust the drawing options dialog, including splitting up `Modifiers` into
  two sections (`What should we draw?` and `How should we draw it?`).

- Replace the `Entire graph (nonredundant)` drawing method with a checkbox in
  the drawing options dialog under the "Layout" section,
  `Just nonredundant components`
  ([#442](https://github.com/marbl/MetagenomeScope/issues/442)).

  - If this option is selected, then -- for the `Component(s), by size rank`,
    `Component(s), by node name`, and `Entire graph (all components)` drawing
    methods -- all pairs of redundant components in a draw request will be
    filtered to just nonredundant components.

  - Making this setting a "modifier" (rather than its own drawing method)
    enables some useful functionalities. In particular, it plays nicely with
    [#448](https://github.com/marbl/MetagenomeScope/issues/448).

  - This option is now selected by default.

- Simplify and improve component sorting procedure
  ([#378](https://github.com/marbl/MetagenomeScope/issues/378),
  [#418](https://github.com/marbl/MetagenomeScope/issues/418),
  [#451](https://github.com/marbl/MetagenomeScope/issues/451),
  [#453](https://github.com/marbl/MetagenomeScope/issues/453),
  [#518](https://github.com/marbl/MetagenomeScope/pull/518)).

  - Among other things, drawings including many single-node components should
    now be sorted nicely from long to short (similarly to how Bandage does
    things).

  - Components should also now be sorted deterministically. Probably that
    was already the case but now it is at least more provably consistent.

- Various improvements to component tiling and padding
  ([#452](https://github.com/marbl/MetagenomeScope/issues/452),
  [#352](https://github.com/marbl/MetagenomeScope/issues/352)).

- Adjust how nodes are scaled based on length
  ([#316](https://github.com/marbl/MetagenomeScope/issues/316),
  [#455](https://github.com/marbl/MetagenomeScope/issues/455)).

- Draw isolated nodes with one circular edge as circle shapes, to make their
  identification at a glance clearer
  ([#443](https://github.com/marbl/MetagenomeScope/issues/443)).

- Turn the `Fix edges' headports and tailports` drawing option on by default.

- Related to the above change: flatten child edges of very simple types of
  bubbles and frayed ropes.

  - Edge ports are very useful for studying repeats in big graphs, since
    they make the "direction" of edges much more visually clear. This can
    matter when looking at repetitive nodes with many in- and out-edges.

  - However, for simple parts of the graph like small bubbles, using fancy
    edge routings like this is overkill (and can even be visually distracting).

  - Long story short, the default way the graph is drawn should generally look
    good ...

- Turn the `Expand patterns to fit labels` label option off by default.

  - I might change my mind about this, but I think the default behavior looks
    better for many graphs: when nodes have really long labels, this option
    being on can cause adjacent patterns to kind of smush into each other.

  - That being said, this option can still be useful -- especially if you are
    using pattern labels!

- Adjust default edge widths, and vary these defaults based on whether or not
  the input graph is node-centric or not. (Node-centric graphs get thicker
  edges by default.)

- By default, selecting a node now darkens it (and changes its label font
  from black to light gray) instead of giving it a border.
  You can choose to use borders instead of (or in addition to!) this behavior
  by using the new "Style" section controls.

- Automatically scale the outline width for labels based on the current label font size.
  The "Outline" option should now look nicer for large-font-size labels
  ([#427](https://github.com/marbl/MetagenomeScope/issues/427)).

- Make histograms (of node/edge counts, coverages, lengths, ...) default to
  using logarithmic y-axes.

- Disable certain UI elements during graph layout / drawing
  ([#266](https://github.com/marbl/MetagenomeScope/issues/266)).

- Allow semicolons as separators when specifying lists of component size ranks or
  node names (in addition to commas).

  - This makes "round-tripping" from formatted lists of component size
    ranks (e.g. `#2 – 4; #8 – 10`) back to the drawing controls easier, for
    [#448](https://github.com/marbl/MetagenomeScope/issues/448).

- As a consequence to the above change, prevent node or edge IDs from including
  semicolons.

- When searching for a node with ID `X`: if `X` is not currently drawn but its
  reverse-complementary node `-X` is drawn, then searching will now find `-X`
  ([#407](https://github.com/marbl/MetagenomeScope/issues/407)).

- Adjust the table of selected nodes' information to not show orientation,
  when it is already obvious from the node names
  ([#470](https://github.com/marbl/MetagenomeScope/issues/470)).

- Use nicer sorting for the `CC #` column in the table of available paths
  ([#415](https://github.com/marbl/MetagenomeScope/issues/415)).

- Clean up the logging messages made when starting layout (e.g. only show
  layout parameters relevant to the currently selected algorithm).

- Log information (only visible if using `--verbose`) about observed
  "self-implying edges" (i.e. edges of the form `X -> -X`) while parsing
  certain types of input graphs
  ([commit `bfd1ce7`](https://github.com/marbl/MetagenomeScope/commit/bfd1ce78aa7c60570d94c5c81f149d631932deed)).

- Tidy up some of the modal dialogs' code and UI
  ([#269](https://github.com/marbl/MetagenomeScope/issues/269),
  [#496](https://github.com/marbl/MetagenomeScope/issues/496)).

- Make "floating buttons" (currently there are three, one for taking
  screenshots and two for fitting the graph display) slightly semitransparent
  in order to show the graph better when things are drawn underneath these
  buttons.

- Emit logging messages in the browser developer console when the "Draw"
  button is clicked, and when a Cytoscape.js rendering event happens.
  (Useful for benchmarking.)

- Various improvements to the documentation, tests, and code.

- Add pyfastx and wotplot as direct dependencies. (And add minimap2 as an
  optional dependency.)

### Fixed

- Fix a rare crash while removing unnecessary split nodes after the pattern
  decomposition
  ([#512](https://github.com/marbl/MetagenomeScope/issues/512)).

- Use consistent conversions between Graphviz points and inches; fixes
  "stretching" in the recursive layout algorithm
  ([#398](https://github.com/marbl/MetagenomeScope/issues/398)).

- Improve Graphviz-to-Cytoscape.js conversion for edge control points; edges
  should now look smoother, and certain types of squiggly edges should be fixed
  ([#465](https://github.com/marbl/MetagenomeScope/issues/465)).

- Try to prevent selecting a path from the path table while the graph is being
  drawn, and adjust the associated alert message that happens if you manage to
  do it anyway
  ([#473](https://github.com/marbl/MetagenomeScope/issues/473)).

- Make tall toast messages have scrollbars, and limit running off the screen
  ([#477](https://github.com/marbl/MetagenomeScope/issues/477)).

- Prevent table formatting from being broken when offline
  ([plotly/dash-ag-grid#484](https://github.com/plotly/dash-ag-grid/issues/484)).

- Pin `dash >= 3`, which should fix some issues with installation.

- Make the logging message saying the N50 say `(K+1)-mers` instead of `bp` for LJA DOT graphs.


## [v1.3.0] - 2026-05-15 - GFA handling improvements, better component tiling, various CLI options
[v1.3.0]: https://github.com/marbl/MetagenomeScope/releases/tag/v1.3.0

### Added

- Add the `-t`/`--vtsv` command-line option, to support reading
  [Verkko](https://github.com/marbl/verkko)-style TSV files describing paths
  ([#336](https://github.com/marbl/MetagenomeScope/issues/336)).

- Add the `--rmdup` command-line option, which controls whether or not to
  remove parallel edges.

  - _By default_, we do not do anything unless the graph is in GFA format.
    If the graph _is_ in GFA format, then MetagenomeScope will now remove
    parallel edges. This behavior can be adjusted using `--rmdup`.

  - See [#430](https://github.com/marbl/MetagenomeScope/issues/430) for some
    context.

- Add the `--decomp` command-line flag, which controls whether or not to run
  pattern decomposition
  ([#425](https://github.com/marbl/MetagenomeScope/issues/425)).

  - Turning decomposition off will just make MetagenomeScope behave as if it
    did not detect any patterns in your graph. This can be useful if you just
    want to interact with the raw graph structure (whether programmatically
    or in the interactive visualization), without having to think about the
    split nodes and fake edges caused by the decomposition.

  - _By default,_ this is set to `--decomp`: that is, decomposition is turned
    on.

- Add the `--dcheck` command-line flag, which controls whether or not to run
  a sanity check after pattern decomposition that verifies the integrity of
  the graph ([#421](https://github.com/marbl/MetagenomeScope/issues/421)).

  - This check involves, among other things, creating an extra copy of the
    input graph structure before decomposition. It can be a bottleneck when
    working with massive graphs on low-memory systems.

  - _By default,_ this is set to `--no-dcheck`: that is, this sanity check is
    now turned off.

### Performance

- Implement a custom GFA parser. This dramatically speeds up loading large
  GFA files
  ([#403](https://github.com/marbl/MetagenomeScope/issues/403)).

### Changed

- Ignore nonstandard GFA line types, rather than crashing
  ([#310](https://github.com/marbl/MetagenomeScope/issues/310)).

- Explicitly ignore all GFA 2 edges that are not
  "[dovetails](https://gfa-spec.github.io/GFA-spec/GFA2.html#edge)."

  - Previously, we ignored containments, but still visualized "general edges"
    that were not dovetails. Now, to simplify things and keep interpretation
    straightforward, we ignore general edges as well.

  - Note that our rules for classifying dovetail edges are currently somewhat
    stricter than those outlined in the GFA 2 specification. See
    [this issue](https://github.com/GFA-spec/GFA-spec/issues/133) for details.

- Document (in the README FAQs) and formalize how we handle GFA 2 paths
  containing edges and other paths.

  - Previously, we were using Gfapy's [`captured_segments`](https://gfapy.readthedocs.io/en/latest/tutorial/references.html#induced-set-and-captured-path)
    property to do this for us. I am not 100% sure that the way we handle
    edges in these paths will always match Gfapy's, but it should be fine.

- Allow paths to span multiple connected components of the graph, since this
  can occur in Verkko output.

  - If a path spans multiple components, its `CC #` entry in the table of
    available paths will be a comma-separated list of these components (rather
    than just a single number). To account for this, the "type" of this column
    has been changed from `number` to `text` -- this will mean that sorting
    the paths table by this column will result in a different ordering.

- Previously, we would create an extra copy of each path in a GFA file
  representing the reverse-complementary copy of this path. Now, to be
  consistent with other path filetypes and make interpretation easier, we
  no longer do this
  ([#357](https://github.com/marbl/MetagenomeScope/issues/357)).

- Use a small amount of padding when fitting the graph drawing. This should
  make it easier to notice small parts of the graph that were previously right
  next to the border of the screen.

- Prevent node or edge IDs from beginning with `[N`. This makes parsing Verkko
  TSV files easier: with this restriction, we can now unambiguously say if
  something on a path is a gap or not.

- Add more detail to the `--verbose` log messages during pattern decomposition.

- Clean up and add some more tests for the path-parsing parts of the code.

- Add some more tests for the GFA-parsing parts of the code.

- Remove some ancient test data / code that was previously in
  `metagenomescope/tests/input/extras/`.

- Clean up the test data descriptions in `metagenomescope/tests/input/README.md`.

- Various updates to the README.

### Fixed

- Improve connected component tiling, including fixing minor bugs in how we set
  total row widths and in how we labelled rows internally
  ([#358](https://github.com/marbl/MetagenomeScope/issues/358)).

  - Inspired by [Bandage](https://github.com/rrwick/Bandage/blob/f94d409a76bf6a13eef6af0a88476eaeffa71b32/ogdf/energybased/MAARPacking.cpp#L60),
    we now try to adjust the vertical padding between rows of components in
    order to fit a desired aspect ratio.

  - These changes should be particularly useful for graphs consisting of many
    long linear components.

- Fix a bug where Flye DOT files with split nodes / fake edges remaining
  after the decomposition would crash the redundant component detection
  ([commit `2a87720`](https://github.com/marbl/MetagenomeScope/commit/2a877209c9cfc90755ef4474f47add8b6e387f1b)).


## [v1.2.0] - 2026-03-27 - Nonredundant drawing, bug fixes, and cleaning up
[v1.2.0]: https://github.com/marbl/MetagenomeScope/releases/tag/v1.2.0

### Added

- Add a new drawing method, `Entire graph (nonredundant)`, that draws the
  entire graph _but_ draws perfectly reverse-complementary components
  only once ([#67](https://github.com/marbl/MetagenomeScope/issues/67)).

- Add bioconda installation instructions to the README
  ([#302](https://github.com/marbl/MetagenomeScope/issues/302)).

- Add a brief note in the "drawing options" dialog that the client-side layout
  algorithms (dagre and fCoSE) may be impractical for large graphs.

- Add various tests (including many for the layout process).

- Add this Changelog.

### Performance

- Clean up the internal formatting of edge control points
  ([#396](https://github.com/marbl/MetagenomeScope/issues/396)).

### Changed

- For Flye DOT files, adjust the random color assignment so that edges `E` and
  `-E` are guaranteed to be assigned the same random color
  ([#401](https://github.com/marbl/MetagenomeScope/issues/401)).

- The icons used to represent layout algorithms in the "drawing options" dialog
  are now drawn with slightly thicker strokes. Um, in case that is relevant to
  you. Probably not.

- Tidy up the README in various ways (e.g. updating screenshots).

### Fixed

- There are extremely rare cases where Graphviz can "lose" an edge and not
  draw it ([#394](https://github.com/marbl/MetagenomeScope/issues/394),
  [Graphviz issue 1323](https://gitlab.com/graphviz/graphviz/-/work_items/1323)).
  Detect these cases, log them
  ([#400](https://github.com/marbl/MetagenomeScope/issues/400)),
  and ensure they are at least drawn as a straight line -- so that all
  edges are shown.

- Fix a race condition that was causing the detection of "bad edges" (and
  converting them to straight lines when initially drawing a region of the
  graph) to not trigger properly ([commit `9810ae0`](https://github.com/marbl/MetagenomeScope/commit/9810ae0a506376b83921277ce13858eb20fecfa0)).

- There are very rare cases where an edge can be routed into the middle of
  nowhere ([#406](https://github.com/marbl/MetagenomeScope/issues/406)).
  As with the other types of problematic edges, detect these cases, log them,
  and flatten them into straight lines.

- Prevent node / edge names that start with `--`
  ([#402](https://github.com/marbl/MetagenomeScope/issues/402)).

- Include additional JavaScript dependencies to make sure that the dagre
  and fCoSE layout methods work consistently
  ([#397](https://github.com/marbl/MetagenomeScope/issues/397)).

- Update the `metagenomescope/tests/README.md` file to reflect the switch
  from `setup.py` to `pyproject.toml`.


## [v1.1.0] - 2026-03-05 - Documentation and refactoring
[v1.1.0]: https://github.com/marbl/MetagenomeScope/releases/tag/v1.1.0

### Added

- Add documentation to the README on patterns, boundary node splitting, etc.

### Changed

- Lower default screenshot scaling factor from 5x to 2x.

- Remove Dash Cytoscape as a dependency; replace it with custom JavaScript code
  that interfaces with Cytoscape.js.
  ([#362](https://github.com/marbl/MetagenomeScope/issues/362))

### Fixed

- Now that we are no longer bound to Dash Cytoscape, this allowed us to upgrade
  the Cytoscape.js version in use to v3.31.4. This addresses
  [#262](https://github.com/marbl/MetagenomeScope/issues/262).

- A few minor development improvements (e.g. using both `license` and
  `license-files` in the `pyproject.toml` file).


## [v1.0.0] - 2026-02-23 - First official release!
[v1.0.0]: https://github.com/marbl/MetagenomeScope/releases/tag/v1.0.0

Restructures MetagenomeScope as a server-side application using Dash.
Implements many long-awaited features, including hierarchical pattern
decomposition, detailed charts of graph statistics, and much more.


## [v0.1.0] - 2020-11-30 - "Classic" MetagenomeScope
[v0.1.0]: https://github.com/marbl/MetagenomeScope/releases/tag/v0.1.0

This is an old version of MetagenomeScope's code, tagged as a release for
posterity. Many of its features will be added back in to newer versions of
MetagenomeScope fairly soon, but some features (e.g. SPQR tree decomposition)
may not be included in the new versions for some time (or at all) due to time
constraints.

Some artifacts from this old version of MetagenomeScope, for the record:

- [Undergrad thesis](https://fedarko.github.io/res/docs/mgsc_thesis.pdf) (2018)

- [Poster](https://marbl.github.io/MetagenomeScope/res/gd2017_mgsc_poster_updated.pdf)
  and
  [poster abstract](https://link.springer.com/book/10.1007/978-3-319-73915-1)
  ([GD 2017](https://gd2017.khoury.northeastern.edu/))
