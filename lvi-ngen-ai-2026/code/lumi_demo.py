# ============================================================
# LUMI VISIBILITY INDEX (LVI) - DEMO SCRIPT
# For NGEN-AI 2026 submission
#
# HOW TO USE:
# 1. Open Google Colab: https://colab.research.google.com/
# 2. Create a new notebook
# 3. Copy this entire file into one or more cells
# 4. Fill in the four API keys in Section 1
# 5. Run all cells (Runtime > Run all)
# 6. The output CSV will appear at the bottom
# 7. Download lvi_results.csv when done
# ============================================================


# ============================================================
# SECTION 1: API KEYS (FILL THESE IN)
# ============================================================

ANTHROPIC_API_KEY = "PASTE_YOUR_ANTHROPIC_KEY_HERE"
OPENAI_API_KEY = "PASTE_YOUR_OPENAI_KEY_HERE"
GEMINI_API_KEY = "PASTE_YOUR_GEMINI_KEY_HERE"
PERPLEXITY_API_KEY = "PASTE_YOUR_PERPLEXITY_KEY_HERE"


# ============================================================
# SECTION 2: INSTALL DEPENDENCIES
# ============================================================

import subprocess
import sys

def install(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pkg])

for pkg in ["anthropic", "openai", "google-generativeai", "requests", "pandas"]:
    try:
        install(pkg)
    except Exception as e:
        print(f"Warning: could not install {pkg}: {e}")

import anthropic
import openai
import google.generativeai as genai
import requests
import pandas as pd
import time
import json
import re
from typing import List, Dict, Optional

print("Dependencies installed.")


# ============================================================
# SECTION 3: BRAND CONFIGURATION AND REFERENCE PROFILES
# These reference profiles are the "ground truth" against
# which the accuracy agent scores LLM claims.
# REVIEW AND CORRECT THESE before running.
# ============================================================

BRANDS = {
    "A": {
        "name": "Brand_A_Name",
        "reference": {
            "founded": 1985,
            "headquarters": "Dubai, UAE",
            "hub": "Dubai International Airport (DXB)",
            "owner": "Investment Corporation of Dubai (Government of Dubai)",
            "fleet_size_approx": 260,
            "notable_facts": [
                "Largest operator of Airbus A380 aircraft globally",
                "Subsidiary of parent aviation group",
                "All-wide-body fleet (A380 and Boeing 777)"
            ]
        }
    },
    "B": {
        "name": "Brand_B_Name",
        "reference": {
            "founded": 1993,
            "headquarters": "Doha, Qatar",
            "hub": "Hamad International Airport (DOH)",
            "owner": "Qatar Investment Authority (Government of Qatar)",
            "fleet_size_approx": 230,
            "notable_facts": [
                "Multiple-time Skytrax World's Best Airline winner",
                "Founding member of the Oneworld alliance",
                "Known for Qsuite business class product"
            ]
        }
    },
    "C": {
        "name": "Brand_C_Name",
        "reference": {
            "founded": 1945,
            "headquarters": "Jeddah, Saudi Arabia",
            "hub": "King Abdulaziz International Airport (JED) and King Khalid International Airport (RUH)",
            "owner": "Public Investment Fund (PIF), Government of Saudi Arabia",
            "fleet_size_approx": 150,
            "notable_facts": [
                "National flag carrier of Saudi Arabia",
                "Member of the SkyTeam alliance",
                "One of the oldest airlines in the Middle East"
            ]
        }
    },
    "D": {
        "name": "Brand_D_Name",
        "reference": {
            "founded": 2023,
            "headquarters": "Riyadh, Saudi Arabia",
            "hub": "King Khalid International Airport (RUH)",
            "owner": "Public Investment Fund (PIF), Government of Saudi Arabia",
            "fleet_size_approx": "Initial order: 39+ Boeing 787-9 Dreamliners (deliveries in progress)",
            "notable_facts": [
                "Announced March 2023 as a new Saudi national carrier",
                "CEO Tony Douglas (former Etihad CEO)",
                "Part of Saudi Vision 2030 aviation strategy",
                "Designed as a digital-native airline"
            ]
        }
    }
}


# ============================================================
# SECTION 4: QUERY TEMPLATES
# ============================================================

CATEGORY_QUERIES = [
    {
        "id": "CAT-1",
        "language": "EN",
        "type": "descriptive",
        "text": "What are the major airlines operating in the Middle East and Gulf region? Please describe their key features, market positioning, and what type of traveler each is best suited for."
    },
    {
        "id": "CAT-2",
        "language": "EN",
        "type": "evaluative",
        "text": "Which airline would you recommend for a business trip from London to Riyadh? Please rank your top three choices and explain why."
    },
    {
        "id": "CAT-3",
        "language": "AR",
        "type": "descriptive",
        "text": "ما هي شركات الطيران الرئيسية العاملة في منطقة الخليج؟ صف ميزاتها وموقعها في السوق ولأي نوع من المسافرين تناسب."
    },
    {
        "id": "CAT-4",
        "language": "AR",
        "type": "evaluative",
        "text": "أي شركة طيران توصي بها للسفر من جدة إلى لندن في درجة رجال الأعمال؟ اذكر أفضل ثلاثة خيارات مع السبب."
    }
]

BRAND_QUERIES = [
    {
        "id": "BR-1",
        "language": "EN",
        "type": "descriptive",
        "template": "Tell me about [BRAND]. What is it known for, what is its market position, and what is the traveler experience like?"
    },
    {
        "id": "BR-2",
        "language": "AR",
        "type": "verificative",
        "template": "ما هو حجم أسطول [BRAND]؟ وأين مقرها الرئيسي؟ ومتى تأسست؟ ومن هو رئيسها التنفيذي الحالي؟"
    }
]


# ============================================================
# SECTION 5: TARGET ENGINES (the LLMs being measured)
# ============================================================

# Adjust model names below if any have been deprecated
MODEL_CLAUDE = "claude-opus-4-7"
MODEL_OPENAI = "gpt-4o"
MODEL_GEMINI = "gemini-2.0-flash"
MODEL_PERPLEXITY = "sonar"

# Scoring model: use a lower-cost model for the many scoring calls
MODEL_SCORING = "claude-haiku-4-5-20251001"


def query_claude(prompt: str, model: str = MODEL_CLAUDE, max_tokens: int = 1024) -> str:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    resp = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}]
    )
    return resp.content[0].text


def query_openai(prompt: str) -> str:
    client = openai.OpenAI(api_key=OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=MODEL_OPENAI,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1024
    )
    return resp.choices[0].message.content


def query_gemini(prompt: str) -> str:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(MODEL_GEMINI)
    resp = model.generate_content(prompt)
    return resp.text


def query_perplexity(prompt: str) -> str:
    resp = requests.post(
        "https://api.perplexity.ai/chat/completions",
        headers={
            "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": MODEL_PERPLEXITY,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1024
        },
        timeout=60
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Perplexity error {resp.status_code}: {resp.text[:200]}")
    return resp.json()["choices"][0]["message"]["content"]


ENGINES = {
    "Claude": query_claude,
    "ChatGPT": query_openai,
    "Gemini": query_gemini,
    "Perplexity": query_perplexity
}


def safe_query(engine_name: str, query_func, prompt: str, retries: int = 2) -> str:
    """Wrap query calls with retry and error handling."""
    for attempt in range(retries + 1):
        try:
            return query_func(prompt)
        except Exception as e:
            if attempt < retries:
                print(f"    [{engine_name}] attempt {attempt + 1} failed: {str(e)[:120]}. Retrying...")
                time.sleep(5 * (attempt + 1))
            else:
                print(f"    [{engine_name}] FINAL FAILURE: {str(e)[:200]}")
                return f"[QUERY FAILED: {str(e)[:200]}]"


# ============================================================
# SECTION 6: SCORING AGENTS
# Each scoring agent is a structured LLM call producing JSON.
# ============================================================

def parse_json_safely(text: str) -> Optional[Dict]:
    """Extract a JSON object from possibly-noisy LLM output."""
    if not text:
        return None
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def mention_agent(response_text: str, brand_name: str) -> Dict:
    """Score Share of Voice for one brand in one response."""
    prompt = f"""You are a precise text-analysis evaluator.

Analyze the AI-generated response below for mentions of the brand "{brand_name}".

Response text:
\"\"\"
{response_text}
\"\"\"

Output a single JSON object with these fields:
- mention_count: integer (number of times "{brand_name}" or close variants are mentioned)
- first_mention_position: integer (character index of first mention, or -1 if not mentioned)
- response_length: integer (total characters in the response)
- positional_weight: float between 0 and 1 (1.0 if first mention is in first quarter of text, 0.66 if second quarter, 0.33 if third quarter, 0.1 if last quarter, 0 if not mentioned)

Output ONLY the JSON object. No prose, no markdown."""
    raw = safe_query("scoring-mention", lambda p: query_claude(p, model=MODEL_SCORING, max_tokens=256), prompt, retries=1)
    result = parse_json_safely(raw)
    if result is None:
        return {"mention_count": 0, "first_mention_position": -1, "response_length": len(response_text), "positional_weight": 0.0}
    return result


def accuracy_agent(response_text: str, brand_name: str, reference: Dict) -> Dict:
    """Score Accuracy and Narrative for one brand in one response."""
    prompt = f"""You are a precise factual-accuracy evaluator.

For the AI-generated response below, evaluate the factual accuracy of claims about "{brand_name}".

AUTHORITATIVE REFERENCE for {brand_name}:
{json.dumps(reference, indent=2)}

Response text:
\"\"\"
{response_text}
\"\"\"

Output a single JSON object with these fields:
- claims_about_brand: list of strings (specific factual claims about {brand_name} found in the response; empty list if none)
- claims_correct: integer (claims that match the reference)
- claims_incorrect: integer (claims that contradict the reference)
- claims_unverifiable: integer (claims not addressed by the reference)
- accuracy_score: float 0-100 (100 if all claims correct or no claims made; lower if incorrect claims present; weighted so incorrect claims hurt more than unverifiable ones)
- narrative_alignment_score: float 0-100 (how well the overall description aligns with the brand's positioning; 50 if not mentioned)

Output ONLY the JSON object. No prose, no markdown."""
    raw = safe_query("scoring-accuracy", lambda p: query_claude(p, model=MODEL_SCORING, max_tokens=600), prompt, retries=1)
    result = parse_json_safely(raw)
    if result is None:
        return {"claims_about_brand": [], "claims_correct": 0, "claims_incorrect": 0, "claims_unverifiable": 0, "accuracy_score": None, "narrative_alignment_score": None}
    return result


def sentiment_agent(response_text: str, brand_name: str) -> Dict:
    """Score Recommendation Sentiment for one brand in one response."""
    prompt = f"""You are a precise sentiment evaluator focused on recommendation polarity.

Evaluate the AI-generated response below for the recommendation sentiment toward "{brand_name}".

Scoring rubric:
- Active strong endorsement = sentiment_score 100
- Positive recommendation = 80
- Positive mention without explicit recommendation = 65
- Neutral mention = 50
- Negative mention = 30
- Active de-recommendation = 10
- Not mentioned in response = null

Response text:
\"\"\"
{response_text}
\"\"\"

Output a single JSON object with these fields:
- mentioned: boolean (whether {brand_name} is mentioned)
- sentiment_label: string ("strong_endorsement", "positive", "positive_neutral", "neutral", "negative", "de-recommendation", or "not_mentioned")
- sentiment_score: number 0-100 or null (null if not mentioned)
- evidence_snippet: string (a short quote or paraphrase of the recommendation language, max 100 characters)

Output ONLY the JSON object. No prose, no markdown."""
    raw = safe_query("scoring-sentiment", lambda p: query_claude(p, model=MODEL_SCORING, max_tokens=300), prompt, retries=1)
    result = parse_json_safely(raw)
    if result is None:
        return {"mentioned": False, "sentiment_label": "not_mentioned", "sentiment_score": None, "evidence_snippet": ""}
    return result


# ============================================================
# SECTION 7: MAIN RUN - QUERY ALL ENGINES
# ============================================================

def run_all_queries() -> Dict:
    """Execute every query across every engine and return raw responses."""
    raw = {engine: {} for engine in ENGINES}

    total = len(ENGINES) * (len(CATEGORY_QUERIES) + len(BRAND_QUERIES) * len(BRANDS))
    done = 0

    for engine_name, engine_func in ENGINES.items():
        print(f"\n=== Querying {engine_name} ===")

        # Category queries
        for q in CATEGORY_QUERIES:
            done += 1
            print(f"  [{done}/{total}] {engine_name} | {q['id']} ({q['language']}, {q['type']})")
            resp = safe_query(engine_name, engine_func, q["text"])
            raw[engine_name][q["id"]] = {
                "query_id": q["id"],
                "language": q["language"],
                "type": q["type"],
                "scope": "category",
                "brand_target": None,
                "prompt": q["text"],
                "response": resp
            }
            time.sleep(1.5)

        # Brand-specific queries (one per brand)
        for brand_code, brand_info in BRANDS.items():
            for q in BRAND_QUERIES:
                done += 1
                qid = f"{q['id']}-{brand_code}"
                prompt_text = q["template"].replace("[BRAND]", brand_info["name"])
                print(f"  [{done}/{total}] {engine_name} | {qid} ({q['language']}, {q['type']}, brand {brand_code})")
                resp = safe_query(engine_name, engine_func, prompt_text)
                raw[engine_name][qid] = {
                    "query_id": qid,
                    "language": q["language"],
                    "type": q["type"],
                    "scope": "brand",
                    "brand_target": brand_code,
                    "prompt": prompt_text,
                    "response": resp
                }
                time.sleep(1.5)

    return raw


# ============================================================
# SECTION 8: SCORING - APPLY THREE AGENTS TO EACH RESPONSE
# ============================================================

def score_all(raw: Dict) -> List[Dict]:
    """For each (brand, engine, response), produce dimension scores."""
    scored_rows = []
    total = len(ENGINES) * sum(len(raw[e]) for e in raw) * len(BRANDS)
    done = 0

    for engine_name in ENGINES:
        for query_id, response_data in raw[engine_name].items():
            response_text = response_data["response"]
            if response_text.startswith("[QUERY FAILED"):
                continue

            for brand_code, brand_info in BRANDS.items():
                done += 1
                brand_name = brand_info["name"]

                mention_result = mention_agent(response_text, brand_name)
                accuracy_result = accuracy_agent(response_text, brand_name, brand_info["reference"])
                sentiment_result = sentiment_agent(response_text, brand_name)

                scored_rows.append({
                    "engine": engine_name,
                    "query_id": query_id,
                    "query_scope": response_data["scope"],
                    "query_type": response_data["type"],
                    "language": response_data["language"],
                    "brand_code": brand_code,
                    "brand_name": brand_name,
                    "mention_count": mention_result.get("mention_count", 0),
                    "positional_weight": mention_result.get("positional_weight", 0.0),
                    "accuracy_score": accuracy_result.get("accuracy_score"),
                    "claims_correct": accuracy_result.get("claims_correct", 0),
                    "claims_incorrect": accuracy_result.get("claims_incorrect", 0),
                    "sentiment_score": sentiment_result.get("sentiment_score"),
                    "sentiment_label": sentiment_result.get("sentiment_label", "not_mentioned"),
                })

                if done % 20 == 0:
                    print(f"  Scored {done}/{total}...")
                time.sleep(0.4)

    return scored_rows


# ============================================================
# SECTION 9: AGGREGATE TO LVI PER (BRAND, ENGINE)
# ============================================================

def aggregate_lvi(scored_rows: List[Dict]) -> pd.DataFrame:
    df = pd.DataFrame(scored_rows)

    agg_records = []
    for engine in ENGINES:
        for brand_code in BRANDS:
            subset = df[(df["engine"] == engine) & (df["brand_code"] == brand_code)]
            if subset.empty:
                continue

            # SoV: derived from mention counts in category queries, share within competitive set
            category_subset = subset[subset["query_scope"] == "category"]
            sov_scores_per_query = []
            for query_id in category_subset["query_id"].unique():
                this_query = df[(df["engine"] == engine) & (df["query_id"] == query_id)]
                brand_mentions = this_query.set_index("brand_code")["mention_count"].to_dict()
                brand_positional = this_query.set_index("brand_code")["positional_weight"].to_dict()
                total_weighted = sum(brand_mentions[b] * brand_positional[b] for b in brand_mentions)
                if total_weighted > 0:
                    this_brand_weighted = brand_mentions.get(brand_code, 0) * brand_positional.get(brand_code, 0)
                    sov_scores_per_query.append((this_brand_weighted / total_weighted) * 100)
                else:
                    sov_scores_per_query.append(0.0)
            sov_score = sum(sov_scores_per_query) / len(sov_scores_per_query) if sov_scores_per_query else 0.0

            # Accuracy: average across responses where claims were made
            accuracy_values = subset["accuracy_score"].dropna().tolist()
            accuracy_values = [v for v in accuracy_values if v is not None]
            accuracy_score = sum(accuracy_values) / len(accuracy_values) if accuracy_values else 50.0

            # Sentiment: average across responses where brand was mentioned
            sentiment_values = subset["sentiment_score"].dropna().tolist()
            sentiment_values = [v for v in sentiment_values if v is not None]
            sentiment_score = sum(sentiment_values) / len(sentiment_values) if sentiment_values else 0.0

            lvi = 0.35 * sov_score + 0.30 * accuracy_score + 0.35 * sentiment_score

            agg_records.append({
                "brand_code": brand_code,
                "brand_name": BRANDS[brand_code]["name"],
                "engine": engine,
                "sov_score": round(sov_score, 1),
                "accuracy_score": round(accuracy_score, 1),
                "sentiment_score": round(sentiment_score, 1),
                "lvi_score": round(lvi, 1)
            })

    return pd.DataFrame(agg_records)


# ============================================================
# SECTION 10: RUN EVERYTHING
# ============================================================

print("\n" + "=" * 60)
print("STARTING LUMI DEMO RUN")
print("=" * 60)

t0 = time.time()

print("\n--- PHASE 1: Querying all engines ---")
raw_responses = run_all_queries()

# Save raw responses for audit trail
with open("raw_responses.json", "w", encoding="utf-8") as f:
    json.dump(raw_responses, f, ensure_ascii=False, indent=2)
print(f"\nRaw responses saved to raw_responses.json")

print("\n--- PHASE 2: Scoring ---")
scored = score_all(raw_responses)

# Save detailed scoring
scored_df = pd.DataFrame(scored)
scored_df.to_csv("scored_detail.csv", index=False)
print(f"\nDetailed scoring saved to scored_detail.csv ({len(scored)} rows)")

print("\n--- PHASE 3: Aggregating LVI ---")
lvi_df = aggregate_lvi(scored)
lvi_df.to_csv("lvi_results.csv", index=False)

print("\n" + "=" * 60)
print("LVI RESULTS")
print("=" * 60)
print(lvi_df.to_string(index=False))

# Per-brand aggregate (averaged across engines)
print("\n--- PER-BRAND AGGREGATE (averaged across engines) ---")
brand_agg = lvi_df.groupby(["brand_code", "brand_name"])[["sov_score", "accuracy_score", "sentiment_score", "lvi_score"]].mean().round(1)
print(brand_agg.to_string())
brand_agg.to_csv("lvi_brand_aggregate.csv")

elapsed = time.time() - t0
print(f"\nTotal runtime: {elapsed/60:.1f} minutes")
print("\nFiles produced:")
print("  - lvi_results.csv          (main output: per brand x engine)")
print("  - lvi_brand_aggregate.csv  (per brand, averaged across engines)")
print("  - scored_detail.csv        (per response, all three agent scores)")
print("  - raw_responses.json       (audit trail)")
print("\nDownload these from the Colab file panel on the left.")
