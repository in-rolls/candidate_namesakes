"""Which party candidates face independent namesakes at nomination?"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyfixest as pf
import statsmodels.api as sm
from tabulate import tabulate

from candidate_namesakes import plotstyle

SEAT = ["election", "State_Name", "DelimID", "Constituency_No"]
POLL = SEAT + ["Assembly_No"]
WAVE = ["election", "State_Name", "Assembly_No", "Year"]
OUTCOMES = {
    "close": "Close",
    "exact": "Exact",
    "multiple": "Multiple close",
    "broad": "Look-alike",
    "excess": "Excess spelling",
}


def previous_contests(u):
    """Link adjacent terms only, within one delimitation period."""
    leaders = u[u.Position.isin([1, 2])].dropna(subset=POLL)
    # Some raw contests have duplicate positions. Never choose one arbitrarily.
    leaders = leaders[~leaders.duplicated(POLL + ["Position"], keep=False)]
    first = leaders[leaders.Position == 1]
    second = leaders[leaders.Position == 2]
    prev = first.merge(second, on=POLL + ["row_id"], suffixes=("", "_two"))
    prev = prev[
        (prev.Party != "IND")
        & (prev.Party_two != "IND")
        & prev.Party_ID.notna()
        & prev.Party_ID_two.notna()
        & (prev.Party_ID != prev.Party_ID_two)
        & (prev.Votes >= prev.Votes_two)
    ].copy()
    prev["gap"] = 100 * (prev.Votes - prev.Votes_two) / prev.Valid_Votes
    prev["combined"] = 100 * (prev.Votes + prev.Votes_two) / prev.Valid_Votes
    prev["Assembly_No"] += 1
    return prev[POLL + ["Party_ID", "Party_ID_two", "gap", "combined"]].rename(
        columns={"Party_ID": "winner", "Party_ID_two": "runner"}
    )


def forecast_inputs(u):
    """Lag all predictors. A current result is only a label for later training."""
    term = ["State_Name", "election", "Assembly_No"]
    elections = u.groupby(term).Year.max()
    shares = 100 * u[u.Party.ne("IND")].groupby(term + ["Party_ID"]).Votes.sum()
    shares = shares / u.groupby(term).Votes.sum()
    prev = previous_contests(u)
    # previous_contests already advanced Assembly_No to the forecast term.
    for lag in (1, 2):
        keys = prev[term].copy()
        keys["Assembly_No"] -= lag
        prev[f"year{lag}"] = elections.reindex(
            pd.MultiIndex.from_frame(keys)
        ).to_numpy()
        for role in ("winner", "runner"):
            idx = pd.MultiIndex.from_frame(keys.assign(Party_ID=prev[role]))
            prev[f"{role}{lag}"] = shares.reindex(idx, fill_value=0).to_numpy()

    prev["swing"] = (prev.winner1 - prev.winner2) - (prev.runner1 - prev.runner2)
    prev["balance"] = prev.winner1 - prev.runner1
    prev["state_gap"] = prev.groupby(term).gap.transform("mean")
    now = u[POLL + ["row_id", "Year"]].drop_duplicates()
    z = now.merge(prev, on=POLL, validate="many_to_one")
    z = z[(z.year2 < z.year1) & (z.year1 <= z.Year - 2)].copy()
    z["general"] = z.election.eq("lok_sabha").astype(int)
    z["log_gap"] = np.log1p(z.gap)
    top = u[u.Position.isin([1, 2])].drop_duplicates(["row_id", "Position"], keep=False)
    votes = top.pivot(index="row_id", columns="Position", values="Votes")
    total = top[top.Position == 1].set_index("row_id").Valid_Votes
    z["actual"] = z.row_id.map(100 * (votes[1] - votes[2]) / total)
    return z


def predict_margins(z, first_year=1980):
    """Expanding-window OLS, leaving a full calendar year before every poll."""
    baseline = ["gap", "log_gap"]
    full = baseline + ["combined", "balance", "swing", "state_gap", "general"]
    z = z.copy()
    for year in sorted(z.loc[z.Year >= first_year, "Year"].unique()):
        train = z[(z.Year <= year - 2) & z.actual.between(0, 100)]
        test = z.Year == year
        for name, cols in [("benchmark", baseline), ("forecast", full)]:
            model = sm.OLS(
                train.actual, sm.add_constant(train[cols], has_constant="add")
            ).fit()
            design = sm.add_constant(z.loc[test, cols], has_constant="add")
            z.loc[test, name] = model.predict(design).clip(0, 100)
    return z[z.Year >= first_year].set_index("row_id")


def spelling_excess(u):
    """Observed matching pairs less expected pairs per candidate, in percent."""
    d = u[WAVE + ["row_id", "name_spelling", "Party"]].copy()
    d["key"] = d.name_spelling.str.replace(" ", "", regex=False)
    d["ind"] = (d.Party == "IND") & d.key.notna()

    def counts(keys):
        return d.groupby(keys).ind.transform("sum")

    total = counts(WAVE)
    here = counts(["row_id"])
    matches = counts(["row_id", "key"])
    elsewhere = counts(WAVE + ["key"]) - matches
    # A single-seat state has no comparison pool. Zero is not an estimate.
    rate = elsewhere / (total - here).replace(0, np.nan)
    return 100 * (matches - here * rate)


def entry_sample(u, pairs):
    """One row per current party candidate, including ballots with no IND."""
    party = u.Party.notna() & (u.Party != "IND") & u.Party_ID.notna()
    cols = POLL + ["Year", "row_id", "candidate_id", "Party_ID", "pid"]
    x = u.loc[party, cols].copy()
    x["excess"] = spelling_excess(u).loc[party]
    x = x.merge(previous_contests(u), on=POLL, validate="many_to_one")
    x["lead"] = (x.Party_ID == x.winner) | (x.Party_ID == x.runner)
    x = x[x.groupby("row_id").lead.transform("nunique") == 2].copy()
    ids = u.loc[u.Party == "IND", "candidate_id"]
    a, b = pairs.candidate_id_a, pairs.candidate_id_b
    # Pair storage is unordered. Each independent counts at most once per target.
    links = pd.concat(
        [
            pd.DataFrame({"target": j, "ind": i, "tier": pairs.level})[i.isin(ids)]
            for i, j in [(a, b), (b, a)]
        ]
    )
    exact = links.tier.isin(["exact", "spelling", "alias"])
    close = exact | links.tier.eq("initials")
    n = links[close].groupby("target").ind.nunique()
    x["close"] = 100 * x.candidate_id.isin(n.index)
    x["multiple"] = 100 * x.candidate_id.isin(n[n >= 2].index)
    x["exact"] = 100 * x.candidate_id.isin(links.target[exact])
    x["broad"] = 100 * x.candidate_id.isin(links.target[links.tier == "lookalike"])
    x["seat"] = x.groupby(SEAT).ngroup()
    x["wave"] = x.groupby(WAVE).ngroup()
    return x


def targeting_gaps(x):
    """Give each ballot one vote regardless of the number of parties."""
    keys = ["row_id", "seat", "wave", "gap", "lead"]
    means = x.groupby(keys)[list(OUTCOMES)].mean().unstack()
    d = means.xs(True, level=1, axis=1) - means.xs(False, level=1, axis=1)
    d = d.reset_index()
    d["ten"] = d.gap / 10
    return d


def entry_outputs(u, pairs, results, tabs, figs):
    x = entry_sample(u, pairs)
    d = targeting_gaps(x)
    # Forecast on all available returns before selecting ballots by name quality.
    z = predict_margins(forecast_inputs(results))
    matched = d.join(
        z[["forecast", "benchmark", "actual", "Year"]], on="row_id", how="inner"
    )
    matched["expected"] = matched.forecast / 10
    scores = matched.dropna(subset=["actual"])
    audit = z.loc[
        matched.row_id,
        POLL
        + [
            "Year",
            "year1",
            "year2",
            "gap",
            "combined",
            "balance",
            "swing",
            "state_gap",
            "benchmark",
            "forecast",
            "actual",
        ],
    ]
    audit.join(matched.set_index("row_id")[["close"]]).sort_index().to_csv(
        tabs / "forecasts.csv", float_format="%.6f"
    )
    metrics = {}
    for sample, period in [(scores, "All"), (scores[scores.Year > 1980], "Later")]:
        metrics["score" + period] = f"{len(sample):,}"
        for col in ["gap", "benchmark", "forecast"]:
            rmse = np.sqrt(((sample.actual - sample[col]) ** 2).mean())
            metrics[col + period] = f"{rmse:.2f}"
    # The same person can run in several seats. Hold the person-seat pair fixed.
    repeat = x.dropna(subset=["pid"]).copy()
    repeat["person"] = repeat.groupby(["seat", "pid"]).ngroup()
    repeat["lead"] = repeat.lead.astype(float)
    repeat["margin_lead"] = repeat.lead * repeat.gap / 10
    within = pf.feols(
        "close ~ lead + margin_lead | row_id + person", repeat, vcov={"CRV1": "seat"}
    )
    rows = []

    def estimates(label, data, term, effects=""):
        cells = []
        for y in OUTCOMES:
            rhs = "1" if term == "Intercept" else term
            fit = pf.feols(
                f"{y} ~ {rhs}{effects}", data, vcov={"CRV1": "seat"}, fixef_rm="none"
            )
            cells.append(
                rf"\makecell{{{fit.coef()[term]:.3f} \\ ({fit.se()[term]:.3f})}}"
            )
        rows.append([label] + cells)

    def counts(data):
        rows.append(["Ballots"] + [f"{data[y].count():,}" for y in OUTCOMES])

    effects = " | wave + seat"
    estimates("Mean gap", d, "Intercept")
    estimates("Prior margin", d, "ten")
    estimates("With election effects", d, "ten", " | wave")
    estimates("Also seat effects", d, "ten", effects)
    counts(d)
    estimates("Prior, matched sample", matched, "ten", effects)
    estimates("Forecast", matched, "expected")
    estimates("With both effects", matched, "expected", effects)
    counts(matched)
    early = targeting_gaps(x[x.Year < 2023])
    early_fit = pf.feols(
        "close ~ ten | wave + seat", early, vcov={"CRV1": "seat"}, fixef_rm="none"
    )

    tex = tabulate(
        rows,
        headers=[""] + list(OUTCOMES.values()),
        tablefmt="latex_raw",
        colalign=["left"] + ["center"] * 5,
    )
    (tabs / "entry.tex").write_text(tex)
    plot_entry(d, matched, figs)
    return {
        **metrics,
        "entryWithin": f"{within.coef()['margin_lead']:.3f}",
        "entryWithinSE": f"{within.se()['margin_lead']:.3f}",
        "entryEarly": f"{early_fit.coef()['ten']:.3f}",
        "entryEarlySE": f"{early_fit.se()['ten']:.3f}",
        "entryN": f"{len(d):,}",
        "entrySeats": f"{d.seat.nunique():,}",
        "entryFirst": str(x.Year.min()),
        "entryLast": str(x.Year.max()),
        "entryLead": f"{x[x.lead].groupby('row_id').close.mean().mean():.2f}",
        "entryOther": f"{x[~x.lead].groupby('row_id').close.mean().mean():.2f}",
    }


def plot_entry(d, matched, figs):
    plotstyle.apply()
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.1), sharey=True)
    for ax, data, col, title in [
        (axes[0], d, "gap", "Previous margin"),
        (axes[1], matched, "forecast", "Predicted margin"),
    ]:
        points = []
        for _, g in data.groupby(pd.qcut(data[col], 10), observed=True):
            fit = pf.feols("close ~ 1", g, vcov={"CRV1": "seat"})
            points.append((g[col].mean(), fit.coef().iloc[0], fit.se().iloc[0]))
        plotstyle.interval_bars(ax, *np.array(points).T, width=5)
        ax.set_xlabel("Margin (percentage points)")
        ax.axhline(0, color="0.4", lw=0.8)
        plotstyle.tidy(ax, title)
    axes[0].set_ylabel("Close-name gap (percentage points)")
    fig.tight_layout()
    fig.savefig(figs / "entry.png", dpi=220)
    plt.close(fig)
