# Extra search interest in New York around Vinted's US launch

[YOUR NAME] · [DATE] · Code and data: [LINK TO THE GITHUB REPOSITORY]

## Question

How much extra Google search interest in "vinted" did the {{treated_metro}} metro have, over and above the national movement, in the months around Vinted's New York-focused US launch ({{launch_date}})?

## Finding

[YOUR WORDS: one or two sentences. Use the phase table. Say "over and above the national movement". Describe the first phase; do not give it a cause.]

| Phase | Weeks | Number of weeks | Average weekly lift | Probability the lift is above zero | Actual / mix |
|---|---|---|---|---|---|
{{phase_table}}

Units are index points: 100 is {{treated_metro}}'s average clean week (the weeks before {{first_phase_start}}, without the masked weeks). Brackets give {{interval_pct}}% credible intervals. "Actual / mix" is the average index of {{treated_metro}} against the average index the mix of states predicts.

The intervals count weekly noise and the uncertainty in the weights only, so they are too narrow (see the limits). For scale: at {{placebo_time_dates}} dates where nothing happened, the same method found 8-week lifts from {{placebo_time_range}}.

## Chart

![Actual search interest in {{treated_metro}} against its synthetic control]({{chart}})

[YOUR WORDS: one line on what the reader should look at in the chart.]

## How it was measured

1. Google Trends weekly search interest for "vinted" in the {{treated_metro}} metro and {{n_controls}} large US states ({{controls_list}}), one download per place, cleaned and tested with dbt and DuckDB. Smaller places show 0 in most weeks, so only a few large states could be used.
2. The model learns only from the clean period: {{n_fit_weeks}} weeks from {{clean_first_week}} to {{clean_last_week}}, without {{n_masked_weeks}} masked weeks. Each place is indexed to its own average clean week.
3. A Bayesian synthetic control in PyMC learns the weighted mix of the states that tracks {{treated_metro}} in the clean period. Weights: {{top_weights}}.
4. In each later phase that mix stands in for {{treated_metro}}. Lift is actual minus mix, with credible intervals from the posterior.
5. Checks:
   - Holdout: {{holdout_inside}} of the last clean weeks, held back from the fit, fall inside the interval (average gap {{holdout_gap}}).
   - Placebo in time: at {{placebo_time_dates}} pretend launch dates in the clean period, the same model found 8-week lifts from {{placebo_time_range}}.{{placebo_space}}
   - Leave one state out: the phase lifts ranged {{loo_ranges}}.
   - Masked weeks put back into the fit: {{mask_included}}.
   - Known truth: on invented data with a planted lift in each phase, {{known_truth}}.

## How the design changed

The first design used 23 January 2026 as the only start date and failed its own holdout check (4 of 8 weeks inside the interval; average gap 138 index points against an 8-week lift of 172). [CONFIRM: numbers from your run of 8 Dec] The data showed why: {{treated_metro}} rises from the week of 5 October 2025, months before the launch, and a nationwide spike in July and August 2025 hit the states much harder than {{treated_metro}}. The model now learns only from the weeks before 5 October 2025, without the spike, and reports each later phase on its own.

[YOUR WORDS: one sentence on what you learned from this.]

## What this proxy cannot tell

[YOUR WORDS: rewrite these points in your own words and keep the ones that matter most.]

- The end of the clean period was read from the data. {{treated_metro}} leaves the states in the week of 5 October 2025, and no published event explains it, so the first phase is described, not attributed.
- The first published step in New York is the UK-New York cross-border test, reported from the week of 17 November 2025. The launch campaign followed, with a press release on 23 January 2026.
- Only {{n_controls}} states could be used as comparison places, and New York is a metro, not a state. A small pool makes the stand-in rougher.
- The states themselves about doubled from November 2025. Every number here is {{treated_metro}}'s extra over that national movement, not its total growth.
- A nationwide spike in July and August 2025, with no known cause, was left out of the fit.
- The credible intervals are too narrow. They treat each week's error as independent. In a test on invented data where New York had a slow movement of its own, the estimates stayed close to the planted lift (3.5% off on average across ten seeds) but only 21 of 40 intervals held it. The placebo and leave-one-out ranges are the better guide to the size of the error.
- Search interest is not installs, listings or sales. It shows attention, not business value.
- Trends values are sampled, rounded to whole numbers and relative to each download's peak. Small changes are within the noise.

## What I would test next with internal data

[YOUR WORDS: two or three tests you would run with Vinted's own data, and what each would answer.]

---

Model checks: largest R-hat {{max_r_hat}}, {{divergences}} divergent transitions, error in the clean period {{fit_rmse}} index points (root mean square).

Sources: cross-border test: Sharecast via Hargreaves Lansdown, 17 Nov 2025 (https://www.hl.co.uk/shares/stock-market-news/company--news/archive/vinted-exploring-potential-eur-8bn-share-sale) and Glossy, 20 Nov 2025 (https://www.glossy.co/fashion/as-resale-platform-vinted-eyes-an-8-7-billion-valuation-and-us-expansion-uk-users-push-back/). Launch: PR Newswire, 23 Jan 2026 (https://www.prnewswire.com/news-releases/your-closet-is-worth-more-than-you-think-vinted-is-here-to-prove-it-302669143.html).
