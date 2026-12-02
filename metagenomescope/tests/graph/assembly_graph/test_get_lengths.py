from metagenomescope.ui_config import CHART_SINGLE, CHART_DOUBLE
from metagenomescope.graph import AssemblyGraph


def test_sample1():
    ag = AssemblyGraph("metagenomescope/tests/input/sample1.gfa")
    assert sorted(ag.get_lengths(CHART_DOUBLE)) == [
        4,
        4,
        7,
        7,
        8,
        8,
        8,
        8,
        10,
        10,
        21,
        21,
    ]
    assert sorted(ag.get_lengths(CHART_SINGLE)) == [4, 7, 8, 8, 10, 21]


def test_lja_dot():
    ag = AssemblyGraph("metagenomescope/tests/input/lja-two-rc-ccs.gv")
    assert sorted(ag.get_lengths(CHART_DOUBLE)) == [33, 33]
    assert sorted(ag.get_lengths(CHART_SINGLE)) == [33]
