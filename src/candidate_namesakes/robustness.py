"""Vary the legislative look-alike definition on a fixed analysis sample."""

import json
from pathlib import Path

import pandas as pd
from rapidfuzz.distance import Levenshtein

from candidate_namesakes import econometrics as e
from candidate_namesakes.all_pairs import OUT
from candidate_namesakes.entry import entry_sample, targeting_gaps
from candidate_namesakes.pairs import differing_words
from candidate_namesakes.tcpd import tier

DEST = Path("data/build/robustness")
KEY = ["row_id", "candidate_id_a", "candidate_id_b"]


def within_limits(a, b):
    """Conservative sensitivity rule on sorted, folded residual words."""
    left, right = (
        sorted(w for w in side.elements() if len(w) > 1)
        for side in differing_words(a, b)
    )
    if not left or len(left) != len(right):
        return False
    total = 0
    for x, y in zip(left, right, strict=True):
        edits = Levenshtein.distance(x, y)
        if edits > min(2, min(len(x), len(y)) // 4):
            return False
        total += edits
    return total <= 2


def alternatives(p, names):
    base = tier(p)
    fixed = base.notna() & (base.ne("lookalike") | p.is_contained)
    marginal = base.eq("lookalike").fillna(False) & ~fixed
    yield "published", base
    strict = base.copy()
    selected = p[marginal]
    strict.loc[marginal] = [
        "lookalike" if within_limits(a, b) else pd.NA
        for a, b in zip(
            selected.candidate_id_a.map(names),
            selected.candidate_id_b.map(names),
            strict=True,
        )
    ]
    yield "word_limits", strict
    for rule, mask in [
        ("similarity60", p.shares_a_word & p.differing_word_similarity.ge(0.6)),
        ("similarity80", p.shares_a_word & p.differing_word_similarity.ge(0.8)),
        ("whole70", p.folded_distance.le(0.3)),
    ]:
        labels = base.where(fixed)
        labels.loc[~fixed & mask] = "lookalike"
        yield rule, labels


def inputs():
    p = pd.read_parquet(OUT / "legislative_pairs.parquet")
    keep = (
        tier(p).notna()
        | p.folded_distance.le(0.3)
        | (p.shares_a_word & p.differing_word_similarity.ge(0.6))
    )
    return p[keep].copy()


def split_groups(old, new):
    """Partition candidates by their strongest match to any eligible target."""
    a, b = old.eq("lookalike"), new.eq("lookalike")
    return {"both": a & b, "added": b & ~a, "dropped": a & ~b}


def marginal_estimates(reference, labeled, rule):
    d = labeled.copy()
    regs = ["t_exact", "t_init", "m_exact", "m_init", "log_name_freq"]
    for prefix, col in (("t_", "like_leader"), ("m_", "like_minor_party")):
        groups = split_groups(reference[col], d[col])
        for group, mask in groups.items():
            if mask.any():
                d[prefix + group] = mask.astype(float)
                regs.append(prefix + group)
    terms = [t for t in regs if t in ("t_both", "t_added", "t_dropped")]
    for outcome in ("rank_pct", "log_votes"):
        fit = e._fit(d, outcome, regs)
        # A shared intercept for all three groups makes each extra indicator
        # a direct contrast with retained matches, including their covariance.
        contrast = d.assign(t_both=d[terms].sum(axis=1))
        delta = e._fit(contrast, outcome, regs)
        for term in terms:
            yield dict(
                rule=rule,
                outcome=outcome,
                group=term[2:],
                candidates=int(d[term].sum()),
                estimate=fit.coef()[term],
                se=fit.se()[term],
                difference=delta.coef()[term] if term != "t_both" else None,
                difference_se=delta.se()[term] if term != "t_both" else None,
            )


def analyze():
    p = inputs()
    names = (
        pd.read_parquet(
            OUT / "legislative_candidates.parquet",
            columns=["candidate_id", "name_spelling"],
        )
        .set_index("candidate_id")
        .name_spelling
    )
    if not names.index.is_unique:
        raise ValueError("Candidate IDs must be unique")
    release = pd.read_parquet("data/release/tcpd/name_pairs.parquet")
    usable, original, _ = e._prepare_tcpd(
        json.loads(Path("data/source.json").read_text())
    )
    reference = e._sample(original[original.Position > 2])
    rows = []
    scenarios = []
    marginal = []
    for rule, labels in alternatives(p, names):
        pairs = p[KEY].assign(level=labels).dropna()
        if rule == "published":
            pd.testing.assert_series_equal(
                pairs.set_index(KEY).level.sort_index(),
                release.set_index(KEY).level.sort_index(),
                check_dtype=False,
            )
        ind = e._attach_pairs(usable, pairs)
        d = e._sample(ind[ind.Position > 2])
        pd.testing.assert_series_equal(d.candidate_id, reference.candidate_id)
        e.TABS = DEST / rule
        e.TABS.mkdir(parents=True, exist_ok=True)
        fits, labeled = e.confusion_table(d)
        if rule == "published":
            pd.testing.assert_series_equal(d.like_leader, reference.like_leader)
        else:
            marginal.extend(marginal_estimates(reference, labeled, rule))
            pd.DataFrame(marginal).to_csv(DEST / "marginal.csv", index=False)
        transfers, n, _ = e.overturn_table(usable, ind, fits)
        for row in transfers:
            scenarios.append(dict(rule=rule, denominator=n, **row))
        pd.DataFrame(scenarios).to_csv(DEST / "transfers.csv", index=False)
        if rule == "published":
            for table in ("confusion.tex", "overturn.tex"):
                if (e.TABS / table).read_bytes() != (Path("tabs") / table).read_bytes():
                    raise ValueError(f"Baseline changed in {table}")
        gaps = targeting_gaps(entry_sample(usable, pairs))
        for key in ("close", "broad"):
            fits["entry_" + key] = e.pf.feols(
                f"{key} ~ 1", gaps, vcov={"CRV1": "seat"}, fixef_rm="none"
            )
        for trend in (False, True):
            for outcome in ("rank_pct", "log_votes"):
                fits[f"photo_{outcome}_trend{int(trend)}"] = e._photo_fit(
                    labeled, outcome, labeled.post2015, trend=trend
                )
        for outcome, fit in fits.items():
            for term in fit.coef().index:
                rows.append(
                    dict(
                        rule=rule,
                        pairs=len(pairs),
                        candidates=len(d),
                        contests=d.row_id.nunique(),
                        look=int(labeled.t_look.sum()),
                        changed=int((d.like_leader != reference.like_leader).sum()),
                        outcome=outcome,
                        term=term,
                        estimate=fit.coef()[term],
                        se=fit.se()[term],
                    )
                )
        pd.DataFrame(rows).to_csv(DEST / "estimates.csv", index=False)
        print(rule, len(pairs), int(labeled.t_look.sum()), flush=True)
        del fits, fit


if __name__ == "__main__":
    analyze()
