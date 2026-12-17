import pytest
from math import log
from metagenomescope import chart_utils as cu
from metagenomescope.errors import WeirdError


def test_get_eqn_parts():
    assert cu.get_eqn_parts(True) == ("n", "Nodes")
    assert cu.get_eqn_parts(False) == ("e", "Edges")


def test_get_total_length_latex_nodes():
    # you can copy this into a latex equation editor online
    # (e.g. https://editor.codecogs.com/) and verify it looks good
    exp = r"\sum_{n \in \text{Nodes}}\text{Length}(n)"
    assert cu.get_total_length_latex(True) == "$" + exp + "$"
    assert cu.get_total_length_latex(True, False) == exp


def test_get_total_length_latex_edges():
    exp = r"\sum_{e \in \text{Edges}}\text{Length}(e)"
    assert cu.get_total_length_latex(False) == "$" + exp + "$"
    assert cu.get_total_length_latex(False, False) == exp


def test_get_weightedavg_cov_latex_nodes():
    exp = (
        # numerator
        r"\dfrac{\sum_{n \in \text{Nodes}}\text{Coverage}(n) "
        r"\times \text{Length}(n)}"
        # denominator
        r"{\sum_{n \in \text{Nodes}}\text{Length}(n)}"
    )
    assert cu.get_weightedavg_cov_latex(True, "cov") == "$" + exp + "$"


def test_get_weightedavg_cov_latex_edges():
    exp = (
        # numerator
        r"\dfrac{\sum_{e \in \text{Edges}}\text{Coverage}(e) "
        r"\times \text{Length}(e)}"
        # denominator
        r"{\sum_{e \in \text{Edges}}\text{Length}(e)}"
    )
    assert cu.get_weightedavg_cov_latex(False, "cov") == "$" + exp + "$"


def test_get_unweightedavg_cov_latex_covs_on_edges_but_nodecentric():
    # basically, this is the metacarvel case (at the moment)
    exp = (
        # numerator
        r"\dfrac{\sum_{e \in \text{Edges}}\text{Bundle Size}(e)}"
        # denominator
        r"{|\text{Edges}|}"
    )
    assert cu.get_unweightedavg_cov_latex(True, "bsize") == "$" + exp + "$"


def test_get_unweightedavg_cov_latex_covs_not_nodecentric():
    with pytest.raises(WeirdError) as ei:
        cu.get_unweightedavg_cov_latex(False, "bsize")
    assert str(ei.value) == "we don't support this yet"


def test_get_plot_missing_data_msg_none():
    assert cu.get_plot_missing_data_msg(0, 100, "asdf", "bruh") is None
    assert cu.get_plot_missing_data_msg(0, 1, "asdf", "bruh") is None


def test_get_plot_missing_data_msg_one():
    msg = cu.get_plot_missing_data_msg(1, 100, "asdf", "bruh")
    assert len(msg) == 2
    # dash html objects don't get along with equality tests so just look at
    # the child strings
    assert msg[0].children == "1 / 100 (1.00%) asdf"
    assert msg[1] == " is omitted from this plot due to bruh."


def test_get_plot_missing_data_msg_two():
    msg = cu.get_plot_missing_data_msg(2, 5, "thing", "being test cases :(")
    assert len(msg) == 2
    assert msg[0].children == "2 / 5 (40.00%) things"
    assert msg[1] == " are omitted from this plot due to being test cases :(."


def lerp_log(x, linthresh=2):
    t = (x + linthresh) / 4
    loglinthresh = log(linthresh, 10)
    # https://en.wikipedia.org/wiki/Linear_interpolation
    return (-loglinthresh * (1 - t)) + (loglinthresh * t)


def test_symlog():
    outs, tick_vals, tick_lbls = cu.symlog(
        [-2.5, -2, -1.5, -0.5, 0, 0.1, 1, 2, 3, 5, 10, 100, 1000, 1_000_001],
        base=10,
        linthresh=2,
    )

    # signs (+/-/0) should stay the same
    for v in outs[:4]:
        assert v < 0, v
    assert outs[4] == 0
    for v in outs[5:]:
        assert v > 0, v

    # order should stay the same (and the input was in ascending order, so
    # that shouldn't change)
    assert (sorted(outs) == outs).all()

    assert len(tick_vals) == len(tick_lbls)
    # the behavior of the tick functionality is up to matplotlib right now
    # so i'm gonna kinda just defer to whatever they go with for this. 3 is
    # a very low bound
    assert len(tick_vals) > 3


def test_symlog_all_inner():
    outs, tick_vals, tick_lbls = cu.symlog(
        [-100, -50, -25, 99, 0, 25, 10, 1],
        base=10,
        linthresh=1000,
    )

    for v in outs[:3]:
        assert v < 0
    assert outs[3] > 1
    assert outs[4] == 0
    for v in outs[5:]:
        assert v > 0

    assert (sorted(outs[:3]) == outs[:3]).all()
    assert (sorted(outs[5:], reverse=True) == outs[5:]).all()


def test_symlog_empty_vals():
    with pytest.raises(WeirdError) as ei:
        cu.symlog([])
    assert str(ei.value) == "No data given"


def test_trim_seq_name():
    # when name length is <= cutoff length, then we can easily show full thing
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=6) == "123456"
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=7) == "123456"
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=8) == "123456"

    # assuming all characters take up equal space (they don't unless we're
    # using a monospace font, but bear with me), then the ellipsis takes up 3
    # characters -- so even if the cutoff length is 3, then we should still
    # show the full name for names of length 6 or lower (since otherwise the
    # ... would be unnecessary)
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=5) == "123456"
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=4) == "123456"
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=3) == "123456"

    # but when the cutoff length is low enough that the ... would SAVE space,
    # then we should start using it
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=2) == "12..."
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=1) == "1..."

    # ok this should never happen but whatever it's a base case
    assert cu.trim_seq_name("123456", is_seq=False, cutoff=0) == "..."


def test_trim_seq_name_seq():
    assert cu.trim_seq_name("ATCGAA", is_seq=True, cutoff=6) == "$ATCGAA$"
    assert cu.trim_seq_name("ATCGAA", is_seq=True, cutoff=2) == "$AT$..."
    assert cu.trim_seq_name("ATCGAA", is_seq=True, cutoff=1) == "$A$..."
