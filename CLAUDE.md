# Project context: Bayesian analysis of volleyball team performance

The full briefing for a Claude Code session working on this project. Last refreshed
2026-11-18. `TODO.md` is the live task list and findings log; this file is the stable
context.

---

## 1. What this is

A semester project for **CSE 5105, Bayesian Methods in Machine Learning (Fall 2026)**,
pursuing **Option 1** (novel project with existing data) rather than the guided
Bayesian-optimization option.

The analysis applies hierarchical Bayesian models to men's club volleyball match data
that the author's team charts from film. The central thesis: teams make tactical
decisions from rotation-level splits computed on 30-50 trials, treating unstable point
estimates as signal. The project quantifies how much of that observed variation is real.

**Author:** Tengis, setter and primary server. Works **alone** on this project.

**Important on data provenance:** a teammate does the charting from film. Tengis
resolves ambiguous calls with him and does all statistical analysis. The expertise claim
for the course's Option 1 requirement rests on being a *participant* — he is the setter
in the rotations being measured and played every match in the dataset — not on being the
recorder. The teammate is a data source, not a project collaborator.

## 2. Deliverables and deadlines

| Deliverable | Due | Notes |
| --- | --- | --- |
| One-page proposal | 9 Nov 2026 | **Submitted.** `proposal/proposal.tex`; defines Q1-Q4 (section 5) |
| Two-page status report | **24 Nov 2026** | Progress plus open questions |
| Four-page final report | **14 Dec 2026** | Final approach and outcomes |
| Ten-minute class presentation | Last week of class | |

The professor explicitly does not require the idea to "work." A well-reasoned negative
result, with analysis of *why* it came out that way, is acceptable and often preferred.

## 3. Data inventory

### Current (available now, in `data/raw/`)

| Tournament | Season | Layout | Contents |
| --- | --- | --- | --- |
| Boilermaker Classic | fall 2026 | per set, with rotation sheets | 5 matches, 13 sets (9-4), runner-up |
| Bear Classic (home) | fall 2026 | per set, with rotation sheets | 4 matches, 8 sets (8-0); C-team match excluded |
| Nationals, Conference Championships, D2 Invite, Division 1 Crossover | spring 2026 | per match, player stats only | 21 matches, all set by the author |
| Season Stats | fall 2026 | derived summary | not ingested |

Spring 2026 has no rotation data, no per-set splits, no in/out-of-system attack split
and no setting errors, so it informs player-level priors only. It may have had a
different charter (dig % 59% spring vs 84% fall; stat keys worded differently) — confirm
before pooling.

**Who set.** Rotation `1 (Setter)` is not always the author. At the Bear Classic,
Albert set every set 1 and the author set every set 2, except the author set both sets
against Maryville Alum. At the Boilermaker the author set everything except part of
Farris set 2 (Cedric, from 15-12 to 18-19). Recorded in `data/corrections/setters.csv`
and exposed as `sets.setter` / `sets.other_setter`.

Fall sheet types (Boilermaker workbook):

- `Stat Key` — column definitions and rating-scale definitions. Read this first.
- `<Opponent> Set N Stats` — player stats per set per opponent
- `<Opponent> Stat Totals` — player stats aggregated per opponent
- `<Opponent> Sideout Totals` — rotation-level sideout/breakpoint per opponent
- `Tournament Total Stats` / `Tournament Total Sideout` — tournament aggregates
- `NCAA Performance Summary` — per-player metrics with D1 baseline and elite thresholds.
  **Unreliable** (narratives contradict its own numbers); not used.

### Incoming

- Tournaments played **7 Nov 2026** and **14 Nov 2026**; workbooks not yet received
  (about 20 more sets). Check whether the rotation-at-end-of-rally column was added.
- Spring 2027 tournaments, subject to the freeze cutoff (section 9)

The pipeline must handle incremental arrival without manual rework.

### Two data levels, and the critical limitation

| Level | Unit | Contents |
| --- | --- | --- |
| Sideout sheets | rotation x set x opponent | points won/lost on serve and on receive |
| Player stat sheets | player x set x opponent | attacks, kills, errors, serve outcomes (0-3), receive ratings (0-3), digs, blocks, assists |

**These two tables cannot be joined at the rally level.** The only shared key is the set.
When a rotation loses a sideout rally, nothing in the data indicates whether the cause was
a bad pass, a bad set, a blocked attack, or opponent excellence. This means the current
data supports **symptom identification only, not diagnosis**.

The fix is a single added column — **rotation at the time of each terminal event** — in
the charting schema. This is a live action item for the in-progress and upcoming
tournaments. See section 8.

## 4. Verified baseline numbers

Use these to validate any ingestion pipeline. If the numbers your code produces disagree,
the pipeline is wrong. They are the data **as charted**, before film corrections
(`build(corrections_dir=None)`; pinned in `tests/test_ingest.py`). The corrected tidy
tables differ in rotation 1: IU A set 1 and Hope set 2 change R1 to 23/29/30/18.

### Boilermaker tournament sideout by rotation

| Rotation | Won serve | Won receive | Lost serve | Lost receive | Breakpoint % | Sideout % |
| --- | --- | --- | --- | --- | --- | --- |
| 1 (Setter) | 22 | 28 | 31 | 17 | 41.51 | 62.22 |
| 2 (OH 1) | 22 | 27 | 27 | 9 | 44.90 | 75.00 |
| 3 (MB 1) | 22 | 26 | 26 | 8 | 45.83 | 76.47 |
| 4 (OP) | 23 | 24 | 24 | 11 | 48.94 | 68.57 |
| 5 (OH 2) | 14 | 23 | 24 | 15 | 36.84 | 60.53 |
| 6 (MB 2) | 13 | 28 | 22 | 25 | 37.14 | 52.83 |
| **Total** | **116** | **156** | **154** | **85** | **42.96** | **64.73** |

Receive trials per rotation: 45, 36, 34, 35, 38, 53. Total 241 receive, 270 serve.

### Team totals

Hitting .218 (132 kills / 325 attacks), kill rate 40.6%, aces 27 (9.9%), service errors
53, ace-to-error 0.51, digs 134 at 70.5%, block 51.8%, pass average 2.16, 181 total points.

### Tengis (the author), setter

15 attacks, 4 kills, hit **.000**, kill 26.7%, 96 assists, 7 aces, **16 service errors**,
ace-to-error **0.44**, 31 digs at 88.6%, block 67.7%, pass average 1.00 (very low volume —
setters rarely receive), 14 points.

### NCAA D1 reference thresholds

| Metric | Baseline | Elite |
| --- | --- | --- |
| Hitting % | .260 - .280 | >= .325 |
| Kill % | 40 - 44% | >= 50% |
| Sideout % | 62 - 66% | >= 70% |
| Breakpoint % | 28 - 32% | >= 36% |
| Dig % | 65 - 70% | >= 75% |
| Pass rating | 2.05 - 2.15 | >= 2.35 |
| Ace % | 7 - 9% | >= 12% |
| Service error % | <= 18 - 20% | <= 14% |
| Ace-to-error | 0.40 - 0.50 | >= 0.70 |
| Block % | 45 - 50% | >= 55% |

**Superseded by the proposal:** because of the club-vs-NCAA level gap, NCAA numbers are
*reference points*, not priors. Priors come from last season's (spring 2026) stats.
For Q2 the comparison is against NCAA setters' season rates scraped from public box
scores (D1 aspirational, D3 closer), not these team-level thresholds. There is no
public benchmark for pass ratings.

## 5. Research questions, prioritized

The submitted proposal commits to four questions, and they take precedence over the
older priority labels below:

| Proposal | Question | Section below |
| --- | --- | --- |
| Q1 | Weakest rotation, regardless of opponent | P0 rotation |
| Q2 | The author's game vs NCAA setters (posterior P(true rate clears typical NCAA setter)); individual findings for the author only | replaces P0 benchmarks |
| Q3 | Setting distribution vs hitter efficiency (hierarchical kill/error/in-play per hitter; compare to the expected-points-optimal distribution; pass quality confounds) | new |
| Q4 | What drives winning, as marginal point value x posterior gap | P2 winning |
| Stretch | Serve-aggression decision analysis; Bayesian experimental design | P1 serve, P2 design |

Q1 and Q3 must condition on `sets.setter` (section 3).

### P0 — Is any rotation consistently weak, independent of opponent?

Hierarchical binomial model over rotation-set cells with an opponent effect. Primary
posterior quantity: probability that rotation r has the lowest true rate among all six.
Compare against complete pooling by BIC.

Prior expectation: substantial shrinkage. At ~65% and 34-53 trials, the standard error per
rotation is roughly 7.5 points, and six draws from an identical process would routinely
span close to the observed 24-point range. A finding of "no rotation is confidently
identifiable as weakest" is a legitimate and useful result.

Note the question is answerable only as a *marginal* rotation effect. A rotation x opponent
interaction would put 7-9 trials per cell and is not estimable.

### P0 — Comparison to NCAA benchmarks, for the author and teammates

*Narrowed in the proposal to Q2 (the author only, against NCAA setters). The framing
below still applies to the author's own metrics.*

Reframe the existing dashboard from point estimates with pass/fail grades into posterior
probabilities: P(true rate below baseline). Hierarchical model over players handles the
multiplicity problem (10 players x 6 metrics = 60 comparisons) through shrinkage rather
than through a multiple-testing correction.

Showcase contrast: the author's pass average of 1.00 is graded "Below D1 Baseline" on a
handful of receptions, so its posterior is nearly uninformative. His serving has enough
volume for a tight posterior. Same dashboard, wildly different epistemic status.

### P1 — Serve aggression as a decision problem

Serve outcomes are categorical over {ace, 1, 2, 3, error}. Compute expected point value of
the author's current aggression and solve for the break-even opponent-sideout suppression
that would justify 16 errors against 7 aces. Requires linking serve quality to resulting
rally outcome — roughly 90 serves of re-charting.

### P1 — Set-number effects

Does performance degrade in later sets? Model comparison with and without a set-number
term.

### P2 — What predicts winning

**Handle carefully or drop.** Three problems: n = 13 sets against 6+ candidate predictors;
sideout% and breakpoint% mechanically determine set outcome in rally scoring, so regressing
one on the other is near-circular; and a correlation would not be actionable anyway.

Better reframing: estimate **marginal point value** (points per set gained per 0.1 of team
pass rating), then rank practice priorities by (gap below baseline) x (points per unit of
improvement). Descriptive only — no causal claims.

### P2 — Within-set autocorrelation

Hot-hand question: are points iid Bernoulli or do runs cluster? Clean model comparison
(iid vs two-state Markov chain, scored by BIC) with real tactical implications for timeout
usage. **Requires point-by-point sequences, which the data does not have:** sideout
sheets hold per-rotation totals only. Out of scope unless future charting records order.
(The counts do reveal each set's starting rotation; see section 7.)

### P2 — Bayesian experimental design

Given the fitted model, which additional measurement would most reduce posterior
uncertainty? Connects to the course's acquisition-function material and yields a
data-collection plan for next season. Strong closing section.

## 6. Statistical issues that must be addressed

**The stopping rule.** Receive-trial counts per rotation are not fixed by design. In rally
scoring, siding out wins the serve and rotates the team forward, while failing to sideout
means receiving again in the same rotation. So the number of receive trials in a rotation
is *mechanically* a function of how poorly the team sides out there. R6 has both the most
trials (53) and the worst rate (52.8%) — these are the same fact. Sampling is closer to
negative-binomial than binomial.

This is a feature, not a bug: by the likelihood principle the Bayesian posterior is
unaffected by which stopping rule generated the data, whereas a frequentist analysis would
need to care. Demonstrating this on self-collected data is a genuine contribution and
should be an explicit section of the report.

**Non-stationarity from author reactivity.** The author plays in the matches he analyzes
and will act on findings. This does not invalidate the data — it means the parameter is
genuinely time-varying. Handle with a changepoint model compared against a constant-rate
model via BIC. Already visible: the author's service error rate went from 11% (spring
2026) to 34% (fall). **A dated log of what was learned and when behavior changed turns an
invisible confound into a modeled covariate.** The log must also record when findings were
shared with the coach or team, since that constitutes a team-level intervention affecting
the rotation analysis.

The author should **not** suppress acting on findings to protect the dataset.

**Single-observer bias.** One charter means internally consistent ratings but possible
systematic bias. Scales like serve quality 0-3 involve judgment. Planned mitigation: the
author independently rates 20-30 calls and reports an agreement rate.

**Competition level mismatch.** Club numbers are not directly comparable to NCAA D1
benchmarks. Since opponent effects are being estimated anyway, report schedule-adjusted
rates ("what our sideout rate would be against an average opponent"). The residual gap
between club-average and D1-average opponents must still be acknowledged.

**Small samples throughout.** One to three tournaments. Credible intervals will be wide.
Report them honestly rather than reaching for significance.

## 7. Engineering conventions

**Read `.xlsx` directly.** `pandas.read_excel(path, sheet_name=None)` returns a dict of all
sheets. Do not ask the user to export sheets individually — a previous attempt lost all
sheets but the first.

**Pipeline shape:**

```
data/raw/           # untouched source .xlsx files, never edited (not committed)
data/corrections/   # hand-entered fixes from film (committed; see vb/corrections.py)
data/tidy/          # canonical long-format outputs (generated, gitignored)
data/snapshots/     # dated copies of tidy/ before each refresh (gitignored)
```

Built by `python -m vb.ingest` (package `vb/`); `python -m pytest tests` checks it. New
tournament: drop the workbook in `data/raw/`, register it in `TOURNAMENTS` in
`vb/config.py`, and add its sets to `data/corrections/setters.csv`.

Tidy tables; all downstream analysis reads only these:

- `sideout.csv` — one row per `(tournament, match, set, rotation)` with won/lost on serve
  and receive (corrections applied)
- `players.csv` — one row per `(tournament, match, set, player, metric, value)`; `set`
  blank for spring 2026
- `sets.csv` — per set: setter, charted vs final score, `won`, `complete` (charted
  rallies add up to the final score), serve/receive cross-checks
- `notes.csv` — charter's free-text notes
- `validation.csv` — live list of data-quality flags

**Corrections, not edits.** Never change the raw workbooks. Fixes go in
`data/corrections/`: `rallies.csv` (add a delta to one sideout cell; `source` is `film`
or `inferred`), `scores.csv` (true final score), `setters.csv`. Rows pointing at
nonexistent sets stop the ingest.

**Rotation-flow check.** Each visit to a rotation adds one point lost on serve and one
sideout won, so `lost_serve - won_receive` per rotation is 0 except -1 where the set
started on receive and +1 where it ended on a lost point (a lost set). Anything else
pins a charting error to a rotation. Most sets show -1 in R6 (start on receive in R6,
side out into R1).

**Assert key stability.** Rotation labels (`1 (Setter)` etc.) and player-name spellings
must be identical across tournaments. Joins will silently drop rows otherwise. The
ingestion script should fail loudly on any mismatch.

**Snapshot before each refresh** so December figures can be traced to specific data
vintages, and so pre-tournament model fits are preserved.

**Modeling stack:** PyMC or Stan, with convergence diagnostics (R-hat, ESS) and posterior
predictive checks reported as a matter of course.

## 8. Immediate priorities

As of 18 Nov. `TODO.md` has the full list.

1. **Pre-register before opening the 7 Nov / 14 Nov workbooks.** The original plan
   (predictions committed before 7 Nov) was missed. If those workbooks have not been
   looked at, fit on Boilermaker + Bear and commit timestamped posterior predictive
   intervals — each rotation's sideout rate, the author's ace and error rates, team
   hitting efficiency — then use them as a held-out calibration test (do 80% intervals
   contain 80% of outcomes?). Predictions locked before seeing the data are clean by
   construction, which also defuses the reactivity problem. Otherwise pre-register for
   the first spring 2027 tournament.

2. **First Q1 fit for the status report (due 24 Nov)**, on the corrected tables, with
   R-hat, ESS and posterior predictive checks.

3. **Collect the 7 Nov / 14 Nov workbooks** and check for the rotation-at-end-of-rally
   column. If it is missing, ask for it going forward: it is the only route from
   symptom to diagnosis.

## 9. Open decisions

- Whether the serve decision analysis stays in scope or is held as a stretch goal (costs
  ~90 serves of re-charting)
- Hard cutoff for including late-arriving tournament data, so the analysis can be frozen
  rather than waiting
- Whether the author designed the charting schema and its rating definitions — if so, that
  strengthens the expertise claim (worth stating in the status or final report)
- How to treat Farris set 2 in setter analyses (two setters on one rotation sheet): flag,
  drop, or model as mixed
- Whether the excluded C-team match's rotation sheet is A-side only and so usable
- Whether the Conference Championships UNI match should be excluded (the workbook has a
  "Totals without UNI" sheet)

Resolved: the Boilermaker set count is 13 (9-4), confirmed by the pipeline.
