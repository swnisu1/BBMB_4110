# Handoff: finish the T4 Rad50 K260C smFRET manuscript

**For:** a coding agent (Codex) running on the HPC that holds the raw and derived smFRET data.
**From:** the drafting session. The text is written; what's left needs the data.
**Repository:** this folder (`smFRET_T4_Rad50/`) on branch `claude/ecstatic-wozniak-hnrwwv`.

---

## 1. What exists

| Path | Contents |
|---|---|
| `T4_Rad50_smFRET_manuscript_draft4.docx` | Current draft, built from the source below. |
| `manuscript_src/build_manuscript.js` | **Source of truth for the manuscript text.** Edit this file, not the .docx. |
| `manuscript_src/postprocess_docx.py` | Removes a docx-js artifact so the .docx validates. Run it after every build. |
| `figures/fig1.png` … `fig4.png` | Data figures. Axes were relabeled from frames to seconds by pixel editing, as a stopgap; **regenerate them from data** (Task 2). |
| `figures/fig5.png`, `make_fig5_model.py` | Schematic model figure, finished. Only regenerate it if transition counts change. |
| `figures/relabel_*.py` | The stopgap relabeling scripts. Delete them once Figures 1–4 are regenerated. |
| `analysis/smfret_controls.py` | Control analyses (see `analysis/README.md`), validated on simulated data. |
| `analysis/simulate_test_data.py` | Simulated data with known answers, for checking the analysis code. |
| `T4_Rad50_smFRET_manuscript_draft2.docx` | Older draft, for reference only. |

### Building the manuscript

```bash
cd manuscript_src
npm install docx            # once; jszip is optional
node build_manuscript.js ../figures ../T4_Rad50_smFRET_manuscript_draft5.docx
python3 postprocess_docx.py ../T4_Rad50_smFRET_manuscript_draft5.docx
```

Markup inside the JS strings:
- `*italic*`, `**bold**`, `^superscript^`, `~subscript~`
- `[[text]]` = yellow-highlighted placeholder
- `{key1,key2}` = numbered citation; keys are in `REF`, and references are numbered automatically by order of first citation

If Node is unavailable, write every filled-in value and paragraph to `RESULTS_FOR_MANUSCRIPT.md`, keyed by the placeholder text, so the author can paste them in.

---

## 2. Ground rules (read before starting)

1. **Never invent or estimate a number.** Every value placed in the manuscript must come from a computation you ran on the data, and you must record where it came from (script, table, row) in `RESULTS_FOR_MANUSCRIPT.md`.
2. **The recording is the unit of replication.** Use per-recording summaries, sign tests across recordings, and bootstrap CIs that resample recordings. Do not compute event-level P values as if events were independent.
3. **Report what the data show, including results that contradict the current narrative.** Several placeholders give wording for two outcomes. If neither fits, write accurate text and flag it. If a control undermines a claim (for example, shot noise explains the short-event trend), change the claim. Do not soften the control. List every such change in the summary for the author.
4. **Time convention:** 40 frames/s, so **1 frame = 25 ms**. Bins:
   - Short events: 2–5, 6–10 and 11–25 frames = 50–125, 150–250 and 275–625 ms.
   - Long events (≥40 frames, ≥1 s): 40–100, 101–300, 301–1000 and >1000 frames = 1–2.5, 2.5–7.5, 7.5–25 and >25 s.
   - Minimum plateau length: 15 frames = 375 ms.
5. **FRET bands:** high ≥0.7, middle 0.3–0.7, low <0.3. FRET = *I*~A~/(*I*~D~ + *I*~A~).
6. **Where numbers go.** The abstract contains no numbers; keep it that way. Results give effect sizes (percentages, fold differences, rates, recording counts, P). Cohort sizes, event counts and filtering details go in Methods, under "Datasets and analysis cohorts". The *n* for each figure goes in its legend.
7. **Formatting:**
   - Percentages to one decimal place.
   - P values to one significant figure, written as `*P* = 6 × 10^−10^`.
   - Use en dashes for ranges (50–125 ms).
   - Call model-derived rates "apparent rates", in s^−1^.
8. Do not change the reference list, except to complete entries flagged with `[[...]]`.
9. Commit to branch `claude/ecstatic-wozniak-hnrwwv` with clear messages. Do not commit raw data or large binaries other than the figures and the .docx.

---

## 3. Tasks, in priority order

### Task 0: Locate the data and export the tables

Find the combined R data object, the derived tables and the 38 SPARTAN trace exports. Export the four CSVs described in `analysis/README.md`:
- `recordings.csv`
- `short_events.csv`
- `long_steps.csv`
- `frame_states.csv`

Column names in the R object may differ; map them carefully.

**`recordings.csv` must contain:**
- recording ID
- imaging day
- condition: one of `standard` (MR + ATP + Mn²⁺), `noATP`, `noMn`, `noMre11` (Rad50 only), or combinations, named consistently
- DNA substrate
- protein preparation, if recorded

The two 25 March channels (3 and 4) have labels that conflict with their export filenames. Give them condition `ambiguous`, so they stay in pooled analyses but out of condition contrasts.

The exported traces have a time column that advances 0.04 s per row, but the true interval is 0.025 s. Do not use that column. Note the error for the author, who will need to fix it before depositing the data.

### Task 1: Reproduce the numbers already in the draft

Before adding anything, confirm that the data reproduce these values. Put a table with columns *value in draft | value recomputed | match?* at the top of `RESULTS_FOR_MANUSCRIPT.md`. If something does not match, stop and report it; do not quietly overwrite it.

| Quantity | Value in draft |
|---|---|
| Traces with ≥1 event; short events; long interactions; recordings | 4,166; 69,341; 13,722; 38 |
| Short events with positive D and A means (2–25 frames); traces | 37,166; 3,980 |
| High FRET by bin: 2–5 / 6–10 / 11–25 frames | 3,978/13,215 (30.1%); 3,469/16,389 (21.2%); 1,027/7,562 (13.6%) |
| Median within-recording difference, 2–5 vs 11–25 frames | 15.5 points |
| Long interactions with usable first and last plateaus; traces | 12,903; 3,225 |
| High-entry interactions | 3,138 (24.3%) |
| Ending low, by lifetime bin | 8/161; 85/1,485; 211/1,242; 77/250 |
| Recordings with ≥10 high-entry events each side of 300 frames; how many show the increase; median | 37; 36; 12.1 points |
| Interactions with ≥1 usable plateau; visiting >1 band | 13,649; 6,891 |
| Pooled occupancy H / M / L | 20.3% / 49.0% / 30.7%; M is 35–65% per recording |
| High-entry (path cohort); visit L; end L | 3,300; 603; 416 |
| Clean high-entry paths; reach L; direct; via M | 3,000; 503; 266; 237 |
| Adjacent transitions HM/MH, ML/LM, HL/LH | 569/414; 1,155/780; 127/12 |
| HML and LMH triples (number of recordings) | 54 (24); 19 (16) |
| Frame-model cohort | 6,823 events; 3,151,403 frames; 2,728 traces |
| Exits per 1,000 frames, H/L, at 0.98 and 0.995 | 22.72/10.15 and 14.90/6.70 |
| Recordings with H exits > L exits | 37 of 38 (both settings) |
| Plateau-call exits per 1,000 frames, H/L; recordings | 3.50/1.85; 35 of 38 |
| Frame-model high-entry events; low-ending fraction 1–2.5 s → >25 s | 1,306–1,365; 9–10% → 41–42% |
| Strict 3–14-frame screen | 253 candidates in 36 recordings |

### Task 2: Regenerate Figures 1–4 from data, in seconds

General style:
- matplotlib, white background, DejaVu Sans or Arial
- 300 dpi PNG, about 6.5 in wide
- bold panel letters **A**, **B** at top left
- no internal identifiers (no recording, trace or event IDs) in titles
- light-gray individual-recording lines, red pooled line

Replace `figures/figN.png` in place, and save each plotting script as `figures/make_figN.py`.

- **Figure 1.** The same event: recording 0325:1, trace 117, event 3. Recorded without ATP; `MR-ATP` in the old title means "MR minus ATP". Three stacked panels:
  - corrected donor (green) and acceptor (red)
  - total intensity
  - FRET with orange plateau segments

  X-axis: **Time (s)** from the start of the plotted window. Y-axis: FRET clipped to −0.2–1.2. No title.
- **Figure 2.**
  - **A:** high-FRET fraction versus short-event duration bin; x tick labels 50–125, 150–250, 275–625 ms.
  - **B:** fraction of high-entry long events ending low versus lifetime bin (1–2.5, 2.5–7.5, 7.5–25, >25 s), **y-axis 0–100%** so that no recording line is clipped.

  Both panels: per-recording gray lines, pooled red line with **95% CIs from a bootstrap over recordings** (1,000 resamples), and pooled n beside each point.
- **Figure 3.** Same content as now: per-recording band occupancy, and the top 10 merged paths. Keep the H/M/L colors (red, gold, blue).
- **Figure 4.**
  - **A:** per-recording ratio of H to L exit rate at the two self-transition probabilities. Log axis with plain tick labels (0.5, 1, 2, 4), dashed line at 1, x labels "0.98" and "0.995" under the axis title "Self-transition probability".
  - **B:** low-ending fraction of high-entry events versus lifetime bin, in seconds, for both settings.
- **Supplementary figures**, from `analysis/` outputs:
  - **S2:** observed versus noise-null H and L fractions by duration, and high fraction by intensity quartile.
  - **S3:** observed versus Markov-null endpoint fractions, with CIs.
  - **S4:** single-frame events.
  - **S5:** dwell-time histograms with 1- and 2-exponential fits.

  Save as `figures/figS*.png`.

After regenerating the figures, remove these figure-related placeholders from the legends in `build_manuscript.js`:
- the "[[Redraw B …]]" note in the Figure 2 legend
- the "[[Relabel the y-axis of A …]]" note in the Figure 4 legend

### Task 3: Run the control analyses and fill in the Results

```bash
python3 analysis/smfret_controls.py --data <csv dir> --out analysis/results --reference standard
```

First run `analysis/simulate_test_data.py` (sim0, sim1 --short-effect, sim2 --aging) to confirm the code behaves as described in `analysis/README.md` on this machine.

**Per-frame noise SD for the shot-noise null.** Use the median within-plateau FRET SD from `long_steps.csv` (`fret_sd` column) if you have it. Otherwise estimate it from frame-level FRET inside long-event plateaus, and report the value you used.

Then fill these placeholders. Search `build_manuscript.js` for the quoted text:

| Placeholder (search text) | Source | Notes |
|---|---|---|
| `([[N]] of [[N]]; median within-recording difference` and `sign test *P* = [[value]]` | report §1, per-recording H row | Use the same minimum-events rule as the 15.5-point median, and state it in Methods. |
| `[[INSERT from analysis report §1.` | `short_noise_null.csv`, `short_band_fractions.csv`, `short_high_by_intensity_quartile.csv` | Two wordings are provided. Report the observed versus null H fraction for 50–125 ms, the low-FRET trend, and the intensity-quartile result. If noise explains most of the trend, rewrite the subsection heading and the matching abstract and Discussion sentences, and flag the change. |
| `[[INSERT from analysis report §3, endpoint_markov_null.csv.` | `endpoint_markov_null.csv/.png` | Two wordings are provided. Report excess (points) with CIs per bin. |
| `[[NEW ANALYSIS — INSERT from analysis report §2–3` (release state) | `frame_exit_frequencies.csv` (release_rate_per_s), `release_hazard_by_band_steps.csv`, per-recording sign test | Give rates in s^−1^. |
| `[[NEW ANALYSIS — INSERT from analysis report §4` (conditions) | `condition_contrasts.csv`, `gee_endpoint_by_condition.csv` | **The most important result.** Report each perturbation against matched-day standard reactions: number of matched days, direction and size, and sign test. If there are too few matched days for a contrast, say so plainly. |
| Table 1 rows `[[from §2–3]]`, `[[insert]]`, `[[matched days]]` | as above | One line each. |
| Dwell-time fits (report §3) | `dwell_fits.csv` | Add one sentence to the "less persistent" subsection if any band clearly favors two exponentials (dBIC < −10). Otherwise put the result in the S5 legend only. |

When the condition results are in, **revise the Discussion paragraph "Relation to structural states" and the "Conclusion and predictions" paragraph** so they say which of hypotheses (i)–(iii) the data now support or disfavor. Keep it measured.

### Task 4: Fill the gaps the data and code can answer

| Placeholder | How to resolve |
|---|---|
| `[[Explain why the path cohort (3,300 …` | Compare the filters in the scripts that produced each cohort; state the difference in one sentence. |
| `[[explain how 26–39-frame events were handled]]` | Read the original R pipeline. |
| `[[state whether donor leakage, direct acceptor excitation and γ corrections were applied]]` and `[[unless γ and crosstalk corrections were applied]]` | Read the pipeline. If no corrections were applied, change to "apparent FRET" wording and delete the placeholders. |
| `[[emission SD]]`, `[[algorithm, e.g. Viterbi]]` | Read the frame-model script. |
| `[[State the number of independent protein preparations and imaging days.]]` | From `recordings.csv` and any preparation logs. |
| `Table S1 [[add]]` | Build Table S1 from `recordings.csv`: date, condition, substrate, preparation, traces, short events, long events. Save as `tables/TableS1.csv` and `.docx` if possible. |
| `[[sequences in Table S2]]` | Only if oligo sequences exist in lab files; otherwise leave the placeholder. |
| Detection channel | Add to Methods ("Trace extraction and event calling") which channel(s) the event detector thresholded: donor, acceptor or total. |
| `[[cite source]]` (1.88-s spike) | Find where 1.88 s was computed, likely in the original R outputs or a thesis/report folder. Confirm it used 25 ms per frame. If the source is an internal analysis, rewrite the sentence to cite this dataset instead. |

### Task 5: Leave these for the author

Do not guess at any of these; list them in your final summary as still open:
- authors, affiliations, email, funding, CRediT statement, competing interests
- `[[report activity relative to wild type …]]`, `[[per dye, and how measured]]`, `[[confirm how they were excluded]]`, `[[report values relative to unlabeled wild type]]`; fill these only if the lab's activity or labeling data are on the HPC
- microscope type, laser wavelengths and power, temperature, and whether the instrument is "Single v1.0.4"
- the purpose of the phosphorothioate in the substrate
- the Fan et al. 2025 citation (`[[article number; full author list]]`)
- repository DOI and raw-data location
- `[[Delete this section if the target journal has none.]]` (Significance)

### Task 6: Rebuild, check and report

1. Build `T4_Rad50_smFRET_manuscript_draft5.docx` and run the postprocessor.
2. List the placeholders that remain:
   ```bash
   grep -no "\[\[[^]]*\]\]" manuscript_src/build_manuscript.js
   ```
   Every one should be in the Task 5 list.
3. Render to PDF if LibreOffice is available, and check that figures and tables are not broken across pages.
4. Write `HANDOFF_REPORT.md` with:
   - (a) the Task 1 reproduction table
   - (b) every value inserted, with its source
   - (c) every claim changed because of a control result
   - (d) placeholders still open
   - (e) anything surprising in the data
5. Commit and push.

---

## 4. Scientific context, so the wording stays consistent

- **Interpretation of the FRET signal.** K260C is in the Rad50 coiled coil, nearer the zinc hook than the ATPase heads. Inter-protomer FRET reports how far apart the coils are at that point: **high = apposed (rod-like), low = separated (ring-like)**. This is a working assignment; T4 coils are short, so "ring-like" means separated at K260, not necessarily a large open ring.
- **Structural context.** DNA-free MR has open, ring-shaped coils. DNA clamping and nuclease-active states have closed, rod-like coils (SbcCD cutting state; human MRN sensing clamp; AFM shows parallel coils on DNA binding).
- **The paper's contribution** is the time axis. Brief contacts are enriched for apposed coils, and complexes that stay bound increasingly separate their coils while still on DNA.
- **The three hypotheses** in the Discussion:
  - (i) opening after ATP hydrolysis that precedes release: predicts ATP dependence and release preferentially from low FRET
  - (ii) a processive-resection mode needing coil mobility: predicts dependence on Mre11, Mn²⁺ and a DNA end
  - (iii) movement local to the apex near the hook

  The condition contrasts and the release-state analysis bear directly on (i) and (ii).
- **High FRET is not a catalytic readout.** High-FRET spikes occur without ATP, Mn²⁺ or Mre11.
- **Related papers from the same lab:**
  - Barfoot et al. 2015 (JBC): coil mobility is needed for processive exonuclease activity
  - Coats et al. 2026 (JBC, in press): DNA-labeled smFRET shows fast and slow exonuclease states set by the Mre11 dimer interface
  - Teklemariam et al. 2026 (Biosci Rep): basic-patch mutations uncouple ATPase from processivity
