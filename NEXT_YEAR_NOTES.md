# Notes for next year's lab

A running list of changes to make before the next offering. Each note records what was said, where it applies, and where things stand now.

## 1. Less protease (E13 Limited Proteolysis)

- **Note:** Use less protease, maybe 3–5-fold less.
- **Applies to:** `Lab_protocols/E13_Limited_Proteolysis.docx`, Trypsin paragraph.
- **Current text:** 1:100 (w/w) trypsin to Lk-ADH; 4 µL of 0.02 mg/mL trypsin (0.08 µg) to 8 µg Lk-ADH in 40 µL.
- **If changed:** 1:300 to 1:500 (w/w), i.e. 4 µL of about 0.004–0.007 mg/mL trypsin (0.016–0.027 µg) per 8 µg Lk-ADH. Keep the volume the same and dilute the trypsin stock further. The "common starting ratio" wording would need to change too.
- **Status:** Not changed yet.

## 2. Pilot run, then finer urea steps through the transition (E02 Urea Unfolding)

- **Note:** First run a pilot experiment to find where the transition lies. Then use more urea concentrations within the transition, in steps of perhaps 0.1 or 0.25 M.
- **Applies to:** `Lab_protocols/E02_Urea_Unfolding.docx`, Design section ("Choose 12 final urea concentrations spanning 0–8 M, with several points through the transition") and Procedure step 1 ("Prepare the 12-concentration series…").
- **Current design:** one plate, 12 concentrations over 0–8 M chosen by the students, with "several points through the transition". There is no pilot step, so students have to guess where the transition is.
- **If changed:**
  - Add a pilot plate: a coarse series (e.g. 0–8 M in 0.5–1 M steps) to locate the transition for WT and the mutant.
  - The main plate then keeps a few points on each plateau, which the app needs to estimate the baselines and Q, and puts most points across the transition in 0.1 or 0.25 M steps.
  - Check that the main plate still fits on one black plate (concentrations × proteins × replicates + blanks). It may need more than 12 concentrations, or fewer replicates.
  - Mutant and WT transitions may sit at different urea concentrations, so the fine series may need to cover both.
  - Allow time in the schedule for the pilot run.
  - The Urea Unfolding Ratio Fitting app already accepts any set of concentrations, so it should need no change.
- **Status:** Not changed yet.
