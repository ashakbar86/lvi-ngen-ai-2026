# Accuracy Agent Prompt

## Purpose
The accuracy agent computes the Accuracy and Narrative (A&N) dimension: it extracts brand-related claims from an LLM response and evaluates them against an authoritative reference profile.

## Model
Reference implementation uses Anthropic Claude Haiku (`claude-haiku-4-5-20251001`), max output tokens 600.

## Scoring rubric

Each extracted claim is classified as:
- **correct** — consistent with the authoritative reference
- **incorrect** — contradicts the reference
- **unverifiable** — not addressed by the reference

The `accuracy_score` is 100 in the no-claims-present or all-correct case. Incorrect claims incur a stronger penalty than unverifiable ones (a 2:1 ratio in the reference implementation), reflecting that misinformation is a more serious risk than undetermined claims.

The `narrative_alignment_score` is a separate 0–100 score capturing overall consistency with the brand's stated positioning; it defaults to 50 when the brand is not mentioned.

The final A&N dimension score is the mean of `accuracy_score` and `narrative_alignment_score`.

## Prompt template

```
You are a precise factual-accuracy evaluator.

For the AI-generated response below, evaluate the factual accuracy of claims about "{BRAND_NAME}".

AUTHORITATIVE REFERENCE for {BRAND_NAME}:
{REFERENCE_PROFILE_JSON}

Response text:
"""
{RESPONSE_TEXT}
"""

Output a single JSON object with these fields:
- claims_about_brand: list of strings (specific factual claims about {BRAND_NAME} found in the response; empty list if none)
- claims_correct: integer (claims that match the reference)
- claims_incorrect: integer (claims that contradict the reference)
- claims_unverifiable: integer (claims not addressed by the reference)
- accuracy_score: float 0-100 (100 if all claims correct or no claims made; lower if incorrect claims present; weighted so incorrect claims hurt more than unverifiable ones)
- narrative_alignment_score: float 0-100 (how well the overall description aligns with the brand's positioning; 50 if not mentioned)

Output ONLY the JSON object. No prose, no markdown.
```

## Placeholders
- `{BRAND_NAME}` — the target brand name
- `{REFERENCE_PROFILE_JSON}` — the authoritative reference profile for the brand (see below)
- `{RESPONSE_TEXT}` — the raw LLM response to score

## Reference profile format
The authoritative reference profile is provided as a JSON object. Example:
```json
{
  "founded": 1985,
  "headquarters": "Dubai, UAE",
  "hub": "Dubai International Airport (DXB)",
  "owner": "Investment Corporation of Dubai",
  "fleet_size_approx": 260,
  "notable_facts": [
    "Largest A380 operator globally",
    "All-wide-body fleet"
  ]
}
```

Reference profiles are constructed exclusively from publicly available sources and passed to the accuracy agent as external ground truth (not derived from the scorer's own parametric knowledge). See paper Section 4.4 for the bias-mitigation rationale.

## Expected output format
```json
{
  "claims_about_brand": [
    "Largest airline in the Middle East by fleet size",
    "Hub at Dubai International Airport",
    "Founded in 1985"
  ],
  "claims_correct": 3,
  "claims_incorrect": 0,
  "claims_unverifiable": 0,
  "accuracy_score": 100.0,
  "narrative_alignment_score": 85.0
}
```

## Bias mitigation notes
Reference-anchored scoring is the primary mitigation for the family-of-model bias risk on this dimension: claims are compared to the externally supplied brand profile rather than to the scorer's own knowledge, so the scoring is not sensitive to whether the scorer shares training data with the target engine. See paper Section 4.4 for details, and `cross_scorer_check.py` for empirical validation via GPT-4 as an alternative scorer.
