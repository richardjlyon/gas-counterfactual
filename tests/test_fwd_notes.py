"""The release notes' figures are read from the keys, never typed (lessons log 8): `tools.forward_notes.render`."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

KEYS = {"fwd.x": {"value": 1234.567}, "fwd.m": {"value": {"2030": 2.5, "2050": 4.0}}, "fwd.s": {"value": -0.1862},
        "fwd.y": {"value": 1000.0}}


@pytest.mark.parametrize("tpl, out", [
    ("cost {{fwd.x|,.1f}} £m", "cost 1,234.6 £m"),
    ("{{fwd.m@2050|.1f}} GW in 2050", "4.0 GW in 2050"),
    ("{{fwd.s|%1}}", "-18.6%"),
    ("{{fwd.x - fwd.y|+,.1f}}", "+234.6"),
    ("{{fwd.m@2030 + fwd.m@2050|.2f}}", "6.50"),
])
def test_render_reads_each_figure_from_its_key(tpl, out):
    from tools import forward_notes
    assert forward_notes.render(tpl, KEYS) == out


def test_render_refuses_a_key_the_figures_do_not_hold():
    from tools import forward_notes
    with pytest.raises(KeyError):
        forward_notes.render("{{fwd.nothing|.1f}}", KEYS)


def test_render_takes_a_key_with_a_bar_in_its_name():
    from tools import forward_notes
    assert forward_notes.render("{{fwd.k.Wind | Onshore|,.0f}} MW", {"fwd.k.Wind | Onshore": {"value": 12150.85}}) \
        == "12,151 MW"


def test_render_signs_a_sum_of_money_before_the_pound():
    from tools import forward_notes
    assert forward_notes.render("{{fwd.s|+£,.1f}}m and {{fwd.x|+£,.1f}}m", KEYS) == "-£0.2m and +£1,234.6m"
