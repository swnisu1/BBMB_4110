#!/usr/bin/env python3
"""
Simulate input tables with a known ground truth to check smfret_controls.py.

Default truth:
  * Short events: state composition does NOT depend on duration; only shot
    noise varies with duration. The noise null should therefore account for
    the apparent high-FRET trend (excess close to 0).
    With --short-effect, P(H) truly falls with duration, and the null should
    leave a positive excess in the shortest bin.
  * Long events: a time-homogeneous 3-state Markov chain with release from
    DNA. The Markov-null excess should be close to 0 in every lifetime bin.
  * With --aging, H->L and M->L rates rise with time bound, so observed L
    endings in long bins should exceed the Markov null.
  * Condition 'noATP' halves the H->L and M->L rates. Condition contrasts
    should detect fewer L endings and a lower H->L frequency.

python3 simulate_test_data.py OUTDIR [--short-effect] [--aging]
"""
import argparse
import os

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
CENT = {"H": 0.85, "M": 0.50, "L": 0.15}
SIG = 0.25  # per-frame FRET SD


def chain(cond):
    # rows: from H, M, L ; cols: H, M, L, release
    P = np.array([[0.0, 0.008, 0.004, 0.003],
                  [0.004, 0.0, 0.004, 0.002],
                  [0.0003, 0.003, 0.0, 0.002]])
    if cond == "noATP":
        P[0, 2] /= 2
        P[1, 2] /= 2
    for i in range(3):
        P[i, i] = 1 - P[i].sum()
    return P


def sim_event(P, start, cap=6000, aging=False):
    s, seq = start, []
    for t in range(cap):
        seq.append(s)
        p = P[s]
        if aging and s in (0, 1):
            # H->L and M->L grow with time bound: a non-Markov "commitment" step
            p = p.copy()
            p[2] *= 1 + t / 200
            p[s] = 1 - (p.sum() - p[s])
        nxt = rng.choice(4, p=p)
        if nxt == 3:
            break
        s = nxt
    return seq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--short-effect", action="store_true")
    ap.add_argument("--aging", action="store_true",
                    help="make H->L and M->L rates rise with time bound (Markov null should fail)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    S = "HML"
    meta, short, steps, frames = [], [], [], []
    rec_id = 0
    for day in range(1, 9):
        for cond in ["standard", "noATP"]:
            rec_id += 1
            rec = f"R{rec_id:02d}"
            meta.append({"recording": rec, "day": f"D{day}", "condition": cond})
            # short events
            for _ in range(1500):
                n = int(min(25, 2 + rng.geometric(1 / 7)))
                pH = 0.22 if not a.short_effect else 0.40 * np.exp(-(n - 2) / 10) + 0.10
                st = rng.choice(3, p=[pH, (1 - pH) * 0.6, (1 - pH) * 0.4])
                f_true = CENT[S[st]] + rng.normal(0, 0.05)
                f = f_true + rng.normal(0, SIG / np.sqrt(n))
                I = rng.lognormal(np.log(1000), 0.3)
                short.append({"recording": rec, "n_frames": n,
                              "donor_mean": I * (1 - f), "acceptor_mean": I * f})
            # long events
            P = chain(cond)
            ev = 0
            while ev < 150:
                start = rng.choice(3, p=[0.3, 0.45, 0.25])
                seq = sim_event(P, start, aging=a.aging)
                if len(seq) < 40:
                    continue
                ev += 1
                seq = np.array(seq)
                for t, s in enumerate(seq):
                    frames.append((rec, ev, t, S[s] if rng.random() > 0.02 else ""))
                # crude step caller: runs, with runs < 15 frames merged into the previous run
                cuts = np.flatnonzero(seq[1:] != seq[:-1]) + 1
                bounds = np.split(np.arange(len(seq)), cuts)
                runs = []
                for b in bounds:
                    if runs and len(b) < 15:
                        runs[-1] = (runs[-1][0], b[-1], runs[-1][2])
                    else:
                        runs.append((b[0], b[-1], seq[b[0]]))
                for a0, a1, s in runs:
                    L = a1 - a0 + 1
                    f = CENT[S[s]] + rng.normal(0, SIG / np.sqrt(L))
                    I = rng.lognormal(np.log(1000), 0.2)
                    steps.append({"recording": rec, "event_id": ev, "event_frames": len(seq),
                                  "step_start": a0, "step_end": a1,
                                  "donor_mean": I * (1 - f), "acceptor_mean": I * f,
                                  "fret_sd": SIG})
    pd.DataFrame(meta).to_csv(os.path.join(a.out, "recordings.csv"), index=False)
    pd.DataFrame(short).to_csv(os.path.join(a.out, "short_events.csv"), index=False)
    pd.DataFrame(steps).to_csv(os.path.join(a.out, "long_steps.csv"), index=False)
    pd.DataFrame(frames, columns=["recording", "event_id", "frame", "state"]).to_csv(
        os.path.join(a.out, "frame_states.csv"), index=False)
    print(f"wrote simulated tables to {a.out}")


if __name__ == "__main__":
    main()
