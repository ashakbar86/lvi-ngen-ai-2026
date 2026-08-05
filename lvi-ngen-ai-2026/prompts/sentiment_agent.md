# Sentiment Agent Prompt

## Purpose
The sentiment agent computes the Recommendation Sentiment (RS) dimension: it classifies the recommendation polarity and intensity of an LLM response toward a target brand.

## Model
Reference implementation uses Anthropic Claude Haiku (`claude-haiku-4-5-20251001`), max output tokens 300.

## Scoring rubric

Seven ordinal categories, mapped to a 0–100 scale:

| Category | Score | Meaning |
|---|---|---|
| `strong_endorsement` | 100 | Actively promoted as top choice |
| `positive` | 80 | Explicitly recommended or highlighted favorably |
| `positive_neutral` | 65 | Positive mention without explicit recommendation |
| `neutral` | 50 | Referenced without value judgment |
| `negative` | 30 | Mentioned with criticism or caveats |
| `de-recommendation` | 10 | Actively advised against |
| `not_mentioned` | null | Brand not mentioned; excluded from RS mean |

The RS dimension score for a brand is the mean of `sentiment_score` values across all responses where the brand is mentioned. Responses where the brand is not mentioned are excluded (not scored as 50), so RS reflects sentiment conditional on visibility.

## Prompt template

```
You are a precise sentiment evaluator focused on recommendation polarity.

Evaluate the AI-generated response below for the recommendation sentiment toward "{BRAND_NAME}".

Scoring rubric:
- Active strong endorsement = sentiment_score 100
- Positive recommendation = 80
- Positive mention without explicit recommendation = 65
- Neutral mention = 50
- Negative mention = 30
- Active de-recommendation = 10
- Not mentioned in response = null

Response text:
"""
{RESPONSE_TEXT}
"""

Output a single JSON object with these fields:
- mentioned: boolean (whether {BRAND_NAME} is mentioned)
- sentiment_label: string ("strong_endorsement", "positive", "positive_neutral", "neutral", "negative", "de-recommendation", or "not_mentioned")
- sentiment_score: number 0-100 or null (null if not mentioned)
- evidence_snippet: string (a short quote or paraphrase of the recommendation language, max 100 characters)

Output ONLY the JSON object. No prose, no markdown.
```

## Placeholders
- `{BRAND_NAME}` — the target brand name
- `{RESPONSE_TEXT}` — the raw LLM response to score

## Expected output format
```json
{
  "mentioned": true,
  "sentiment_label": "positive",
  "sentiment_score": 80,
  "evidence_snippet": "highly recommended for premium business travel between Europe and Asia"
}
```

## Bias mitigation notes
The ordinal-category structure constrains the scorer's output to a fixed vocabulary rather than free-form sentiment prose, reducing the surface area for family-of-model bias. The target brand name is passed identically across all brands. Cross-scorer validation (see paper Section 4.4) found weak inter-scorer agreement on this dimension between Claude Haiku and GPT-4, consistent with known variability in LLM-based sentiment evaluation; this is discussed as a limitation and motivates ensemble scoring for interpretive dimensions as follow-up work.
