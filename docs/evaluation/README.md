# Forecast archive

The national-team file contains predictions for 2022–2025 from a Dixon–Coles model fitted on earlier matches. It uses the recorded final score, which can include extra time. The model uses a five-year time-decay half-life, an L2 penalty of 0.01 and a 100-team fit limit. The file includes fixtures for which a team estimate was missing.

The tournament file covers selected fixtures from 2014 to 2024. It uses the score after 90 minutes. Model parameters were fixed before each tournament. The market probabilities come from normalizing the inverse decimal odds for a home win, draw or away win. Only one odds snapshot is available per fixture.

The two samples overlap in time and use different outcome definitions. Of the two figures in my original summary, the archived forecasts reproduce the rounded market baseline only. The script in this directory scores the saved probabilities against the recorded outcomes. Fitting the model again requires the original match data, odds snapshots and training cutoffs.

## Recheck the saved probabilities

Run `python docs/evaluation/check.py` from the repository root. The international holdout returned 2,089 correct calls in 4,257 matches with log loss 1.065466. In the smaller tournament sample the standalone model called 99 of 193 correctly (log loss 1.022930), the market 103 (0.982315) and the blend 104 (0.997935). The blend added one correct call over the market but assigned less probability to the observed results on average by log loss. The available blend predictions yield 53.89% accuracy. They do not establish a 54.9% result.
