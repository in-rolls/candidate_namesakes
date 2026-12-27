import pandas as pd

from candidate_namesakes.robustness import alternatives, split_groups, within_limits


def test_limits():
    assert not within_limits("UMA DEVI", "SUMA DEVI")
    assert within_limits("SITA DEVI", "SIMA DEVI")
    assert not within_limits("SITA DEVI", "SOMA DEVI")
    assert not within_limits("SITA KUMAR RAM", "SIMA RAM")
    assert not within_limits("ABCD EFGH IJKL", "ABCE EFGI IJKM")


def test_special_tiers_fixed():
    frame = pd.DataFrame(
        dict(
            is_same_exact=[True, False, False],
            is_same_spelling=[True, False, False],
            is_alias_match=[False] * 3,
            is_same_except_initials=[True, True, False],
            is_contained=[True] * 3,
            differing_word_similarity=[0.0] * 3,
            shares_a_word=[True] * 3,
            folded_distance=[0.9] * 3,
            candidate_id_a=[1] * 3,
            candidate_id_b=[2] * 3,
        )
    )
    for _, levels in alternatives(frame, pd.Series(dtype=str)):
        assert levels.tolist() == ["exact", "initials", "lookalike"]


def test_split_groups():
    old = pd.Series(["lookalike", "unlike", "lookalike", "exact", "unlike"])
    new = pd.Series(["lookalike", "lookalike", "unlike", "exact", "unlike"])
    groups = split_groups(old, new)
    assert {key: list(old[mask].index) for key, mask in groups.items()} == {
        "both": [0],
        "added": [1],
        "dropped": [2],
    }
