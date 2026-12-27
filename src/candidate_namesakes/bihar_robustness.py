"""Compare winner resemblance rules on the paper's Bihar sample."""

import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from candidate_namesakes import econometrics as e
from candidate_namesakes.robustness import DEST, OUT, within_limits


def winner_pairs(sample, batches):
    """Match either ordering and require exactly one comparison per candidate."""
    winners = sample.set_index("candidate_id").winner_id
    if not winners.index.is_unique:
        raise ValueError("Repeated candidate in Bihar sample")
    selected = []
    for p in batches:
        a, b = p.candidate_id_a, p.candidate_id_b
        for cid, other in ((a, b), (b, a)):
            mask = cid.map(winners).eq(other)
            selected.append(p.loc[mask].assign(candidate_id=cid[mask]))
    pairs = pd.concat(selected).set_index("candidate_id")
    if not pairs.index.is_unique or len(pairs) != len(sample):
        raise ValueError("Expected one winner pair per candidate")
    aligned = pairs.loc[sample.candidate_id].set_axis(sample.index)
    pd.testing.assert_series_equal(aligned.row_id, sample.row_id, check_dtype=False)
    return aligned


def shared_word(a, b):
    return any(len(w) > 1 for w in set(a.split()).intersection(b.split()))


def same_position(a, b, position):
    left = a.split()[position]
    return len(left) > 1 and left == b.split()[position]


def rules(p, a, b):
    score = p.differing_word_similarity.where(p.shares_a_word)
    base = score.ge(0.7)
    yield "similarity70", base
    strict = base.copy()
    strict.loc[base] = [
        within_limits(x, y) for x, y in zip(a[base], b[base], strict=True)
    ]
    yield "word_limits", strict
    yield "similarity60", score.ge(0.6)
    yield "similarity80", score.ge(0.8)
    yield "whole70", p.folded_distance.le(0.3)
    yield "shared_word", pd.Series(
        [shared_word(x, y) for x, y in zip(a, b, strict=True)], index=a.index
    )

    for label, position in (("first_word", 0), ("last_word", -1)):
        yield label, pd.Series(
            [same_position(x, y, position) for x, y in zip(a, b, strict=True)],
            index=a.index,
        )


def main():
    e.TABS = DEST / "bihar"
    e.TABS.mkdir(parents=True, exist_ok=True)
    d = e._bihar_sample(json.loads(Path("data/source.json").read_text()))
    e._bihar_results(d)
    if (e.TABS / "bihar.tex").read_bytes() != Path("tabs/bihar.tex").read_bytes():
        raise ValueError("Bihar baseline changed")
    print("Reproduced Bihar table", len(d), d.row_id.nunique(), flush=True)
    batches = pq.ParquetFile(OUT / "local_pairs.parquet").iter_batches(200000)
    p = winner_pairs(d, (batch.to_pandas() for batch in batches))
    names = pd.read_parquet(
        OUT / "local_candidates.parquet",
        columns=["candidate_id", "name_spelling"],
        filters=[("state", "=", "Bihar"), ("eligible", "=", True)],
    )
    other = d.winner_id.map(names.set_index("candidate_id").name_spelling)
    if other.isna().any():
        raise ValueError("Missing winner name")
    fixed = d.like_winner.isin(["same name", "alias", "contained", "initials differ"])
    regs = ["b_same", "b_contained", "b_look", "log_name_freq"]
    rows = []
    for rule, mask in rules(p, d.name_spelling, other):
        d["b_look"] = (mask & ~fixed).astype(float)
        if rule in ("similarity60", "similarity80"):
            expected = d.b_sim8 + (d.b_sim6 if rule == "similarity60" else 0)
            pd.testing.assert_series_equal(d.b_look, expected, check_names=False)
        for outcome in e.OUTCOMES:
            fit = e._fit(d, outcome, regs, poisson=outcome == "Votes")
            for term in regs[:3]:
                rows.append(
                    dict(
                        rule=rule,
                        outcome=outcome,
                        term=term,
                        candidates=int(d[term].sum()),
                        estimate=fit.coef()[term],
                        se=fit.se()[term],
                    )
                )
        print(rule, int(d.b_look.sum()), flush=True)
        pd.DataFrame(rows).to_csv(e.TABS / "estimates.csv", index=False)


if __name__ == "__main__":
    main()
