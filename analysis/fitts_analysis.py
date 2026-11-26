"""Analyse FittsLab pointing data (ISO 9241-9 / MacKenzie's method).

For every participant x device x (A, W) condition:
  MT  mean movement time of hits and misses (ms)
  We  effective width = 4.133 x SD of the selection offsets along the task axis
  Ae  effective amplitude = mean distance actually travelled
  IDe effective index of difficulty = log2(Ae / We + 1)
  TP  throughput = IDe / MT (bits/s), then averaged per participant ("mean of means")
Also fits Fitts' law MT = a + b * IDe per device (least squares, R^2) and plots it.

Usage:
  python fitts_analysis.py data/*.csv --out results
  python fitts_analysis.py --simulate --out results     # demo on simulated participants
"""
from __future__ import annotations

import argparse
import glob
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


def simulate(n_participants: int = 12, seed: int = 4) -> pd.DataFrame:
    """Simulated data following Fitts' law, to test the pipeline (not real users)."""
    rng = np.random.default_rng(seed)
    rows = []
    devices = {"mouse": (150, 160), "touchpad": (200, 230)}          # (a ms, b ms/bit), plausible values
    for p in range(n_participants):
        skill = rng.normal(1, 0.1)
        for dev, (a, b) in devices.items():
            for A in (250, 450):
                for W in (20, 40, 80):
                    for t in range(1, 14):
                        sd = W / 4.133 * rng.uniform(0.8, 1.2)
                        dx = rng.normal(0, sd)
                        ide = np.log2(A / W + 1)
                        mt = max(120, (a + b * ide) * skill + rng.normal(0, 60))
                        rows.append({"participant": f"S{p + 1:02d}", "device": dev, "A": A, "W": W, "trial": t,
                                     "mt_ms": mt, "hit": int(abs(dx) <= W / 2), "dx": dx, "ae": A + rng.normal(0, 8)})
    return pd.DataFrame(rows)


def per_condition(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["participant", "device", "A", "W"])
    out = g.agg(mt_ms=("mt_ms", "mean"), error_rate=("hit", lambda h: 1 - h.mean()),
                sd_dx=("dx", "std"), ae=("ae", "mean")).reset_index()
    out["id_nominal"] = np.log2(out.A / out.W + 1)
    out["we"] = 4.133 * out.sd_dx
    out["ide"] = np.log2(out.ae / out.we + 1)
    out["tp"] = out.ide / (out.mt_ms / 1000)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--out", type=Path, default=Path("results"))
    a = ap.parse_args()
    if a.simulate:
        df, label = simulate(), "Simulated participants (pipeline test)"
    else:
        paths = [p for f in a.files for p in glob.glob(f)]
        if not paths:
            raise SystemExit("give CSV files exported by FittsLab, or use --simulate")
        df, label = pd.concat(map(pd.read_csv, paths), ignore_index=True), f"{len(paths)} files"
    a.out.mkdir(parents=True, exist_ok=True)
    cond = per_condition(df)
    cond.round(4).to_csv(a.out / "conditions.csv", index=False)
    tp_part = cond.groupby(["device", "participant"]).tp.mean().reset_index()
    lines = ["# FittsLab analysis", "", f"Data: {label}. Participants: {df.participant.nunique()}, trials: {len(df)}.", "",
             "| Device | Throughput (bits/s, mean ± SD) | Error rate | Fitts' law MT = a + b·IDe | R² |", "|---|---|---|---|---|"]
    fig, ax = plt.subplots(figsize=(5.4, 3.8), dpi=150)
    for dev, g in cond.groupby("device"):
        m = g.groupby(["A", "W"]).agg(ide=("ide", "mean"), mt=("mt_ms", "mean")).reset_index()
        fit = stats.linregress(m.ide, m.mt)
        tp = tp_part[tp_part.device == dev].tp
        lines.append(f"| {dev} | {tp.mean():.2f} ± {tp.std():.2f} | {g.error_rate.mean():.1%} | {fit.intercept:.0f} + {fit.slope:.0f}·IDe ms | {fit.rvalue ** 2:.3f} |")
        ax.scatter(m.ide, m.mt, s=22, label=dev)
        xs = np.linspace(m.ide.min(), m.ide.max(), 10)
        ax.plot(xs, fit.intercept + fit.slope * xs, lw=1.2)
    if tp_part.device.nunique() == 2:
        w = tp_part.pivot(index="participant", columns="device", values="tp").dropna()
        t = stats.ttest_rel(w.iloc[:, 0], w.iloc[:, 1])
        lines += ["", f"Paired t-test on throughput ({w.columns[0]} vs {w.columns[1]}): t({len(w) - 1}) = {t.statistic:.2f}, p = {t.pvalue:.4f}"]
    ax.set_xlabel("Effective index of difficulty IDe (bits)"); ax.set_ylabel("Movement time (ms)")
    ax.set_title(label, fontsize=8); ax.legend(fontsize=8); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(a.out / "fitts_law.png")
    (a.out / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
