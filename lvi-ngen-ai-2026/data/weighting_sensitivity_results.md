# Weighting Sensitivity Analysis — Results

## Method

We recomputed the LVI composite score under five weighting schemes on the case-study data. For each weighting, we ranked the four brands by their aggregate LVI (averaged across the three engines) and compared the resulting rank ordering to that produced by the default weighting.

## Weightings tested

| Weighting | SoV | A&N | RS |
|---|---|---|---|
| Default (used in paper) | 0.35 | 0.30 | 0.35 |
| Equal | 0.33 | 0.33 | 0.33 |
| Accuracy-heavy | 0.30 | 0.40 | 0.30 |
| SoV-heavy | 0.45 | 0.25 | 0.30 |
| Sentiment-heavy | 0.30 | 0.25 | 0.45 |

## Results — aggregate LVI per brand under each weighting

| Weighting | Brand A | Brand B | Brand C | Brand D | Ranking |
|---|---|---|---|---|---|
| Default (0.35 / 0.30 / 0.35) | 64.5 | 64.2 | 62.3 | 48.4 | A > B > C > D |
| Equal (0.33 / 0.33 / 0.33) | 65.9 | 65.6 | 63.6 | 50.3 | A > B > C > D |
| Accuracy-heavy (0.30 / 0.40 / 0.30) | 68.6 | 68.5 | 66.3 | 54.2 | A > B > C > D |
| SoV-heavy (0.45 / 0.25 / 0.30) | 59.9 | 59.2 | 57.7 | 40.8 | A > B > C > D |
| Sentiment-heavy (0.30 / 0.25 / 0.45) | 65.1 | 65.1 | 62.9 | 50.1 | A ≈ B > C > D |

## Rank stability — Kendall τ vs. default weighting

| Alternative weighting | Kendall τ |
|---|---|
| Equal | 1.000 |
| Accuracy-heavy | 1.000 |
| SoV-heavy | 1.000 |
| Sentiment-heavy | 1.000 (with tie at top) |

## Interpretation

Brand rank orderings are preserved under all four alternative weightings, with Kendall τ = 1.000 vs. the default in each case. The sentiment-heavy weighting produces a tie between Brand A and Brand B at the top rather than a rank inversion.

**Conclusion:** the paper's brand-level conclusions — most notably the universal omission of Brand D from competitive contexts and the ranking of Brand A/B/C above Brand D — are robust to reasonable variation in the dimension weights. The specific choice of the default 0.35/0.30/0.35 weighting does not drive the findings.

This analysis is reported in Section 3.3 of the paper as an empirical response to reviewer concerns about weighting justification.

## Reproduction

Run `../code/weighting_sensitivity.py` to reproduce this table. The script reads `lvi_results.csv` and computes the analysis in ~1 second with no API calls.
