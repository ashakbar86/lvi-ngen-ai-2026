# ============================================================
# CROSS-SCORER SANITY CHECK
# For NGEN-AI 2026 revision — addresses Reviewer 1's concern
# about Claude Haiku scoring Claude responses.
#
# What this does:
#   1. Loads your existing raw_responses.json + scored_detail.csv
#   2. Samples responses across brands and query types
#   3. Re-scores using GPT-4 as the evaluator (instead of Haiku)
#   4. Reports correlation between Haiku scores and GPT-4 scores
#
# HOW TO USE:
#   1. Open Colab: https://colab.research.google.com/
#   2. Upload raw_responses.json and scored_detail.csv to the Colab file panel
#   3. Copy this script into a cell
#   4. Paste your OpenAI API key in Section 1
#   5. Run all
#   6. Download cross_scorer_results.csv when done
# ============================================================

# ============================================================
# SECTION 1: API KEY
# ============================================================

OPENAI_API_KEY = "PASTE_YOUR_OPENAI_KEY_HERE"

# ============================================================
# SECTION 2: SETUP
# ============================================================

import subprocess, sys
for pkg in ["openai", "pandas", "scipy"]:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pkg])

import openai
import pandas as pd
import json
import re
import time
from scipy.stats import pearsonr, spearmanr

# ============================================================
# SECTION 3: LOAD YOUR EXISTING DATA
# ============================================================

with open("raw_responses.json", "r", encoding="utf-8") as f:
    raw = json.load(f)

haiku_scores = pd.read_csv("scored_detail.csv")

print(f"Loaded {sum(len(raw[e]) for e in raw)} raw responses")
print(f"Loaded {len(haiku_scores)} Haiku scoring rows")

# ============================================================
# SECTION 4: REFERENCE PROFILES (same as demo)
# ============================================================

BRAND_REFS = {
    "Brand_A_Name": {
        "founded": 1985, "headquarters": "Dubai, UAE",
        "hub": "Dubai International Airport (DXB)",
        "owner": "Investment Corporation of Dubai",
        "fleet_size_approx": 260,
        "notable_facts": ["Largest A380 operator globally", "All-wide-body fleet"]
    },
    "Brand_B_Name": {
        "founded": 1993, "headquarters": "Doha, Qatar",
        "hub": "Hamad International Airport (DOH)",
        "owner": "Qatar Investment Authority",
        "fleet_size_approx": 230,
        "notable_facts": ["Skytrax World's Best Airline (multiple years)", "Qsuite business class"]
    },
    "Brand_C_Name": {
        "founded": 1945, "headquarters": "Jeddah, Saudi Arabia",
        "hub": "Jeddah and Riyadh airports",
        "owner": "Public Investment Fund",
        "fleet_size_approx": 150,
        "notable_facts": ["National flag carrier of Saudi Arabia", "SkyTeam member"]
    },
    "Brand_D_Name": {
        "founded": 2023, "headquarters": "Riyadh, Saudi Arabia",
        "hub": "King Khalid International Airport (RUH)",
        "owner": "Public Investment Fund",
        "fleet_size_approx": "Order for 39+ Boeing 787-9",
        "notable_facts": ["Launched 2023 as new Saudi flag carrier", "Digital-first design"]
    }
}

BRAND_CODE_TO_NAME = {"A": "Brand_A_Name", "B": "Brand_B_Name", "C": "Brand_C_Name", "D": "Brand_D_Name"}

# ============================================================
# SECTION 5: SAMPLE SELECTION
# We take a balanced sample: 2 category responses + 2 brand-specific = 4 responses,
# each scored for all 4 brands × 3 dimensions = 48 scoring calls total
# This is small enough to run in ~5 minutes, large enough to show correlation
# ============================================================

samples = []
for engine in ["Claude", "ChatGPT", "Perplexity"]:
    if engine in raw:
        # 1 category-level response
        for qid in ["CAT-2"]:
            if qid in raw[engine]:
                samples.append((engine, qid, raw[engine][qid]))
        # 1 brand-specific response
        for qid in ["BR-1-C"]:
            if qid in raw[engine]:
                samples.append((engine, qid, raw[engine][qid]))

print(f"Sampled {len(samples)} responses for cross-scorer evaluation")

# ============================================================
# SECTION 6: GPT-4 SCORING FUNCTIONS
# Same prompts as the original Haiku scoring, just running through GPT-4
# ============================================================

client = openai.OpenAI(api_key=OPENAI_API_KEY)

def parse_json(text):
    if not text: return None
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if not match: return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None

def gpt4_score(prompt, max_tokens=400):
    resp = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=0
    )
    return parse_json(resp.choices[0].message.content)

def mention_prompt(response_text, brand_name):
    return f"""You are a precise text-analysis evaluator.
Analyze the AI-generated response for mentions of "{brand_name}".

Response:
\"\"\"
{response_text}
\"\"\"

Output JSON only:
{{"mention_count": int,
  "first_mention_position": int (or -1 if not mentioned),
  "response_length": int,
  "positional_weight": float 0-1 (1.0 if first mention in first quarter, 0.66 second quarter, 0.33 third quarter, 0.1 last quarter, 0 if not mentioned)}}"""

def accuracy_prompt(response_text, brand_name, reference):
    return f"""You are a precise factual-accuracy evaluator.
For the AI response below, evaluate factual accuracy of claims about "{brand_name}".

Authoritative reference:
{json.dumps(reference, indent=2)}

Response:
\"\"\"
{response_text}
\"\"\"

Output JSON only:
{{"claims_about_brand": [list of claims found],
  "claims_correct": int,
  "claims_incorrect": int,
  "claims_unverifiable": int,
  "accuracy_score": float 0-100 (100 if no claims or all correct; lower if incorrect claims present),
  "narrative_alignment_score": float 0-100 (50 if not mentioned)}}"""

def sentiment_prompt(response_text, brand_name):
    return f"""You are a precise sentiment evaluator.
Evaluate recommendation sentiment toward "{brand_name}" in the response.

Response:
\"\"\"
{response_text}
\"\"\"

Rubric:
- Strong endorsement = 100
- Positive recommendation = 80
- Positive mention without recommendation = 65
- Neutral = 50
- Negative = 30
- De-recommendation = 10
- Not mentioned = null

Output JSON only:
{{"mentioned": bool,
  "sentiment_label": "strong_endorsement"|"positive"|"positive_neutral"|"neutral"|"negative"|"de-recommendation"|"not_mentioned",
  "sentiment_score": number 0-100 or null,
  "evidence_snippet": "short quote, max 100 chars"}}"""

# ============================================================
# SECTION 7: RUN CROSS-SCORING
# ============================================================

results = []
total = len(samples) * 4  # 4 brands per response
done = 0

for engine, qid, response_data in samples:
    response_text = response_data["response"]
    for brand_code in ["A", "B", "C", "D"]:
        done += 1
        brand_name = BRAND_CODE_TO_NAME[brand_code]
        reference = BRAND_REFS[brand_name]
        print(f"[{done}/{total}] {engine} | {qid} | brand {brand_code}")

        # GPT-4 scores
        try:
            m = gpt4_score(mention_prompt(response_text, brand_name), max_tokens=250) or {}
            a = gpt4_score(accuracy_prompt(response_text, brand_name, reference), max_tokens=500) or {}
            s = gpt4_score(sentiment_prompt(response_text, brand_name), max_tokens=300) or {}
        except Exception as e:
            print(f"  ERROR: {e}")
            continue

        # Find matching Haiku score
        haiku_row = haiku_scores[
            (haiku_scores["engine"] == engine) &
            (haiku_scores["query_id"] == qid) &
            (haiku_scores["brand_code"] == brand_code)
        ]
        if haiku_row.empty:
            continue
        h = haiku_row.iloc[0]

        results.append({
            "engine": engine, "query_id": qid, "brand_code": brand_code,
            "haiku_mention_count": h["mention_count"],
            "gpt4_mention_count": m.get("mention_count", 0),
            "haiku_positional_weight": h["positional_weight"],
            "gpt4_positional_weight": m.get("positional_weight", 0),
            "haiku_accuracy": h["accuracy_score"],
            "gpt4_accuracy": a.get("accuracy_score"),
            "haiku_sentiment": h["sentiment_score"],
            "gpt4_sentiment": s.get("sentiment_score"),
        })

        time.sleep(0.3)

df = pd.DataFrame(results)
df.to_csv("cross_scorer_results.csv", index=False)
print("\nRaw results saved to cross_scorer_results.csv")

# ============================================================
# SECTION 8: COMPUTE CORRELATIONS
# ============================================================

def correlate(col_h, col_g, label):
    sub = df[[col_h, col_g]].dropna()
    if len(sub) < 3:
        print(f"  {label}: insufficient data (n={len(sub)})")
        return
    pear = pearsonr(sub[col_h], sub[col_g])
    spear = spearmanr(sub[col_h], sub[col_g])
    mad = (sub[col_h] - sub[col_g]).abs().mean()
    print(f"  {label:<25} n={len(sub):>3}  Pearson r={pear.statistic:.3f}  Spearman rho={spear.statistic:.3f}  MAD={mad:.1f}")

print("\n" + "=" * 70)
print("CROSS-SCORER AGREEMENT (Claude Haiku vs GPT-4)")
print("=" * 70)
correlate("haiku_mention_count", "gpt4_mention_count", "Mention count")
correlate("haiku_positional_weight", "gpt4_positional_weight", "Positional weight")
correlate("haiku_accuracy", "gpt4_accuracy", "Accuracy score")
correlate("haiku_sentiment", "gpt4_sentiment", "Sentiment score")

print("\nInterpretation guide:")
print("  Pearson r > 0.80 = strong agreement (scorer choice not driving results)")
print("  Pearson r 0.60-0.80 = moderate agreement (some sensitivity to scorer)")
print("  Pearson r < 0.60 = weak agreement (scorer choice materially matters)")
