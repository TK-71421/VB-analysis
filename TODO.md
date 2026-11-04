# TODO

Status as of 2026-11-03. `python -m vb.ingest` regenerates `data/tidy/validation.csv`,
which is the live list of data-quality flags; this file records what to do about them.

## Blockers (need input from me / the team)

- [ ] **Who set each set this fall.** At the Bear Classic, Albert set every set 1
      and I set every set 2, so rotation `1 (Setter)` is not always me. Needed for
      Q1 (rotations) and Q3 (setting distribution). Add a `setter` field per set.
- [ ] **Final scores of the four incomplete sets** (re-watch film):
      - Boilermaker / IU A set 1 — charted 14-24
      - Boilermaker / Hope set 2 — charted 24-19
      - Boilermaker / Farris set 2 — charted 22-23 (charter note: "Idk where i missed points")
      - Bear / Maryville set 2 — charted 24-17
- [ ] **Tournament dates**, especially the four spring 2026 tournaments, so the
      changepoint / non-stationarity model has a time axis. Add a `date` to each
      entry in `TOURNAMENTS` (`vb/config.py`).
- [ ] **Why the Conference Championships file has a "Totals without UNI" sheet.**
      Should the UNI match be excluded or treated differently?
- [ ] **Ask the charter for a "rotation at end of rally" column** for the
      7 Nov and 14 Nov tournaments. This is what allows diagnosing *why*
      a rotation loses points, not just where.
- [ ] **Was last season charted by the same person?** Dig % jumped from 59%
      (spring) to 84% (fall), and the spring stat keys word several definitions
      differently (digs, points, attacks). Need to know whether spring and fall
      ratings are comparable before using spring as a prior.

## Data-quality flags to resolve

- [ ] **IU A set 1 (Boilermaker) breaks the rotation-flow check**
      (`lost_serve - won_receive = [2, 0, 0, 0, 0, -1]`): rallies are missing or
      assigned to the wrong rotation mid-set, not only at the end.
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

- [ ] Fit a first hierarchical sideout model (Q1) and commit timestamped posterior
      predictive intervals **before 7 Nov**.
- [ ] Scrape NCAA box scores (Sidearm sites; per-player serve/reception attempts
      and play-by-play) for setter reference distributions (Q2).
- [ ] Add the 7 Nov and 14 Nov tournaments; spring 2027 tournaments later.
- [ ] Re-rate 20-30 charting calls to estimate agreement with the charter.

## Ideas

- [ ] **Monte Carlo set simulator.** Simulate sets rally by rally from posterior
      draws of each rotation's sideout/breakpoint rates vs an opponent, to get
      win probabilities, starting-rotation effects, and the win-probability value
      of improving a specific rotation or skill. Check it against the observed
      set scores.
