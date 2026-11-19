# TODO

Status as of 2026-11-18. `python -m vb.ingest` regenerates `data/tidy/validation.csv`,
which is the live list of data-quality flags; this file records what to do about them.
Fixes from film go in `data/corrections/` (see README), never in the raw workbooks.

**Deadlines:** status report 24 Nov (2 pages), final report 14 Dec (4 pages),
presentation last week of class. Proposal submitted 9 Nov.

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

- [ ] Fit a first hierarchical sideout model (Q1), using the corrected tables, for
      the 24 Nov status report.
- [ ] **Pre-registration missed 7 Nov / 14 Nov.** Fit on Boilermaker + Bear only and
      commit timestamped predictions *before opening* the 7 Nov / 14 Nov workbooks;
      they can still serve as a held-out calibration test if not yet looked at.
      Otherwise pre-register for the first spring 2027 tournament.
- [ ] Scrape NCAA box scores (Sidearm sites; per-player serve/reception attempts
      and play-by-play) for setter reference distributions (Q2).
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
