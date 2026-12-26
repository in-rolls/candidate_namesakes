import json
from itertools import combinations

import pandas as pd
import pytest

from candidate_namesakes import all_pairs as ap
from candidate_namesakes import rate_all_pairs as muse


def sample():
    return pd.DataFrame(
        dict(
            row_id=["1", "2", "1", "1", "2", "1", "3"],
            candidate_id=list("abcdefg"),
            candidate_name=["Uma", "Zara", "Uma", "Zara", "Uma", None, "Solo"],
            name_exact=["UMA", "ZARA", "UMA", "ZARA", "UMA", None, "SOLO"],
            name_spelling=["UMA", "ZARA", "UMA", "ZARA", "UMA", None, "SOLO"],
            name_alias_keys=[[]] * 7,
            eligible=[True] * 5 + [False, True],
        )
    )


def test_all_not_only_near_pairs(tmp_path):
    for family in ap.FAMILIES:
        sample().to_parquet(tmp_path / f"{family}_candidates.parquet", index=False)
    ap.prepare(tmp_path)
    for family in ap.FAMILIES:
        ap.write_scores(tmp_path, family)
    ap.finish(tmp_path)
    data = pd.read_parquet(tmp_path / "local_pairs.parquet")
    expected = set(combinations("acd", 2)) | {("b", "e")}
    assert set(zip(data.candidate_id_a, data.candidate_id_b, strict=True)) == expected
    assert data.is_same_exact.sum() == 1
    assert data.smart_distance.gt(0.5).any()
    assert data.smart_distance.between(0, 1).all()
    lookup = pd.read_parquet(tmp_path / "muse_inputs.parquet")
    assert len(lookup) == 2
    assert data.pair_id.isin(lookup.pair_id).all()
    assert data.loc[~data.is_same_exact, "pair_id"].nunique() == 1
    assert (
        json.loads((tmp_path / "manifest.json").read_text())["distinct_printed_pairs"]
        == 2
    )


def test_unshared_distance_fallback():
    f = pd.DataFrame(
        dict(differing_word_similarity=[None, 0.8], folded_distance=[0.3, 0.1])
    )
    assert ap.distances(f).smart_distance.tolist() == pytest.approx([0.3, 0.2])


def test_duplicate_id_fails():
    with pytest.raises(ValueError, match="duplicate"):
        ap.indices(sample().assign(candidate_id="same"))


def test_metered_ratings_resume_by_pair_without_client(tmp_path, monkeypatch):
    frame = pd.DataFrame(
        dict(
            pair_id=[1, 2],
            candidate_name_a=["ANIL", "A"],
            candidate_name_b=["ANIL", "B"],
        )
    )
    path = tmp_path / "muse_inputs.parquet"
    frame.to_parquet(path, index=False)
    meta = {"files": {path.name: {"sha256": muse.sha256(path)}}}
    (tmp_path / "manifest.json").write_text(json.dumps(meta))

    class Fake:
        def complete(self, *args, **kwargs):
            items = json.loads(args[0][1]["content"])
            return {
                "results": [
                    dict(id=r["id"], confusion=3 if r["names"][0] == "ANIL" else 0)
                    for r in reversed(items)
                ]
            }

        def spend(self):
            return {}

    monkeypatch.setattr(muse, "Client", lambda *a, **kw: Fake())
    muse.run(tmp_path, tmp_path / "ratings", 1, 1)
    monkeypatch.setattr(muse, "Client", None)
    muse.run(tmp_path, tmp_path / "ratings", 1, 1)
    df = pd.read_parquet(next((tmp_path / "ratings").rglob("*.parquet")))
    assert df.set_index("pair_id").muse_confusion.to_dict() == {1: 3, 2: 0}
    with pytest.raises(ValueError):
        muse.run(tmp_path, tmp_path / "ratings", float("inf"), 1)


def test_duplicate_answer_is_not_a_rating():
    class Bad:
        def complete(self, *args, **kwargs):
            return {"results": [{"id": 0, "confusion": 1}] * 2}

    with pytest.raises(ValueError, match="duplicate"):
        muse.rate(
            Bad(),
            pd.DataFrame(
                dict(candidate_name_a=["X", "Y"], candidate_name_b=["P", "Q"])
            ),
        )
