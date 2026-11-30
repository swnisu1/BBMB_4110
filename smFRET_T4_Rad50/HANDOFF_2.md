# Handoff 2: acceptor background, leakage and dark-acceptor states

**For:** Codex on the HPC (same project as before; continues from `HANDOFF_REPORT.md` and draft 5.1).
**Why:** a check of `results/terminal_acceptor_screen.csv` suggests that much of what the analyses call "low FRET" may be an artifact of how the acceptor background is subtracted, rather than separated coils. This needs to be resolved before the long-event results can be interpreted.

## The finding to verify first

For the 268 terminal high-entry plateaus in the 0.1–0.3 sub-band:

| Quantity (median) | Value |
|---|---|
| Pipeline-corrected acceptor (`last_saved_acceptor`) | 1.82 |
| Raw acceptor − post-event background (`last_raw_acceptor − bg_acceptor`) | 0.16 |
| Raw acceptor / raw donor, both background-subtracted | 0.03 |
| Pipeline acceptor offset (saved − raw-minus-background), all 381 terminal plateaus | ≈ 1.45 |
| Pipeline-corrected donor (`last_saved_donor`) | 7.2 |

A raw acceptor/donor ratio of about 0.03 is what donor leakage alone, or no acceptor at all, would give. An acceptor offset of about 1.45 on a donor of about 7 yields an apparent FRET of about 0.17 on its own. If this holds generally:
- terminal "0.1–0.3" plateaus are mostly **acceptor-dark** (bleached or blinking acceptor, or a donor-only molecule);
- the same offset inflates low FRET throughout the dataset, including the HMM low state centered at 0.15;
- the "acceptor above background" tests in the internal-return screen do not exclude a dark acceptor, because leakage plus offset also produce acceptor-channel signal above background.

## Ground rules

Unchanged from `HANDOFF.md`:
- no invented numbers;
- days are the replicate level, and recordings are secondary;
- report results that weaken the paper;
- edit `build_manuscript.js`, not the .docx.

Keep the endpoint cohort that `HANDOFF_REPORT.md` describes. Do not substitute the broader cohort from `smfret_controls.py`.

`smfret_controls.py` has been fixed so that it fits a condition model (GEE or mixed model) only for conditions with at least 3 days that also include the reference condition, and uses only those days. With the current data it fits none, which is correct.

## Tasks

### A. Locate and size the background offset

1. Read the R pipeline and document exactly how the donor and acceptor backgrounds are estimated: window, statistic, per trace or per event, and any smoothing.
2. For every long-event plateau, and a random sample of at least 5,000 short events, recompute the background-subtracted donor and acceptor from the raw traces. Do it three ways:
   - (i) the pre-event window;
   - (ii) the post-event window;
   - (iii) linear interpolation in time between them.

   Exclude the 10 frames nearest each event boundary, as in `screen_terminal_low.py`.
3. Report the distribution of the offset (pipeline value minus recomputed value) for each channel, by day and by time within the movie. Say which background is defensible.
   - A sanity check: after an event ends, and after donor loss, FRET should be undefined. In segments where the acceptor is known to be dark but the donor is present, corrected FRET should equal the leakage level.

### B. Estimate leakage (β) and, if possible, γ from the data

- **β:** use donor-present, acceptor-dark segments, for example after an irreversible acceptor-loss step within an event, or events that stay donor-only from start to end and end in a single donor step:

  β = median[(*I*~A~ − bg)/(*I*~D~ − bg)]

  Report β per day, with the number of segments.
- **γ:** use clean acceptor-loss steps, where the acceptor drops to the leakage level while the donor rises and the donor-plus-acceptor total stays continuous:

  γ = Δ*I*~A~/Δ*I*~D~

  Report γ only if there are at least 30 clean steps; otherwise state that γ = 1 is assumed.
- Save the steps you used, with trace IDs, so that the author can inspect 10 of them by eye. Make a supplementary figure of four example steps.

### C. Recompute FRET and add a dark-acceptor class

1. Compute corrected FRET for every short event, plateau and frame, using the defensible background from Task A:

   *E* = (*I*~A~ − β*I*~D~) / [(*I*~A~ − β*I*~D~) + γ*I*~D~]
2. Classify a plateau as **acceptor-dark** if *I*~A~ − bg is not greater than β·(*I*~D~ − bg) + 3 SE. Otherwise assign it by corrected FRET to:
   - **high** (≥0.7)
   - **middle** (0.3–0.7)
   - **low-active**: acceptor detectably above leakage and *E* < 0.3. Report the *E* distribution of these plateaus. If almost none exist, say so plainly.

### D. Rerun the analyses with the corrected classes

For each, report old versus new side by side:

1. **Short events.**
   - High-FRET fraction by duration, with the noise null.
   - Acceptor-dark fraction by duration; donor-only candidates are expected to be a large part of the old "low" tail.
   - Day-level directions.
2. **Long events.**
   - Occupancy (H/M/low-active/dark).
   - Complete paths.
   - Adjacent transitions, including H → dark versus H → low-active.
   - Endpoint versus lifetime, separately for ending dark and ending low-active.
3. **Internal returns.** Retest each low → middle return against leakage (Task C rule), not against background. How many of the 696 (and of the stringent 187) are low-active rather than dark? Dark-to-middle returns are candidate Cy5 blinks; report their dark-dwell durations.
4. **Markov comparison.** Rerun with four states, treating dark as its own state. Report whether a late low-active excess remains.

### E. Acceptor photophysics from this dataset

1. **Bleaching hazard.** Count irreversible acceptor-dark onsets per second of acceptor-active time, per day, at the recording laser power. Compare this hazard with:
   - the apparent H → low rate;
   - the >25 s endpoint excess.

   This partly substitutes for the missing matched-power Cy5 survival control. State that it assumes event endings are independent of bleaching.
2. **Blinking.** Report the frequency and duration distribution of reversible dark intervals.
3. **Donor-only fraction.** Estimate the fraction of long events that are acceptor-dark from start to end (donor-only candidates). Compare it with the fraction expected from random Cy3/Cy5 labeling, given the labeling stoichiometry in Methods.

### F. Update the manuscript

1. Rewrite whatever Tasks A–E change: the Results subsections on endpoints, paths, internal returns and persistence; Figures 2B, 3, 4 and S3; S7; Table 1; the Discussion; Limitations; and the abstract. No numbers go in the abstract.
2. **Methods.** Describe the background method, the β and γ estimation (with values and n), the corrected *E* formula and the acceptor-dark rule. Replace "No additional donor-leakage … correction was applied" accordingly.
3. **Tidy-ups:**
   - Number supplementary figures in order of first citation. S6 and S7 currently appear before S4 and S5, and S4 is not cited in the text.
   - Use one date style ("March 25" vs "25 March").
   - In Data and Code Availability, list the scripts actually used (`analyze_controls.py`, `markov_sensitivity.py`, `screen_terminal_low.py`, `bleaching_and_replication.py`, the new scripts), not only `smfret_controls.py`.
4. Build `draft6`, postprocess and validate it.

### G. Report

Write `HANDOFF_REPORT_2.md`. Its first section must answer these three questions in plain words:

1. Does an acceptor-active low-FRET state (separated coils) exist in these data, and how much of the old "low" band was acceptor-dark?
2. After correction, does any lifetime dependence of low-active endings remain?
3. Does the short-event high-FRET enrichment survive?

Then give the old-versus-new tables, the β/γ values and their sources, and the open items.
