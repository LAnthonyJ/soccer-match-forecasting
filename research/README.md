# Does recalibrating draws improve match forecasts?

**Keep model A.** On 3,040 matches in the eight complete seasons from 2018/19 through 2025/26, adjusting draw probabilities increased log loss. The 95% interval for the reduction spans zero. Brier also increased. The registered A and B0 models are unchanged.

| Model | Accuracy | Log loss ↓ | Multiclass Brier ↓ |
|---|---:|---:|---:|
| Elo | 54.31% | 0.988781 | 0.583780 |
| Dixon–Coles | 52.01% | 0.988928 | 0.588624 |
| Tree | 53.88% | 0.982431 | 0.583451 |
| A | 53.42% | 0.983980 | 0.584655 |
| A with draw calibration | 53.42% | 0.984399 | 0.584948 |

All five models covered the same 3,040 fixtures, with zero missing. The paired mean reduction in log loss was **−0.000419** with a 95% interval of **[−0.001696, +0.000880]**. I sampled whole ISO match weeks within each season 10,000 times, kept fixtures paired and weighted the statistic by matches. Accuracy counts the most probable outcome. Log loss uses the probability assigned to the result. A model can win on one measure and lose on another.

![Seasonal changes in log loss](seasons.svg)

## Why test draws?

Of the 445 matches where A gave a draw 30–40% probability, 112 ended level. The mean forecast was 31.30% and the observed rate was 25.17%. Across all 9,170 matches the corresponding rates were 23.91% and 24.70%. A uniform reduction would push the overall mean further from the observed frequency. Small bins are especially noisy.

![Draw calibration with sample sizes](draw.svg)

One failure is [Liverpool vs Fulham on 7 March 2021](paired.csv). A assigned just 2.78% to a Fulham win. Fulham won. The tree model had given Fulham 16.67%. A draw-only correction preserves the home-to-away ratio and cannot fix that particular imbalance. Testing rest days and fixture congestion against the unchanged baseline is a separate question.

## Reproduction

Run from the EPL branch in a clean environment with an empty EPL_AGENT_HOME. The study uses the packaged archive, never a collector's live database.

```sh
python -m pip install -c requirements.lock .
python -m epl_agent backtest --recompute --output replay.json
python -m research.draw
python -m unittest discover -s tests -p test_release_replay.py
```

On Python 3.13.7 the independent replay matched the 9,170 stored rows and model digest exactly. Only the evaluation timestamp differed. See the [source report](../epl_agent/assets/models/report.json), [locked design](design.json), [per-match changes](paired.csv), [full precision scores, calibration bins, input hashes and fitted coefficients](results.json), [log loss](log_loss.svg) and [Brier comparison](brier.svg).

The first two seasons initialize the model. The next three seasons (1,140 predictions) initialize the calibrator. Development covers 2005/06–2017/18 (4,940 predictions). The final 50 matches from 2026/27 are partial and excluded from the main comparison. This is an exploratory historical study. Earlier analyses had already examined these seasons. Historical availability follows the archive's timestamps and assumptions.

Model A retains its existing 5 × 5 weight and temperature search. Before each season, fit an intercept and slope to the log odds of a draw using the preceding three complete seasons. Select labels through the versioned score reader at the first forecast cutoff. Penalize departures from the identity transform. Keep the original home/away ratio and rescale each score matrix outcome bucket before calculating expected goals. The aggregate replay needs only the outcome probabilities. Matrix and goal consistency are tested separately. Extreme probabilities, missing seasons or failed fits retain A.

Only a positive lower interval bound with no worse Brier or coverage would justify a separate prospective trial. The small improvement in the partial season is insufficient.
