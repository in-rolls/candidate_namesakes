"""Entry comparisons must not use this election's results to select targets."""

import numpy as np
import pandas as pd
import pytest

from candidate_namesakes.entry import entry_sample, spelling_excess, targeting_gaps


def ballot(term, seat, names, parties):
    return pd.DataFrame(
        {
            "election": "assembly",
            "State_Name": "X",
            "DelimID": 1,
            "Constituency_No": seat,
            "Assembly_No": term,
            "Year": 1990 + 5 * term,
            "row_id": 10 * term + seat,
            "Position": range(1, len(names) + 1),
            "Party": parties,
            "Party_ID": [None if p == "IND" else ord(p) for p in parties],
            "candidate_id": [f"{term}{seat}|{j}" for j in range(1, len(names) + 1)],
            "pid": None,
            "name_spelling": names,
            "Votes": [490, 450, 30, 20, 10][: len(names)],
            "Valid_Votes": 1000,
        }
    )


def test_targeting():
    polls = [ballot(1, j, ["Old", "Other"], ["A", "B"]) for j in (1, 2)] + [
        ballot(2, 1, ["Unrelated", "Y", "X", "X", "X"], ["C", "B", "A", "IND", "IND"]),
        ballot(2, 2, ["Z", "Q"], ["B", "C"]),
    ]
    u = pd.concat(polls, ignore_index=True)
    pairs = pd.DataFrame(
        {
            "candidate_id_a": ["21|3", "21|5", "21|4", "21|3"],
            "candidate_id_b": ["21|4", "21|3", "21|5", "21|4"],
            "level": ["exact", "initials", "exact", "exact"],
        }
    )
    x = entry_sample(u, pairs)
    assert set(x[x.lead].candidate_id) == {"21|2", "21|3", "22|1"}
    d = targeting_gaps(x).set_index("row_id")
    assert d.loc[21, "gap"] == 4
    assert d.loc[21, "multiple"] == d.loc[21, "exact"] == 50
    assert d.loc[22, "close"] == 0
    assert entry_sample(u.assign(DelimID=u.Year), pairs).empty
    assert entry_sample(u.assign(Assembly_No=u.Assembly_No * 2), pairs).empty
    # An IND winner does not supply a party target in the following term.
    u.loc[u.candidate_id == "11|1", "Party"] = "IND"
    assert set(entry_sample(u, pairs).row_id) == {22}


def test_elsewhere_excludes_own_seat():
    u = pd.concat(
        [
            ballot(2, 1, ["X Y", "XY", "XY"], ["A", "IND", "IND"]),
            ballot(2, 2, ["XY", "XY", "Z"], ["B", "IND", "IND"]),
        ],
        ignore_index=True,
    )
    excess = spelling_excess(u)
    assert excess.iloc[0] == pytest.approx(100)
    assert excess.iloc[3] == pytest.approx(-100)
    assert spelling_excess(u.iloc[:3]).isna().all()


def test_forecast_inputs_use_prior_party_shares():
    from candidate_namesakes.entry import forecast_inputs

    u = pd.concat(
        [
            ballot(1, 1, ["One", "Two"], ["B", "C"]),
            ballot(2, 1, ["Three", "One"], ["A", "B"]),
            ballot(2, 2, ["Four", "Five"], ["A", "IND"]),
            ballot(3, 1, ["Six", "Seven"], ["C", "A"]),
        ],
        ignore_index=True,
    )
    z = forecast_inputs(u)
    assert list(z.row_id) == [31]
    assert z.iloc[0].winner2 == 0
    assert z.iloc[0].balance == pytest.approx(100 * (980 - 450) / 1880)
    assert z.iloc[0].swing == pytest.approx(100 * ((980 - 450) / 1880 + 490 / 940))
    assert z.iloc[0].combined == 94
    u.loc[u.Assembly_No == 3, "Year"] = 2001
    assert forecast_inputs(u).empty


def test_forecast_excludes_recent_and_future_outcomes():
    from candidate_namesakes.entry import predict_margins

    z = pd.DataFrame(
        {
            "row_id": range(12),
            "Year": list(range(1970, 1982)),
            "actual": [10.0] * 9 + [90.0, 80.0, 70.0],
        }
    )
    # At the training mean, OLS with an intercept predicts the mean outcome.
    cols = ["gap", "log_gap", "combined", "balance", "swing", "general", "state_gap"]
    z[cols] = np.random.default_rng(87).normal(size=(12, len(cols)))
    z.loc[11, cols] = z.loc[:9, cols].mean()
    a = predict_margins(z)
    assert a.loc[10, "forecast"] == pytest.approx(10)
    assert a.loc[11, "forecast"] == pytest.approx(18)
    z.loc[z.Year >= 1979, "actual"] = 0
    b = predict_margins(z)
    for col in ["benchmark", "forecast"]:
        assert a.loc[10, col] == pytest.approx(b.loc[10, col])
        assert a.loc[11, col] != pytest.approx(b.loc[11, col])
