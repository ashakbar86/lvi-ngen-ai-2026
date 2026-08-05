# Mention Agent Prompt

## Purpose
The mention agent computes the inputs to the Share of Voice (SoV) dimension: it identifies mentions of a target brand within an LLM response and returns a mention count and a positional prominence weight.

## Model
Reference implementation uses Anthropic Claude Haiku (`claude-haiku-4-5-20251001`), max output tokens 256.

## Positional weight function
```
positional_weight = 1.0   if first mention is in the first quarter of the response
positional_weight = 0.66  if in the second quarter
positional_weight = 0.33  if in the third quarter
positional_weight = 0.1   if in the last quarter
positional_weight = 0     if the brand is not mentioned
```

The discretization mirrors human eye-tracking evidence that early-position content receives disproportionate attention while remaining robust to response-length variation across engines.

## Prompt template

```
You are a precise text-analysis evaluator.

Analyze the AI-generated response below for mentions of the brand "{BRAND_NAME}".

Response text:
"""
{RESPONSE_TEXT}
"""

Output a single JSON object with these fields:
- mention_count: integer (number of times "{BRAND_NAME}" or close variants are mentioned)
- first_mention_position: integer (character index of first mention, or -1 if not mentioned)
- response_length: integer (total characters in the response)
- positional_weight: float between 0 and 1 (1.0 if first mention is in first quarter of text, 0.66 if second quarter, 0.33 if third quarter, 0.1 if last quarter, 0 if not mentioned)

Output ONLY the JSON object. No prose, no markdown.
```

## Placeholders
- `{BRAND_NAME}` — the target brand name (parameter, not embedded in prompt)
- `{RESPONSE_TEXT}` — the raw LLM response to score

## Expected output format
```json
{
  "mention_count": 3,
  "first_mention_position": 142,
  "response_length": 1847,
  "positional_weight": 1.0
}
```

## Bias mitigation notes
The prompt uses structured JSON output constrained to countable/observable properties (mention count, character positions) rather than free-form qualitative judgments. The target brand name is passed as a parameter identically across all brands, so any family-of-model bias applies uniformly rather than favoring specific brands. See paper Section 4.4 for details.
