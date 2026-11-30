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

### H. Use the day structure properly (condition comparisons)

Days *can* be compared. What cannot be done is to compare a condition recorded only on one day with a condition recorded only on other days, because then the condition effect and the day effect are the same contrast. The earlier drafts applied this too broadly. Recording design (from Table S1):

| Day | Conditions (recordings) |
|---|---|
| 0227 | MR25DNA (3), MRdsDNA (3), R50dsDNA (3) |
| 0228 | MRhpDNA (3), MRssDNA (3), R50dsDNA (3) |
| 0313 | MR25DNA (2), MRdsDNA (2), MRssDNA (2), MRhpDNA (2) |
| 0325 | MR-ATP (3), MR-Mn (3), MR_alone (2), R50-ATP (2), ambiguous (2) |

Days 0227, 0228 and 0313 form a **connected block design**. Every condition in that set was recorded on two of those days, and the days share conditions, so condition effects can be estimated with day as a block. Day 0325 shares no condition with any other day, so it is disconnected.

Day effects are real in these data. The same condition on different days gives high-entry low-ending fractions (not lifetime-adjusted) of:
- MRdsDNA: 6.8% (0227) vs 13.4% (0313)
- R50dsDNA: 8.2% (0227) vs 4.2% (0228)

Every 0325 condition (12–26%) sits above every condition on the other days. Check whether the acceptor-background offset from Task A differs by day, since that would be one cause.

**Author decision: restructure the comparative analysis around days that allow comparisons.**

| Role | Data | Purpose |
|---|---|---|
| **Primary comparative dataset** | Days 0227, 0228 and 0313: 26 recordings, about 9,700 long interactions and 50,700 short calls. Five conditions (MR on ds, 25-bp, ss and hairpin DNA; Rad50 alone on dsDNA), each on 2 days with 5–6 recordings. | All condition comparisons (Mre11 and substrate), with day as a block. |
| **Single-day perturbation set** | Day 0325: ATP, Mn²⁺ and subunit perturbations, plus the channel 5 standard once it is processed. | Within-day comparisons only, labeled as single-day. |
| **Descriptive / supplementary** | All 38 recordings pooled. | Pooled trends (short-event enrichment, paths), each shown by day. |

Fix this split **before looking at any condition results**, and state it in Methods as a design-based choice (connected days versus a disconnected day), not an outcome-based one. Do not drop or add recordings or days on the basis of what they show.

Keep in mind that many events do not mean many replicates. For condition comparisons, the replicates are recordings (5–6 per condition) nested in days (2 per condition). Report recording-level estimates and judge differences against the day-to-day spread of the same condition.

1. **Process the March 25 channel 5 standard export** with the original R pipeline, using the same parameters as the rest of the dataset. This gives 0325 a same-day standard and connects it to the rest of the design. Record exactly how it was processed.
2. **Block analysis on the connected days.** Fit a recording-level model: metric ~ condition + day (fixed effects), or day as a random intercept if it is stable.
   - Metrics:
     - short-event high fraction (shortest bin, and the decline);
     - high-entry low-active and dark endings, lifetime-adjusted (for example, a logistic model with log duration);
     - corrected occupancy;
     - H → low-active rate.
   - Contrasts:
     - **Mre11 dependence:** MRdsDNA vs R50dsDNA.
     - **DNA end and substrate:** ds vs 25 bp, ss vs hp, ds vs ss/hp. These bear directly on the Discussion's hypothesis (ii), that coil separation depends on an accessible DNA end.
   - Report the estimate, its interval, and the number of recordings and days behind each contrast. With 2–3 recordings per condition-day, emphasize direction and size.
3. **Within-day 0325 contrasts.** These are valid but come from one day only:
   - MR-ATP vs R50-ATP (Mre11 dependence without ATP);
   - MR-ATP vs MR-Mn vs MR_alone. First establish what "MR_alone" means from lab records or filenames.
   - Also compare each with the channel 5 standard if Task H1 succeeds.

   Label them as single-day results.
4. **Report the size of the day effect** (variance across days for repeated conditions) next to the condition effects, so that readers can judge cross-day comparisons themselves.
5. **Manuscript.** Replace the blanket statement that conditions cannot be compared with this design-based treatment. Add a Results subsection on Mre11 and substrate dependence if the block analysis supports one. Correct the "standard reaction" definition if needed: substrate recordings use MR with ATP and Mn²⁺ too, so confirm which conditions count as "standard".

`smfret_controls.py` §4 only compares conditions with a single reference on days where both appear, so it does not use the block structure. Do this analysis with a separate script.

### F. Update the manuscript

1. Rewrite whatever Tasks A–E change: the Results subsections on endpoints, paths, internal returns and persistence; Figures 2B, 3, 4 and S3; S7; Table 1; the Discussion; Limitations; and the abstract. No numbers go in the abstract.
2. **Methods.** Describe the background method, the β and γ estimation (with values and n), the corrected *E* formula and the acceptor-dark rule. Replace "No additional donor-leakage … correction was applied" accordingly.
3. **Tidy-ups:**
   - Number supplementary figures in order of first citation. S6 and S7 currently appear before S4 and S5, and S4 is not cited in the text.
   - Use one date style ("March 25" vs "25 March").
   - In Data and Code Availability, list the scripts actually used (`analyze_controls.py`, `markov_sensitivity.py`, `screen_terminal_low.py`, `bleaching_and_replication.py`, the new scripts), not only `smfret_controls.py`.
4. Build `draft6`, postprocess and validate it.

### G. Report

Write `HANDOFF_REPORT_2.md`. Its first section must answer these four questions in plain words:

1. Does an acceptor-active low-FRET state (separated coils) exist in these data, and how much of the old "low" band was acceptor-dark?
2. After correction, does any lifetime dependence of low-active endings remain?
3. Does the short-event high-FRET enrichment survive?
4. What do the within-day and block comparisons (Task H) show about Mre11 and DNA-substrate dependence, and how large are the day effects?

Then give the old-versus-new tables, the β/γ values and their sources, and the open items.
