"""Check a mixed-tier contest and a strict tie at the margin."""

from types import SimpleNamespace

import numpy as np
import pandas as pd

from candidate_namesakes import econometrics as econ


def test_transfers(tmp_path, monkeypatch):
    monkeypatch.setattr(econ, "TABS", tmp_path)
    poll = pd.DataFrame(
        {
            "row_id": [1, 1, 2, 2],
            "Position": [1, 2, 1, 2],
            "Party": ["A", "B", "A", "B"],
            "Votes": [111, 100, 110, 100],
        }
    )
    ind = pd.DataFrame(
        {
            "row_id": [1, 1, 2],
            "Position": [3, 4, 3],
            "Votes": [20, 10, 20],
            "like_runner_up": ["exact", "lookalike", "exact"],
        }
    )
    tiers = ["t_exact", "t_init", "t_look"]
    full = SimpleNamespace(
        coef=lambda: pd.Series(np.log(2), index=tiers),
        se=lambda: pd.Series(0.1, index=tiers),
    )
    net = SimpleNamespace(coef=lambda: pd.Series([np.log(2), 0, -0.2], index=tiers))
    rows, n, _ = econ.overturn_table(poll, ind, {"log_votes": full, "difference": net})
    assert n == 2
    assert rows[0]["point"] == 0
    assert rows[-1]["bound"] == 2
    assert rows[-1]["point"] == 1
    assert rows[-1]["adjusted"] == 0
    assert rows[-1]["low"] == 0
    assert rows[-1]["high"] == 2


def test_winning_independent_cannot_transfer_votes(tmp_path, monkeypatch):
    monkeypatch.setattr(econ, "TABS", tmp_path)
    poll = pd.DataFrame(
        {
            "row_id": [1, 1, 2, 2, 2, 3, 3, 3],
            "Position": [1, 2, 1, 2, 3, 1, 2, 3],
            "Party": ["IND", "B", "IND", "B", "IND", "A", "B", "IND"],
            "Votes": [101, 100, 110, 100, 4, 110, 100, 30],
        }
    )
    ind = poll.loc[poll.Party == "IND"].assign(like_runner_up="exact")
    tiers = ["t_exact", "t_init", "t_look"]
    fit = SimpleNamespace(
        coef=lambda: pd.Series(np.log(2), index=tiers),
        se=lambda: pd.Series(0.01, index=tiers),
    )
    rows, n, third = econ.overturn_table(
        poll, ind, {"log_votes": fit, "difference": fit}
    )
    assert n == 3
    for row in rows:
        assert row["contests"] == 2
        for key in ("bound", "point", "adjusted", "low", "high"):
            assert row[key] == 1
    assert third.to_dict() == {2: False, 3: True}
