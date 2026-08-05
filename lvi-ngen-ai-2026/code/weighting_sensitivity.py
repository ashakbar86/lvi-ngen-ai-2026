# ============================================================
# WEIGHTING SENSITIVITY ANALYSIS
# For LVI (LUMI Visibility Index)
#
# What this does:
#   1. Loads lvi_results.csv (per brand per engine dimension scores)
#   2. Recomputes LVI under multiple alternative weightings
#   3. Compares brand rank orderings across weightings
#   4. Reports Kendall tau agreement with the default weighting
#
# This script generates the sensitivity result reported in
# paper Section 3.3.
# ============================================================

import pandas as pd
from scipy.stats import kendalltau

# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv("../data/lvi_results.csv")

# Aggregate to brand level (mean across engines)
brand_agg = df.groupby("brand_code")[["sov_score", "accuracy_score", "sentiment_score"]].mean().reset_index()
brand_agg.columns = ["brand", "sov", "accuracy", "sentiment"]

print(f"Loaded {len(df)} brand-engine rows")
print(f"Aggregated to {len(brand_agg)} brand-level rows")
print()

# ============================================================
# WEIGHTINGS TO TEST
# ============================================================

weightings = {
    "Default (0.35 / 0.30 / 0.35)":        (0.35, 0.30, 0.35),
    "Equal (0.33 / 0.33 / 0.33)":          (1/3,  1/3,  1/3),
    "Accuracy-heavy (0.30 / 0.40 / 0.30)": (0.30, 0.40, 0.30),
    "SoV-heavy (0.45 / 0.25 / 0.30)":      (0.45, 0.25, 0.30),
    "Sentiment-heavy (0.30 / 0.25 / 0.45)": (0.30, 0.25, 0.45),
}

# ============================================================
# COMPUTE LVI UNDER EACH WEIGHTING
# ============================================================

print("Weighting sensitivity analysis")
print("=" * 100)
print(f"{'Weighting':<42} {'A':>8} {'B':>8} {'C':>8} {'D':>8}   Rank order")
print("-" * 100)

rank_vectors = {}
for name, (w_sov, w_acc, w_sent) in weightings.items():
    scores = {}
    for _, row in brand_agg.iterrows():
        lvi = w_sov * row["sov"] + w_acc * row["accuracy"] + w_sent * row["sentiment"]
        scores[row["brand"]] = round(lvi, 1)
    ranked = sorted(scores.items(), key=lambda x: -x[1])
    order = " > ".join(f"{b}({s})" for b, s in ranked)
    print(f"{name:<42} {scores['A']:>8} {scores['B']:>8} {scores['C']:>8} {scores['D']:>8}   {order}")
    rank_vectors[name] = [b for b, _ in ranked]

# ============================================================
# KENDALL TAU AGREEMENT WITH DEFAULT
# ============================================================

print()
print("Kendall tau vs default weighting:")
default = list(weightings.keys())[0]
brands = ["A", "B", "C", "D"]
default_ranks = [rank_vectors[default].index(b) for b in brands]

for name in list(weightings.keys())[1:]:
    other_ranks = [rank_vectors[name].index(b) for b in brands]
    tau, _ = kendalltau(default_ranks, other_ranks)
    print(f"  vs {name:<45}  tau = {tau:.3f}")

# ============================================================
# INTERPRETATION
# ============================================================

print()
print("Interpretation:")
print("  Kendall tau = 1.0 means identical ranking to default")
print("  Kendall tau < 1.0 means rank inversions are present")
print()
print("If tau = 1.0 across multiple alternative weightings, the paper's brand-level")
print("conclusions are robust to reasonable variation in dimension weights, indicating")
print("that the specific choice of default weighting is not driving the findings.")
