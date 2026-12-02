# Extra search interest from Vinted's New York launch

Aayush Sharma · 02/12/2026 · Code and data: [LINK TO THE GITHUB REPOSITORY]

## Question

How much extra Google search interest in "vinted" did Vinted's New York-focused US launch ({{launch_date}}) create in the {{treated_metro}} metro, over and above the trend in other US metros?

## Finding

[YOUR WORDS: one sentence. Use the 8-week average and its interval from the table. Say "over and above the national trend".]

| Weeks after launch | Average weekly lift | Cumulative lift | Probability the lift is above zero |
|---|---|---|---|
| 4 | {{avg_4}} | {{cum_4}} | {{p_4}} |
| 8 | {{avg_8}} | {{cum_8}} | {{p_8}} |
| 12 | {{avg_12}} | {{cum_12}} | {{p_12}} |

Units are index points: 100 is {{treated_metro}}'s average pre-launch week. A cumulative lift of 100 equals one extra normal pre-launch week of search interest. Brackets give {{interval_pct}}% credible intervals. The first post-launch week starts {{first_post_week}}.

## Chart

![Actual search interest in {{treated_metro}} against its synthetic control]({{chart}})

[YOUR WORDS: one line on what the reader should look at in the chart.]

## How it was measured

1. Google Trends weekly search interest for "vinted" in {{treated_metro}} and {{n_controls}} other US metros, one download per metro, cleaned and tested with dbt and DuckDB.
2. In dbt, each metro is indexed to its own pre-launch average, so metros of different size and scale can be compared.
3. A Bayesian synthetic control in PyMC learns the weighted mix of comparison metros that tracks {{treated_metro}} over {{n_pre_weeks}} pre-launch weeks. Largest weights: {{top_weights}}.
4. After launch that mix stands in for {{treated_metro}} without the launch. Lift is actual minus mix, with credible intervals from the posterior.
5. Checks: {{holdout_inside}} held-back pre-launch weeks fall inside the interval (average gap {{holdout_gap}}); {{treated_metro}} ranks {{placebo_rank}} in a placebo test across metros; the code recovers a planted lift in invented data.

## What this proxy cannot tell

[YOUR WORDS: rewrite these points in your own words and keep the ones that matter most.]

- Search interest is not installs, listings or sales. It shows attention, not business value.
- Vinted grew across the whole US at the same time, so the other metros are not untouched. The estimate is {{treated_metro}}'s extra lift over the national trend, and it is cleanest in the first weeks.
- National press about a New York campaign also reaches other metros. That would make the estimate smaller than the true New York effect.
- Trends values are sampled, rounded to whole numbers and relative to a peak. Small changes are within the noise.

## What I would test next with internal data

[YOUR WORDS: two or three tests you would run with Vinted's own data, and what each would answer.]

---

Model checks: largest R-hat {{max_r_hat}}, {{divergences}} divergent transitions, pre-launch error {{pre_launch_rmse}} index points (root mean square).
