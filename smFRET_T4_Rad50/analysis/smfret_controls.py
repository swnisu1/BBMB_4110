#!/usr/bin/env python3
"""
Control analyses for the T4 Rad50 K260C smFRET manuscript.

These are the analyses a reviewer is most likely to ask for. Each one runs
only if its input tables are present, so you can start with whatever you
have and add tables later.

  1. Short events  : H/M/L fractions by duration, a shot-noise null model,
                     an intensity-matched comparison, per-recording sign tests.
  2. Long events   : endpoint-vs-lifetime, final (release) state, release
                     hazard from each band, complete paths, first passage,
                     adjacent transitions.
  3. Frame states  : bound-state transition matrix with release as an
                     absorbing state, the Markov null for the endpoint-vs-
                     lifetime trend, exit frequencies, dwell-time fits.
  4. Conditions    : matched-day contrasts against a reference condition
                     (sign test, Wilcoxon, mixed model) and an event-level
                     GEE clustered by recording.

Every pooled fraction gets a 95% CI from a bootstrap over recordings, so the
recording, not the event, is the unit of replication.

Input tables (CSV; column names are case-sensitive; extra columns ignored)
--------------------------------------------------------------------------
recordings.csv   recording, day, condition            [optional: prep, ...]
short_events.csv recording, n_frames, donor_mean, acceptor_mean
long_steps.csv   recording, event_id, event_frames, step_start, step_end,
                 donor_mean, acceptor_mean            [optional: fret, fret_sd]
frame_states.csv recording, event_id, frame, state     (state in H/M/L;
                 blank/NA = frame not assigned)

`event_id` must be unique within a recording. Durations are in frames;
pass --frame-interval (s) to add seconds to the report.

Usage
-----
python3 smfret_controls.py --data DIR --out OUT [--reference standard]
        [--sigma-frame 0.12] [--n-boot 1000] [--frame-interval 0.04]
"""
from __future__ import annotations

import argparse
import math
import warnings
import os
import sys
from collections import Counter

import numpy as np
import pandas as pd
from scipy import optimize, stats

HIGH, LOW = 0.7, 0.3
SHORT_BINS = [(2, 5), (6, 10), (11, 25)]
LONG_BINS = [(40, 100), (101, 300), (301, 1000), (1001, 10**9)]
STATES = ["H", "M", "L"]
RNG = np.random.default_rng(20261129)
FRAME_S = 0.025  # seconds per frame (40 frames/s); set by --frame-interval
warnings.filterwarnings("ignore")


# --------------------------------------------------------------------- utils
def band(f):
    f = np.asarray(f, dtype=float)
    out = np.full(f.shape, "", dtype=object)
    out[f >= HIGH] = "H"
    out[(f >= LOW) & (f < HIGH)] = "M"
    out[f < LOW] = "L"
    out[~np.isfinite(f)] = ""
    return out


def bin_label(lo, hi):
    return f">{lo - 1}" if hi >= 10**9 else f"{lo}-{hi}"


def assign_bin(n, bins):
    lab = np.full(len(n), "", dtype=object)
    for lo, hi in bins:
        lab[(n >= lo) & (n <= hi)] = bin_label(lo, hi)
    return lab


def sign_test(diffs):
    """Two-sided exact sign test; zeros dropped. Returns (n_pos, n, p)."""
    d = np.asarray([x for x in diffs if np.isfinite(x) and x != 0])
    n, k = len(d), int((d > 0).sum())
    if n == 0:
        return 0, 0, float("nan")
    return k, n, float(stats.binomtest(k, n, 0.5).pvalue)


def boot_by_recording(df, stat, n_boot, group="recording"):
    """95% percentile CI for stat(df) resampling recordings with replacement."""
    recs = df[group].unique()
    if len(recs) < 2:
        return (float("nan"), float("nan"))
    parts = {r: g for r, g in df.groupby(group)}
    vals = []
    for _ in range(n_boot):
        pick = RNG.choice(recs, size=len(recs), replace=True)
        v = stat(pd.concat([parts[r] for r in pick], ignore_index=True))
        if np.isfinite(v):
            vals.append(v)
    if not vals:
        return (float("nan"), float("nan"))
    return tuple(np.percentile(vals, [2.5, 97.5]))


def fmt_p(p):
    if not np.isfinite(p):
        return "n/a"
    return f"{p:.2g}" if p >= 1e-3 else f"{p:.1e}"


def pct(x):
    return "n/a" if not np.isfinite(x) else f"{100 * x:.1f}%"


class Report:
    def __init__(self, path):
        self.path, self.lines = path, []

    def h(self, t, lvl=2):
        self.lines += ["", "#" * lvl + " " + t, ""]

    def p(self, t=""):
        self.lines.append(t)

    def table(self, df, floatfmt="{:.4g}"):
        if df is None or df.empty:
            self.p("_(no rows)_")
            return
        cols = list(df.columns)
        self.p("| " + " | ".join(map(str, cols)) + " |")
        self.p("|" + "---|" * len(cols))
        for _, r in df.iterrows():
            cells = []
            for c in cols:
                v = r[c]
                if isinstance(v, (float, np.floating)):
                    cells.append("" if not np.isfinite(v) else floatfmt.format(v))
                else:
                    cells.append(str(v))
            self.p("| " + " | ".join(cells) + " |")

    def save(self):
        with open(self.path, "w") as fh:
            fh.write("\n".join(self.lines).lstrip() + "\n")


def load(path, required):
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path)
    miss = [c for c in required if c not in df.columns]
    if miss:
        sys.exit(f"{os.path.basename(path)} is missing columns: {miss}")
    df["recording"] = df["recording"].astype(str)
    return df


# ------------------------------------------------------------ 1. short events
def analyze_short(se, sigma_frame, n_boot, min_n, rep, out):
    se = se.copy()
    se = se[(se.donor_mean > 0) & (se.acceptor_mean > 0)]
    se["fret"] = se.acceptor_mean / (se.donor_mean + se.acceptor_mean)
    se["total"] = se.donor_mean + se.acceptor_mean
    se["band"] = band(se.fret)
    se["dbin"] = assign_bin(se.n_frames.values, SHORT_BINS)
    se = se[se.dbin != ""]
    order = [bin_label(*b) for b in SHORT_BINS]

    rep.h("1. Short events: is the high-FRET trend more than shot noise?")
    rep.p(f"{len(se):,} events with positive donor and acceptor means, "
          f"{se.recording.nunique()} recordings.")

    rows = []
    for b in order:
        g = se[se.dbin == b]
        row = {"duration_bin": b, "n": len(g)}
        for s in STATES:
            row[f"frac_{s}"] = (g.band == s).mean()
            lo, hi = boot_by_recording(g, lambda d, s=s: (d.band == s).mean(), n_boot)
            row[f"{s}_ci_lo"], row[f"{s}_ci_hi"] = lo, hi
        rows.append(row)
    tab = pd.DataFrame(rows)
    tab.to_csv(os.path.join(out, "short_band_fractions.csv"), index=False)
    rep.p("\nPooled band fractions by duration (95% CI from a bootstrap over recordings):\n")
    rep.table(tab)

    # per-recording first-vs-last bin differences for H and L
    first, last = order[0], order[-1]
    rep.p(f"\nPer-recording change from {first} to {last} frames "
          f"(recordings with at least {min_n} events in both bins):\n")
    prow = []
    for s in ["H", "L", "M"]:
        diffs = []
        for r, g in se.groupby("recording"):
            a, b = g[g.dbin == first], g[g.dbin == last]
            if len(a) >= min_n and len(b) >= min_n:
                diffs.append((a.band == s).mean() - (b.band == s).mean())
        k, n, p = sign_test(diffs)
        prow.append({"band": s, "recordings": n, "n_first_bin_higher": k,
                     "median_diff_pp": 100 * np.median(diffs) if diffs else np.nan,
                     "sign_test_p": p})
    rep.table(pd.DataFrame(prow))
    rep.p("\nHow to read this: if H **and** L both fall with duration while M rises, "
          "the trend is at least partly noise broadening. If H falls while L is flat or "
          "rises, it is a real shift in state composition.")

    # shot-noise null
    if sigma_frame is None:
        rep.p("\nNoise null skipped: give --sigma-frame or long_steps.csv with fret_sd.")
    else:
        ref = se[se.dbin == last]
        null_rows = []
        for b in order:
            tgt_n = se.loc[se.dbin == b, "n_frames"].values
            if len(tgt_n) == 0 or len(ref) == 0:
                continue
            n_t = RNG.choice(tgt_n, size=len(ref), replace=True).astype(float)
            n_r = ref.n_frames.values.astype(float)
            var = sigma_frame**2 * np.clip(1.0 / n_t - 1.0 / n_r, 0, None)
            sd = np.sqrt(var)
            f = ref.fret.values
            with np.errstate(divide="ignore", invalid="ignore"):
                pH = np.where(sd > 0, 1 - stats.norm.cdf((HIGH - f) / sd), (f >= HIGH).astype(float))
                pL = np.where(sd > 0, stats.norm.cdf((LOW - f) / sd), (f < LOW).astype(float))
            g = se[se.dbin == b]
            null_rows.append({"duration_bin": b,
                              "obs_H": (g.band == "H").mean(), "null_H": pH.mean(),
                              "obs_L": (g.band == "L").mean(), "null_L": pL.mean()})
        nt = pd.DataFrame(null_rows)
        nt["excess_H_pp"] = 100 * (nt.obs_H - nt.null_H)
        nt["excess_L_pp"] = 100 * (nt.obs_L - nt.null_L)
        nt.to_csv(os.path.join(out, "short_noise_null.csv"), index=False)
        rep.p(f"\nShot-noise null (per-frame FRET SD = {sigma_frame:.3f}). The {last}-frame "
              "events are taken as the 'true' distribution, and each one is given the extra "
              "variance it would carry at a shorter duration, sigma^2*(1/n_short - 1/n_ref). "
              "Positive excess means more events in that band than noise alone predicts:\n")
        rep.table(nt)
        rep.p("\nCaveat: the requirement for positive donor and acceptor means removes "
              "noisy, extreme events mostly at short durations, so observed H and L in the "
              "shortest bin can fall 1–2 points below the null even with no real effect. "
              "Only an excess well above that counts as enrichment.")

    # intensity-matched comparison
    se["Iq"] = se.groupby("recording")["total"].transform(
        lambda x: pd.qcut(x.rank(method="first"), 4, labels=False) if len(x) >= 8 else 0)
    im = (se.groupby(["Iq", "dbin"]).band.apply(lambda x: (x == "H").mean())
          .unstack("dbin").reindex(columns=order))
    im.index = [f"intensity Q{int(i) + 1}" for i in im.index]
    im.to_csv(os.path.join(out, "short_high_by_intensity_quartile.csv"))
    rep.p("\nHigh-FRET fraction by duration within quartiles of total intensity "
          "(quartiles taken within each recording). If the trend holds inside every "
          "quartile, differences in brightness do not explain it:\n")
    rep.table(im.reset_index().rename(columns={"index": "stratum"}))
    return se


# ------------------------------------------------------------- 2. long steps
def build_long_events(ls):
    ls = ls.copy()
    if "fret" not in ls.columns:
        ls["fret"] = ls.acceptor_mean / (ls.donor_mean + ls.acceptor_mean)
    ls["valid"] = (ls.donor_mean > 0) & (ls.acceptor_mean > 0) & np.isfinite(ls.fret)
    ls["band"] = band(ls.fret)
    ls["len"] = ls.step_end - ls.step_start + 1
    ls = ls.sort_values(["recording", "event_id", "step_start"])
    ev = []
    for (r, e), g in ls.groupby(["recording", "event_id"], sort=False):
        v = g[g.valid]
        if v.empty:
            continue
        seq = list(v.band)
        merged = [seq[0]] + [s for i, s in enumerate(seq[1:], 1) if s != seq[i - 1]]
        ev.append({"recording": r, "event_id": e,
                   "event_frames": int(g.event_frames.iloc[0]),
                   "first": seq[0], "last": seq[-1], "path": "".join(merged),
                   "n_bands": len(set(seq)),
                   "frames_H": int(v.loc[v.band == "H", "len"].sum()),
                   "frames_M": int(v.loc[v.band == "M", "len"].sum()),
                   "frames_L": int(v.loc[v.band == "L", "len"].sum()),
                   "has_invalid_between": bool((~g.valid).any())})
    return ls, pd.DataFrame(ev)


def analyze_long(ls, n_boot, min_n, rep, out):
    ls, ev = build_long_events(ls)
    ev["lbin"] = assign_bin(ev.event_frames.values, LONG_BINS)
    ev.to_csv(os.path.join(out, "long_events_derived.csv"), index=False)
    order = [bin_label(*b) for b in LONG_BINS]

    rep.h("2. Long events: endpoints, release state and paths")
    rep.p(f"{len(ev):,} long events with at least one valid plateau, "
          f"{ev.recording.nunique()} recordings.")

    hi = ev[ev["first"] == "H"]
    rows = []
    for b in order:
        g = hi[hi.lbin == b]
        lo_, hi_ = boot_by_recording(g, lambda d: (d["last"] == "L").mean(), n_boot)
        rows.append({"lifetime_bin": b, "n_high_entry": len(g),
                     "frac_end_L": (g["last"] == "L").mean() if len(g) else np.nan,
                     "ci_lo": lo_, "ci_hi": hi_,
                     "frac_end_H": (g["last"] == "H").mean() if len(g) else np.nan})
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(out, "long_endpoint_by_lifetime.csv"), index=False)
    rep.p("\nHigh-entry events: fraction ending in L, by lifetime:\n")
    rep.table(t)

    diffs = []
    for r, g in hi.groupby("recording"):
        a, b = g[g.event_frames <= 300], g[g.event_frames > 300]
        if len(a) >= min_n and len(b) >= min_n:
            diffs.append((b["last"] == "L").mean() - (a["last"] == "L").mean())
    k, n, p = sign_test(diffs)
    rep.p(f"\nPer recording (>= {min_n} high-entry events on each side of 300 frames): "
          f"{k}/{n} show more L endings above 300 frames; median difference "
          f"{100 * np.median(diffs) if diffs else float('nan'):.1f} pp; sign test P = {fmt_p(p)}.")

    # entry and release-state composition
    comp = (ev.groupby("lbin")[["first", "last"]]
            .agg(lambda x: dict(Counter(x))).reindex(order))
    crow = []
    for b in order:
        g = ev[ev.lbin == b]
        if g.empty:
            continue
        crow.append({"lifetime_bin": b, "n": len(g),
                     **{f"entry_{s}": (g["first"] == s).mean() for s in STATES},
                     **{f"release_{s}": (g["last"] == s).mean() for s in STATES}})
    ct = pd.DataFrame(crow)
    ct.to_csv(os.path.join(out, "long_entry_release_composition.csv"), index=False)
    rep.p("\nEntry and final (release) band for **all** long events, by lifetime:\n")
    rep.table(ct)

    # release hazard per band, plateau level
    def hazard(d, s):
        fr = d[f"frames_{s}"].sum()
        return (d["last"] == s).sum() / fr * 1000 if fr > 0 else np.nan
    hz = []
    for s in STATES:
        lo_, hi_ = boot_by_recording(ev, lambda d, s=s: hazard(d, s), n_boot)
        hz.append({"band": s, "releases": int((ev["last"] == s).sum()),
                   "frames": int(ev[f"frames_{s}"].sum()),
                   "release_per_1000_frames": hazard(ev, s), "ci_lo": lo_, "ci_hi": hi_})
    hz = pd.DataFrame(hz)
    hz.to_csv(os.path.join(out, "release_hazard_by_band_steps.csv"), index=False)
    rep.p("\nRelease hazard by band: events whose last plateau is in the band, divided by "
          "the frames spent in that band. This tests whether complexes leave DNA "
          "preferentially from the ring-like (L) state. (Plateau-level and slightly biased "
          "toward the entry band by the >= 40-frame selection; section 3 gives the unbiased "
          "frame-level version.)\n")
    rep.table(hz)
    d_rec = []
    for r, g in ev.groupby("recording"):
        a, b = hazard(g, "L"), hazard(g, "H")
        if np.isfinite(a) and np.isfinite(b):
            d_rec.append(a - b)
    k, n, p = sign_test(d_rec)
    rep.p(f"\nPer recording, release hazard from L exceeds that from H in {k}/{n} "
          f"recordings (sign test P = {fmt_p(p)}).")

    # paths and first passage
    top = ev.path.value_counts().head(15).rename_axis("path").reset_index(name="n")
    top.to_csv(os.path.join(out, "long_top_paths.csv"), index=False)
    rep.p("\nMost frequent merged paths:\n")
    rep.table(top)
    clean = hi[~hi.has_invalid_between]
    reachL = clean[clean.path.str.contains("L")]
    direct = reachL.path.apply(lambda s: s[: s.index("L")].endswith("H")).sum()
    rep.p(f"\nFirst passage H→L among {len(clean):,} high-entry events with no invalid "
          f"plateau in between: {len(reachL):,} reach L; {direct:,} directly from H and "
          f"{len(reachL) - direct:,} via M.")

    # adjacent transitions
    tr = Counter()
    for (r, e), g in ls[ls.valid].groupby(["recording", "event_id"], sort=False):
        b = list(g.band)
        tr.update(f"{x}{y}" for x, y in zip(b, b[1:]) if x != y)
    trt = pd.DataFrame([{"pair": f"{a}↔{b}", "forward": tr[a + b], "reverse": tr[b + a],
                         "binomial_p": stats.binomtest(tr[a + b], tr[a + b] + tr[b + a]).pvalue
                         if tr[a + b] + tr[b + a] else np.nan}
                        for a, b in [("H", "M"), ("M", "L"), ("H", "L")]])
    trt.to_csv(os.path.join(out, "adjacent_transitions.csv"), index=False)
    rep.p("\nAdjacent plateau transitions (forward = toward lower FRET). Note that "
          "plateaus are not independent, so treat the P values as descriptive only:\n")
    rep.table(trt)
    return ev


# ------------------------------------------------------------ 3. frame states
def frame_runs(fs):
    """Yield (recording, event_id, states array) with unassigned frames dropped."""
    fs = fs.sort_values(["recording", "event_id", "frame"])
    for (r, e), g in fs.groupby(["recording", "event_id"], sort=False):
        s = g.state.astype(str).values
        s = s[np.isin(s, STATES)]
        if len(s):
            yield r, e, s


MIN_LONG = 40  # long events were selected as >= 40 frames


def transition_counts(seqs, skip=None):
    """Transition counts C[s, s'] and release counts R[s].

    Long events were selected for lasting >= MIN_LONG frames, so release
    cannot occur in their first MIN_LONG - 1 frames, and paths early in an
    event are biased toward states that release slowly. Counting only from
    frame MIN_LONG - 1 onward removes that selection bias (the process
    after that point is unaffected by the selection under a Markov model).
    """
    skip = MIN_LONG - 1 if skip is None else skip
    idx = {s: i for i, s in enumerate(STATES)}
    C = np.zeros((3, 3))
    R = np.zeros(3)
    for s in seqs:
        a = np.array([idx[x] for x in s])
        if len(a) <= skip:
            continue
        a = a[skip:]
        np.add.at(C, (a[:-1], a[1:]), 1)
        R[a[-1]] += 1
    return C, R


def markov_from_counts(C, R):
    tot = C.sum(1) + R
    Q = C / tot[:, None]           # bound -> bound, per frame
    r = R / tot                    # release probability per frame
    return Q, r


def markov_endpoint_null(Q, r, T_list, start=0, end=2):
    """P(last state = end | start state, release exactly after T frames)."""
    Tmax = int(max(T_list))
    v = np.zeros(3)
    v[start] = 1.0
    res = np.empty(Tmax + 1)
    for t in range(1, Tmax + 1):
        w = v * r
        res[t] = w[end] / w.sum() if w.sum() > 0 else np.nan
        v = v @ Q
        s = v.sum()
        if s > 0:
            v = v / s
    return res


def dwell_fit(d, dmin):
    """Single vs double exponential MLE on dwells >= dmin (shifted). Returns dict."""
    x = np.asarray(d, float)
    x = x[x >= dmin] - dmin + 0.5
    if len(x) < 30:
        return {"n": len(x)}
    m = x.mean()
    ll1 = -len(x) * math.log(m) - x.sum() / m

    def nll(p):
        a = 1 / (1 + math.exp(-p[0]))
        t1, t2 = math.exp(p[1]), math.exp(p[2])
        f = a / t1 * np.exp(-x / t1) + (1 - a) / t2 * np.exp(-x / t2)
        return -np.sum(np.log(f + 1e-300))
    best = None
    for a0, k in [(0.0, 0.3), (1.0, 0.2), (-1.0, 0.5)]:
        res = optimize.minimize(nll, [a0, math.log(m * k), math.log(m * 3)], method="Nelder-Mead",
                                options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-6})
        if best is None or res.fun < best.fun:
            best = res
    a = 1 / (1 + math.exp(-best.x[0]))
    t1, t2 = sorted([math.exp(best.x[1]), math.exp(best.x[2])])
    ll2 = -best.fun
    n = len(x)
    return {"n": n, "tau_1exp": m + dmin - 0.5,
            "tau_fast": t1, "tau_slow": t2, "amp_fast": a if math.exp(best.x[1]) <= math.exp(best.x[2]) else 1 - a,
            "dBIC_2vs1": (3 * math.log(n) - 2 * ll2) - (1 * math.log(n) - 2 * ll1)}


def analyze_frames(fs, ev_steps, n_boot, min_n, dwell_min, rep, out):
    runs = list(frame_runs(fs))
    rep.h("3. Frame-level states: a Markov null for the endpoint trend")
    rep.p(f"{len(runs):,} events with assigned frames, "
          f"{len({r for r, _, _ in runs})} recordings.")

    C, R = transition_counts([s for _, _, s in runs])
    Q, r = markov_from_counts(C, R)
    qt = pd.DataFrame(Q, index=STATES, columns=STATES)
    qt["release"] = r
    qt.to_csv(os.path.join(out, "frame_transition_matrix.csv"))
    rep.p("\nPooled per-frame transition matrix, with release from DNA as an absorbing state. "
          f"Estimated from frame {MIN_LONG} onward, because the >= {MIN_LONG}-frame selection "
          "of long events biases release (and, slightly, transitions) earlier in each event:\n")
    rep.table(qt.reset_index().rename(columns={"index": "from"}), floatfmt="{:.5f}")

    # exit frequencies
    occ = C.sum(1) + R
    exits = C.sum(1) - np.diag(C)
    ex = pd.DataFrame({"band": STATES, "frames": occ,
                       "exits_per_1000_frames": 1000 * exits / occ,
                       "release_per_1000_frames": 1000 * R / occ,
                       "exit_rate_per_s": exits / occ / FRAME_S,
                       "release_rate_per_s": R / occ / FRAME_S})
    ex.to_csv(os.path.join(out, "frame_exit_frequencies.csv"), index=False)
    rep.p(f"\nExit and release frequencies in each band (per 1,000 frames, and per second at {FRAME_S * 1000:g} ms per frame):\n")
    rep.table(ex)
    ratios, rel_d = [], []
    by_rec = {}
    for rr, e, s in runs:
        by_rec.setdefault(rr, []).append(s)
    for rr, seqs in by_rec.items():
        c, rv = transition_counts(seqs)
        o = c.sum(1) + rv
        if o[0] > 0 and o[2] > 0:
            eh = (c[0].sum() - c[0, 0]) / o[0]
            el = (c[2].sum() - c[2, 2]) / o[2]
            if el > 0:
                ratios.append(eh / el)
            rel_d.append(rv[2] / o[2] - rv[0] / o[0])
    k, n, p = sign_test(np.log(ratios))
    rep.p(f"\nH exits more often than L in {k}/{n} recordings (sign test P = {fmt_p(p)}).")
    k, n, p = sign_test(rel_d)
    rep.p(f"Release per frame is higher from L than from H in {k}/{n} recordings "
          f"(sign test P = {fmt_p(p)}).")

    # Markov null for endpoint vs lifetime
    hi = [(rr, e, s) for rr, e, s in runs if s[0] == "H"]
    if hi:
        T = np.array([len(s) for _, _, s in hi])
        df = pd.DataFrame({"recording": [x[0] for x in hi], "T": T,
                           "obs_end_L": [x[2][-1] == "L" for x in hi]})
        # Each recording's events are compared with that recording's own chain,
        # so pooling recordings (or conditions) with different rates does not
        # bias the null. Recordings with too few frames fall back to the pooled chain.
        pooled_curve = markov_endpoint_null(Q, r, T)
        df["null_end_L"] = pooled_curve[df["T"].values]
        for rr, seqs in by_rec.items():
            mask = (df.recording == rr).values
            if not mask.any():
                continue
            c, rv = transition_counts(seqs)
            if c.sum() + rv.sum() < 5000 or rv.min() == 0:
                continue
            q, rr_ = markov_from_counts(c, rv)
            curve = markov_endpoint_null(q, rr_, df.loc[mask, "T"].values)
            df.loc[mask, "null_end_L"] = curve[df.loc[mask, "T"].values]
        df["lbin"] = assign_bin(df["T"].values, LONG_BINS)
        rows = []
        for lo, hi_ in LONG_BINS:
            b = bin_label(lo, hi_)
            g = df[df.lbin == b]
            if g.empty:
                continue
            ci = boot_by_recording(g, lambda d: d.obs_end_L.mean() - d.null_end_L.mean(), n_boot)
            rows.append({"lifetime_bin": b, "n": len(g), "observed": g.obs_end_L.mean(),
                         "markov_null": g.null_end_L.mean(),
                         "excess_pp": 100 * (g.obs_end_L.mean() - g.null_end_L.mean()),
                         "excess_ci_lo_pp": 100 * ci[0], "excess_ci_hi_pp": 100 * ci[1]})
        mt = pd.DataFrame(rows)
        mt.to_csv(os.path.join(out, "endpoint_markov_null.csv"), index=False)
        rep.p("\nHigh-entry events (frame-level states): observed fraction ending in L "
              "compared with a time-homogeneous Markov chain that has the same per-frame "
              "transition and release probabilities. Observed ≈ null means the lifetime trend "
              "is what a memoryless process with these rates produces, i.e. longer events "
              "simply had more time to change. Observed > null in long bins means "
              "commitment to L builds up beyond what those rates predict (an aging or "
              "time-dependent step); a deficit in short bins together with an excess in long "
              "bins is the typical signature of such a step. The null "
              "uses each recording's own transition matrix.\n")
        rep.table(mt)
        _plot_null(mt, os.path.join(out, "endpoint_markov_null.png"))

    # dwell times
    dw = {s: [] for s in STATES}
    for _, _, s in runs:
        if len(s) < 3:
            continue
        cuts = np.flatnonzero(s[1:] != s[:-1]) + 1
        segs = np.split(s, cuts)
        for seg in segs[1:-1]:       # drop censored first/last dwells
            dw[seg[0]].append(len(seg))
    rows = []
    for s in STATES:
        f = dwell_fit(dw[s], dwell_min)
        f["band"] = s
        rows.append(f)
    dt = pd.DataFrame(rows)
    cols = ["band"] + [c for c in dt.columns if c != "band"]
    dt = dt[cols]
    dt.to_csv(os.path.join(out, "dwell_fits.csv"), index=False)
    rep.p(f"\nInternal (uncensored) dwell times of at least {dwell_min} frames: single versus "
          "double exponential. A dBIC below -10 strongly favors two lifetimes, which "
          "would mean the band contains kinetically distinct sub-states:\n")
    rep.table(dt)


def _plot_null(mt, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return
    fig, ax = plt.subplots(figsize=(4.2, 3.2), dpi=200)
    x = np.arange(len(mt))
    ax.plot(x, 100 * mt.observed, "o-", color="#b22222", label="observed")
    ax.plot(x, 100 * mt.markov_null, "s--", color="#555555", label="Markov null")
    ax.set_xticks(x, mt.lifetime_bin)
    ax.set_xlabel("High-entry interaction duration (frames)")
    ax.set_ylabel("Ending in low FRET (%)")
    ax.legend(frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# -------------------------------------------------------------- 4. conditions
def per_recording_metrics(se, ev, fs_runs):
    m = {}
    if se is not None:
        for r, g in se.groupby("recording"):
            d = m.setdefault(r, {})
            for b in ["2-5", "11-25"]:
                gb = g[g.dbin == b]
                d[f"short_H_{b.replace('-', 'to')}"] = (gb.band == "H").mean() if len(gb) >= 10 else np.nan
            d["short_H_drop_pp"] = 100 * (d["short_H_2to5"] - d["short_H_11to25"])
    if ev is not None:
        for r, g in ev.groupby("recording"):
            d = m.setdefault(r, {})
            h = g[g["first"] == "H"]
            d["highentry_end_L"] = (h["last"] == "L").mean() if len(h) >= 10 else np.nan
            d["release_from_L"] = (g["last"] == "L").mean() if len(g) >= 10 else np.nan
            d["occupancy_L"] = g.frames_L.sum() / max(1, g[["frames_H", "frames_M", "frames_L"]].sum().sum())
    if fs_runs is not None:
        by = {}
        for r, e, s in fs_runs:
            by.setdefault(r, []).append(s)
        for r, seqs in by.items():
            c, rv = transition_counts(seqs)
            o = c.sum(1) + rv
            d = m.setdefault(r, {})
            if o[0] and o[2]:
                eh, el = (c[0].sum() - c[0, 0]) / o[0], (c[2].sum() - c[2, 2]) / o[2]
                d["log2_exitH_over_exitL"] = math.log2(eh / el) if eh > 0 and el > 0 else np.nan
                d["H_to_L_per_1000"] = 1000 * (c[0, 2] + 0) / o[0]
    return pd.DataFrame.from_dict(m, orient="index").rename_axis("recording").reset_index()


def analyze_conditions(meta, se, ev, fs_runs, reference, rep, out):
    import statsmodels.api as sm
    import statsmodels.formula.api as smf

    rep.h("4. Condition contrasts within matched days")
    pm = per_recording_metrics(se, ev, fs_runs).merge(meta, on="recording", how="left")
    pm.to_csv(os.path.join(out, "per_recording_metrics.csv"), index=False)
    metrics = [c for c in pm.columns if c not in meta.columns]
    conds = [c for c in pm.condition.dropna().unique() if c != reference]
    if reference not in set(pm.condition):
        rep.p(f"Reference condition '{reference}' not found; conditions are: "
              f"{sorted(pm.condition.dropna().unique())}.")
        return
    rows = []
    for c in conds:
        for mtr in metrics:
            sub = pm[pm.condition.isin([reference, c])].dropna(subset=[mtr])
            day_means = sub.groupby(["day", "condition"])[mtr].mean().unstack()
            if reference not in day_means or c not in day_means:
                continue
            paired = day_means.dropna(subset=[reference, c])
            diffs = (paired[c] - paired[reference]).values
            k, n, p = sign_test(diffs)
            w = (stats.wilcoxon(diffs).pvalue if n >= 6 and np.any(diffs != 0) else np.nan)
            mm_est = mm_p = np.nan
            mm_ok = ""
            sub = sub[sub.day.isin(paired.index)]   # matched days only; never across days
            if len(paired) >= 3 and len(sub) >= 6:
                try:
                    sub2 = sub.assign(is_c=(sub.condition == c).astype(int))
                    with warnings.catch_warnings(record=True) as wl:
                        warnings.simplefilter("always")
                        fit = smf.mixedlm(f"{mtr} ~ is_c", sub2, groups=sub2["day"]).fit(reml=True)
                    mm_est, mm_p = fit.params["is_c"], fit.pvalues["is_c"]
                    mm_ok = "no" if any("converge" in str(w.message) or "boundary" in str(w.message)
                                        for w in wl) else "yes"
                except Exception:
                    mm_ok = "failed"
            rows.append({"condition": c, "metric": mtr, "matched_days": len(paired),
                         "median_diff_vs_ref": np.median(diffs) if len(diffs) else np.nan,
                         "days_higher": k, "sign_p": p, "wilcoxon_p": w,
                         "mixed_model_est": mm_est, "mixed_model_p": mm_p,
                         "mixed_model_clean_fit": mm_ok})
    ct = pd.DataFrame(rows)
    ct.to_csv(os.path.join(out, "condition_contrasts.csv"), index=False)
    rep.p(f"Reference condition: **{reference}**. Each test uses only days on which both "
          "conditions were recorded, averaging recordings within a day. The mixed model is "
          "metric ~ condition + (1 | day), fitted to recordings from both conditions. "
          "With few days, rely on the direction and size of the effect, not on P. "
          "mixed_model_clean_fit = 'no' usually means the day variance is ~0 (boundary), "
          "in which case the estimate equals an ordinary regression:\n")
    rep.table(ct)

    # event-level GEE on high-entry endpoint. Only conditions with >= 3 days on
    # which the reference was also recorded are included, and only those matched
    # days are used; otherwise condition is confounded with day and no model is fit.
    if ev is not None:
        ref_days = set(pm.loc[pm.condition == reference, "day"])
        ok = [c for c in conds if len(ref_days & set(pm.loc[pm.condition == c, "day"])) >= 3]
        if not ok:
            rep.p("\nEvent-level GEE not fitted: no condition has at least 3 days that also "
                  "include the reference condition, so condition is confounded with day.")
        d = ev[ev["first"] == "H"].merge(meta, on="recording", how="left")
        d = d[d.condition.isin([reference] + ok)].copy()
        matched = ref_days & set(d.loc[d.condition.isin(ok), "day"])
        d = d[d.day.isin(matched)]
        d["end_L"] = (d["last"] == "L").astype(int)
        d["log10T"] = np.log10(d.event_frames)
        if ok and d.condition.nunique() >= 2 and d.recording.nunique() >= 4:
            try:
                fit = smf.gee(f"end_L ~ log10T * C(condition, Treatment('{reference}'))",
                              groups="recording", data=d, family=sm.families.Binomial(),
                              cov_struct=sm.cov_struct.Exchangeable()).fit()
                gt = pd.DataFrame({"term": fit.params.index, "estimate": fit.params.values,
                                   "se": fit.bse.values, "p": fit.pvalues.values})
                gt.to_csv(os.path.join(out, "gee_endpoint_by_condition.csv"), index=False)
                rep.p("\nEvent-level GEE (binomial, exchangeable within recording): "
                      "P(end in L | starts in H) ~ log10(duration) × condition. The "
                      "interaction terms test whether a condition changes how fast "
                      "L endings accumulate with lifetime:\n")
                rep.table(gt)
            except Exception as exc:
                rep.p(f"\nGEE failed: {exc}")


# --------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="folder containing the input CSVs")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--reference", default="standard", help="reference condition name")
    ap.add_argument("--sigma-frame", type=float, default=None,
                    help="per-frame FRET SD for the shot-noise null (default: median "
                         "fret_sd in long_steps.csv, if that column exists)")
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--min-events", type=int, default=10,
                    help="minimum events per recording per group for per-recording tests")
    ap.add_argument("--dwell-min", type=int, default=3, help="shortest dwell (frames) used in dwell fits")
    ap.add_argument("--frame-interval", type=float, default=0.025,
                    help="seconds per frame (default 0.025 = 40 frames/s)")
    a = ap.parse_args(argv)
    global FRAME_S
    FRAME_S = a.frame_interval
    os.makedirs(a.out, exist_ok=True)
    rep = Report(os.path.join(a.out, "report.md"))
    rep.p("# smFRET control analyses")
    rep.p(f"Bands: H >= {HIGH}, M {LOW}–{HIGH}, L < {LOW}. Durations in frames "
          f"(1 frame = {a.frame_interval * 1000:g} ms). Lifetime bins 40–100, 101–300, 301–1000 and "
          ">1000 frames = 1–2.5, 2.5–7.5, 7.5–25 and >25 s; short bins 2–5, 6–10, 11–25 frames "
          "= 50–125, 150–250, 275–625 ms.")

    meta = load(os.path.join(a.data, "recordings.csv"), ["recording", "day", "condition"])
    se_raw = load(os.path.join(a.data, "short_events.csv"),
                  ["recording", "n_frames", "donor_mean", "acceptor_mean"])
    ls = load(os.path.join(a.data, "long_steps.csv"),
              ["recording", "event_id", "event_frames", "step_start", "step_end",
               "donor_mean", "acceptor_mean"])
    fs = load(os.path.join(a.data, "frame_states.csv"), ["recording", "event_id", "frame", "state"])

    sigma = a.sigma_frame
    if sigma is None and ls is not None and "fret_sd" in ls.columns:
        sigma = float(np.nanmedian(ls.fret_sd))
        rep.p(f"Per-frame FRET SD estimated from long_steps.csv fret_sd: {sigma:.3f}.")

    se = analyze_short(se_raw, sigma, a.n_boot, a.min_events, rep, a.out) if se_raw is not None else None
    ev = analyze_long(ls, a.n_boot, a.min_events, rep, a.out) if ls is not None else None
    runs = None
    if fs is not None:
        analyze_frames(fs, ev, a.n_boot, a.min_events, a.dwell_min, rep, a.out)
        runs = list(frame_runs(fs))
    if meta is not None:
        analyze_conditions(meta, se, ev, runs, a.reference, rep, a.out)
    rep.save()
    print(f"Wrote {rep.path}")


if __name__ == "__main__":
    main()
