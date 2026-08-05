# LVI: LUMI Visibility Index — NGEN-AI 2026 Supplementary Materials

This repository contains the reference implementation, prompts, data, and analysis scripts accompanying the paper:

**"The LUMI Visibility Index (LVI): A Composite Framework for Measuring Brand Representation Across Frontier Generative AI Systems"**
Ashwaq Akbar (TRACCS, Jeddah, Saudi Arabia)
Presented at NGEN-AI 2026, University of Trento, Italy, September 1–4, 2026.

## Purpose

The materials in this repository make the case study in the paper fully reproducible and provide the exact prompts, data, and analysis code so that reviewers, extension researchers, and practitioners can replicate, extend, or critique the methodology.

## Repository Structure

```
lvi-ngen-ai-2026/
├── README.md                     — this file
├── LICENSE                       — MIT license
├── CITATION.cff                  — citation metadata
├── code/
│   ├── lumi_demo.py             — main LVI evaluation pipeline
│   ├── cross_scorer_check.py    — GPT-4-as-scorer sanity check
│   └── weighting_sensitivity.py — sensitivity analysis under alternative weightings
├── prompts/
│   ├── mention_agent.md         — Share of Voice scoring prompt
│   ├── accuracy_agent.md        — Accuracy and Narrative scoring prompt
│   └── sentiment_agent.md       — Recommendation Sentiment scoring prompt
└── data/
    ├── lvi_results.csv          — main output: LVI per brand per engine
    ├── lvi_brand_aggregate.csv  — brand-level aggregates averaged across engines
    ├── scored_detail.csv        — per-response, per-brand, per-agent scoring
    ├── raw_responses.json       — full raw LLM responses (audit trail)
    ├── cross_scorer_results.csv — cross-scorer sanity check outputs
    └── weighting_sensitivity_results.md — sensitivity table + interpretation
```

## Case Study Summary

The reference case study applied LVI to four airlines operating in the Middle East and global aviation markets, anonymized in the paper as Brand A through Brand D. Each brand was probed with a 12-query protocol per engine (four category-level queries plus two brand-specific queries), executed across three frontier LLMs: Anthropic Claude, OpenAI GPT-4, and Perplexity Sonar. A fourth engine (Google Gemini) was included in the initial design but excluded from results due to model-availability issues during the evaluation window. Scoring across all three dimensions (Share of Voice, Accuracy and Narrative, Recommendation Sentiment) was performed by Anthropic Claude Haiku acting as three independent scoring agents.

The full run produced 36 raw LLM responses and 144 brand-engine-response evaluations.

## Reproducing the Case Study

### Requirements

- Python 3.10 or later
- API access to Anthropic Claude, OpenAI GPT-4, and Perplexity Sonar
- Approximately $30–60 in API credits across the three providers

### Running the pipeline

The main pipeline is `code/lumi_demo.py`. It is designed to run end-to-end in a Google Colab notebook. See the header comments in that file for step-by-step instructions.

Briefly:
1. Open Google Colab and create a new notebook
2. Copy the entire content of `code/lumi_demo.py` into a cell
3. Paste your Anthropic, OpenAI, and Perplexity API keys in Section 1 of the script
4. Review the brand reference profiles in Section 3 (adjust if any facts have changed)
5. Run all cells; total runtime approximately 30–40 minutes
6. The script produces `lvi_results.csv`, `lvi_brand_aggregate.csv`, `scored_detail.csv`, and `raw_responses.json`

### Model versions used in the case study

Reproducibility note: LLM model behavior is not fully stable across time even for the same model identifier. The reference case study used the following model versions on June 21, 2026:

- Anthropic Claude (target engine): `claude-opus-4-7`
- OpenAI GPT-4 (target engine): `gpt-4o`
- Perplexity Sonar (target engine): `sonar`
- Anthropic Claude Haiku (scoring agent): `claude-haiku-4-5-20251001`

Later runs may produce systematically different absolute scores as underlying models are updated. The methodology (dimension definitions, scoring rubrics, aggregation formula) remains stable regardless.

## Supplementary Analyses

### Cross-scorer sanity check

The paper reports a cross-scorer sanity check (Section 4.4) in which GPT-4 was used as an alternative evaluator to Claude Haiku on a sample of six responses across engines and query types (24 dimension-score comparisons total). See `code/cross_scorer_check.py` and `data/cross_scorer_results.csv`.

Headline finding: Mention count and positional weight (which determine Share of Voice) showed strong inter-scorer agreement (Pearson r = 0.923 and 0.975 respectively), indicating that the paper's central Brand D omission finding is robust to scorer choice. Interpretive dimensions (Accuracy, Sentiment) showed weak inter-scorer agreement, consistent with known variability in LLM-based evaluation of subjective content.

### Weighting sensitivity

The paper reports a weighting sensitivity analysis (Section 3.3) demonstrating that brand rank orderings are preserved under four of five alternative weightings (Kendall τ = 1.000). See `code/weighting_sensitivity.py` and `data/weighting_sensitivity_results.md`.

## Data Notes

- **Anonymization.** Brand identities are anonymized as Brand A through Brand D in both the paper and in `raw_responses.json`. Original brand names were used at query time (so that the LLMs would respond about specific real brands) but are replaced with pseudonyms in the released data. The mapping is not released.
- **Reference profiles.** Reference profiles used by the accuracy agent (founding year, headquarters, hub, ownership, approximate fleet size, notable facts) are constructed exclusively from publicly available sources.
- **Language coverage.** Queries were drafted natively in English and Arabic. Responses in the raw data reflect the original language of the query.

## Citation

If you use these materials, please cite the paper. See `CITATION.cff` for a machine-readable citation record.

## License

MIT License. See `LICENSE` file.

## Contact

Ashwaq Akbar — ashwaq.akbar@traccs.net

## Acknowledgments

This work was conducted independently by the author while affiliated with TRACCS (Trans-Arabian Creative Communications). No external funding was received. The author thanks the NGEN-AI 2026 Program Committee and the three reviewers for their constructive feedback during the review process.
