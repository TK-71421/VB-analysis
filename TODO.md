# TODO

Status as of 2026-12-12. `python -m vb.ingest` regenerates `data/tidy/validation.csv`,
which is the live list of data-quality flags; this file records what to do about them.
Fixes from film go in `data/corrections/` (see README), never in the raw workbooks.

**Deadlines:** status report 24 Nov (2 pages), final report 14 Dec (4 pages),
presentation last week of class. Proposal submitted 9 Nov.

## Session handoff, 13 Dec 2026 (read first)

**Final report (4 pages) due Mon 14 Dec. Final draft reviewed** (13 Dec): `final/final.tex`
-> `final/final.pdf`, 10pt / 0.75in in the author's preferred report style (title block,
numbered subsections), exactly 4 pages with no room to spare. Figures: `python -m
final.figures` plus results/q1_all/marginals, results/heldout/locked_vs_observed,
results/q3/hitters. The professor's comments are woven in (marginals -> Results; opponent
at prediction time -> held-out paragraph; mixing -> Methods).

**Open items in the report, for the author to decide before submitting:**
- [x] SLU B pool set 1 quote: removed. The set was never filmed (13 Dec), so the report now
      says it cannot be charted and bounds its effect (67.1% -> 66.8% at worst).
- [x] Naming teammates in Q3: fine (author's call, 13 Dec).
- [x] Final review done (13 Dec). Submit `final/final.pdf` by Mon 14 Dec.

**Q2 data** (`data/external/ncaa_setters.csv`, source URL per row): Thelle (Hawaii
2021-23, plain HTML), Rowan (UCLA 2026, stats PDF), Nikolov (LBSU 2025, game-log total
from a browser-saved page; LBSU pages need JavaScript). Nikolov's page also shows a "2025"
summary of 179 sets / 56 matches that does not match one season; not used.

**Data state.** Cougar Clash (7 Nov) and Billiken Bash (14 Nov) ingested; 47 fall sets,
852 sideout rallies. Season Stats_latest cross-checks against the pipeline. Six
incomplete November sets completed by inference (`data/corrections/`). Cougar SLU B pool
set 1 was played and lost but never charted: missing not at random, biases sideout up
slightly (~20 of 850 rallies); mention in the report with a sensitivity note.

**Analyses, all done; numbers in each `results/*/summary.json`:**
- `analysis/q1_sideout.py --data all` -> results/q1_all (results/q1 is the locked
  27 Nov fit; do not refit it). No rotation identifiable as weakest; sigma_rot 0.21 -> 0.10.
- `analysis/heldout.py` -> results/heldout. Locked 80% intervals 11/12 and 6/6;
  rank order of rotations did not hold up (Spearman -0.37); hierarchical ~ complete
  pooling > no pooling on log score.
- `analysis/marginals.py` -> results/q1_all/marginals.png (professor comment 1).
- `analysis/stopping_rule.py` -> results/stopping_rule (posteriors identical,
  p-values differ; simulation shows little bias).
- `analysis/changepoint.py` -> results/changepoint (service errors: 11% spring |
  34% Boilermaker+Bear | 18% Nov; aces constant).
- `analysis/q3_hitters.py` -> results/q3 (usage tracks in-system efficiency loosely,
  rho 0.45, P>0 0.90; Titus ~.39 in system once his OOS load is removed; Ben most-used
  in system but lower; reallocation worth <1 point per 100 in-system sets).
- `analysis/q4_point_value.py` -> results/q4. Shaky: values a service error at 0.06-0.26
  points/set per 5 pp when the accounting value is ~1 (aggression/opponent confounding).
- `analysis/q2_ncaa.py` -> results/q2: per-set comparison with Thelle, Rowan, Nikolov
  (my errors/set match Rowan and Nikolov; my aces/set are half of Nikolov's).

**Uncommitted:** everything since 3af4a02 (pipeline changes, corrections, analysis
scripts, results, TODO). `data/raw/` is deliberately never committed.

## After the course: future work (from the report and the 13 Dec review)

**Charting additions** (ask the charter; the one change that unlocks most questions):
- [ ] A **rally ID on every event**, so the sideout and player tables can be joined. Per
      rally: rotation and serve/receive; server, serve type (float/topspin) and serve
      rating; passer and pass rating; setter and who was set; attacker and result
      (kill/error/in play); block/dig involvement; how the rally ended and who ended it;
      score at the start of the rally.
- [ ] Minimum version if a full log is too much: rally number + rotation on every attack
      and serve row.

**Questions this would answer:**
- [ ] Which hitter is most efficient **by rotation**? Hierarchical hitter x rotation model
      (cells are small, so partial pooling is essential). Also gives kills split in/out
      of system directly, removing Q3's mixture likelihood.
- [ ] What should we drill most? Model the rally as serve -> pass -> set -> attack; estimate
      e.g. how much +1 pass grade raises P(sideout), weighted by how often each failure
      happens, to rank practice priorities.
- [ ] Which controllable metric matters most for winning (largest effect size)? Do it at the
      rally level (P(win rally | pass grade), P(win rally | serve type)), then roll up to
      points per set. Replaces the confounded set-level Q4 regression.

**Modelling ideas:**
- [ ] **Opponent-strength prior from last season's nationals finish:**
      b_o ~ N(gamma * strength_o, sigma^2), gamma learned, prior widened for roster
      turnover, with a division offset (we play across divisions; we are WashU-STL in D-II).
      Standings: https://results.advancedeventsystems.com/event/MjAyNl9OQ1ZGX0NoYW1waW9uc2hpcHM1/divisions/-50010/standings
      (JavaScript page: save it from a browser, like the Nikolov page, then parse). Expect
      modest gains for Q1 (sigma_opp ~ 0.13) but better predictions for new opponents.
- [ ] Serve aggression as a decision problem: needs serve type + rally outcome per serve;
      find the error rate at which aggression pays (gap to Nikolov is aces, not errors).
- [ ] Bayesian experimental design: which extra measurement most reduces posterior
      uncertainty?
- [ ] Scale up Q2: scrape NCAA setter stats (Hawaii-style pages are plain HTML; UCLA/LBSU
      need a stats PDF or a browser-saved page) for a real population, with play-by-play
      to recover serve counts.
- [ ] Re-rate 20-30 charting calls to measure agreement with the charter.

## Findings so far

- **Rotation flow is a usable consistency check.** Each visit to a rotation adds one
  point lost on serve and one sideout won, so `lost_serve - won_receive` per rotation
  is 0 except -1 where the set started on receive and +1 where it ended on a lost
  point. It caught both rally-level charting errors found so far (IU A 1, Hope 2), and
  pinned each to a single rotation.
- **Starting rotations are recoverable from the counts.** Most sets show -1 in R6:
  we start on receive in R6 and side out into R1 (setter serving). Sets with all zeros
  started on our serve. Useful for a starting-rotation term in the model.
- **Rotation 1 is not always me.** Albert set every set 1 at the Bear Classic, and
  Cedric set part of Farris 2. Q1/Q3 must use `sets.setter`, and Farris 2 mixes two
  setters in one rotation sheet (cannot be split; flag or drop it in setter analyses).
- **Two sets have rallies that cannot be localized** (Farris 2, Bear Maryville 2).
  `sets.csv` keeps both the charted and the final score; `complete` is False for them.

## Blockers (need input from me / the team)

- [x] **Who set each set this fall.** In `data/corrections/setters.csv`. Bear: Albert
      set 1 / Tengis set 2, except Tengis set both vs Maryville Alum. Boilermaker: Tengis,
      except Cedric set Farris set 2 from 15-12 (R1 receive) to 18-19 (R4 serve).
- [x] **Final scores of the four incomplete sets** (2026-11-18, `data/corrections/`).
      IU A 1 (15-25) and Hope 2 (25-18) are fully fixed in the rotation counts. Still not
      localized to a rotation: Farris 2 (charted 22-23, final 21-25) and Bear / Maryville 2
      (charted 24-17, assumed 25-17; the missing point must be won on serve).
- [ ] **Tournament dates**, especially the four spring 2026 tournaments, so the
      changepoint / non-stationarity model has a time axis. Add a `date` to each
      entry in `TOURNAMENTS` (`vb/config.py`).
- [ ] **Why the Conference Championships file has a "Totals without UNI" sheet.**
      Should the UNI match be excluded or treated differently?
- [ ] **Get the 7 Nov and 14 Nov workbooks** from the charter, and check whether
      the "rotation at end of rally" column was added. That column is what allows
      diagnosing *why* a rotation loses points, not just where.
- [ ] **Was last season charted by the same person?** Dig % jumped from 59%
      (spring) to 84% (fall), and the spring stat keys word several definitions
      differently (digs, points, attacks). Need to know whether spring and fall
      ratings are comparable before using spring as a prior.

## Data-quality flags to resolve

- [x] **Cougar Clash SLU B pool set 1** cannot be charted: never filmed (13 Dec). The
      report states it and bounds the effect.
- [ ] **Cougar Clash SLU A set 1 / set 2 player sheets look swapped** (serves charted
      24 vs 20 serve rallies in set 1, 20 vs 25 in set 2; swapping fixes both). Affects
      player stats only, not the rotation sideout data. Check against film. No effect on
      Q2 (totals) or Q3 (same match, opponent and setter); only the Q4 set-level pairing,
      which the report does not rely on.
- [x] **Six incomplete sets in the Nov tournaments** (2026-12-11). Final scores and the
      missing rallies inferred from rotation flow (chart stopped before each set's final
      rallies); SLU A set 3 at Cougar Clash confirmed 16-14. In `data/corrections/`.

- [x] **Rotation-flow breaks**: IU A 1 (missing R1 sideout + final point lost on receive,
      confirmed from film) and Hope 2 (one R1 serve point recorded as lost, actually won;
      inferred as the only single-rally fix). Both in `data/corrections/rallies.csv`.
- [ ] **Serve-count mismatches (1-3 serves) in 9 sets** between the player sheets
      and the rotation sheets: Bear Maryville 2, UMSL 2, S&T 2, Maryville Alum 1 & 2;
      Boilermaker IU A 1 & 2, Farris 2 & 3. Small; decide whether to fix from film or
      leave as charting noise.
- [ ] **C match (A team vs our own C team) is excluded.** Its player sheets mix both
      sides (e.g. 31 receptions charted against 13 receive rallies). Rotation sheet
      may be usable if it's A-side only — confirm.
- [ ] **Spring 2026 files lack:** set counts per match, in- vs out-of-system attack
      split, setting errors, and any rotation/sideout data.
- [ ] **Charter notes record 4 points lost to rotation faults** at Conference
      Championships that aren't captured in any stat.
- [ ] **"NCAA Performance Summary" sheet in the Boilermaker file is unreliable**
      (narratives contradict its own numbers; D1 thresholds inconsistent). Not used.
- [ ] Stat Key's Ace % formula excludes aces from the denominator; the pipeline
      recomputes all rates from raw counts, so this only matters for the sheets.

## Next steps

- [x] Fit a first hierarchical sideout model (Q1), using the corrected tables, for
      the 24 Nov status report.
- [x] Q3 hitter model (`analysis/q3_hitters.py`, results/q3).
- [x] Q4 point-value framework (`analysis/q4_point_value.py`, results/q4). Shaky: it
      values a service error at ~0.06-0.26 points when the accounting value is ~1.
- [ ] **Pre-registration missed 7 Nov / 14 Nov.** Fit on Boilermaker + Bear only and
      commit timestamped predictions *before opening* the 7 Nov / 14 Nov workbooks;
      they can still serve as a held-out calibration test if not yet looked at.
      Otherwise pre-register for the first spring 2027 tournament.
- [x] Q2: NCAA setter comparison (see handoff).
- [ ] Add the 7 Nov and 14 Nov tournaments (register in `TOURNAMENTS`, add setters
      to `data/corrections/setters.csv`; the ingest warns on any set without one);
      spring 2027 tournaments later.
- [ ] Hope 2 correction is inferred, not seen on film: confirm a won R1 serve point
      if re-watching.
- [ ] Re-rate 20-30 charting calls to estimate agreement with the charter.

## Ideas

- [ ] **Monte Carlo set simulator.** Simulate sets rally by rally from posterior
      draws of each rotation's sideout/breakpoint rates vs an opponent, to get
      win probabilities, starting-rotation effects, and the win-probability value
      of improving a specific rotation or skill. Check it against the observed
      set scores.
