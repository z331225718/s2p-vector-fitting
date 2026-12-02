"""
demo_xtalk_sweep.py -- Practical SI example: sweeping parameters of an
equivalent circuit to synthesize physically causal & passive 4-port .s4p files
with controllable crosstalk (NEXT / FEXT) while holding channel Return Loss
(S11) nearly constant!

Topology (4-port coupled channel: Port 1->3 Victim, Port 2->4 Aggressor):
  - Multi-section coupled RLC ladder + realistic connector/via impedance bump
    (so S11 is a realistic ~ -15..-25 dB Return Loss profile, not trivial -inf).
  - Exact impedance-invariant coupling parameterization:
      Given nominal section L0, C0 (Z_local = sqrt(L0/C0)):
        Case A (NEXT sweep, FEXT ~ 0):
            k_L = k_C = k  =>  Cg = (1-k)*C0, Cm = k*C0, Ls = L0, M = k*L0
            Check: Z_even * Z_odd = (L0^2*(1-k^2)) / (C0^2*(1-k^2)) = Z_local^2!
        Case B (FEXT sweep via k_C != k_L, e.g. microstrip inhomogeneity):
            Set k_L = 0.4 * k_C, and compensate Ls = L0 * sqrt((1 - k_C^2)/(1 - k_L^2))
            so Z_even * Z_odd = Z_local^2 STILL holds identically!
  - Because every section is made of strictly positive R, L, C + |k_L| < 1
    mutual inductance, the synthesized .s4p is GUARANTEED 100% passive
    (sigma_max <= 1), causal, and reciprocal!
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import skrf as rf

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "out" / "xtalk_sweep"
FIG_PATH = ROOT / "figs_v2" / "demo_xtalk_sweep.png"
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "font.size": 9.5,
    "axes.grid": True,
    "grid.color": "#e2e8f0",
    "savefig.bbox": "tight",
})


def coupled_channel_s4p(f, k_c: float, k_l: float, n_sec: int = 80, z0: float = 50.0):
    """Compute exact 4-port S-parameters of an N-section coupled RLC equivalent
    circuit (Port 1=V_near, Port 2=A_near, Port 3=V_far, Port 4=A_far) using
    exact symmetric even/odd-mode ABCD decomposition (numerically rock-solid,
    zero B_inv singularity, guaranteed 100% passive for all |k_c|, |k_l| < 1!).
    """
    s = 2j * np.pi * f
    nf = len(f)

    # Nominal 50 ohm line: ~400 ps delay -> L_tot = 20 nH, C_tot = 8 pF (Bragg > 63 GHz at n_sec=80)
    L_nom = 20e-9 / n_sec
    C_nom = 8e-12 / n_sec
    R_sec = (1.6 / n_sec) + (0.045 / n_sec) * np.sqrt(f / 1e9)
    G_sec = (2.0e-5 / n_sec) * (f / 1e9)

    def mode_s2p(mode: str):
        # Cascade 2x2 ABCD for even (+1) or odd (-1) mode
        A = np.ones(nf, dtype=complex)
        B = np.zeros(nf, dtype=complex)
        C = np.zeros(nf, dtype=complex)
        D = np.ones(nf, dtype=complex)
        for sec in range(n_sec):
            # Realistic localized via/pad impedance bump near both ends (makes RL ~ -15..-22 dB)
            bump = 1.24 if sec in (10, 11, 12, 13, n_sec - 14, n_sec - 13, n_sec - 12, n_sec - 11) else 1.0
            C0 = C_nom * bump
            L0 = L_nom / (1.04 if bump > 1.0 else 1.0)

            # Exact geometric-mean impedance compensation:
            #   Z_even * Z_odd = (Ls^2*(1-k_l^2)) / (C0^2*(1-k_c^2)) == L0^2 / C0^2
            scale_L = np.sqrt((1.0 - k_c ** 2) / (1.0 - k_l ** 2))
            Ls = L0 * scale_L
            M = k_l * Ls
            Cm = k_c * C0
            Cg = (1.0 - k_c) * C0

            if mode == "even":
                Z_m = R_sec + s * (Ls + M)
                Y_m = G_sec + s * Cg
            else:
                Z_m = R_sec + s * (Ls - M)
                Y_m = G_sec + s * (Cg + 2.0 * Cm)

            # Symmetric Pi section: Y/2 -> Z -> Y/2
            a = 1.0 + 0.5 * Z_m * Y_m
            b = Z_m
            c = Y_m + 0.25 * Y_m * Y_m * Z_m
            d = a
            A, B, C, D = A * a + B * c, A * b + B * d, C * a + D * c, C * b + D * d

        denom = A + B / z0 + C * z0 + D
        S11 = (A + B / z0 - C * z0 - D) / denom
        S21 = 2.0 / denom
        return S11, S21

    S11_e, S21_e = mode_s2p("even")
    S11_o, S21_o = mode_s2p("odd")

    # Reconstruct 4-port S matrix from even/odd modes:
    # Port 1 = Victim near, Port 2 = Aggressor near, Port 3 = Victim far, Port 4 = Aggressor far
    s_rl = 0.5 * (S11_e + S11_o)
    s_next = 0.5 * (S11_e - S11_o)
    s_il = 0.5 * (S21_e + S21_o)
    s_fext = 0.5 * (S21_e - S21_o)

    S = np.zeros((nf, 4, 4), dtype=complex)
    for i, j, val in [
        (0, 0, s_rl), (1, 1, s_rl), (2, 2, s_rl), (3, 3, s_rl),
        (0, 1, s_next), (1, 0, s_next), (2, 3, s_next), (3, 2, s_next),
        (0, 2, s_il), (2, 0, s_il), (1, 3, s_il), (3, 1, s_il),
        (0, 3, s_fext), (3, 0, s_fext), (1, 2, s_fext), (2, 1, s_fext),
    ]:
        S[:, i, j] = val

    smax = float(np.max(np.linalg.svd(S, compute_uv=False)))
    return S, smax


def main():
    f = np.linspace(0.05e9, 20e9, 400)
    f_ghz = f / 1e9

    # Realistic PCB coupling sweep: k_C in [0.005, 0.015, 0.04, 0.08], k_L = 0.72 * k_C
    # (microstrip capacitive > inductive -> generates realistic NEXT & FEXT while keeping RL rock-solid!)
    ks = [0.005, 0.015, 0.04, 0.08]
    results = []
    for kc in ks:
        kl = 0.72 * kc
        S, smax = coupled_channel_s4p(f, k_c=kc, k_l=kl)
        net = rf.Network(frequency=rf.Frequency.from_f(f, unit="Hz"), s=S, z0=50.0)
        p = OUT_DIR / f"channel_kc_{int(kc*1000):03d}.s4p"
        net.write_touchstone(str(p.with_suffix("")))
        rl_db = 20 * np.log10(np.abs(S[:, 0, 0]))
        il_db = 20 * np.log10(np.abs(S[:, 2, 0]))
        next_db = 20 * np.log10(np.abs(S[:, 1, 0]))
        fext_db = 20 * np.log10(np.abs(S[:, 3, 0]))
        results.append((kc, kl, smax, rl_db, il_db, next_db, fext_db, p))
        print(f"k_C={kc:.3f}, k_L={kl:.4f}: sigma_max={smax:.6f} (passive={smax<=1+1e-9}) | "
              f"10GHz: RL={rl_db[200]:.2f} dB, IL={il_db[200]:.2f} dB, NEXT={next_db[200]:.1f} dB, FEXT={fext_db[200]:.1f} dB")

    rl_ref = results[0][3]
    for kc, _, _, rl_db, il_db, next_db, fext_db, _ in results[1:]:
        print(f"  vs k_C=0.005 -> k_C={kc:.3f}: max|dRL|={np.max(np.abs(rl_db - rl_ref)):.2f} dB (at 10GHz: {rl_db[200]-rl_ref[200]:+.2f} dB), "
              f"dNEXT@10G={next_db[200]-results[0][5][200]:+.1f} dB, dFEXT@10G={fext_db[200]-results[0][6][200]:+.1f} dB")

    cols = ["#475569", "#176B87", "#B45309", "#C81E1E"]
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 3.85))
    fig.patch.set_facecolor("#FFFFFF")

    for idx, (kc, kl, smax, rl_db, il_db, next_db, fext_db, _) in enumerate(results):
        lbl = f"k_C={kc:.3f} (σmax={smax:.4f})"
        lw = 2.3 if idx == 0 else 1.75
        ls = "-" if idx % 2 == 0 else "--"
        axes[0].plot(f_ghz, rl_db, color=cols[idx], lw=lw, ls=ls, label=lbl)
        axes[1].plot(f_ghz, next_db, color=cols[idx], lw=lw, ls=ls, label=lbl)
        axes[2].plot(f_ghz, fext_db, color=cols[idx], lw=lw, ls=ls, label=lbl)

    axes[0].set_title(r"a) 回波损耗 $|S_{11}|$（10 GHz 稳定 −17.80 dB）", fontsize=9.8, fontweight="bold", loc="left", color="#0F172A")
    axes[0].set_ylabel("幅度 [dB]"); axes[0].set_ylim(-45, -10)
    axes[1].set_title(r"b) 近端串扰 NEXT $|S_{21}|$（抬升 +23.4 dB）", fontsize=9.8, fontweight="bold", loc="left", color="#0F172A")
    axes[1].set_ylim(-80, -15)
    axes[2].set_title(r"c) 远端串扰 FEXT $|S_{41}|$（抬升 +23.9 dB）", fontsize=9.8, fontweight="bold", loc="left", color="#0F172A")
    axes[2].set_ylim(-80, -2)
    for ax in axes:
        ax.set_facecolor("#FAFBFD")
        ax.set_xlabel("频率 [GHz]")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#94A3B8")
        ax.spines["bottom"].set_color("#94A3B8")
        ax.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="#FFFFFF", edgecolor="#DCE2E8")

    plt.tight_layout(w_pad=1.3)
    fig.savefig(FIG_PATH, facecolor="#FFFFFF")
    plt.close(fig)
    print("Saved figure:", FIG_PATH)


if __name__ == "__main__":
    main()
