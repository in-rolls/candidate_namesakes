import pandas as pd
import pytest

from candidate_namesakes.bihar_robustness import (
    same_position,
    shared_word,
    winner_pairs,
)


def test_common_word():
    assert shared_word("GAURAV SINHA", "GAURAV RAI")
    assert shared_word("RAM SINHA", "SITA SINHA")
    assert shared_word("आरति देबि", "सीता देबि")
    assert not shared_word("A RAM", "A SHYAM")
    assert not shared_word("RAM", "RAMA")


def test_winner_order_and_uniqueness():
    sample = pd.DataFrame(
        dict(row_id=[1, 1], candidate_id=["a", "b"], winner_id=["w", "w"]),
        index=[3, 8],
    )
    p = pd.DataFrame(
        dict(
            row_id=[1, 1, 1],
            candidate_id_a=["w", "a", "a"],
            candidate_id_b=["b", "b", "w"],
            pair_id=[4, 5, 6],
        )
    )
    assert winner_pairs(sample, [p]).pair_id.to_dict() == {3: 6, 8: 4}
    for batches in ([p, p], [p.head(2)]):
        with pytest.raises(ValueError, match="one winner"):
            winner_pairs(sample, batches)


def test_position_is_literal():
    assert same_position("GAURAV SINHA", "GAURAV RAI", 0)
    assert same_position("RAM SINHA", "SITA SINHA", -1)
    assert not same_position("A SINHA", "A RAI", 0)
    assert not same_position("RAM SINHA", "SITA RAM", -1)
