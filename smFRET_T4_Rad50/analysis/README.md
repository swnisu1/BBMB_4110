# Control analyses for the T4 Rad50 K260C smFRET manuscript

`smfret_controls.py` runs the analyses a reviewer is most likely to ask for.
Each section of the manuscript's draft 3 that has a yellow placeholder maps to
one of the outputs below.

| Reviewer question | Section of `report.md` | Output files |
|---|---|---|
| Is the short-event high-FRET trend just shot noise or brightness? | 1 | `short_band_fractions.csv`, `short_noise_null.csv`, `short_high_by_intensity_quartile.csv` |
| Do longer events end in L more often than a memoryless process predicts? | 3 | `endpoint_markov_null.csv/.png`, `frame_transition_matrix.csv` |
| Which state do complexes leave DNA from? | 2, 3 | `release_hazard_by_band_steps.csv`, `frame_exit_frequencies.csv`, `long_entry_release_composition.csv` |
| Does H→L conversion depend on ATP, Mn²⁺ or Mre11? | 4 | `condition_contrasts.csv`, `gee_endpoint_by_condition.csv`, `per_recording_metrics.csv` |
| Are there hidden sub-states within a band? | 3 | `dwell_fits.csv` |
| Confidence intervals that respect recordings as replicates | all | `*_ci_lo/*_ci_hi` columns (bootstrap over recordings) |

## Requirements

Python 3.9+ with `numpy pandas scipy statsmodels matplotlib`:

```bash
pip install numpy pandas scipy statsmodels matplotlib
```

## Input tables

Put these CSVs in one folder. Only the tables you have are needed, and each
section runs if its inputs exist.

| File | Required columns | Notes |
|---|---|---|
| `recordings.csv` | `recording, day, condition` | One row per recording. `condition` labels such as `standard`, `noATP`, `noMn`, `R50only`. Leave out the two ambiguous 25 March channels, or give them their own condition. |
| `short_events.csv` | `recording, n_frames, donor_mean, acceptor_mean` | One row per short event. |
| `long_steps.csv` | `recording, event_id, event_frames, step_start, step_end, donor_mean, acceptor_mean` | One row per saved plateau. Optional: `fret`, `fret_sd` (within-plateau SD; its median sets the per-frame noise for the shot-noise null). |
| `frame_states.csv` | `recording, event_id, frame, state` | One row per frame inside long events. `state` is H, M, L or blank (from the frame-level HMM). |

### Exporting from R

The column names in your saved R object may differ. Adapt the right-hand
sides below to match:

```r
obj <- readRDS("combined_object.rds")   # adjust
write.csv(data.frame(recording = obj$short$video, n_frames = obj$short$length,
                     donor_mean = obj$short$Avg_Donor, acceptor_mean = obj$short$Avg_Acceptor),
          "short_events.csv", row.names = FALSE)
write.csv(data.frame(recording = obj$steps$video, event_id = obj$steps$event,
                     event_frames = obj$steps$event_length,
                     step_start = obj$steps$start, step_end = obj$steps$end,
                     donor_mean = obj$steps$Avg_Donor, acceptor_mean = obj$steps$Avg_Acceptor,
                     fret_sd = obj$steps$FRET_sd),
          "long_steps.csv", row.names = FALSE)
```

## Run

```bash
python3 smfret_controls.py --data path/to/tables --out results --reference standard
```

Useful options:

- `--sigma-frame 0.15`: per-frame FRET SD, if `fret_sd` is not available.
- `--frame-interval 0.025`: seconds per frame (default; 40 frames/s).
- `--min-events 10`: minimum events per recording per group for per-recording sign tests.
- `--n-boot 1000`: bootstrap resamples over recordings.

## Validation on simulated data

`simulate_test_data.py` writes tables with a known ground truth:

```bash
python3 simulate_test_data.py sim0                  # no real short-event effect; memoryless long events
python3 simulate_test_data.py sim1 --short-effect   # true high-FRET enrichment in brief events
python3 simulate_test_data.py sim2 --aging          # H->L rate rises with time bound (non-Markov)
python3 smfret_controls.py --data sim0 --out sim0_out
```

Results checked before release (16 simulated recordings over 8 days; `noATP` halves H→L and M→L):

| Scenario | What should happen | What happened |
|---|---|---|
| `sim0` short events | Noise null explains the trend (excess ≈ 0) | Excess −1 to −2 pp (positivity-gate effect, see report caveat) |
| `sim1` short events | Positive H excess in short bins | +17 pp (2–5 frames), +11 pp (6–10) |
| `sim0` long events | Observed ≈ Markov null | Within bootstrap CI in every bin; a 20,000-event check agreed within 1 pp |
| `sim2` long events | Deficit in short bins, excess in long bins | −14, −18, +3, +13 pp |
| `noATP` contrast | Fewer L endings, lower H→L | Lower in 8/8 matched days for both |

One correction came out of this testing. Because long events are selected as
≥40 frames, release cannot happen in their first 39 frames. Estimating rates
from all frames therefore underestimates release, which biased the Markov
null. Rates are now estimated from frame 40 onward.
