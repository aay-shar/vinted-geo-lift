# Extra search interest in New York around Vinted's US launch

Aayush Sharma · 8 December 2026 · Code and data: https://github.com/sodiumhaze/vinted-geo-lift

## Question

How much extra Google search interest in "vinted" did the New York NY metro have, over and above the national movement, in the months around Vinted's New York-focused US launch (2026-01-23)?

## Finding

From October 2025 to mid-March 2026, search interest in New York ran at about 2 to 2.7 times what the comparison states predict. That is 225 to 327 index points over and above the national movement, and the launch weeks are the highest. The rise began in October, three months before the launch, and no published event explains it. From mid-March there is no clear extra (25, with an interval that crosses zero).

| Phase | Weeks | Number of weeks | Average weekly lift | Probability the lift is above zero | Actual / mix |
|---|---|---|---|---|---|
| Early rise, no published cause | 2025-10-05 to 2025-11-09 | 6 | 255.7 [233.4 to 278.1] | 1.00 | 405 / 149 |
| Cross-border test | 2025-11-16 to 2026-01-11 | 9 | 224.8 [196.2 to 253.2] | 1.00 | 464 / 240 |
| Launch campaign, first 8 weeks | 2026-01-18 to 2026-03-08 | 8 | 326.9 [293.1 to 360.1] | 1.00 | 595 / 268 |
| After the launch weeks | 2026-03-15 to 2026-05-10 | 9 | 25.1 [-36.4 to 84.3] | 0.75 | 531 / 506 |

Units are index points: 100 is New York NY's average clean week (the weeks before 2025-10-05, without the masked weeks). Brackets give 90% credible intervals. "Actual / mix" is the average index of New York NY against the average index the mix of states predicts.

The intervals count weekly noise and the uncertainty in the weights only, so they are too narrow (see the limits). For scale: at 6 dates where nothing happened, the same method found 8-week lifts from -3.5 to 20.3.

## Chart

![Actual search interest in New York NY against its synthetic control](outputs/real/figures/02_actual_vs_counterfactual.png)

Until September 2025 the mix follows New York, apart from the masked spike weeks, with a typical weekly error of about 20 index points. From October 2025 New York runs far above the mix, and in spring 2026 the mix catches up.

## How it was measured

1. Google Trends weekly search interest for "vinted" in the New York NY metro and 3 large US states (California, Texas, Florida), one download per place, cleaned and tested with dbt and DuckDB. Smaller places show 0 in most weeks, so only a few large states could be used.
2. The model learns only from the clean period: 87 weeks from 2023-12-31 to 2025-09-28, without 5 masked weeks. Each place is indexed to its own average clean week.
3. A Bayesian synthetic control in PyMC learns the weighted mix of the states that tracks New York NY in the clean period. Weights: California 0.79, Texas 0.12, Florida 0.09.
4. In each later phase that mix stands in for New York NY. Lift is actual minus mix, with credible intervals from the posterior.
5. Checks:
   - Holdout: 7 of 8 of the last clean weeks, held back from the fit, fall inside the interval (average gap 20.6 [3.9 to 37.0]).
   - Placebo in time: at 6 pretend launch dates in the clean period, the same model found 8-week lifts from -3.5 to 20.3.
   - Leave one state out: the phase lifts ranged Early rise, no published cause: 235.3 to 258.6; Cross-border test: 211.1 to 227.5; Launch campaign, first 8 weeks: 319.5 to 327.8; After the launch weeks: -38.6 to 33.8.
   - Masked weeks put back into the fit: Early rise, no published cause: 238.2; Cross-border test: 212.2; Launch campaign, first 8 weeks: 306.0; After the launch weeks: 40.4.
   - Known truth: on invented data with a planted lift in each phase, the estimate was within 4% of the planted lift in every phase (largest miss); 2 of 4 intervals held it.

## How the design changed

The first design used 23 January 2026 as the only start date and failed its own holdout check (4 of 8 weeks inside the interval; average gap 138 index points against an 8-week lift of 172). The data showed why: New York NY rises from the week of 5 October 2025, months before the launch, and a nationwide spike in July and August 2025, with no known cause, hit the states much harder than New York NY. The model now learns only from the weeks before 5 October 2025, without the spike, and reports each later phase on its own. The second and third phase start at the two published steps: the UK-New York cross-border test, reported from the week of 17 November 2025, and the launch campaign, with a press release on 23 January 2026.

## What this proxy cannot tell

- The end of the clean period was read from the data. New York NY leaves the states in the week of 5 October 2025, and no published event explains it, so the first phase is described, not attributed.
- The launch campaign did not start from a quiet baseline. New York was already high in the test phase, so the launch weeks cannot be read as the effect of the campaign alone.
- Only 3 states could be used as comparison places, and California carries most of the mix (weight 0.79). Without California the first three phases stay at 235, 211 and 320, but the last phase turns negative (-39).
- The states themselves about doubled from November 2025. Every number here is New York NY's extra over that national movement, not its total growth.
- The credible intervals are too narrow, because they treat each week's error as independent. In the test on invented data the estimates were within 4% of the planted lift, but only 2 of 4 intervals held it. The practical error is about 20 index points: that is the size of the holdout gap (20.6), the largest placebo lift (20.3) and the error in the clean period (19.9).
- Search interest is not installs, listings or sales. It shows attention, not business value.
- Trends values are sampled, rounded to whole numbers and relative to each download's peak. Small changes are within the noise.

## What I would test next with internal data

1. A randomised geo experiment for the next city launch: choose the test and comparison cities at random before the campaign starts. That would show whether the marketing causes the lift, which this study cannot.
2. A media mix model for the US, to split the effect by channel. This geo result could be used to check it.
3. The same method on a business outcome, such as new members or first listings per city, to see whether search interest turned into use.

---

Model checks: largest R-hat 1.001, 0 divergent transitions, error in the clean period 19.85 index points (root mean square).

Sources: cross-border test: Sharecast via Hargreaves Lansdown, 17 Nov 2025 (https://www.hl.co.uk/shares/stock-market-news/company--news/archive/vinted-exploring-potential-eur-8bn-share-sale) and Glossy, 20 Nov 2025 (https://www.glossy.co/fashion/as-resale-platform-vinted-eyes-an-8-7-billion-valuation-and-us-expansion-uk-users-push-back/). Launch: PR Newswire, 23 Jan 2026 (https://www.prnewswire.com/news-releases/your-closet-is-worth-more-than-you-think-vinted-is-here-to-prove-it-302669143.html).