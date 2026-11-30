# T4 Rad50 K260C smFRET manuscript

| File | What it is |
|---|---|
| `T4_Rad50_smFRET_manuscript_draft4.docx` | Current draft: durations in seconds (40 frames/s), abstract without numbers, cohort counts in Methods. Yellow highlights mark open items. |
| `T4_Rad50_smFRET_manuscript_draft3.docx` | Previous draft. |
| `manuscript_src/` | Build script that generates the .docx (source of truth for the text). |
| `HANDOFF.md` | Instructions for finishing the remaining work on the HPC where the data live. |
| `T4_Rad50_smFRET_manuscript_draft2.docx` | Previous draft, kept for comparison. |
| `figures/` | Figures 1–4 with A/B panel letters and axes relabeled to seconds as a stopgap (to be regenerated from data, see HANDOFF.md), plus the model figure (Fig. 5). |
| `analysis/` | Control-analysis code for the reviewer questions, with a simulation-based test suite. See `analysis/README.md`. |

## Checklist before submission (most important first; HANDOFF.md has the details)

1. **Frame interval:** done (40 frames/s, 25 ms per frame). Note that the exported traces' time column (0.04 s per row) is wrong and should be fixed before deposition.
2. **Condition contrasts** (`analysis/` §4). Compare ±ATP, ±Mn²⁺ and ±Mre11 on matched days. This result decides whether the paper is mechanistic.
3. **Shot-noise and intensity controls for short events** (§1). Fill in the Results paragraph that has the yellow placeholder.
4. **Markov null for the endpoint trend** (§3). Fill in the Results paragraph.
5. **Release state** (§2–3). Fill in the new Results subsection.
6. **Methods gaps:** microscope, lasers and temperature; FRET corrections (γ, leakage, direct excitation); per-dye labeling efficiency; post-labeling activity; handling of 26–39-frame events; phosphorothioate purpose; HMM emission SD and decoder; number of protein preparations and imaging days.
7. **Cohort discrepancy:** 3,300 vs 3,138 high-entry events (416 vs 381 ending low).
8. **Figures:** redraw 2B with the y-axis extended to 100% and recording-bootstrap CIs; plain tick labels on 4A.
9. **References:** complete the Fan et al. 2025 citation, and add the source of the 1.88 s / 1.9 s comparison.
10. **Front matter:** authors, funding, CRediT statement, competing interests, Tables S1–S2.
