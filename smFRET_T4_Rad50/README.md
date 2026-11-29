# T4 Rad50 K260C smFRET manuscript

| File | What it is |
|---|---|
| `T4_Rad50_smFRET_manuscript_draft3.docx` | Current draft. Yellow highlights mark text only the authors can supply. |
| `T4_Rad50_smFRET_manuscript_draft2.docx` | Previous draft, kept for comparison. |
| `figures/` | Figures 1–4 relabeled (A/B panel letters; Fig. 2 title overlap removed) and the new model figure (Fig. 5), with the scripts that made them. |
| `analysis/` | Control-analysis code for the reviewer questions, with a simulation-based test suite. See `analysis/README.md`. |

## Checklist before submission (most important first)

1. **Frame interval.** Verify it from the movie headers or the acquisition settings used for Coats et al. (JBC 2026). Then convert durations to seconds.
2. **Condition contrasts** (`analysis/` §4). Compare ±ATP, ±Mn²⁺ and ±Mre11 on matched days. This result decides whether the paper is mechanistic.
3. **Shot-noise and intensity controls for short events** (§1). Fill in the Results paragraph that has the yellow placeholder.
4. **Markov null for the endpoint trend** (§3). Fill in the Results paragraph.
5. **Release state** (§2–3). Fill in the new Results subsection.
6. **Methods gaps:** microscope, lasers and temperature; FRET corrections (γ, leakage, direct excitation); per-dye labeling efficiency; post-labeling activity; handling of 26–39-frame events; phosphorothioate purpose; HMM emission SD and decoder; number of protein preparations and imaging days.
7. **Cohort discrepancy:** 3,300 vs 3,138 high-entry events (416 vs 381 ending low).
8. **Figures:** redraw 2B with the y-axis extended to 100% and recording-bootstrap CIs; plain tick labels on 4A.
9. **References:** complete the Fan et al. 2025 citation, and add the source of the 1.88 s / 1.9 s comparison.
10. **Front matter:** authors, funding, CRediT statement, competing interests, Tables S1–S2.
