"""Card t_a6fd25b7: the run file's meta.counterfactual describes the v4-s39 central, not the v4-s38 one.

Literals are the rulings' own subjects (decisions 0164, 0166, 0167, 0169), not engine output.
"""
from __future__ import annotations

from gascf import export_v4 as E


def test_counterfactual_text_names_the_v4_s39_rulings():
    t = E._counterfactual_text()
    assert "Shao et al. 2022" in t                                   # CPIH-indexed outside 2009-20
    assert "May 2021-Dec 2023" in t and "M9" in t                    # M9 B direct outturn coefficients
    assert "1,500-hr" in t and "IED" in t                            # v4-s48 D4 symmetric EU IED caps
    assert "marginal plant" in t                                     # M7 merit order
    assert "MID" in t                                                # M8 symmetric HH MID shape
    assert "generator BSUoS" in t                                    # v4-s48 M1-05 BSUoS-only pass-through
    assert "RO mutualisation" in t


def test_counterfactual_text_no_longer_says_shao_is_the_uplift_in_every_year():
    t = E._counterfactual_text()
    assert "merit-order uplift = Shao et al. 2022 (spec" not in t
    assert "kept coal capped at the DUKES 5.10.B load factor" not in t
