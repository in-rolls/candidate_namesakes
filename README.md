# Candidate namesakes in Indian local elections

How often a local-election candidate faced a rival whose name a voter could
mistake for theirs, in the same contest. Coverage so far: Bihar's 2016 and 2021
panchayat elections, every seat in all six offices, and Rajasthan's 2020
sarpanch elections with the by-elections of 2021-22. These are the cycles for
which the pooled [local_elections](https://github.com/in-rolls/local_elections)
tables list every candidate; earlier cycles in both states list winners only.
Tamil Nadu, Uttar Pradesh and Uttarakhand candidate tables can be added as
further inputs; each output row carries `state`.

A **contest** is one seat in one election: a gram panchayat's mukhiya, a ward,
a panchayat samiti or zila parishad constituency, a gram kachahari's sarpanch or
member seat. The quantity of interest is voter confusion, so names are compared
in three widening tiers:

- **exact namesake**: identical once case, punctuation, spacing and the State
  Election Commission's numbering are removed. The SEC writes it many ways:
  "(1)", "2", "01", "(१)", "II", "(II)", "-2", "-II", "DEVI1".
- **spelling namesake**: also identical once spellings of one spoken name are
  folded together: ी/ि, ू/ु, श/ष/स, व/ब, nukta, half-n/anusvara (सन्जय = संजय), and
  in Latin letters ee/i, oo/u, w/v/b, sh/s, aspirates, doubled letters,
  Md/Mohammad, Kr./Kumar; spaces inside a name are ignored (राज कुमार =
  राजकुमार). Suneel and Sunil, सुनील and सुनिल, Vinod and Binod count as one
  name. The fold table is in [`names.py`](src/candidate_namesakes/names.py), with
  tests in [`tests/test_names.py`](tests/test_names.py).
- **look-alike**: a spelling namesake, or one name contained in the other
  (MADAN RAY, MADAN KISHOR RAY), or names that share a word and whose remaining
  words are at least 0.7 similar by edit distance (गीता/सीता देवी, MANJU/SANJU
  DEVI, KANTI/SANTI DEVI). Shared words are set aside before measuring, because
  a common surname or "Devi" makes whole names look alike when the given names
  are nothing alike (ANIL KUMAR SINGH, NIRMAL KUMAR SINGH). See
  [Look-alike names](#look-alike-names) for how 0.7 was chosen.

## Results

<!-- summary:start -->

| State     |   Year | Office                                   | Election         |   Contests |   Mean candidates |   Exact namesake (%) |   Spelling namesake (%) |   Look-alike (%) |   Repeated records dropped |
|:----------|-------:|:-----------------------------------------|:-----------------|-----------:|------------------:|---------------------:|------------------------:|-----------------:|---------------------------:|
| Bihar     |   2016 | Ward Member (`gp_ward`)                  | not recorded     |     98,088 |               2.8 |                  0.9 |                     0.9 |              2.3 |                        107 |
| Bihar     |   2016 | Panch (`kachahari_member`)               | not recorded     |     93,019 |               1.4 |                  0.1 |                     0.2 |              0.4 |                         41 |
| Bihar     |   2016 | Panchayat Samiti Member (`block_member`) | not recorded     |     10,839 |               7.4 |                  5.3 |                     5.7 |             13.4 |                         75 |
| Bihar     |   2016 | Mukhiya (`gp_head`)                      | not recorded     |      7,995 |              12.0 |                 13.8 |                    14.6 |             26.8 |                        131 |
| Bihar     |   2016 | Sarpanch (`kachahari_head`)              | not recorded     |      7,915 |               5.7 |                  3.4 |                     3.6 |              8.6 |                         78 |
| Bihar     |   2016 | Zila Parishad Member (`zp_member`)       | not recorded     |        895 |              11.3 |                  9.9 |                    10.7 |             20.1 |                         16 |
| Bihar     |   2021 | Ward Member (`gp_ward`)                  | not recorded     |    109,583 |               4.6 |                  2.1 |                     2.8 |              5.9 |                          1 |
| Bihar     |   2021 | Panch (`kachahari_member`)               | not recorded     |    106,839 |               2.0 |                  0.3 |                     0.4 |              1.1 |                          3 |
| Bihar     |   2021 | Panchayat Samiti Member (`block_member`) | not recorded     |     11,075 |               6.7 |                  3.5 |                     4.3 |              9.9 |                          0 |
| Bihar     |   2021 | Mukhiya (`gp_head`)                      | not recorded     |      8,062 |               8.2 |                  6.2 |                     7.9 |             14.2 |                          0 |
| Bihar     |   2021 | Sarpanch (`kachahari_head`)              | not recorded     |      8,056 |               6.2 |                  3.1 |                     4.1 |              8.6 |                          1 |
| Bihar     |   2021 | Zila Parishad Member (`zp_member`)       | not recorded     |      1,158 |              11.2 |                  7.7 |                    10.1 |             18.0 |                          0 |
| Rajasthan |   2020 | Sarpanch (`gp_head`)                     | General Election |     11,300 |               6.0 |                  5.6 |                     5.9 |             13.2 |                          4 |
| Rajasthan |   2021 | Sarpanch (`gp_head`)                     | By Election      |         79 |               3.0 |                  0.0 |                     0.0 |              2.5 |                          0 |
| Rajasthan |   2021 | Sarpanch (`gp_head`)                     | General Election |         10 |               8.8 |                  0.0 |                     0.0 |             30.0 |                          0 |
| Rajasthan |   2022 | Sarpanch (`gp_head`)                     | By Election      |         56 |               3.3 |                  5.4 |                     5.4 |              7.1 |                          0 |

<!-- summary:end -->

Bihar's candidate tables come from its general elections but do not record the
election type. "Mean namesakes" counts every candidate who has a namesake: a contest with two
Sunita Devis contributes 2. A contest has a look-alike when any two of its
candidates are look-alikes. The table is written by `make build` from
[`data/release/summary.csv`](data/release/summary.csv).

Most namesakes carry very common names: सुनीता देवी, रेखा देवी, गीता देवी and
SUNITA DEVI head the list. Women's seats gather many "X Devi" candidates.

## Lok Sabha and assembly elections

Every Lok Sabha candidate from 1962 to 2024 and every state assembly
candidate from 1962 to May 2026 (see Source). For each general-election contest, the winner's and runner-up's
lower-placed rivals are matched at each level. Contests from by-elections,
and state-years whose names TCPD prints mostly as initials and a surname
("K.N. RAO": most of 1967), are left out;
[`excluded_abbreviated.csv`](data/release/tcpd/excluded_abbreviated.csv)
lists them.

![Share of contests where the winner or runner-up faces a namesake](docs/figures/namesake_trends.png)

Share of general-election contests in which the winner or runner-up faces at
least one lower-placed namesake: exact (left) or at any look-alike level
(right), Lok Sabha 1962-2024 (top) and state assemblies 1961-2026 (bottom).
Solid line: a linear probability model with state fixed effects and a natural
cubic spline in election year, averaged over all contests; shading, a 95%
interval with standard errors clustered by state. Dashed line: the same model
also holding log(number of candidates) fixed. Dots: yearly shares after
removing each state's mean, for years with at least 100 contests. Red line:
the Election Commission's rule putting candidate photographs on voting
machines from 1 May 2015. The spline is least reliable at the ends of each
series. Year-by-year counts at every level, and the share of namesakes who are
independents, are in [`extent.csv`](data/release/tcpd/extent.csv); the model
predictions are in [`trend.csv`](data/release/tcpd/trend.csv).

Do leading candidates attract namesakes? Among all pairs of a leader (winner
or runner-up) and a minor candidate in the same contest, the number that are
namesakes, per 10,000 pairs, against pairs of two minor candidates. If
namesakes were coincidence the two rates would be about equal. Common names
may be commoner among leaders or among minor candidates, so a ratio above 1 is
suggestive, not proof of planting.

<!-- tcpd:start -->

| Election   | Match level   |   Leader-minor pairs (per 10,000) |   Minor-minor pairs (per 10,000) |   Ratio |
|:-----------|:--------------|----------------------------------:|---------------------------------:|--------:|
| Assembly   | exact         |                               8.4 |                              4.8 |    1.75 |
| Assembly   | spelling      |                               9.9 |                              5.4 |    1.85 |
| Assembly   | alias         |                              10.1 |                              5.4 |    1.87 |
| Assembly   | initials      |                              23.2 |                             10.9 |    2.13 |
| Assembly   | lookalike     |                              48.1 |                             27.5 |    1.75 |
| Lok Sabha  | exact         |                               7.6 |                              2.9 |    2.58 |
| Lok Sabha  | spelling      |                               8.7 |                              3.5 |    2.49 |
| Lok Sabha  | alias         |                               8.7 |                              3.5 |    2.50 |
| Lok Sabha  | initials      |                              22.0 |                              7.0 |    3.14 |
| Lok Sabha  | lookalike     |                              46.0 |                             17.0 |    2.70 |

<!-- tcpd:end -->

Checks against published accounts: Mahasamund 2014, where the BJP's Chandu Lal
Sahu won by 1,217 votes, has six other CHANDU LAL SAHUs and a CHANDOO LAL SAHU,
who polled 62,934 votes, the figure Factly reported; Hisar 2014 has six
KULDEEPs beside runner-up Kuldeep Bishnoi; Hindustan Times counted at least 23
Lok Sabha seats in 2014 with two candidates of the same full name; the parsed
names give 31.

How names are cleaned before matching, and what each source prints in the
name field, is in [docs/names.md](docs/names.md). The results input keeps the
official printed name. Here the parser separates family relationships before
comparison. For joined and split Latin spellings such as Kanhiya Lal and
Kanhaiyalal, the look-alike rule recognizes the shared word and checks for
a single added or omitted vowel in the other word.

## Look-alike names

Two ways of judging whether a voter could mix up two names were compared on
180 within-contest pairs spread across similarity levels: edit similarity of
the words the names do not share, and a 0-3 rating from Muse Spark
(`muse-spark-1.3-contributor`; 0 clearly different, 2 easily confused at a
glance, 3 the same name). Muse rated 48 of 51 pairs above 0.7 similarity as
easily confused or the same, 11 of 16 between 0.6 and 0.7, and 10 of 70 below
0.4.
The two measures largely agree, and 0.7 is where Muse's ratings turn.

Muse also catches cases edit distance cannot: a name inside a longer one
(KRISHNA KUMAR, KRISHNA KUMAR GUPTA), now its own tier, and names split by a
space, now folded. But its ratings did not repeat well enough to replace edit
distance: re-rating 80 pairs in different batches gave the same 0-3 rating 70%
of the time (99% within one point), below the 80% set in advance.
[`rate_confusion.py`](src/candidate_namesakes/rate_confusion.py) rates the
uncertain band (similarity 0.5-0.8 and contained names; about 50,000 distinct
pairs, about $1.10); it was stopped after 2,000 pairs on that gate, and its
output is not published.

## Comparing every pair on a ballot

Run `make all-pairs` after obtaining the pinned inputs with `make fetch`.
This offline analysis writes to `data/build/all_pairs/`. It leaves the original
data, published tables, pilot judgments and cached responses intact.

| Archive | Eligible candidate rows | Candidate pairs | Distinct printed pairs |
|---|---:|---:|---:|
| Bihar and Rajasthan local elections | 1,629,317 | 3,793,342 | 3,159,784 |
| Assembly and Lok Sabha | 605,446 | 4,046,671 | 3,954,077 |
| Combined | 2,234,763 | 7,840,013 | 7,103,306 |

Each contest with n eligible candidates contributes n(n−1)/2 rows. No name
similarity threshold selects the pairs. This includes by-elections and the
legislative years flagged for abbreviated names. The original input rules still
apply, including removal of NOTA from legislative inputs. Unparsed names and
duplicate records stay in the candidate files with `eligible=False`. Two
different candidates can have identical names.

- `local_candidates.parquet` and `legislative_candidates.parquet` retain
  candidate identifiers, printed names, spelling keys and inclusion flags.
- `local_pairs.parquet` and `legislative_pairs.parquet` identify each pair by
  `row_id`, `candidate_id_a` and `candidate_id_b` within its archive. Join each
  side to the corresponding candidate file using the contest and candidate IDs.
  `smart_distance` runs from zero (closest) to one (furthest). It is one minus
  the existing differing-word similarity, leaving out shared words such as Devi.
  Where that comparison is undefined, as for a contained name, use
  `folded_distance`, normalized Levenshtein distance on the full folded names.
  The original similarity stays null in these cases. The separate spelling,
  alias, initial, containment and shared-word flags support the original rules.
- `muse_inputs.parquet` contains one row per unordered pair of printed strings.
  We assume a symmetric judgment based on the names alone. The two archives
  share 10,555 such pairs. The canonical order can differ from the candidate
  order. Never deduplicate on folded spellings. `pair_id` is a lookup key
  within this build only. Use `manifest.json` for counts and file hashes.

### Do the paper's results depend on the matching rule?

Run `make robustness` after `make all-pairs` with the release files in place.
The [analysis](src/candidate_namesakes/robustness.py) checks the original
17,526 legislative pair keys and tiers and reproduces the published vote and
transfer tables byte for byte. It writes estimates, clustered standard errors
and transfer scenarios under `data/build/robustness/`. No model calls are needed.

The same 246,894 independents placed third or lower in 41,495 contests enter
each vote regression. The first count below is the number classified as
look-alikes of a party candidate who finished first or second. Rank is the
estimated advantage in percentile points among independents on that ballot.
Net log votes subtracts the coefficient for resembling a lower-placed party
candidate from the leader coefficient in the log(1 + votes) regression.
Parentheses give standard errors clustered by constituency.

| Rule | Independents classified | Rank | Net log votes | Full / net transfers above margin |
|---|---:|---:|---:|---:|
| Published, 0.70 | 1,542 | 4.67 (0.94) | 0.016 (0.037) | 11 / 6 |
| Published plus word limits | 1,333 | 4.70 (1.01) | 0.000 (0.040) | 9 / 4 |
| Lower cutoff, 0.60 | 2,504 | 3.27 (0.73) | 0.050 (0.028) | 12 / 10 |
| Higher cutoff, 0.80 | 1,234 | 4.68 (1.06) | −0.031 (0.043) | 7 / 4 |
| Whole name, 0.70 | 3,242 | 2.48 (0.65) | −0.002 (0.026) | 15 / 4 |

Exact, folded spelling, alias, initials and containment rules stay fixed.
The published rule compares the remaining words after removing common words
and requires a shared word or two single-word names. The word limits also
require equal numbers of remaining full words. Pair them in alphabetical
order, allowing zero edits for a shorter word of 1–3 characters, one for
4–7 and two for 8 or more, with two edits total. The whole-name comparison
uses the full folded string and drops the shared-word requirement. For example,
SADAL PRASAD and SANT PRASAD (row 53963) score 0.75 together but only 0.40
after removing PRASAD. Conversely, the word limits exclude G. NATARAJ and
P. NATARAJAN (row 22907), a plausible resemblance.

The exact/spelling group's rank estimate stays between 7.75 and 7.78 points.
Broader look-alikes rank higher under every rule, but the mean vote count
coefficient from Poisson is negative throughout. The leader and minor-party
log premiums are hard to distinguish under all five rules. The entry gap for
broad look-alikes ranges from 0.62 to 0.86 percentage points for previous
top-two parties versus other parties. The close-name gap stays at 0.95 by
construction. The estimated change in look-alike rank after the 2015 photo
rule switches sign across specifications.

The last column uses all namesake tiers in 57,166 contests with a party
runner-up. Only independents who finished third or lower can transfer votes.
The column counts hypothetical transfers to the runner-up exceeding the
margin using the full log premium or the premium net of the minor-party
comparison. These scenarios cannot identify actual mistaken votes. This
exercise covers legislative elections only. It does not evaluate Muse ratings.

#### Which candidates change the estimate?

For each alternative, a single regression separates candidates flagged by
both rules, only by the alternative (added), or only by the published rule
(dropped). It makes the same split for resemblance to minor-party candidates.
The unit is an independent candidate, even if several names resemble theirs.
Each cell shows the number of candidates and their estimated rank advantage
in percentile points relative to independents with no leader resemblance
under either rule, holding the other controls fixed.

| Alternative | Both | Added | Dropped |
|---|---:|---:|---:|
| 0.60 | 1,542 / 4.70 | 962 / 1.03 | — |
| Whole name | 1,324 / 4.56 | 1,918 / 1.06 | 218 / 5.47 |
| 0.80 | 1,234 / 4.69 | — | 308 / 4.61 |
| Word limits | 1,333 / 4.71 | — | 209 / 4.40 |

Added candidates have a smaller estimated advantage than retained candidates
at 0.60 (difference −3.66, clustered SE 1.46) and under whole-name matching
(−3.50, SE 1.29). The corresponding log vote differences are less precise
(−0.066, SE 0.044 and −0.044, SE 0.039). These are exploratory comparisons.
Voting results cannot determine whether voters confused two names.
See `data/build/robustness/marginal.csv` for estimates and direct contrasts
with the retained group. Splitting the comparison group changes estimates
slightly relative to the pooled regressions above.

### Bihar panchayat elections

Run `make bihar-robustness` after `make all-pairs`. The [Bihar analysis](src/candidate_namesakes/bihar_robustness.py)
first reproduces the paper's [table](tabs/bihar.tex) byte for byte. It then
links each of the 646,399 candidates placed third or lower in 155,194 contests
to that contest's winner. The vote filters require complete counts, unique
first and last places, and at least two candidates below second place.
All eight regressions use the same candidates and control for contest and
name frequency. The published table uses separate bands for 0.60 to below
0.80 and 0.80 or higher. Here each rule gets its own regression, keeping
same-name or alias and containment indicators separate throughout.

| Rule | Candidates resembling winner | Rank difference (SE) | Log vote difference (SE) |
|---|---:|---:|---:|
| Residual similarity ≥0.70 | 1,872 | -0.44 (0.88) | -0.024 (0.019) |
| 0.70 plus word limits | 1,471 | 0.23 (0.99) | -0.003 (0.021) |
| Residual similarity ≥0.60 | 6,639 | -0.01 (0.47) | -0.002 (0.010) |
| Residual similarity ≥0.80 | 631 | -0.91 (1.50) | -0.010 (0.032) |
| Whole name ≥0.70 | 29,631 | -0.51 (0.23) | -0.009 (0.005) |
| Any shared word | 257,273 | -0.44 (0.13) | -0.012 (0.003) |
| Shared first word | 3,953 | -0.61 (0.65) | -0.027 (0.015) |
| Shared last word | 235,393 | -1.24 (0.14) | -0.031 (0.003) |

Rank differences are in percentile points. Standard errors are clustered by
contest. The command writes the estimates for rank, log(1 +
votes) and Poisson vote counts to `data/build/robustness/bihar/estimates.csv`.

The last three rules compare full words on folded spellings, excluding
one-character initials. Word position is literal. For example, नरसिंह प्रसाद
and नरसिंह बैठा share a first word on ballot `f99588695ec2`. आरती देवी and
बबीता देवी share a last word on ballot `9604202af179`. A last word can be
a widely used title or name component. We do not infer family relationships.
The groups overlap across regressions. Vote totals cannot tell us which
names voters found similar, what they knew about candidates, or whether
they relied on symbols.

### Optional paid scoring

No paid calls run during the build. After authorizing the spend and checking the
model, start with a small number of batches using
`uv run --locked python -m candidate_namesakes.rate_all_pairs --cap USD --batches N`.
Replace USD with the cumulative dollar limit and N with a positive integer.
The fixed random order samples the entire printed-pair universe. Each batch has
up to 40 pairs. Increasing N extends the same prefix. The client shares one
spending ledger under `data/build/all_pairs_muse/cache/`. Stop and inspect
incomplete responses or invalid IDs before extending a run. Check costs,
repeatability and agreement with human judgments before scaling up.

The prompt covers Indian elections generally and does not see the mechanical
scores. The earlier Bihar prompt and pilot remain separate. The paid command
prints the lookup directory, keyed by the input hash and prompt hash.
Each completed batch is saved with printed names, pair IDs, model, prompt hash
and `muse_confusion` from 0 (clearly different) to 3 (same name or variant).
These ordered judgments are not probabilities. For a comparable direction,
`3 - muse_confusion` gives an ordinal distance. Keep missing judgments null.
Preserve the lookup and accounting before publishing any results.

For example, after rating a prefix, join the scores to one archive as follows.

```python
from pathlib import Path
import pandas as pd

pairs = pd.read_parquet("data/build/all_pairs/local_pairs.parquet")
ratings = pd.read_parquet(Path(lookup_directory))
comparison = pairs.merge(ratings, on="pair_id", how="left", validate="m:1")
comparison["muse_distance"] = 3 - comparison.muse_confusion
```

## Do look-alikes draw votes?

Bihar only: Rajasthan records votes for the winner and runner-up alone, so its
losing candidates cannot be compared. If voters mix up names, some votes meant
for a strong candidate should land on
the rival whose name resembles it. [`check_votes.py`](src/candidate_namesakes/check_votes.py)
compares candidates in the same contest: among those who did not win, how much
higher is the vote share of those whose name resembles the winner's, at each
level of resemblance, than of those whose name does not? Contest fixed effects
absorb everything a contest shares; standard errors are clustered by contest.
As a placebo the same comparison is made against the last-placed candidate,
whose votes are too few for confusion to matter.

<!-- votes:start -->

232,231 contests with every vote count recorded and one clear winner and last-placed candidate.

| Resembles             | Resemblance        |   Candidates |   Vote-share gap (points) |   Standard error |
|:----------------------|:-------------------|-------------:|--------------------------:|-----------------:|
| winner                | same name          |        2,591 |                     -0.07 |             0.18 |
| winner                | alias              |            5 |                     -2.38 |             3.29 |
| winner                | contained          |          867 |                     -0.61 |             0.37 |
| winner                | similarity 0.8+    |        1,009 |                     +0.30 |             0.31 |
| winner                | similarity 0.6-0.8 |        9,362 |                     -0.06 |             0.10 |
| winner                | similarity 0.5-0.6 |       17,213 |                     -0.21 |             0.07 |
| last-placed (placebo) | same name          |        1,929 |                     -0.01 |             0.19 |
| last-placed (placebo) | alias              |            3 |                     -5.68 |             4.56 |
| last-placed (placebo) | initials differ    |            1 |                    +11.02 |             0.00 |
| last-placed (placebo) | contained          |          711 |                     +0.06 |             0.38 |
| last-placed (placebo) | similarity 0.8+    |          786 |                     -0.51 |             0.27 |
| last-placed (placebo) | similarity 0.6-0.8 |        7,450 |                     -0.28 |             0.10 |
| last-placed (placebo) | similarity 0.5-0.6 |       13,768 |                     -0.22 |             0.07 |

<!-- votes:end -->

No level of resemblance to the winner, including an exact namesake, comes with
a detectable gain in vote share. This does not show that voters are never
confused. Namesakes planted to split a vote are likely weak candidates, while
the comparison group includes serious runners-up, so a gain of a point or two
could be hidden by that difference. By office, in
[`data/release/vote_check.csv`](data/release/vote_check.csv).

## Files

| File | Rows | Each row is |
|---|---:|---|
| [`data/release/contests.parquet`](data/release/contests.parquet) | 463,524 | a contest |
| [`data/release/namesake_candidates.parquet`](data/release/namesake_candidates.parquet) | see `MANIFEST.json` | a candidate with a spelling namesake or a look-alike |
| [`data/release/name_pairs.parquet`](data/release/name_pairs.parquet) | see `MANIFEST.json` | a pair of candidates in one contest whose names resemble each other (spelling namesakes, contained names, or similarity at least 0.5) |
| [`data/release/summary.csv`](data/release/summary.csv) | 12 | a year and office |
| [`data/release/vote_check.csv`](data/release/vote_check.csv) | 70 | an office, comparison and resemblance level |

`contests.parquet` keeps the pooled seat columns (`row_id`, `state`, `year`, `tier`,
`tier_local`, `district`, `block`, `gp_no`, `gram_panchayat`, `ward_no`,
`reserved_caste`, `reserved_woman`) and adds:

| Column | Meaning |
|---|---|
| `candidate_count` | distinct candidates, after removing repeated records |
| `duplicate_record_count` | records dropped as repeats of a candidate (see below) |
| `namesake_exact_count`, `namesake_spelling_count` | candidates who have a namesake |
| `namesake_exact_group_count`, `namesake_spelling_group_count` | distinct shared names (two Sunitas and two Rekhas = 2) |
| `has_namesake_exact`, `has_namesake_spelling` | any namesake in the contest |
| `lookalike_count`, `has_lookalike` | candidates with a look-alike; any in the contest |

`name_pairs.parquet` has `row_id`, `state`, `year`, `tier`, both candidates'
`candidate_id` and printed name (`_a`, `_b`), their spelling keys, and the
signals: `is_same_exact`, `is_same_spelling`, `is_contained`,
`differing_word_similarity` (0-1; blank when one name contains the other) and
`shares_a_word`.

`namesake_candidates.parquet` has `row_id`, `state`, `year`, `tier`, the
candidate's columns from the source (`candidate_id`, `candidate_name`,
`relation_name`, `candidate_age`, `candidate_woman`, `votes`, `elected`), the
keys (`name_exact`, `name_spelling`), the size of each namesake group and
`has_lookalike`. Join to the pooled tables on `row_id` or `candidate_id`.

## Source

Two inputs, pinned with SHA-256 in [`data/source.json`](data/source.json), both
from [in-rolls/local_elections](https://github.com/in-rolls/local_elections) at
commit `112e86b7`:

- `data/master/candidates_bihar.parquet`: 1,569,245 candidates, pooled from
  [in-rolls/local_elections_bihar](https://github.com/in-rolls/local_elections_bihar)
  (commit `ff9c616`).
- `data/master/candidates_rajasthan.parquet`: 68,202 candidates, pooled from
  [in-rolls/local_elections_rajasthan](https://github.com/in-rolls/local_elections_rajasthan).

TCPD Indian Elections Data v2.0 (Lok Dhaba, Trivedi Centre for Political
Data, Ashoka University): `All_States_GE` (91,669 Lok Sabha candidates,
1962-2019 and by-elections to 2021) and `All_States_AE` (483,565 assembly
candidates, to 2023). Cite: Agarwal, Ananay, et al. 2021. "TCPD Indian
Elections Data v2.0." Trivedi Centre for Political Data, Ashoka University. Free
for non-commercial use with citation; the files are not redistributed here.
The official download (`lokdhaba.ashoka.edu.in/downloads/All_States/`) refused
connections on 2026-11-01, so the copies were taken from a GitHub mirror of a
2026-07-26 download (`Ayush12358/electoral-reservation`); its Rajasthan and
Uttar Pradesh assembly rows match TCPD files downloaded in April 2023 except
one 1995 row TCPD has since corrected. Paths, URLs and SHA-256 are in
`data/source.json`; `make fetch` retrieves them.

After TCPD's coverage ends, results come from
[in-rolls/eci_results](https://github.com/in-rolls/eci_results) (commit
`d1f308a`): the 2024 Lok Sabha and the assemblies from November 2023 to 2026
from the Election Commission's statistical reports, in TCPD's column
layout, so the two are appended without reshaping. Its README documents
sources, checks and the columns it leaves empty. Not covered there:
by-elections.

## Prior work

Namesake and "dummy" candidates in Indian elections are well covered by
journalism and data journalism, mostly for Lok Sabha and assembly races:
counts of constituencies where top contestants faced a namesake
([Hindustan Times, 2019](https://www.pressreader.com/india/hindustan-times-st-jaipur/20190319/281526522388541)),
the motives and remedies ([The Diplomat, 2020](https://thediplomat.com/2020/12/indias-fight-against-copying-candidates/)),
whether namesakes swung close races ([Factly](https://factly.in/analysis-do-dummy-candidates-with-similar-names-affect-election-results/)),
and a fuzzy match of about 350,000 candidates from 1960 to 2023 that finds most
namesakes take under 1% of the vote ([Diagram Chasing, 2024](https://diagramchasing.fun/2024/votes-in-a-name)).
No peer-reviewed estimate of how much namesakes take from their target turned
up, and nothing on panchayat elections. The nearest causal designs are about
other ballot cues: minor candidates' votes nearly double when listed next to a
major candidate ([Shue and Luttmer 2009](https://www.hks.harvard.edu/publications/who-misvotes-effect-differential-cognition-costs-election-outcomes-0)),
and Tamil Nadu independents gain from the symbol they are assigned
([Lee, PSRM](https://www.cambridge.org/core/journals/political-science-research-and-methods/article/election-symbols-and-vote-choice-evidence-from-india/4AA674319062BDF272A3C0509374C12F)).

## Limitations

- **Repeated records in 2016.** The 2016 release repeats some candidates inside
  a contest, sometimes with their vote totals crossed between two people of the
  same name. A record with the same name, relation name and age as an earlier
  one in the contest is counted once (`duplicate_record_count`, and the last
  column of the results table). Where relation name or age is blank, records are
  never merged. Vote totals for these candidates are unreliable upstream.
- **Scripts.** Voters saw names in Devanagari. 2016 lists are 88% Latin
  transliterations, so 2016 similarity is measured on a spelling voters did not
  see. A Latin and a Devanagari spelling of one name are not matched; 64
  contests mix scripts.
- **Rajasthan names** are Latin transliterations, and many women are listed by
  given name alone (ANITA, MANJU), so common given names make exact namesakes
  more likely than full names would.
- **The 0.7 threshold** rests on 180 rated pairs and one rater. The pair table
  keeps the similarity, so other cut-offs can be applied.

## Reproduce

```sh
uv sync --group dev
make fetch        # download the pinned input and print its SHA-256
make build        # write data/release/ and MANIFEST.json (about 3 minutes)
make check-votes  # write data/release/vote_check.csv and its README table
make tcpd
make paper
make test
```

The [paper](ms/main.pdf) starts with [strategic entry](src/candidate_namesakes/entry.py).
The [table](tabs/entry.tex) and [figure](figs/entry.png) compare candidates from
the previous top two parties with other party candidates on the same ballot,
including ballots with no independents. [Ballot-level forecasts](tabs/forecasts.csv)
start in 1980. For year `Year`, both statewide elections (`year1`, `year2`)
and the training outcomes end by `Year - 2`. The [entry code](src/candidate_namesakes/entry.py)
fits `benchmark` using the previous margin (`gap`) and its log after adding one.
The full `forecast` adds previous local top-two share (`combined`), statewide
winner-minus-runner-up party share (`balance`), its change (`swing`), mean
prior margin (`state_gap`) and chamber. Margins, swings, and the difference in
close-name incidence (`close`) are in percentage points. Missing realized
margins (`actual`) are excluded only when scoring predictions. Join `row_id`
to [contests](data/release/tcpd/contests.parquet) to identify a seat.

The spelling benchmark uses independents
in other seats in the same state election. The [transfer scenarios](tabs/overturn.tex)
use the full log premium and the difference from the minor-party premium.
The winner keeps all votes. Only independent namesakes who finished third
or lower can supply votes to a party runner-up.
Rebuilding the paper requires XeLaTeX and latexmk.

`MANIFEST.json` records the input and every output of `make build` with row
counts and SHA-256.
