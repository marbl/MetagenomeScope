from metagenomescope.ui_config import CHART_SINGLE, CHART_DOUBLE
from metagenomescope.graph import AssemblyGraph


def test_sample1():
    ag = AssemblyGraph("metagenomescope/tests/input/sample1.gfa")
    assert ag.get_covs(CHART_DOUBLE) == ([4 / 21, 4 / 21], 10, 12)
    assert ag.get_covs(CHART_SINGLE) == ([4 / 21], 5, 6)


def test_lja_dot():
    ag = AssemblyGraph("metagenomescope/tests/input/lja-two-rc-ccs.gv")
    assert ag.get_covs(CHART_DOUBLE) == ([2.5, 2.5], 0, 2)
    assert ag.get_covs(CHART_SINGLE) == ([2.5], 0, 1)
