import pytest
from metagenomescope.errors import UIError
from metagenomescope.graph import AssemblyGraph
from metagenomescope import ui_config, cy_config


def test_init():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    assert ag.fasta_filename == "metagenomescope/tests/input/sample1.fa"
    assert ag.fasta_basename == "sample1.fa"
    assert ag.seq_holder is not None
    assert ag.has_seqs


def color(ag, n):
    # given asm graph & node name, find random color
    return cy_config.RANDOM_COLORS[ag.get_only_node(n).rand_idx]


def test_get_seqs_graph_seq_just_one():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    assert ag._get_seqs(ui_config.GRAPH_SEQ, "1", None, 1, True, True) == (
        ["CGATGCAA"],
        ["1 (8 nt)"],
        [color(ag, "1")],
    )


def test_get_seqs_graph_seq_multi():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    assert ag._get_seqs(ui_config.GRAPH_SEQ, "1, -1,2", None, 1, True) == (
        ["CGATGCAA", "TTGCATCG", "TGCAAAGTAC"],
        ["1\n(8 nt)", "-1\n(8 nt)", "2\n(10 nt)"],
        [color(ag, "1"), color(ag, "-1"), color(ag, "2")],
    )
    # while we're at it...
    assert color(ag, "1") == color(ag, "-1")


def test_get_seqs_graph_seq_multi_no_lengths():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    assert ag._get_seqs(ui_config.GRAPH_SEQ, "1, -1,2", None, 1, False) == (
        ["CGATGCAA", "TTGCATCG", "TGCAAAGTAC"],
        ["1", "-1", "2"],
        [color(ag, "1"), color(ag, "-1"), color(ag, "2")],
    )


def test_get_seqs_other_seq_just_one():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    assert ag._get_seqs(ui_config.OTHER_SEQ, None, "ACGT", 1, True) == (
        ["ACGT"],
        ["$ACGT$ (4 nt)"],
        [ui_config.DEFAULT_LABEL_COLOR],
    )


def test_get_seqs_other_seq_just_one_name_trimmed():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    assert ag._get_seqs(
        ui_config.OTHER_SEQ, None, "ACGTACGTACGTACGT", 1, True
    ) == (
        ["ACGTACGTACGTACGT"],
        ["$ACGTACGT$... (16 nt)"],
        [ui_config.DEFAULT_LABEL_COLOR],
    )


def test_get_seqs_other_seq_just_one_name_trimmed_no_lengths():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    assert ag._get_seqs(
        ui_config.OTHER_SEQ, None, "ACGTACGTACGTACGT", 1, False
    ) == (
        ["ACGTACGTACGTACGT"],
        ["$ACGTACGT$..."],
        [ui_config.DEFAULT_LABEL_COLOR],
    )


def test_get_seqs_no_graph_seq():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    with pytest.raises(UIError) as ei:
        ag._get_seqs(ui_config.GRAPH_SEQ, None, "", 1, False)
    assert str(ei.value) == "x-axis: No node name(s) specified."

    with pytest.raises(UIError) as ei:
        ag._get_seqs(ui_config.GRAPH_SEQ, None, "", 2, False)
    assert str(ei.value) == "y-axis: No node name(s) specified."


def test_get_seqs_no_graph_seq_only_commas_and_whitespace():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    # this error is thrown by get_node_names(), and that doesn't
    # prefix the err msg with the "x-axis" thing. which is fine -
    # this shouldn't happen anyway unless the user tries to break
    # things... (like we could set up a way to pass a prefix to
    # get_node_names() but tbh not worth it)
    with pytest.raises(UIError) as ei:
        ag._get_seqs(ui_config.GRAPH_SEQ, " ,  ", "", 1, False)
    assert str(ei.value) == "No node name(s) specified."


def test_get_seqs_no_other_seq():
    ag = AssemblyGraph(
        "metagenomescope/tests/input/sample1.gfa",
        fasta_fp="metagenomescope/tests/input/sample1.fa",
    )
    with pytest.raises(UIError) as ei:
        ag._get_seqs(ui_config.OTHER_SEQ, None, "", 1, False)
    assert str(ei.value) == "x-axis: No sequence given."

    with pytest.raises(UIError) as ei:
        ag._get_seqs(ui_config.OTHER_SEQ, None, None, 1, False)
    assert str(ei.value) == "x-axis: No sequence given."

    with pytest.raises(UIError) as ei:
        ag._get_seqs(ui_config.OTHER_SEQ, None, "   ", 2, False)
    assert str(ei.value) == "y-axis: No sequence given."
