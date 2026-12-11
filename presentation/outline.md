# Class presentation: slide-by-slide guide

**Slot:** 10 minutes, Wednesday 2 Dec 2026. **Audience:** classmates and the instructor.
They know Bayesian statistics but not volleyball.

**The one sentence to land:** *our team makes lineup decisions from rotation splits,
and on our data, a 16-point gap between the best and worst rotation is about what six
identical rotations would produce by luck.*

**Files you need**
- Figures: `presentation/figs/*.png` (regenerate with `python -m presentation.figures`)
- Equations: `presentation/equations.tex` holds the copy-paste LaTeX, numbered 01–16.
  The same blocks are rendered as images in `presentation/figs/eq/eq-01.png` …
  `eq-16.png`. If your slide tool can't render LaTeX, insert the PNGs.

**How to read this guide.** Each slide has three parts:
- **On the slide:** what the slide should look like.
- **Say:** your speaker notes, written to be said more or less as is.
- **Understand it** (from the methodology onward): background for *you*, not to read
  aloud. It explains the mechanics and the reasoning behind each modelling choice, so
  you can answer questions.

| # | Slide | Time |
| --- | --- | --- |
| 1 | Title | 0:15 |
| 2 | Motivation | 0:45 |
| 3 | Goals | 0:45 |
| 4 | Volleyball primer | 1:00 |
| 5 | Data and cleaning | 1:00 |
| 6 | Methodology: the model | 1:30 |
| 7 | Methodology: why Bayesian | 1:00 |
| 8 | Result 1: shrinkage | 1:00 |
| 9 | Result 2: could it be chance? | 0:50 |
| 10 | Result 3: which rotation is weakest? | 0:40 |
| 11 | Held-out test | 0:40 |
| 12 | Next steps and takeaways | 0:40 |
| | **Total** | **~10:00** |

Your current layout puts the methodology on a single slide. I've split it into two
(**the model** and **why Bayesian**), because together they're too much for one slide.
If you have to keep one, keep the model slide and say the "why Bayesian" points out loud.

---

## 1. Title

**On the slide:** *How Much of What We See Is Real? A Bayesian Look at Club Volleyball
Film Data.* Your name, CSE 5105, Fall 2026. Optionally a game photo as the background.

**Say:** "I'm Tengis. I'm the setter on our club volleyball team, and this project asks
how much of what our stats tell us is real."

---

## 2. Motivation (your volleyball background and current role)

**On the slide:** a photo, plus three short lines:
- 10 years playing; formerly DIII; now setter for WashU men's club
- We chart every match from film and make decisions from the numbers
- But those numbers come from small samples

**Say:**
- "I've played volleyball for about ten years. I now set for our club team, which makes
  me something like the quarterback: I touch the second ball on nearly every play and
  decide who gets to attack."
- "Like a lot of teams, we chart our matches from film, then make decisions from the
  numbers: which rotation to start in, where to spend practice time, how aggressively
  to serve."
- "The problem is that each of those numbers comes from about 60 rallies. When one
  rotation wins 61% of its rallies and another wins 78%, it looks like a clear problem
  to fix. This project asks whether a gap like that is real or just noise."

---

## 3. Goals

Your draft list mixes what's done with what's planned, and one item (correlation with
winning) is something we decided against. This version matches the project as it stands:

**On the slide:**

| | Question | Status |
| --- | --- | --- |
| **Q1** | Is any rotation consistently weaker at siding out, regardless of opponent? | **Today's results** |
| Q2 | How do my setter stats compare with NCAA setters'? | Final report |
| Q3 | Does how I distribute sets match how efficient each hitter is? | Final report |
| Q4 | Which skills are worth the most points? | Final report, if time |
| Stretch | Is my serving too aggressive? (a decision analysis) | Stretch goal |

**Say:**
- "The main question today is Q1: is any of our six rotations really weaker than the
  others, or are we chasing noise?"
- "The other questions are for the final report. One change from my original list: I
  originally wanted to find which stat is most correlated with winning. But in rally
  scoring, winning a set is basically the definition of winning more rallies, so that
  correlation is close to circular. With only 21 sets, it would also be very noisy.
  Instead I'll estimate how many points each skill is worth."

---

## 4. Volleyball primer

**On the slide:** the rotation diagram on one side, with the six court positions numbered
and an arrow showing the clockwise rotation order. Short definitions on the other side:

| Term | Definition |
| --- | --- |
| Rally scoring | Every rally scores a point for someone. Sets go to 25; the deciding third set goes to 15 (best of 3) |
| Rotation (R1–R6) | One of the six lineups the team cycles through. We rotate each time we win the serve back |
| Positions | Setter (S), outside hitter (OH), middle blocker (MB), opposite (OPP), libero. Our rotations are named by who is serving: R1 = setter serving |
| Serve receive | A rally where the *other* team serves; we have to pass, set and attack to win it |
| Sideout / sideout % | Winning a serve-receive rally. Sideout % = serve-receive rallies won ÷ played |
| Breakpoint | Winning a rally on our own serve |
| Split | A stat broken down by subgroup, here by rotation |

**Say** (your notes, tightened):
- "Every rally scores a point for someone. Sets go to 25, and a deciding third set to 15."
- "There are six players on the court, and they cycle through six positions. Each of
  those six arrangements is a rotation. We rotate forward every time we win back the
  serve. Our data names each rotation after who is serving, so R1 means I'm serving."
- "When the other team serves, we're in serve receive: we pass, I set, someone attacks.
  Winning that rally is a sideout. Sideout percentage is the share of those rallies we
  win, and it's the main measure of how good our offense is."
- "Winning a rally on our own serve is a breakpoint. A split just means a stat broken
  down by rotation."
- *(Bridge to the next slide)* "So the question is whether our sideout percentage really
  differs by rotation."

---

## 5. Data and cleaning

**On the slide:** two columns.

*Left: the data*
- **Spring 2026:** D1 Crossover, D2 Invitational, Conference Championships, NCVF
  Nationals. Player stats only, with no rotation-level data.
- **Fall 2026:** Boilermaker Classic (Purdue) and Bear Classic (home). 21 sets (17–4),
  **390 serve-receive rallies**, with points won and lost per rotation in every set.
- Hand-charted from film by a teammate. I resolve disputed calls.

*Right: a built-in checksum.* Equation **16** (`eq-16.png`) plus the example:

> IU A, set 1, as charted: d = [**+2**, 0, 0, 0, 0, −1]

**Say:**
- "All the rotation analysis uses the two fall tournaments: 21 sets and 390
  serve-receive rallies. Spring has player stats only."
- "The data is charted by hand, so it has errors. But the rules of volleyball give us a
  free checksum. Each time a rotation comes around, we serve until we lose a point, then
  receive until we win one back and rotate. So in each rotation, every point we lose on
  serve should be matched by exactly one sideout later."
- "That means points lost on serve minus sideouts won should be zero in every rotation.
  There are two exceptions: minus one where the set started with us receiving, and plus
  one where the set ended on a point we lost."
- "Here's a set we lost: +2 in rotation 1, but only one +1 can be explained by the set
  ending there. So one sideout in rotation 1 was missing from the chart, and the film
  confirmed it."
- "Overall, this check found two charting errors and traced each to the exact rotation.
  It also found four sets whose scores didn't add up, and showed that 'rotation 1 =
  setter' isn't always me: another teammate set three of the sets. I log every fix
  separately rather than editing the raw files."

**Understand it.** Why the check works: a "visit" to a rotation starts when we rotate
into it and ends when we side out and rotate again. In between, we serve (winning some
points) until we lose one, then receive (losing some) until we win one. So every
complete visit contributes exactly one "lost on serve" and one "sideout won." The only
incomplete visits are the first and last of a set.

---

## 6. Methodology: the model

**On the slide:** the model at the top, using equation **05** (or **01** + **02** + **04**
for a bigger version). Equation **03**, the symbol key, sits beside or below it. A small
footer line: *Fit in PyMC (NUTS), 4 chains × 2,000 draws; R̂ ≤ 1.002, effective sample
size ≥ 3,100, no divergences.*

**Say:**
- "Here's the model. The data point is one rotation in one set. Say rotation 3 played 4
  serve-receive rallies in a set and won 3. So y is 3 and n is 4, and I treat y as
  binomial: n tries, each won with probability p."
- "I model the log-odds of p, not p itself. Log-odds can be any real number, so I can
  add effects together without p leaving the 0 to 1 range. That's ordinary logistic
  regression."
- "The log-odds is a sum of four pieces: a team baseline, mu; an offset for the rotation,
  a; an offset for the opponent, b, because a strong opponent lowers everyone's rate;
  and a term c for the three sets where a different setter played."
- "The key choice is the second line. The six rotation offsets aren't independent: they
  come from a shared normal distribution with spread sigma-rot, and the model learns
  sigma-rot from the data. That's what makes the model *hierarchical*. If sigma-rot
  comes out small, the data says the rotations are similar, and their estimates get
  pulled together."
- "I fit it with MCMC in PyMC. The diagnostics are clean: the four chains agree and
  there were no sampler warnings."

**Understand it: the pieces and why each is there.**

- **Why binomial per set and rotation, not one row per rally.** The binomial count per
  cell carries exactly the same information about p as listing every rally individually
  (the count of wins is a *sufficient statistic*). It's just more compact.
- **Why the logit link.** It keeps p between 0 and 1 and makes effects additive. One
  unit on the log-odds scale is a lot: near our 69% rate, a change of 0.1 in log-odds is
  about **2 percentage points** (the slope of the inverse-logit there is
  p(1 − p) ≈ 0.21).
- **What each prior means, in plain terms.**
  - *μ ~ N(0.5, 0.5²).* A log-odds of 0.5 is about 62%, a typical sideout rate. A
    standard deviation of 0.5 puts 95% of the prior between about 38% and 81%, so it's
    weak: it rules out silly values and little else. The posterior for μ is about 0.73,
    or 68%, so the data dominated.
  - *a_r ~ N(0, σ_rot²) with σ_rot ~ Half-Normal(0.5).* This says each rotation differs
    from the team baseline by a typical amount σ_rot, and that σ_rot itself is unknown.
    Half-Normal(0.5) has a median of about 0.34 on the log-odds scale, about ±7 points,
    and allows anything from "identical rotations" (σ near 0) to about ±20 points.
    "Half" because a standard deviation can't be negative.
  - *b_o (9 opponents).* The same structure, so the model can say "that set looked bad
    because the opponent was good," not "because the rotation was bad." The rotation
    effects are then *versus an average opponent*.
  - *c ~ N(0, 0.5²).* A plain weak prior. There's only one alternative setter, so there's
    nothing to pool.
- **Why hierarchical, and what "partial pooling" means.** There are three options:
  - *No pooling:* estimate each rotation separately. With about 60 rallies each, this
    is noisy, and it's exactly the raw splits.
  - *Complete pooling:* assume all rotations are identical and use one shared rate. This
    can't find a weak rotation even if one exists.
  - *Partial pooling* (hierarchical): let the data decide where to sit between the two,
    through σ_rot. A large σ_rot means trust each rotation's own data; a small σ_rot
    means pull them toward the mean.
- **Why the opponent effect.** Different sets are played against different opponents
  (Boilermaker opponents were tougher than Bear Classic ones). Without it, set-to-set
  differences in the opponent would look like extra noise in the rotations.
- **Why the setter term.** When Albert sets, "R1" is a different player arrangement. In
  three sets, the label means something different. The term absorbs that difference.
- **What's deliberately left out.** A rotation × opponent interaction ("R6 is bad
  against IU specifically") would give about 3 rallies per combination, which is far
  too few to estimate anything.
- **How it's fit.** There's no closed-form posterior, so MCMC draws samples from it. NUTS
  is the gradient-based sampler PyMC uses.
  - **R̂** compares the variation *between* the four chains with the variation *within*
    each. A value of about 1.00 means they all found the same distribution.
  - **ESS** (effective sample size) is how many independent draws the correlated MCMC
    draws are worth. At ≥ 3,100, the percentages we report are precise to about ±1 point.
  - A **divergence** is a sampler warning that it couldn't explore part of the
    posterior. We had zero.
  - Behind the scenes, I wrote a_r = σ_rot · z_r with z_r ~ N(0, 1). This is the
    *non-centred* form. It's the same model, but it avoids a sampling difficulty
    (the "funnel") that hierarchical models have when σ is near 0. Mention it only if
    asked.

---

## 7. Methodology: why Bayesian

**On the slide:** three numbered points, each one line, plus `stopping_rule.png`. Optionally
add equation **11** for the stopping-rule point.
1. Small samples, six comparisons at once → partial pooling
2. The question *is* a probability → read it off the posterior
3. The data's sample size isn't fixed in advance → the posterior doesn't care

**Say:**
- "Why Bayesian here? First, we have small samples and we're comparing six rotations at
  once. Pick the worst of six noisy numbers and it will usually look worse than it
  really is. The usual frequentist fix is a multiple-comparison correction. The
  hierarchical model handles it instead by pulling all six toward the team average, by
  an amount the data itself decides."
- "Second, the question a coach actually asks is 'how likely is it that rotation 6 is
  our weakest?' That's a probability about a parameter. A posterior gives it directly; a
  p-value doesn't."
- "Third, and specific to volleyball: the number of rallies each rotation plays isn't
  fixed in advance. A rotation that can't side out stays in serve receive and keeps
  playing rallies. So the worse a rotation is, the more data we get on it. You can see
  it here *(point at the figure)*: the weaker rotations, on the left, played the most
  rallies."
- "For a frequentist analysis, that matters: p-values and confidence intervals depend on
  the sampling plan. For a Bayesian analysis it doesn't. Whether the plan was 'play n
  rallies' or 'keep receiving until you side out,' the likelihood has the same shape in
  p. So the posterior is identical. This is the likelihood principle."

**Understand it.**
- **Multiple comparisons.** If six rotations have identical true rates, the lowest of
  the six raw rates is *by construction* below the true rate. Selecting the minimum
  selects for bad luck. Shrinkage counteracts this, because the most extreme raw values
  get pulled in the most (relative to their noise).
- **The stopping rule (equation 11).** Under a fixed-n design, the probability of seeing
  y wins in n tries is C(n, y) pᵞ(1 − p)ⁿ⁻ᵞ. Under "keep going until the y-th win," it's
  C(n − 1, y − 1) pᵞ(1 − p)ⁿ⁻ᵞ. The two differ only in the constant in front, which
  doesn't involve p. Bayes' rule multiplies by the prior and renormalizes, so the
  constant cancels and the posterior is the same. A frequentist p-value sums over
  *other* outcomes that could have happened, and which outcomes were possible depends on
  the plan. So it changes.
- **Reading the figure.** Each visit to a rotation ends with exactly one sideout, and the
  rotations come around in order, so every rotation gets about the same number of
  visits. The sideouts per rotation are therefore roughly equal (39–49). Rallies ≈
  sideouts ÷ sideout rate, so lower rate → more rallies. The dashed curve is that
  relationship. R1 sits a little above it, because most sets start in R6 → R1, giving R1
  slightly more visits.
- **Is it really fine to ignore?** Yes: the rule for continuing depends only on outcomes
  we observed. In the technical term, the stopping rule is *ignorable*. It would stop
  being ignorable only if it depended on something unrecorded.

---

## 8. Result 1: shrinkage

**On the slide:** `shrinkage.png`, large. Title: *Raw splits are pulled toward the team
average.* Optionally add equation **10** in a corner.

**Say:**
- "Each row is a rotation. The orange diamond is the raw split, which is what we'd
  write on a whiteboard. The blue dot is the model's estimate, and the light blue bar is
  its 80% credible interval: given the model and the data, there's an 80% probability
  the true sideout rate is inside it."
- "The raw splits run from 61% to 78%, a 16-point spread. The model's estimates only run
  from 65% to 70%. Every rotation got pulled toward the team average of 69%, and the
  most extreme ones got pulled the most."
- "Why so much? The model learned that the rotations probably don't differ by much: the
  typical rotation-to-rotation difference it found is only about 4 or 5 percentage
  points. Next to that, a rotation's own 60 rallies are noisy, so the estimate leans
  heavily on the team average."
- "And all six intervals overlap a lot, so no rotation clearly stands apart."

**Understand it.**
- **Where the pull comes from (equation 10).** For a hierarchical normal model, the
  estimate is a precision-weighted average of the rotation's own data and the group
  mean. Precision is 1 / variance.
  - The rotation's own data has precision about n · p(1 − p) on the log-odds scale:
    60 rallies × 0.21 ≈ 13.
  - The group's "prior" for that rotation has precision 1 / σ_rot². With σ_rot ≈ 0.21,
    that's 1 / 0.044 ≈ 23.
  - So the weight on the rotation's own data is about 13 / (13 + 23) ≈ **0.35–0.4**. The
    estimate keeps only about a third of its raw distance from the average. A rotation
    with more rallies keeps a bit more.
  - The rest of each shift comes from the opponent and setter adjustments.
- **Interpreting σ_rot = 0.21.** This is the posterior mean of the spread of rotation
  effects on the log-odds scale. Near 69%, 0.21 log-odds is about 0.21 × 0.21 ≈ 0.045,
  so **±4–5 percentage points**. Its 80% interval is wide (about 0.04 to 0.41, i.e.
  ±1 to ±9 points), so the data can't rule out moderately different rotations. It just
  doesn't show them.
- **Credible versus confidence interval.** "80% probability the true rate is in this
  interval, given the data" is the credible-interval statement, and it's the
  interpretation people usually *want* from a confidence interval. Ours are
  equal-tailed: the 10th to 90th percentile of the MCMC draws (equation 09).
- **What "true sideout rate" means here.** It's the sideout rate vs. an *average*
  opponent, with me setting (equation 07). The orange diamonds aren't adjusted for
  opponent, so the comparison isn't perfectly like-for-like. But the opponent effects
  turned out small (σ_opp ≈ 0.14), so the difference is minor.

---

## 9. Result 2: could it be chance?

**On the slide:** `chance_spread.png`, large. Below it, one line: *Model check agrees:
55% of datasets simulated from the fitted model spread this wide. BIC prefers one
shared rate (271 vs 295).* Optionally equation **13** or **14**.

**Say:**
- "Here's the most intuitive version of the result. Suppose all six rotations were
  *exactly* the same, each siding out 69% of the time. I simulated that team 20,000
  times, giving each rotation the number of rallies ours actually played, and measured
  the gap between the best and worst rotation."
- "The histogram is those gaps. Our real gap, 16 points, is the orange line, right in
  the middle. More than a third of the time, six identical rotations produce a gap at
  least that big."
- "Two other checks agree. If I simulate new data from the fitted model, 55% of the
  simulated datasets spread at least this much. That's a posterior predictive check,
  and it says the model reproduces what we see. And BIC, which trades fit against
  complexity, prefers one shared rate for everybody over six separate rates."
- "So, if you can't tell your data apart from a team whose six rotations are
  identical, you shouldn't rearrange your lineup because of it."

**Understand it.** These are three different checks:
- **The histogram is not Bayesian.** It's a simulation under the hypothesis "all
  rotations equal" (equation 13). The 35% works like a p-value of 0.35: no evidence
  against equal rotations. It's in the talk because it's the easiest version to grasp.
- **The posterior predictive check *is* Bayesian (equation 12).** Take a draw of all
  the parameters from the posterior, simulate a fresh dataset of the same size, repeat
  8,000 times, then ask: does the real data look like a typical simulated dataset? Here
  the statistic is the best-minus-worst spread. 55% of simulated spreads were at least
  as large as ours, so the real data is typical. That's a pass. A failure would be a
  value near 0% or 100%. Separately, each rotation's total sideouts fell well inside
  its simulated range (tail probabilities 0.24–0.77).
- **BIC (equation 14) = k ln N − 2 ln L̂.** Lower is better. Six separate rates improve
  the log-likelihood by 3.0 over one shared rate, but cost 5 extra parameters × ln(390)
  ≈ 30 in penalty. The difference of 24 is "very strong" evidence for the simpler model
  on the usual scale (a difference above 10). Caveat: BIC was computed for the two
  extreme models (complete pooling and no pooling) without opponent effects, because the
  hierarchical model has no clear parameter count. That's one of the questions I asked
  the instructor. The hierarchical model's own fit is summarized by PSIS-LOO instead.

---

## 10. Result 3: which rotation is weakest?

**On the slide:** `p_weakest.png`, large. One line underneath: *Answer to Q1: no rotation
is confidently the weakest.* Optionally equation **08**.

**Say:**
- "Finally, the question as a coach would ask it: what's the probability each rotation
  is our weakest?"
- "Rotation 6 is the most likely, at 33%. Rotation 1 is next at 23%. Rotations 2 and 3
  are nearly ruled out, at 5 to 6%. The dashed line at one in six is what you'd get with
  no information at all."
- "So R6 is the best guess, but there's a two-in-three chance it *isn't* the weakest.
  The answer to Q1, for now, is that no rotation is confidently the weakest. That's a
  negative result, but a useful one: it tells us not to overreact to one bad split."

**Understand it.**
- **How it's computed (equation 08).** Each of the 8,000 MCMC draws is one plausible
  set of six true rates. In each draw, note which rotation is lowest. P(R6 weakest) is
  the fraction of draws where R6 was lowest. This is easy with posterior samples and
  awkward to do any other way.
- **Why 1/6 is the no-information line.** If the data said nothing, each of six
  rotations would be weakest 1/6 of the time. R6 at 33% is twice that: some
  information, but nowhere near certainty.
- **Is R6's lead meaningful?** Its raw rate was the lowest (61%), and it played the
  most rallies (75). So the data leans that way, but the shrinkage shows the lean is
  weak. More data, or the next tournaments, could easily change the order.

---

## 11. Held-out test

**On the slide:** `preregistered.png`. Title: *Predictions locked before the data
arrived.* One line underneath: *Committed to GitHub on 27 Nov, before the 7 and 14 Nov
data was charted. Test: about 80% of outcomes should land in the 80% intervals.*
Optionally equation **15**.

(Your draft notes for this slide repeat the ones for slide 10. These replace them.)

**Say:**
- "Fitting the data you already have is the easy part. The real test is predicting data
  you haven't seen."
- "We played two more tournaments in November, and that data hasn't been charted yet. So
  before it arrived, I used the model to predict each rotation's sideout rate over those
  roughly 20 sets, and committed the predictions to GitHub with a timestamp. That's
  pre-registration: I can't adjust the predictions after seeing the answers."
- "The dark bars are 50% intervals and the light bars are 80% intervals. They're wide,
  roughly plus or minus 10 points, because the model is honest about how little 60
  rallies tell you."
- "When the data comes in, the check is calibration: if the model is honest, about 80%
  of outcomes should land inside the 80% intervals, and about half inside the 50%
  intervals."

**Understand it.**
- **How the predictions were made (equation 15).** For each posterior draw: take that
  draw's μ and a_r, draw a *new* opponent effect from N(0, σ_opp²) (since we don't know
  who we'll face), simulate the number of sideouts from the binomial with the expected
  number of rallies, and convert to a rate. The spread of those simulated rates gives
  the interval. The intervals combine uncertainty about the parameters with ordinary
  binomial luck.
- **Why they're wider than the slide-8 intervals.** Slide 8 is uncertainty about the
  *true* rate. This slide also includes the randomness of a fresh, finite sample of
  rallies.
- **Be honest about the test's power.** With 6 rotations, "80%" means about 5 of 6
  inside. Getting 6 of 6, or even 4 of 6, is consistent with good calibration. Only
  something like 3 or fewer of 6 inside (about a 10% chance if calibrated) would be a
  real warning. Pooling the 50% and 80% checks, and adding future tournaments, makes it
  stronger.
- **Assumptions to mention if asked.** The predictions assume I set every set. I also
  changed how I serve at those tournaments (more situational topspin versus float), and
  I logged that. It mainly affects my serving stats, not the sideout rates being
  predicted.

---

## 12. Next steps and takeaways

**On the slide:** two columns.

*Next steps (final report)*
- Score the held-out predictions (calibration)
- Stopping-rule simulation: show the posterior is unchanged while frequentist answers shift
- Changepoint model for my serving (errors went from 11% to 34%), using a dated log of
  when I changed how I play
- Q2 (vs NCAA setters) and Q3 (setting distribution), scope permitting
- Ask our charter for one extra column, the rotation at the end of each rally, to see
  *why* points are lost

*Takeaways*
1. Rotation splits on about 60 rallies are mostly noise, and the Bayesian analysis says
   so with explicit probabilities
2. Hierarchical shrinkage handles "six comparisons at once" without ad hoc corrections
3. The rules of volleyball give both a data checksum and a stopping rule the Bayesian
   approach doesn't have to model

**Say:**
- "Next: once the November data is charted, I'll score those predictions. I'll also run
  a simulation of the stopping-rule point: generate sets rally by rally, analyse them
  both ways, and show the Bayesian answer doesn't move while the frequentist one does."
- "My own service error rate went from 11% last spring to 34% this fall, partly because
  I've been serving more aggressively. I keep a dated log of those changes, so a
  changepoint model can test whether my serving really shifted, and when."
- "The biggest single improvement would be one extra column in our charting: which
  rotation we were in when each rally ended. Right now the data shows *where* we lose
  points, but not *why*: a bad pass, a bad set, or a blocked attack."
- "Three takeaways. Splits on 60 rallies are mostly noise, and the Bayesian analysis
  makes that explicit. Partial pooling handles comparing six things at once. And the
  rules of the game gave us both a checksum and a stopping rule the Bayesian approach
  doesn't have to model. Thank you, I'm happy to take questions."

---

## Likely questions and short answers

- **"Isn't shrinkage just biasing the estimates?"** Yes, deliberately: a little bias
  for a large drop in variance. With six noisy estimates, the shrunken ones are closer
  to the truth on average (the James–Stein result). The amount of shrinkage is learned
  from the data, not chosen by me.
- **"How sensitive is this to the priors?"** The priors are weak: the posterior for μ
  moved well away from the prior centre. The one that matters most is σ_rot's prior,
  Half-Normal(0.5), which allows differences up to about ±20 points. A sensitivity
  check with a wider prior is on the list for the final report.
- **"Why not just a chi-square test?"** It would answer "are they all exactly equal?"
  with a p-value. It can't give "probability R6 is the weakest," and it doesn't help
  estimate each rotation.
- **"Your opponents differ a lot. Does that bias the comparison?"** The opponent effect
  adjusts for it. And because every rotation plays in every set, each rotation faces
  the same mix of opponents anyway.
- **"Why BIC and not WAIC or LOO?"** BIC was in my proposal. For hierarchical models,
  the parameter count is ambiguous, so I also computed PSIS-LOO, and I've asked the
  instructor which to standardize on.
- **"What would convince you a rotation *is* weak?"** P(weakest) well above 50%, a
  posterior interval for its gap to the team average that excludes zero, and the
  held-out data agreeing.

---

## Checklist before presenting

- [ ] Court and rotation diagram for slide 4
- [ ] Insert the figures (`presentation/figs/`) and equations (`figs/eq/`) into the deck
- [ ] One timed run-through, aiming for 9:30
- [ ] Optional backup slide: the full model (equation 05 plus the priors table) in case
      of questions
