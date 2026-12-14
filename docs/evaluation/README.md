# How well did the forecasts travel?

On 193 matches with comparable market probabilities, adding the model to the market changed the number of correct picks from **103 to 104**. The market alone had lower log loss. That one extra hit is weak evidence for a better forecaster.

| Sample and forecast | Correct | Accuracy | Log loss ↓ |
|---|---:|---:|---:|
| National teams · Dixon–Coles | 2,089 / 4,257 | 49.07% | 1.0655 |
| Matched subset · pure model | 99 / 193 | 51.30% | 1.0229 |
| Matched subset · market | 103 / 193 | 53.37% | **0.9823** |
| Matched subset · product blend | 104 / 193 | **53.89%** | 0.9979 |

## Two questions, two samples

**Can the model forecast later national-team matches?** I evaluated the [scoring model](../../src/models/score_models.py) on results dated 2022–2025 using earlier training data. This target uses the recorded final result, which may include extra time. The model has a five-year time-decay half-life, L2 penalty of 0.01 and a 100-team fit limit. Missing team estimates remain in the denominator.

**How does the blend compare with the market on the same matches?** The second sample spans selected tournament matches from 2014 to 2024. It uses the result after 90 minutes and excludes extra time. Parameters are frozen before each tournament. The market baseline normalizes the inverse decimal odds for home, draw and away. One archived snapshot per fixture limits what we can infer about information available at prediction time.

The 193 matches form a separate market comparison. Some dates predate the national holdout. The original [70-match review](../../PROJECT_PROGRESS.md) was exploratory and uses another sample.

## Recalculate

Run `python docs/evaluation/check.py` from the repository root with Python 3. The script scores the argmax and the negative natural logarithm of the probability assigned to the outcome. Lower log loss rewards well-calibrated confidence and penalizes confident mistakes.

[National forecasts](national.tsv) · [Matched forecasts](market.tsv) · [Checker](check.py)

The extracts contain dates, outcomes and model probabilities. They support scoring the saved forecasts. A fresh historical fit requires the original match data, market snapshots and training cutoffs.
