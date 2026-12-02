"""Scan sustained composition changes and compare a conditional H(z) with galaxy ages."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


HERE = Path(__file__).resolve().parent
STEM = "reciprocal-seam-v3-history-"
SHUFFLES = 9999
MATTER = 0.3153


def scan(rec, seed):
    bins = np.asarray(rec["binned_series"], dtype=np.int64)
    counts, extreme = bins[:, 2], bins[:, 3]
    n, k = int(counts.sum()), int(extreme.sum())
    before = counts.cumsum()[:-1]
    active = (before >= n*0.1) & (before <= n*0.9)
    before = before[active]
    after = n-before
    sd = np.sqrt((k/n)*(1-k/n)*(n/(n-1))*(1/before+1/after))

    def differences(prefix):
        return (k-prefix)/after - prefix/before

    observed = differences(extreme.cumsum()[:-1][active])
    scores = np.abs(observed)/sd
    peak = int(np.argmax(scores))
    # The conditional null randomly assigns the recorded extreme labels to the
    # same arrivals. Sampling without replacement preserves each bin's traffic.
    rng = np.random.default_rng(seed)
    left_extreme = np.full(SHUFFLES,k)
    left_total = n
    largest = np.zeros(SHUFFLES)
    eligible = 0
    for idx, bin_size in enumerate(counts[:-1]):
        drawn = rng.hypergeometric(left_extreme, left_total-left_extreme, int(bin_size))
        left_extreme -= drawn
        left_total -= int(bin_size)
        if active[idx]:
            diff = left_extreme/after[eligible] - (k-left_extreme)/before[eligible]
            largest = np.maximum(largest,np.abs(diff)/sd[eligible])
            eligible += 1
    p = (1+np.count_nonzero(largest>=scores[peak]))/(SHUFFLES+1)
    # Exchange labels across the nearest half-history split to inject a sustained
    # 0.5 percentage-point step without changing traffic or total label counts.
    middle = int(np.argmin(abs(before-n/2)))
    exchanged = round(.005/(1/before[middle]+1/after[middle]))
    prefix = int(extreme.cumsum()[:-1][active][middle])
    assert exchanged <= min(before[middle]-prefix,k-prefix)
    control = abs(observed[middle]-exchanged*(1/before[middle]+1/after[middle]))/sd[middle]
    control_p = (1+np.count_nonzero(largest>=control))/(SHUFFLES+1)
    return {"origin_count":n,"tested_boundaries":int(active.sum()),
            "strongest_split_after_version":int(bins[:-1,1][active][peak]),
            "later_minus_earlier_percentage_points":float(100*observed[peak]),
            "maximum_standardized_difference":float(scores[peak]),
            "within_history_scan_p":float(p),"two_histories_adjusted_p":min(1,2*p),
            "synthetic_step_percentage_points":0.5,"synthetic_labels_exchanged":exchanged,
            "synthetic_step_two_histories_p_upper":min(1,2*control_p),"shuffle_seed":seed}


def expansion(vacuum):
    values = [(0.46,88.48,.57,12.32),(.67,119.45,6.39,16.64),(.83,108.28,10.07,15.08)]
    h0 = vacuum / np.sqrt(1-MATTER)
    def rate(z):
        return h0*np.sqrt((1-MATTER)+MATTER*(1+z)**3)
    data = [{"redshift":z,"observed_H":h,"statistical_error":es,"systematic_error":ey,
             "plotted_error_quadrature":float(np.hypot(es,ey)),
             "conditional_level202_H":float(rate(z))} for z,h,es,ey in values]
    return {"H_vacuum":vacuum,"externally_supplied_matter_fraction":MATTER,"conditional_H0":float(h0),
            "units":"km s^-1 Mpc^-1","observations":data,
            "observation_source":"https://arxiv.org/abs/2511.02730",
            "curve_assumptions":"Whole parent screen is the calibrated horizon. Spatially flat dust plus vacuum, negligible radiation in the displayed range. No redshift was measured by the central v3 observer."}


def figure(model):
    with plt.rc_context({"font.size":12,"font.family":"DejaVu Sans","text.color":"#d6eff0",
                         "xtick.color":"#abc6ca","ytick.color":"#abc6ca","axes.labelcolor":"#c4dfe1",
                         "axes.edgecolor":"#415961","axes.facecolor":"#0a171c","figure.facecolor":"#0a171c"}):
        fig, ax = plt.subplots(figsize=(6.6,3.9),layout="constrained")
        z = np.linspace(0,1,201)
        curve = model["conditional_H0"]*np.sqrt((1-MATTER)+MATTER*(1+z)**3)
        ax.plot(z,curve,color="#4cf1e8",lw=2.5,label="Level 202 · conditional model")
        rows = model["observations"]
        ax.errorbar([r["redshift"] for r in rows],[r["observed_H"] for r in rows],
                    yerr=[r["plotted_error_quadrature"] for r in rows],fmt="o",markersize=7,
                    capsize=5,color="#ffba72",elinewidth=1.8,label="Galaxy-age measurements")
        ax.set(xlabel="Astronomical redshift  z",ylabel="H(z)  [km s⁻¹ Mpc⁻¹]",xlim=(-.025,1.025),ylim=(50,147))
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",color="#304249",lw=.6)
        ax.legend(loc="upper left",frameon=False,fontsize=10)
        fig.savefig(HERE/(STEM+"expansion.png"),dpi=170)
        plt.close(fig)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true")
    verify = cli.parse_args().verify
    receipt = json.loads((HERE/"reciprocal-seam-v3-thermal-history.json").read_text())
    history = receipt["observer_journals"]
    horizon = json.loads((HERE/"reciprocal-seam-v3-row28.json").read_text())
    result = {"composition_scan":{"scope":"All 96-bin boundaries leaving at least 10% of origins on each side. Null conditional on total extreme labels and bin traffic, pooled over ingress. Distinct original preparations, not repeat thermometry.",
                 "shuffles":SHUFFLES,"level13":scan(history["level13_complete"],23013),
                 "level202":scan(history["level202_prefix"],23202)},
              "expansion_comparison":expansion(float(horizon["calibrated_levels"]["202"]["H_Lambda_km_s_Mpc"]))}
    target = HERE/(STEM+"comparison.json")
    if verify:
        assert result == json.loads(target.read_text())
    else:
        target.write_text(json.dumps(result,indent=2)+"\n")
        figure(result["expansion_comparison"])
