import pytest

from candidate_namesakes.pairs import differing_word_similarity, is_kept, score


def test_shared_words_are_set_aside():
    assert differing_word_similarity("ANIL KUMAR SINGH", "NIRMAL KUMAR SINGH") < 0.5
    assert differing_word_similarity("RANJU DEBI", "SANJU DEBI") == pytest.approx(0.8)


def test_spaces_do_not_make_two_names():
    assert score("राज कुमार सहनि", "राजकुमार सहनि")[0]


def test_a_name_inside_a_longer_one_is_contained():
    same, initials, contained, similarity, _ = score("MADAN RAI", "MADAN KISOR RAI")
    assert not same and not initials and contained and similarity is None
    assert is_kept(same, initials, contained, similarity)


def test_word_order_does_not_matter():
    assert score("N SUBRAMANIAN", "SUBRAMANIAN N")[0]


def test_names_that_differ_only_in_initials():
    assert score("K MURTI", "S MURTI")[1]
    assert score("A K MURTI", "MURTI")[1]
    assert not score("K MURTI", "K RAMES")[1]


def test_names_with_nothing_in_common_share_no_word():
    assert not score("BEBI SINA", "SIMA DEBI")[4]
    assert score("कलाम", "सलाम")[4]


def test_unlike_names_are_dropped():
    assert not is_kept(*score("RAM KUMAR", "SURES PRASAD")[:4])


def test_different_names_with_shared_initials_are_not_lookalikes():
    similarity = score("K MURALIDARAN", "M K SASIDARAN")[3]
    assert similarity is None or similarity < 0.7


def test_alias_match():
    from types import SimpleNamespace as Row

    from candidate_namesakes.pairs import alias_match

    one = Row(name_spelling="MANOJ KUMAR", name_alias_keys=["MANOJ SAH"])
    two = Row(name_spelling="MANOJ SAH", name_alias_keys=[])
    three = Row(name_spelling="RAJU SAH", name_alias_keys=[])
    assert alias_match(one, two) and not alias_match(one, three)


def test_one_full_word_and_an_initial():
    from candidate_namesakes.names import fold

    a, b = fold("PANNEERSELVAM O"), fold("PANNERSELVAM O")
    assert score(a, b)[4] and score(a, b)[3] >= 0.7
    assert score(fold("PANNEERSELVAM O"), fold("PANNIR SELVAM M"))[1]


@pytest.mark.parametrize(
    "one, two, expected",
    [
        ("Kanhiya Lal S/o Goutam Lal", "Kanhaiyalal S/o Amritlal", True),
        ("PARSHURAM S/O RAM ASRE", "PARASHU RAM S/O ALGU", True),
        ("RAMPAL", "RAM LAL", False),
        ("KANHIYALAL", "KANIYA LAL", False),
        ("RAMU", "R AM", False),
        ("S.S/O SOHANLAL", "S.SONCHA", False),
    ],
)
def test_split_spelling_in_published_match_tier(one, two, expected):
    import pandas as pd

    from candidate_namesakes.names import add_name_columns
    from candidate_namesakes.pairs import build_pairs
    from candidate_namesakes.tcpd import tier

    candidates = pd.DataFrame(
        {"candidate_name": [one, two], "candidate_id": [1, 2], "row_id": [1, 1]}
    ).assign(is_duplicate_record=False)
    candidates = add_name_columns(candidates, "candidate_name", False)
    for frame in (candidates, candidates.iloc[::-1]):
        levels = tier(build_pairs(frame)).dropna().tolist()
        assert levels == (["lookalike"] if expected else [])
