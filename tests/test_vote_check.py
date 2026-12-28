"""Contest support for the vote-share comparison."""

import pandas as pd
import pytest

from candidate_namesakes.check_votes import within_contest_fit


def test_uncertainty_requires_multiple_informative_contests():
    frame = pd.DataFrame(
        {
            "row_id": [1, 1, 2, 2, 3, 3, 4],
            "vote_share_pct": [12, 10, 11, 10, 18, 10, 22],
            "match": [
                "same name",
                "unlike",
                "same name",
                "unlike",
                "alias",
                "unlike",
                "alias",
            ],
        }
    )
    result = within_contest_fit(frame, "match").set_index("level")
    assert result.loc["same name", "std_error"] > 0
    assert result.loc["alias", "vote_share_gap_pct"] == pytest.approx(8)
    assert pd.isna(result.loc["alias", "std_error"])
