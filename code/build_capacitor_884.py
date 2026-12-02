"""
build_capacitor_884.py -- Reproducible numerical pipeline following 884.pdf
(Kong et al., 2013) on the Murata GRM155R71C104KA88 0.1 uF MLCC s2p.

Steps:
1. Load Murata .s2p -> convert S to Y (2x2 matrix).
2. Apply 884.pdf Eq. (3) (2-port pi-network mapping):
       YA = Y11 + Y12,  YC = Y22 + Y12,  YB = -Y12
   Verify YA ~ 0, YC ~ 0 (pure series two-terminal capacitor).
3. Fit YB(s) using scikit-rf VectorFitting (order 16: 8 real + 4 complex pairs,
   strictly proper d=0, e=0). Also sweep orders for teaching curve.
4. Synthesize the exact parallel admittance equivalent circuit using
   884.pdf Eq. (10) (real poles -> series R-L) and Eq. (13) (conjugate pairs ->
   R1-L1 in series with R2||C1), assembled in parallel as Fig. 5.
5. Export SPICE netlist (netlists/cap_vf884.sp) and verify in ngspice:
   - AC S-parameters vs raw .s2p vs Murata official .mod
   - Passivity check: min Re(YB) on 1 Hz .. 20 GHz
   - Time-domain transient step response vs Murata official .mod
6. Also generate a clean 4-pole synthetic VF pole-relocation trajectory
   (iter 0 -> 1 -> 2 -> 3) for the teaching animation.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import skrf as rf
from skrf.vectorFitting import VectorFitting

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import sparam_lib as L  # noqa: E402

DATA_S2P = ROOT / "data" / "GRM155R71C104KA88.s2p"
DATA_MOD = ROOT / "data" / "GRM155R71C104KA88.mod"
OUT_DIR = ROOT / "out"
NG_DIR = OUT_DIR / "ng_884"
NET_PATH = ROOT / "netlists" / "cap_vf884.sp"
NGSPICE = r"C:\Users\z3312\tools\agent-spice-solvers\ngspice-46\Spice64\bin\ngspice_con.exe"


def synthesize_884(poles, residues, d=0.0, e=0.0):
    """Apply 884.pdf Eq. (10) & Eq. (13) to pole-residue pairs (one entry per conjugate pair)."""
    branches = []
    # Sort real poles by |a| ascending, complex pairs by imag ascending
    reals = [(p.real, c.real) for p, c in zip(poles, residues) if abs(p.imag) == 0]
    cplxs = [(p, c) for p, c in zip(poles, residues) if abs(p.imag) > 0]
    reals.sort(key=lambda x: abs(x[0]))
    cplxs.sort(key=lambda x: abs(x[0].imag))

    for idx, (a, ck) in enumerate(reals, 1):
        L_val = 1.0 / ck
        R_val = -a / ck
        branches.append({
            "kind": "RL",
            "id": f"RL{idx}",
            "a": float(a),
            "c": float(ck),
            "R": float(R_val),
            "L": float(L_val),
            "f_corner_hz": float(abs(a) / (2 * np.pi)),
        })

    for idx, (p, c) in enumerate(cplxs, 1):
        a1, a2 = p, np.conj(p)
        c1, c2 = c, np.conj(c)
        c_sum = (c1 + c2).real
        a_sum = (a1 + a2).real
        a_prod = (a1 * a2).real
        k = (c1 * a2 + c2 * a1).real / c_sum
        L1 = 1.0 / c_sum
        R1 = L1 * (k - a_sum)
        C1 = c_sum / (a_prod + (k - a_sum) * k)
        R2 = -1.0 / (C1 * k)
        branches.append({
            "kind": "RLC",
            "id": f"RLC{idx}",
            "a_re": float(p.real),
            "a_im": float(abs(p.imag)),
            "c_re": float(c.real),
            "c_im": float(c.imag if p.imag > 0 else -c.imag),
            "k": float(k),
            "R1": float(R1),
            "L1": float(L1),
            "R2": float(R2),
            "C1": float(C1),
            "f_res_hz": float(abs(p.imag) / (2 * np.pi)),
        })

    return branches


def write_spice_884(branches, path: Path, subckt_name="cap_vf884"):
    lines = [
        "* Equivalent circuit of Murata GRM155R71C104KA88 (0.1uF 0402)",
        "* Synthesized directly via Kong et al. (2013) [884.pdf] Eq. (3), (10), (13) & Fig. 5",
        f".subckt {subckt_name} p1 p2",
    ]
    node = 10
    for b in branches:
        if b["kind"] == "RL":
            n1 = node
            node += 1
            lines.append(f"R_{b['id']} p1 n{n1} {b['R']:.10e}")
            lines.append(f"L_{b['id']} n{n1} p2 {b['L']:.10e}")
        else:
            n1, n2 = node, node + 1
            node += 2
            lines.append(f"R1_{b['id']} p1 n{n1} {b['R1']:.10e}")
            lines.append(f"L1_{b['id']} n{n1} n{n2} {b['L1']:.10e}")
            lines.append(f"R2_{b['id']} n{n2} p2 {b['R2']:.10e}")
            lines.append(f"C1_{b['id']} n{n2} p2 {b['C1']:.10e}")
    lines.append(f".ends {subckt_name}")
    text = "\n".join(lines) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text


def run_transient_compare(subckt_text: str, vendor_text: str):
    NG_DIR.mkdir(parents=True, exist_ok=True)
    cir = NG_DIR / "tran_cmp.cir"
    out_txt = NG_DIR / "tran_cmp.txt"
    cir.write_text(
        f"""* Transient step-response comparison: 884.pdf VF circuit vs Murata official .mod
{subckt_text}
{vendor_text}
Vsrc in 0 PULSE(0 1 1n 0.2n 0.2n 80n 200n)
Rsrc1 in a1 50
X1 a1 out_ours cap_vf884
Rload1 out_ours 0 50

Rsrc2 in a2 50
X2 a2 out_vend GRM155R71C104KA88_DC0V_25degC
Rload2 out_vend 0 50

.tran 0.05n 40n
.control
set wr_vecnames
run
wrdata {out_txt} v(in) v(out_ours) v(out_vend)
quit
.endc
.end
""",
        encoding="utf-8",
    )
    proc = subprocess.run([NGSPICE, "-b", str(cir)], capture_output=True, text=True)
    if proc.returncode != 0 or not out_txt.exists():
        raise RuntimeError(f"ngspice transient failed:\n{proc.stdout}\n{proc.stderr}")
    arr = np.loadtxt(out_txt, skiprows=1)
    # wrdata writes pairs (time, val) for each vector
    t = arr[:, 0]
    v_in = arr[:, 1]
    v_ours = arr[:, 3]
    v_vend = arr[:, 5]
    return t, v_in, v_ours, v_vend


def run_toy_vf_animation_trace():
    """Run a clean, transparent 6-pole (3 conjugate pairs) VF iteration trace
    with realistic 0.5% VNA noise so the animation shows genuine multi-step
    pole relocation (Iter 0 -> 1 -> 2 -> 3) converging to the true resonances.
    """
    rng = np.random.default_rng(42)
    f = np.linspace(0.05, 5.0, 250)  # GHz
    s = 2j * np.pi * f

    # True system: 3 complex conjugate pairs (0.9, 2.3, 4.1 GHz) + d
    p_true = np.array([
        -0.08 + 2j * np.pi * 0.9, -0.08 - 2j * np.pi * 0.9,
        -0.12 + 2j * np.pi * 2.3, -0.12 - 2j * np.pi * 2.3,
        -0.18 + 2j * np.pi * 4.1, -0.18 - 2j * np.pi * 4.1,
    ])
    c_true = np.array([
        0.35 + 0.12j, 0.35 - 0.12j,
        0.55 - 0.18j, 0.55 + 0.18j,
        0.75 + 0.25j, 0.75 - 0.25j,
    ])
    d_true = 0.05
    H_clean = np.full_like(s, d_true, dtype=complex)
    for p, c in zip(p_true, c_true):
        H_clean += c / (s - p)
    H_true = H_clean + 0.008 * (rng.standard_normal(len(s)) + 1j * rng.standard_normal(len(s)))

    # Initial guesses deliberately misplaced (0.4, 1.3, 2.8 GHz, high damping)
    poles = np.array([
        -0.30 + 2j * np.pi * 0.4, -0.30 - 2j * np.pi * 0.4,
        -0.40 + 2j * np.pi * 1.3, -0.40 - 2j * np.pi * 1.3,
        -0.50 + 2j * np.pi * 2.8, -0.50 - 2j * np.pi * 2.8,
    ])

    def fit_residues(poles_now):
        cols = []
        for i in range(0, len(poles_now), 2):
            p = poles_now[i]
            cols.append(1.0 / (s - p) + 1.0 / (s - np.conj(p)))
            cols.append(1j / (s - p) - 1j / (s - np.conj(p)))
        cols.append(np.ones_like(s))
        Phi = np.column_stack(cols)
        A = np.vstack([Phi.real, Phi.imag])
        b = np.concatenate([H_true.real, H_true.imag])
        x, *_ = np.linalg.lstsq(A, b, rcond=None)
        H_hat = Phi @ x
        return H_hat, x

    def vf_step(poles_now):
        N = len(poles_now)
        phi_cols = []
        for i in range(0, N, 2):
            p = poles_now[i]
            phi_cols.append(1.0 / (s - p) + 1.0 / (s - np.conj(p)))
            phi_cols.append(1j / (s - p) - 1j / (s - np.conj(p)))
        Phi = np.column_stack(phi_cols)
        M = np.hstack([Phi, np.ones((len(s), 1)), -H_true[:, None] * Phi])
        A = np.vstack([M.real, M.imag])
        b = np.concatenate([H_true.real, H_true.imag])
        sc = np.linalg.norm(A, axis=0)
        sc[sc == 0] = 1.0
        x_s, *_ = np.linalg.lstsq(A / sc, b, rcond=None)
        x = x_s / sc
        c_tilde = x[N + 1:]

        A_mat = np.zeros((N, N))
        b_vec = np.zeros(N)
        for i in range(0, N, 2):
            p = poles_now[i]
            A_mat[i, i] = p.real
            A_mat[i, i + 1] = p.imag
            A_mat[i + 1, i] = -p.imag
            A_mat[i + 1, i + 1] = p.real
            b_vec[i] = 2.0
            b_vec[i + 1] = 0.0
        eigvals = np.linalg.eigvals(A_mat - np.outer(b_vec, c_tilde))
        eigvals = np.where(eigvals.real > 0, -eigvals.real + 1j * eigvals.imag, eigvals)
        pos = sorted([z for z in eigvals if z.imag >= 0], key=lambda z: z.imag)
        new_poles = []
        for z in pos:
            new_poles.extend([z, np.conj(z)])
        return np.array(new_poles)

    history = []
    for it in range(5):
        H_hat, _ = fit_residues(poles)
        rel_rms = float(np.linalg.norm(H_hat - H_true) / np.linalg.norm(H_true))
        history.append({
            "iter": it,
            "poles_re": [float(p.real) for p in poles],
            "poles_im": [float(p.imag) for p in poles],
            "poles_f_ghz": [float(p.imag / (2 * np.pi)) for p in poles if p.imag > 0],
            "mag_db": [float(20 * np.log10(max(abs(v), 1e-12))) for v in H_hat],
            "rel_rms": rel_rms,
        })
        if it < 4:
            poles = vf_step(poles)

    return {
        "f_ghz": [float(v) for v in f],
        "true_mag_db": [float(20 * np.log10(max(abs(v), 1e-12))) for v in H_true],
        "clean_mag_db": [float(20 * np.log10(max(abs(v), 1e-12))) for v in H_clean],
        "true_poles_re": [float(p.real) for p in p_true],
        "true_poles_im": [float(p.imag) for p in p_true],
        "true_f_ghz": [float(p.imag / (2 * np.pi)) for p in p_true if p.imag > 0],
        "history": history,
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    NG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load Murata .s2p and convert to Y
    net = rf.Network(str(DATA_S2P))
    f = net.f
    S_data = net.s
    z0 = float(np.real(np.ravel(net.z0)[0]))
    Y = net.y

    # 2. 884.pdf Eq. (3) pi-network branch admittances
    YA = Y[:, 0, 0] + Y[:, 0, 1]
    YC = Y[:, 1, 1] + Y[:, 0, 1]
    YB = -Y[:, 0, 1]
    Z_data = 1.0 / YB

    print(f"Murata GRM155R71C104KA88: {len(f)} pts, {f[0]:.0f} Hz .. {f[-1]/1e9:.1f} GHz, Z0={z0}")
    print(f"  884.pdf Eq.(3): max|YA|={np.max(np.abs(YA)):.2e} S, max|YC|={np.max(np.abs(YC)):.2e} S, |YB| in [{np.min(np.abs(YB)):.2e}, {np.max(np.abs(YB)):.2f}] S")

    # 3. Order sweep with skrf.VectorFitting on YB
    net_yb = rf.Network(frequency=net.frequency, s=YB[:, None, None], z0=z0)
    order_sweep = []
    for nr, nc in [(2, 2), (2, 3), (2, 4), (4, 4), (4, 5), (4, 6)]:
        vf_t = VectorFitting(net_yb)
        vf_t.vector_fit(n_poles_real=nr, n_poles_cmplx=nc, fit_constant=False, fit_proportional=False)
        y_hat = vf_t.get_model_response(0, 0, f)
        y_rel = float(np.linalg.norm(y_hat - YB) / np.linalg.norm(YB))
        z_hat = 1.0 / y_hat
        s11_hat = z_hat / (2 * z0 + z_hat)
        s21_hat = 2 * z0 / (2 * z0 + z_hat)
        dS11 = float(np.max(np.abs(s11_hat - S_data[:, 0, 0])))
        dS21_rms = float(np.sqrt(np.mean((20 * np.log10(np.abs(s21_hat)) - 20 * np.log10(np.abs(S_data[:, 1, 0]))) ** 2)))
        n_r = int(np.sum(vf_t.poles.imag == 0))
        n_c = int(np.sum(vf_t.poles.imag != 0))
        order_sweep.append({
            "order": n_r + 2 * n_c,
            "n_real": n_r,
            "n_cplx_pairs": n_c,
            "n_branches": n_r + n_c,
            "y_rel_rms": y_rel,
            "max_dS11": dS11,
            "dS21_db_rms": dS21_rms,
        })
        print(f"  order {n_r+2*n_c:2d} ({n_r}R + {n_c}C_pair): Y_rel={y_rel:.2e}, max|dS11|={dS11:.2e}, dS21_rms={dS21_rms:.4f} dB")

    # 4. Main fit: order 16 (8 real + 4 complex pairs)
    vf = VectorFitting(net_yb)
    vf.vector_fit(n_poles_real=4, n_poles_cmplx=6, fit_constant=False, fit_proportional=False)
    y_vf = vf.get_model_response(0, 0, f)
    y_rel_rms = float(np.linalg.norm(y_vf - YB) / np.linalg.norm(YB))

    # Passivity check on dense wideband grid 1 Hz .. 20 GHz
    f_fine = np.geomspace(1.0, 20e9, 20000)
    y_fine = vf.get_model_response(0, 0, f_fine)
    min_re_y = float(np.min(y_fine.real))

    # 5. Synthesize via 884.pdf Eq. (10) & Eq. (13)
    branches = synthesize_884(vf.poles, vf.residues[0])
    subckt_text = write_spice_884(branches, NET_PATH)
    n_elements = sum(2 if b["kind"] == "RL" else 4 for b in branches)
    n_neg_branches = sum(
        1 for b in branches
        if (b["kind"] == "RL" and (b["R"] < 0 or b["L"] < 0))
        or (b["kind"] == "RLC" and any(b[k] < 0 for k in ("R1", "L1", "R2", "C1")))
    )
    print(f"  Synthesized {len(branches)} parallel branches ({n_elements} elements, {n_neg_branches} branches with negative R/L), min Re(YB)={min_re_y:.2e} S")

    # 6. Verify BOTH our circuit and Murata official .mod in ngspice (AC + transient)
    vendor_text = DATA_MOD.read_text(encoding="utf-8")
    S_ours, Y_ours = L.y_parameters(subckt_text + "\nX1 p1 p2 cap_vf884\n", f, NG_DIR, tag="vf884", z0=z0)
    S_vend, Y_vend = L.y_parameters(vendor_text + "\nX1 p1 p2 GRM155R71C104KA88_DC0V_25degC\n", f, NG_DIR, tag="vendor", z0=z0)

    def metrics(S_sim, Y_sim):
        dS11_max = float(np.max(np.abs(S_sim[:, 0, 0] - S_data[:, 0, 0])))
        dS21_db = np.abs(20 * np.log10(np.abs(S_sim[:, 1, 0])) - 20 * np.log10(np.abs(S_data[:, 1, 0])))
        Z_sim = 1.0 / (-Y_sim[:, 0, 1])
        i_min = int(np.argmin(np.abs(Z_sim)))
        return {
            "S11_max_abs": dS11_max,
            "S21_db_rms": float(np.sqrt(np.mean(dS21_db ** 2))),
            "S21_db_max": float(np.max(dS21_db)),
            "srf_hz": float(f[i_min]),
            "zmin_ohm": float(np.abs(Z_sim[i_min])),
        }

    m_ours = metrics(S_ours, Y_ours)
    m_vend = metrics(S_vend, Y_vend)
    i_dat_min = int(np.argmin(np.abs(Z_data)))
    srf_data = float(f[i_dat_min])
    zmin_data = float(np.abs(Z_data[i_dat_min]))

    print(f"  AC ngspice Ours   : |dS21| rms={m_ours['S21_db_rms']:.4f} dB, max={m_ours['S21_db_max']:.4f} dB, max|dS11|={m_ours['S11_max_abs']:.2e}, SRF={m_ours['srf_hz']/1e6:.3f} MHz ({m_ours['zmin_ohm']*1e3:.2f} mOhm)")
    print(f"  AC ngspice Vendor : |dS21| rms={m_vend['S21_db_rms']:.4f} dB, max={m_vend['S21_db_max']:.4f} dB, max|dS11|={m_vend['S11_max_abs']:.2e}, SRF={m_vend['srf_hz']/1e6:.3f} MHz ({m_vend['zmin_ohm']*1e3:.2f} mOhm)")

    # Transient comparison
    t_tr, v_in, v_ours, v_vend = run_transient_compare(subckt_text, vendor_text)
    max_dv_tran = float(np.max(np.abs(v_ours - v_vend)))
    print(f"  Transient ngspice : max |v_ours - v_vend| = {max_dv_tran:.2e} V ({max_dv_tran/np.max(v_vend)*1e6:.1f} ppm)")

    # 7. Toy VF animation trace
    toy_trace = run_toy_vf_animation_trace()
    print("  Toy 4-pole VF trace rel_rms:", [f"{h['rel_rms']:.2e}" for h in toy_trace["history"]])

    # Save full results
    np.savez(
        OUT_DIR / "cap884_arrays.npz",
        f=f,
        S_data=S_data,
        S_ours=S_ours,
        S_vend=S_vend,
        YA=YA,
        YB=YB,
        YC=YC,
        Y_vf=y_vf,
        Z_data=Z_data,
        Z_ours=1.0 / (-Y_ours[:, 0, 1]),
        Z_vend=1.0 / (-Y_vend[:, 0, 1]),
        t_tr=t_tr,
        v_in=v_in,
        v_ours=v_ours,
        v_vend=v_vend,
    )

    summary = {
        "part": "GRM155R71C104KA88",
        "desc": "0402 / X7R / 0.1 uF / 16 V",
        "n_points": int(len(f)),
        "f_start_hz": float(f[0]),
        "f_stop_hz": float(f[-1]),
        "z0": z0,
        "max_abs_YA": float(np.max(np.abs(YA))),
        "max_abs_YC": float(np.max(np.abs(YC))),
        "min_abs_YB": float(np.min(np.abs(YB))),
        "max_abs_YB": float(np.max(np.abs(YB))),
        "srf_data_hz": srf_data,
        "zmin_data_ohm": zmin_data,
        "fit_order": 16,
        "n_real_poles": sum(1 for b in branches if b["kind"] == "RL"),
        "n_cplx_pairs": sum(1 for b in branches if b["kind"] == "RLC"),
        "n_branches": len(branches),
        "n_elements": n_elements,
        "n_neg_branches": n_neg_branches,
        "y_rel_rms": y_rel_rms,
        "min_re_yb_1hz_20ghz": min_re_y,
        "is_passive": bool(min_re_y >= 0),
        "branches": branches,
        "order_sweep": order_sweep,
        "ac_ours": m_ours,
        "ac_vendor": m_vend,
        "tran_max_diff_v": max_dv_tran,
        "tran_ppm": float(max_dv_tran / np.max(v_vend) * 1e6),
        "toy_vf_trace": toy_trace,
    }
    (OUT_DIR / "cap884_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_DIR / 'cap884_results.json'} and {NET_PATH}")


if __name__ == "__main__":
    main()
