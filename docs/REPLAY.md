# From kickoff to a checkable forecast in one minute

[Dashboard](https://lanthonyj.github.io/soccer-match-forecasting/) · [Match](https://lanthonyj.github.io/soccer-match-forecasting/#/match/2026-27_nottingham-forest_chelsea) · [Original receipt](https://github.com/LAnthonyJ/soccer-match-forecasting/issues/1#issuecomment-7202154858) · [Scores](https://lanthonyj.github.io/soccer-match-forecasting/#/report)

<img src="home-mobile.png" width="300" alt="Schedule with separate snapshot and result dates"> <img src="replay-mobile.png" width="300" alt="Post-match card with the original three probabilities and scoring details">

**0–15 seconds** · Check when the dashboard was built and how far results have been confirmed. The two clocks can differ. Open 我的球队 to follow a club on this device and export its next verified match to a calendar. Reimport after a schedule change.

**15–40 seconds** · Open Forest vs Chelsea. Forest had the largest probability at 37.7%, just 2.7 percentage points ahead of Chelsea. A draw had 27.3%. The 3–2 home win gave A log loss 0.9767 and Brier 0.5860. Expand 核验原始记录 to compare the hash with the original public comment. Copying the match link pins that receipt. An older batch may still say it is waiting for the score.

**40–60 seconds** · Open 成绩. Explore historical probabilities, then compare the pilot and formal panels. Only timely receipts with confirmed results score. The pilot has one independently scored result in the December release. It cannot establish model quality. Market coverage requires contemporaneous quotes. A missing quote never becomes a synthetic market baseline.

## What I built

I combined a score distribution and tree forecasts, tracked schedule changes and separated the mutable preview from the original prediction. Every scored forecast links the fixture, kickoff revision, model, cutoff and witness. Two other observations can be collected around 72 hours and one hour before kickoff. They are display-only and are never reconstructed after the fact.

A late receipt or a disputed result cannot enter official scores. Rescheduling invalidates the previous revision. After six hours without a new snapshot the page warns of delays. After 24 hours the public dashboard suppresses live previews. The header can still reflect missing results even when new snapshots are arriving.

The [negative calibration result](../research/) explains why A is unchanged. A historical replay uses reconstructed information availability. The 2026/27 pilot tests collection and scoring. The formal seasons are 2027/28 and 2028/29.

[Data](DATA.md) · [Model](MODEL.md) · [Scoring protocol](EVALUATION.md) · [Operations and release checks](RELEASE-CHECKS.md)
