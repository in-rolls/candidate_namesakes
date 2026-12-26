"""All candidate pairs on each ballot. No minimum resemblance and no API calls."""

import json
from collections import namedtuple
from contextlib import ExitStack
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from rapidfuzz.distance import Levenshtein

from candidate_namesakes.count_namesakes import load
from candidate_namesakes.pairs import alias_match, score
from candidate_namesakes.tcpd import read_tcpd

Name = namedtuple("Name", "name_spelling name_alias_keys")
OUT = Path("data/build/all_pairs")
FIELDS = [
    "row_id",
    "candidate_id",
    "candidate_name",
    "name_exact",
    "name_spelling",
    "name_alias_keys",
    "is_duplicate_record",
]


def candidates(source, family):
    if family == "local":
        frame = load(source)
        fields = ["state", "year", "tier", "election_type"]
    elif family == "legislative":
        frame = read_tcpd(source)
        fields = ["State_Name", "Year", "election", "names_abbreviated"]
    else:
        raise ValueError(family)
    data = frame[FIELDS + fields].copy()
    data["eligible"] = ~data.is_duplicate_record & data.name_exact.notna()
    return data


def indices(data):
    """Upper triangle within each ballot, preserving the original row order."""
    valid = data.loc[data.eligible]
    if (
        valid.candidate_id.isna().any()
        or valid.duplicated(["row_id", "candidate_id"]).any()
    ):
        raise ValueError("Missing or duplicate candidate identifiers")
    if valid.row_id.isna().any() or valid.name_spelling.isna().any():
        raise ValueError("Eligible row lacks contest or spelling")
    groups = valid.groupby("row_id", sort=False).indices
    size = sum(len(ids) * (len(ids) - 1) // 2 for ids in groups.values())
    left = np.empty(size, dtype=np.int64)
    right = np.empty_like(left)
    pos = 0
    for ids in groups.values():
        if len(ids) < 2:
            continue
        a, b = triangle(len(ids))
        end = pos + len(a)
        left[pos:end] = ids[a]
        right[pos:end] = ids[b]
        pos = end
    if pos != size:
        raise ValueError("Pair count differs from the sum of n choose 2")
    return valid.reset_index(drop=True), left, right


@lru_cache(maxsize=64)
def triangle(n):
    return np.triu_indices(n, 1)


def prepare(out):
    """Cache by unordered printed strings only, without folding different names."""
    families = FAMILIES
    raw = [
        pd.read_parquet(out / f"{k}_candidates.parquet", columns=["candidate_name"])
        for k in families
    ]
    names = pd.Index(
        pd.concat(raw, ignore_index=True).candidate_name.dropna().unique()
    ).sort_values()
    width = len(names)
    if width**2 > np.iinfo(np.int64).max:
        raise OverflowError("Name index is too large")
    codes = []
    for family in families:
        data = pd.read_parquet(
            out / f"{family}_candidates.parquet",
            columns=[
                "row_id",
                "candidate_id",
                "candidate_name",
                "name_spelling",
                "eligible",
            ],
        )
        people, a, b = indices(data)
        ids = names.get_indexer(people.candidate_name)
        if (ids < 0).any():
            raise ValueError("Missing printed name")
        x, y = ids[a], ids[b]
        code = np.minimum(x, y) * width + np.maximum(x, y)
        codes.append(np.unique(code))
        pd.DataFrame({"left": a, "right": b, "pair_id": code}).to_parquet(
            out / f"{family}_index.parquet", index=False
        )
        print(family, len(code), len(codes[-1]), flush=True)
    ids, counts = np.unique(np.concatenate(codes), return_counts=True)
    print("both sources", len(ids), "shared", (counts == 2).sum(), flush=True)
    pd.DataFrame(
        {
            "pair_id": ids,
            "candidate_name_a": names.take(ids // width),
            "candidate_name_b": names.take(ids % width),
        }
    ).to_parquet(out / "muse_inputs.parquet", index=False)


def measures(people, index):
    left = index.left.to_numpy()
    right = index.right.to_numpy()
    result = index[["pair_id"]].copy()
    for key, label in [("row_id", "row_id"), ("candidate_id", "candidate_id_a")]:
        result[label] = people[key].array.take(left)
    result["candidate_id_b"] = people.candidate_id.array.take(right)
    result["is_same_exact"] = people.name_exact.array.take(
        left
    ) == people.name_exact.array.take(right)
    spelling = people.name_spelling.to_numpy()
    aliases = people.name_alias_keys.to_numpy()
    values = []
    for i, j in zip(left, right, strict=True):
        a, b = spelling[i], spelling[j]
        same, initials, contained, similarity, shared = score(a, b)
        alias = False
        if not same and (len(aliases[i]) or len(aliases[j])):
            alias = alias_match(Name(a, list(aliases[i])), Name(b, list(aliases[j])))
        distance = Levenshtein.normalized_distance(a, b)
        values.append((same, alias, initials, contained, similarity, shared, distance))
    details = pd.DataFrame(
        values,
        columns=[
            "is_same_spelling",
            "is_alias_match",
            "is_same_except_initials",
            "is_contained",
            "differing_word_similarity",
            "shares_a_word",
            "folded_distance",
        ],
        index=result.index,
    )
    details["differing_word_similarity"] = details.differing_word_similarity.astype(
        "float64"
    )
    return distances(result.join(details))


def distances(frame):
    """Keep the full-name fallback distinguishable from residual-word distance."""
    frame["smart_distance"] = (1 - frame.differing_word_similarity).fillna(
        frame.folded_distance
    )
    return frame


def write_scores(out, family):
    data = pd.read_parquet(
        out / f"{family}_candidates.parquet",
        columns=[
            "eligible",
            "row_id",
            "candidate_id",
            "name_exact",
            "name_spelling",
            "name_alias_keys",
        ],
    )
    people = data.loc[data.eligible].reset_index(drop=True)
    path = out / f"{family}_pairs.parquet"
    tmp = path.with_suffix(".part")
    batches = pq.ParquetFile(out / f"{family}_index.parquet").iter_batches(
        batch_size=100000
    )
    with ExitStack() as stack:
        writer = None
        for batch in batches:
            table = pa.Table.from_pandas(
                measures(people, batch.to_pandas()), preserve_index=False
            )
            if writer is None:
                writer = stack.enter_context(
                    pq.ParquetWriter(tmp, table.schema, compression="zstd")
                )
            writer.write_table(table)
    tmp.replace(path)
    print(path, pq.ParquetFile(path).metadata.num_rows, flush=True)


FAMILIES = ("local", "legislative")


def verify(out):
    """Check the pairs against the candidate universe and the printed-name lookup."""
    lookup = pq.ParquetFile(out / "muse_inputs.parquet")
    ids = pd.read_parquet(
        out / "muse_inputs.parquet", columns=["pair_id"]
    ).pair_id.to_numpy()
    if not np.all(ids[1:] > ids[:-1]):
        raise ValueError("Repeated or unsorted Muse key")
    used = np.zeros(len(ids), dtype=bool)
    summary = []
    for family in FAMILIES:
        frame = pd.read_parquet(
            out / f"{family}_candidates.parquet",
            columns=["row_id", "candidate_id", "eligible"],
        )
        valid = frame[frame.eligible]
        counts = valid.groupby("row_id").size()
        expected = counts * (counts - 1) // 2
        observed = pd.Series(0, index=expected.index, dtype="int64")
        inventory = np.zeros(len(ids), dtype=bool)
        for batch in pq.ParquetFile(out / f"{family}_pairs.parquet").iter_batches(
            batch_size=200000
        ):
            part = batch.to_pandas()
            positions = np.searchsorted(ids, part.pair_id.to_numpy())
            if (positions >= len(ids)).any() or not np.array_equal(
                ids[positions], part.pair_id.to_numpy()
            ):
                raise ValueError("Pair missing from Muse inputs")
            used[positions] = True
            if (
                not part.smart_distance.between(0, 1).all()
                or not part.folded_distance.between(0, 1).all()
                or part.candidate_id_a.eq(part.candidate_id_b).any()
            ):
                raise ValueError("Bad distance or self pair")
            totals = part.row_id.value_counts()
            observed.loc[totals.index] += totals
            inventory[positions] = True
        if not expected.equals(observed):
            raise ValueError(f"{family} ballot totals differ")
        summary.append(
            dict(
                family=family,
                rows=len(frame),
                eligible=len(valid),
                contests=len(counts),
                pairs=int(expected.sum()),
                distinct=int(inventory.sum()),
            )
        )
    if not used.all() or len(ids) != lookup.metadata.num_rows:
        raise ValueError("Unused lookup pair")
    return {"families": summary, "distinct_printed_pairs": len(ids)}


def finish(out):
    from candidate_namesakes.count_namesakes import sha256

    summary = verify(out)
    summary["files"] = {
        p.name: {"rows": pq.ParquetFile(p).metadata.num_rows, "sha256": sha256(p)}
        for p in sorted(out.glob("*.parquet"))
        if not p.name.endswith("_index.parquet")
    }
    (out / "manifest.json").write_text(json.dumps(summary, indent=2) + "\n")
    for family in FAMILIES:
        (out / f"{family}_index.parquet").unlink(missing_ok=True)


def main():
    source = json.loads(Path("data/source.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "manifest.json").unlink(missing_ok=True)
    for family in FAMILIES:
        candidates(source, family).to_parquet(
            OUT / f"{family}_candidates.parquet", index=False
        )
    prepare(OUT)
    for family in FAMILIES:
        write_scores(OUT, family)
    finish(OUT)


if __name__ == "__main__":
    main()
