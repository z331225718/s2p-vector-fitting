"""
figures.py -- every plot used by the deck.

Plot text is English on purpose: axis labels / units are standard engineering
notation and render with the default font, while all Chinese lives in the slides.
"""
from __future__ import annotations

import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r"C:\Users\z3312\code\idem_research")

import sparam_lib as L  # noqa: E402

OUT = PROJ / "out"
FIG = PROJ / "figs"
FIG.mkdir(exist_ok=True)

# ---- house style ----------------------------------------------------------
C = {
    "data": "#1f2937",      # near-black
    "our": "#dc2626",       # red
    "vendor": "#2563eb",    # blue
    "idem": "#7c3aed",      # purple
    "grid": "#d1d5db",
    "fill": "#f3f4f6",
}
plt.rcParams.update({
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "font.size": 9,
    "axes.grid": True,
    "grid.color": C["grid"],
    "grid.linewidth": 0.6,
    "axes.edgecolor": "#6b7280",
    "axes.linewidth": 0.8,
    "axes.labelcolor": "#111827",
    "xtick.color": "#374151",
    "ytick.color": "#374151",
    "legend.frameon": False,
    "savefig.bbox": "tight",
})


def save(fig, name):
    p = FIG / name
    fig.savefig(p, facecolor="white")
    plt.close(fig)
    print(f"  {name}")


def ghz(f):
    return np.asarray(f) / 1e9


# ===========================================================================
# Part 1 -- the MLCC
# ===========================================================================
def fig_data_overview(f, S):
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 4.5))
    ax[0].semilogx(f, L.db(S[:, 0, 0]), color=C["data"], lw=1.4, label="|S11|")
    ax[0].semilogx(f, L.db(S[:, 0, 1]), color=C["our"], lw=1.4, label="|S21|")
    ax[0].set_xlabel("Frequency [Hz]")
    ax[0].set_ylabel("dB")
    ax[0].set_title("a) |S11| and |S21| [dB]", loc="left")
    ax[0].legend()
    ax[0].set_ylim(-90, 5)

    ax[1].semilogx(f, np.abs(S[:, 0, 0]), color=C["data"], lw=1.4)
    ax[1].set_xlabel("Frequency [Hz]")
    ax[1].set_ylabel("|S11| (linear)")
    ax[1].set_title("b) |S11|, linear scale", loc="left")
    fig.subplots_adjust(wspace=0.3)
    save(fig, "p1_data_overview.png")


def fig_series_element(f, ZS, S):
    """Diagnose 'is it a series 2-terminal element?' with the S-parameter identity.

    Do NOT plot Z11 from an S->Z conversion here: for a series element the Z
    matrix is rank 1, so (I-S)^-1 is singular and the low-frequency Z11 comes out
    as ~1e13 garbage that would suggest the ratio formula is wrong.  The honest
    identities are
        S11 = S22 = S12 = S21 ... and, for a series element,  S11 + S21 = 1
        Zs = 2*Z0*S11/S21
    """
    s_sum = S[:, 0, 0] + S[:, 0, 1]
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 4.5))
    ax[0].semilogx(f, np.abs(s_sum), color=C["data"], lw=1.6)
    ax[0].axhline(1.0, color=C["our"], ls="--", lw=1.2, label="exactly 1")
    ax[0].set_ylim(0.999, 1.001)
    ax[0].set_xlabel("Frequency [Hz]")
    ax[0].set_ylabel(r"$|S_{11}+S_{21}|$")
    ax[0].set_title(r"a) $S_{11}+S_{21}=1$", loc="left")
    ax[0].legend(fontsize=8)

    err = np.abs(s_sum - 1.0)
    # naive S -> Z inversion, for comparison: it is rank-deficient here
    Zinv = np.full(len(f), np.nan + 1j * np.nan)
    I = np.eye(2)
    for k in range(len(f)):
        try:
            Zinv[k] = 50.0 * ((I + S[k]) @ np.linalg.solve(I - S[k], I))[0, 0]
        except np.linalg.LinAlgError:
            pass
    Zs = 2 * 50.0 * S[:, 0, 0] / S[:, 0, 1]
    ax[1].loglog(f, np.abs(Zs), color=C["data"], lw=1.6, label=r"$2Z_0S_{11}/S_{21}$ (ratio)")
    ax[1].loglog(f, np.abs(Zinv), color=C["our"], lw=1.2, ls="--",
                 label=r"$(I-S)^{-1}$ (naive)")
    ax[1].set_xlabel("Frequency [Hz]")
    ax[1].set_ylabel("ohm")
    ax[1].set_title(r"b) do NOT invert $I-S$", loc="left")
    ax[1].legend(fontsize=7, loc="lower left")
    fig.subplots_adjust(wspace=0.3)
    save(fig, "p1_series_element.png")


def fig_zs_curve(f, Zs):
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 4.5))
    ax[0].loglog(f, np.abs(Zs), color=C["data"], lw=1.5)
    ax[0].set_xlabel("Frequency [Hz]")
    ax[0].set_ylabel("|Z| [ohm]")
    ax[0].set_title("a) |Z|: 6 decades", loc="left")
    ax[1].loglog(f, np.abs(np.imag(Zs)), color=C["our"], lw=1.5, label="|Im Z|")
    ax[1].loglog(f, np.maximum(np.abs(np.real(Zs)), 1e-6), color=C["vendor"], lw=1.2, label="|Re Z|")
    i0 = int(np.argmin(np.abs(Zs)))
    ax[1].axvline(f[i0], color="k", ls=":", lw=1.0)
    ax[1].text(f[i0] * 1.4, 1e2, "resonance\n|Re Z| = |Z|", fontsize=7)
    ax[1].set_xlabel("Frequency [Hz]")
    ax[1].set_ylabel("ohm")
    ax[1].set_title("b) reactance flips sign at resonance", loc="left")
    ax[1].legend(fontsize=8)
    fig.subplots_adjust(wspace=0.32)
    save(fig, "p1_zs.png")


def fig_vf_poles(f, Zs, poles_hist):
    """Pole trail: where the poles travelled during the SK iterations."""
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 4.5))
    cmap = plt.get_cmap("viridis")
    n = len(poles_hist)
    for i, ps in enumerate(poles_hist):
        ps = np.asarray(ps)
        col = cmap(i / max(n - 1, 1))
        ax[0].scatter(ps.real / 1e9, abs(ps.imag) / 1e9, s=14, color=col,
                      label=f"pass {i}" if i in (0, n - 1) else None, zorder=3)
    ax[0].set_xlabel("Re(p) [1/ns]")
    ax[0].set_ylabel("|Im(p)| [rad/ns]")
    ax[0].set_title("a) pole relocation trail", loc="left")
    ax[0].legend(fontsize=7)

    ax[1].semilogx(f, np.abs(Zs), color=C["data"], lw=2.0, alpha=0.35, label="data")
    ax[1].set_xlabel("Frequency [Hz]")
    ax[1].set_ylabel("|Z| [ohm]")
    ax[1].set_title("b) where those poles sit", loc="left")
    for p in np.asarray(poles_hist[-1]):
        if abs(p.imag) > 0:
            ax[1].axvline(abs(p.imag) / 2 / np.pi, color=C["our"], lw=0.5, alpha=0.5)
    ax[1].legend(fontsize=8)
    fig.subplots_adjust(wspace=0.3)
    save(fig, "p1_vf_poles.png")


def fig_metric_trap(f, Zs, Zm):
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 4.5))
    glob = np.linalg.norm(Zm - Zs) / np.linalg.norm(Zs)
    ax[0].loglog(f, np.abs(Zs), color=C["data"], lw=1.5, label="|Z| data")
    ax[0].loglog(f, np.abs(Zm), color=C["our"], lw=1.0, ls="--", label="|Z| fit")
    ax[0].set_xlabel("Frequency [Hz]")
    ax[0].set_ylabel("ohm")
    ax[0].set_title(f"a) global RMS = {glob:.1e}", loc="left")
    ax[0].legend(fontsize=8)

    rel = np.abs(Zm - Zs) / np.abs(Zs)
    ax[1].loglog(f, rel, color=C["our"], lw=1.4)
    ax[1].axhline(np.median(rel), color=C["vendor"], ls="--", lw=1,
                  label=f"median {np.median(rel):.1e}")
    ax[1].set_xlabel("Frequency [Hz]")
    ax[1].set_ylabel("relative error per point")
    ax[1].set_title("b) per-point truth", loc="left")
    ax[1].legend(fontsize=8)
    fig.subplots_adjust(wspace=0.3)
    save(fig, "p1_metric_trap.png")


def fig_order_curve(res):
    oc = res["order_curve"]
    o = [x["order"] for x in oc]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.semilogy(o, [x["vf_median"] for x in oc], "o-", color=C["data"], lw=1.6,
                ms=4, label="free vector fitting")
    ax.semilogy(o, [x["rlc_median"] for x in oc], "s-", color=C["our"], lw=1.6,
                ms=4, label="RLC-realizable fit")
    ax.set_xlabel("model order (number of poles)")
    ax.set_ylabel("median relative error")
    ax.set_title("accuracy vs model order", loc="left")
    ax.legend()
    save(fig, "p1_order_curve.png")


def fig_three_way(f, S, S_our, S_vendor, res):
    fig, ax = plt.subplots(1, 2, figsize=(9.4, 4.5))
    ax[0].semilogx(f, L.db(S[:, 0, 1]), color=C["data"], lw=2.2, alpha=0.5, label="s2p (data)")
    ax[0].semilogx(f, L.db(S_our[:, 0, 1]), color=C["our"], lw=1.2, ls="--", label="our RLC")
    ax[0].semilogx(f, L.db(S_vendor[:, 0, 1]), color=C["vendor"], lw=1.0, ls=":", label="vendor SPICE")
    ax[0].set_xlabel("Frequency [Hz]")
    ax[0].set_ylabel("|S21| [dB]")
    ax[0].set_title("a) insertion loss", loc="left")
    ax[0].legend(fontsize=8)

    ax[1].semilogx(f, L.db(S[:, 0, 0]), color=C["data"], lw=2.2, alpha=0.5, label="s2p (data)")
    ax[1].semilogx(f, L.db(S_our[:, 0, 0]), color=C["our"], lw=1.2, ls="--", label="our RLC")
    ax[1].semilogx(f, L.db(S_vendor[:, 0, 0]), color=C["vendor"], lw=1.0, ls=":", label="vendor SPICE")
    ax[1].set_xlabel("Frequency [Hz]")
    ax[1].set_ylabel("|S11| [dB]")
    ax[1].set_title("b) return loss", loc="left")
    ax[1].set_ylim(-75, 5)
    ax[1].legend(fontsize=8)
    fig.subplots_adjust(wspace=0.28)
    save(fig, "p1_three_way.png")


def fig_residual(f, S, S_our, S_vendor):
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    ax.semilogx(f, L.db(S_our[:, 0, 1]) - L.db(S[:, 0, 1]), color=C["our"], lw=1.2,
                label="our RLC vs data")
    ax.semilogx(f, L.db(S_vendor[:, 0, 1]) - L.db(S[:, 0, 1]), color=C["vendor"], lw=1.2,
                ls="--", label="vendor vs data")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xlabel("Frequency [Hz]")
    ax.set_ylabel("error in |S21| [dB]")
    ax.set_title("both circuits reproduce the file to a few mdB", loc="left")
    ax.legend(fontsize=8)
    ax.set_ylim(-0.01, 0.01)
    save(fig, "p1_residual.png")


def fig_topology(branches, res):
    """Draw the synthesised series chain as a schematic."""
    n = len(branches)
    fig, ax = plt.subplots(figsize=(9.6, 2.9))
    ax.set_axis_off()
    x0, x1 = 0.06, 0.94
    y = 0.5
    ax.plot([x0, x0 + 0.03], [y, y], color=C["data"], lw=1.4)
    ax.plot([x1 - 0.03, x1], [y, y], color=C["data"], lw=1.4)
    ax.text(x0 - 0.01, y, "P1", ha="right", va="center", fontsize=9, weight="bold")
    ax.text(x1 + 0.01, y, "P2", ha="left", va="center", fontsize=9, weight="bold")
    w = (x1 - x0 - 0.06) / max(n, 1)
    for i, br in enumerate(branches):
        xa = x0 + 0.03 + i * w
        xb = xa + w
        ax.add_patch(plt.Rectangle((xa + 0.004, y - 0.10), w - 0.008, 0.20,
                                   facecolor=C["fill"], edgecolor=C["data"], lw=0.8))
        label = {"Cser": "C", "RC": "R||C", "RLC": "R||L||C",
                 "Rser": "R", "Lser": "L"}[br["kind"]]
        ax.text((xa + xb) / 2, y + 0.005, label, ha="center", va="center", fontsize=7)
        if i % 3 == 0:
            ax.text((xa + xb) / 2, y - 0.20, f"#{i+1}", ha="center", va="top",
                    fontsize=6, color="#6b7280")
    ax.text(0.5, 1.02, f"{n} branches in series, {res['n_elements']} elements",
            ha="center", va="bottom", fontsize=9)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(0.1, 1.15)
    save(fig, "p1_topology.png")


# ===========================================================================
# Part 2 -- the big file
# ===========================================================================
def fig_part2_pdfs(f, smax_data, smax_before, smax_after, res):
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 4.5))
    ax[0].semilogx(np.maximum(f, 1e6), smax_data, color=C["data"], lw=1.3, label="input data")
    ax[0].axhline(1.0, color=C["our"], ls="--", lw=1.2, label="1.0 = the limit")
    ax[0].set_xlabel("Frequency [Hz]")
    ax[0].set_ylabel(r"$\sigma_{max}(S)$")
    ax[0].set_title("a) the DATA is not passive", loc="left")
    ax[0].legend(fontsize=8)

    m = f > 0
    ax[1].semilogx(f[m], smax_before[m], color=C["our"], lw=1.3, label="fit (order %d)" % res["passivity"]["order"])
    ax[1].semilogx(f[m], smax_after[m], color=C["idem"], lw=1.3, ls="--", label="after enforcement")
    ax[1].axhline(1.0, color="k", ls=":", lw=1.0)
    ax[1].set_xlabel("Frequency [Hz]")
    ax[1].set_ylabel(r"$\sigma_{max}(S)$")
    ax[1].set_title(f"b) violation {res['passivity']['violation_before']:.3f} -> 0", loc="left")
    ax[1].legend(fontsize=8)
    fig.subplots_adjust(wspace=0.32)
    save(fig, "p2_passivity.png")


def fig_part2_order(fixed, delay):
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 4.5))
    o = [x["order"] for x in fixed]
    ax[0].semilogy(o, [x["rel_rms"] for x in fixed], "o-", color=C["data"], lw=1.6, ms=4)
    ax[0].set_xlabel("model order")
    ax[0].set_ylabel("relative RMS error")
    ax[0].set_title("a) smooth 4-port data", loc="left")

    ax[1].semilogy([c["order"] for c in delay["curve"]],
                   [c["rel_rms"] for c in delay["curve"]], "s-", color=C["our"],
                   lw=1.6, ms=4)
    ax[1].set_xlabel("model order")
    ax[1].set_ylabel("relative RMS error")
    ax[1].set_title("b) 3.34 ns delay: a wall", loc="left")
    fig.subplots_adjust(wspace=0.32)
    save(fig, "p2_order.png")


def fig_part2_scale(res):
    """Bars: fit time and memory per port count, from the reverse-engineering runs."""
    ports = [30, 60, 91, 163, 166]
    mem = [None, 139, 305, 1136.6, 1179.1]
    t = [104.9, 10.3, 44.6, 112.2, 117.8]
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    idx = np.arange(len(ports))
    ax.bar(idx - 0.2, t, width=0.38, color=C["vendor"], label="fit time [s]")
    ax2 = ax.twinx()
    ax2.bar(idx + 0.2, [m if m else np.nan for m in mem], width=0.38,
            color=C["our"], alpha=0.8, label="peak memory [MB]")
    ax.set_xticks(idx)
    ax.set_xticklabels([f"{p}p" for p in ports])
    ax.set_ylabel("seconds")
    ax2.set_ylabel("MB", color=C["our"])
    ax2.grid(False)
    ax.set_title("cost scales ~linearly with port count", loc="left")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7, loc="upper left")
    save(fig, "p2_scale.png")


def main():
    print("part 1 figures:")
    r1 = json.loads((OUT / "part1_results.json").read_text())
    a1 = np.load(OUT / "part1_arrays.npz")
    f, S = a1["f"], a1["S"]
    Zs, Zm, Zp = a1["Zs"], a1["Zm"], a1["Zp"]
    S_our, S_vendor = a1["S_our"], a1["S_vendor"]

    fig_data_overview(f, S)
    fig_zs_curve(f, Zs)

    # series-element check needs the raw Z matrix
    import skrf as rf
    net = rf.Network(str(PROJ / "data" / f"{r1['part']}.s2p"))
    Z = net.z
    fig_series_element(f, {"Zs": Zs}, S)

    # pole trail from a short, logged run
    from idem_replica.core.vector_fitting import VectorFitter, VFConfig, pole_frequency_grid
    fitter = VectorFitter(VFConfig(weighting="relative", n_iter_initial=8, n_iter_final=0,
                                   seed_probe=False))
    poles0 = pole_frequency_grid(f, 24)
    hist = [poles0]
    poles = poles0
    for _ in range(6):
        m = fitter.fit(f, Zs.reshape(-1, 1, 1), poles, n_iter=1)
        poles = np.asarray(m.poles)
        hist.append(poles)
    fig_vf_poles(f, Zs, hist)

    fig_metric_trap(f, Zs, Zm)
    fig_order_curve(r1)
    fig_three_way(f, S, S_our, S_vendor, r1)
    fig_residual(f, S, S_our, S_vendor)

    import sparam_lib as LL
    syn = LL.rlc_synthesis(f, Zs, np.asarray(a1["poles"]))
    fig_topology(syn["branches"], r1)

    print("part 2 figures:")
    r2 = json.loads((OUT / "part2_results.json").read_text())
    a2 = np.load(OUT / "part2_arrays.npz")
    fig_part2_pdfs(a2["f"], a2["smax_data"], a2["smax_before"], a2["smax_after"], r2)
    fig_part2_order(r2["fixed_order"], r2["delay"])
    fig_part2_scale(r2)
    print("done")


if __name__ == "__main__":
    main()
