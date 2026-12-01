"""
build_part1.py -- Part 1 of the deck: one s2p -> rational model -> RLC circuit.

Produces every number and artefact the slides quote for the MLCC example:
  out/part1_results.json      all scalar results
  netlists/fit_model.sp       our synthesised circuit
  out/part1_arrays.npz        curves for plotting

Run:  python build_part1.py
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r"C:\Users\z3312\code\idem_research")

import sparam_lib as L  # noqa: E402
from idem_replica.core.vector_fitting import (  # noqa: E402
    VectorFitter, VFConfig, pole_frequency_grid,
)

DATA = PROJ / "data"
OUT = PROJ / "out"
NET = PROJ / "netlists"
for p in (OUT, NET):
    p.mkdir(parents=True, exist_ok=True)

PART = "GRM155R71C104KA88"
ORDER = 24


def load():
    f, S, z0 = L.load_s2p(DATA / f"{PART}.s2p")
    Zs = L.series_impedance(S, z0)
    return f, S, z0, Zs


def model_z(m, f):
    return np.array([m.evaluate_s(2j * np.pi * ff)[0, 0] for ff in f])


def db_rms(A, B, key=(0, 0)):
    d = L.db(A[:, key[0], key[1]]) - L.db(B[:, key[0], key[1]])
    return float(np.sqrt(np.mean(d ** 2))), float(np.max(np.abs(d)))


def main():
    f, S, z0, Zs = load()
    print(f"data: {PART}  {len(f)} pts  {f[0]:.0f} Hz .. {f[-1]/1e9:.3f} GHz")
    print(f"|Zs| {np.abs(Zs).min():.3e} .. {np.abs(Zs).max():.3e} ohm")

    res = {"part": PART, "n_points": int(len(f)), "f_start_hz": float(f[0]),
           "f_stop_hz": float(f[-1]), "z0": z0, "order": ORDER}

    # ---- 1. free vector fitting -----------------------------------------
    m = VectorFitter(VFConfig(weighting="relative", n_iter_initial=8,
                              n_iter_final=2, seed_probe=True)).fit(
        f, Zs.reshape(-1, 1, 1), pole_frequency_grid(f, ORDER))
    Zm = model_z(m, f)
    rel = np.abs(Zm - Zs) / np.abs(Zs)
    res.update({
        "vf_n_real": int(sum(1 for p in m.poles if abs(p.imag) < 1e-6 * abs(p))),
        "vf_n_pairs": int(sum(1 for p in m.poles if p.imag > 1e-6 * abs(p))),
        "vf_global_rel_rms": float(np.linalg.norm(Zm - Zs) / np.linalg.norm(Zs)),
        "vf_median_rel": float(np.median(rel)),
        "vf_max_rel": float(np.max(rel)),
        "vf_db_rms_S11": db_rms(L.s_from_zseries(Zm, z0), S)[0],
    })
    # the metric trap: a global RMS is dominated by the biggest |Z| values
    lo = f < 1e6
    res["share_of_energy_below_1MHz"] = float(
        np.sum(np.abs(Zs[lo]) ** 2) / np.sum(np.abs(Zs) ** 2))
    print(f"  1. free VF order {m.n_poles}: global {res['vf_global_rel_rms']:.2e}, "
          f"median {res['vf_median_rel']:.2e}, max {res['vf_max_rel']:.2e}")
    print(f"     {100*res['share_of_energy_below_1MHz']:.1f}% of ||Z||^2 sits below 1 MHz")

    # ---- 2. physically realisable synthesis ------------------------------
    syn = L.rlc_synthesis(f, Zs, m.poles, positive=True)
    branches = syn["branches"]
    Zp = syn["Zfit"]
    relp = np.abs(Zp - Zs) / np.abs(Zs)
    nkind = {}
    for b in branches:
        nkind[b["kind"]] = nkind.get(b["kind"], 0) + 1
    res["branches"] = nkind
    res["n_elements"] = int(sum({"Cser": 1, "RC": 2, "RLC": 3, "Rser": 1, "Lser": 1}[b["kind"]]
                                for b in branches))
    res["syn_median_rel"] = float(np.median(relp))
    res["syn_max_rel"] = float(np.max(relp))
    print(f"  2. RLC synthesis: {nkind}  ({res['n_elements']} elements)  "
          f"median {res['syn_median_rel']:.2e} max {res['syn_max_rel']:.2e}")

    # the element values themselves, for a slide table
    table = []
    for b in branches:
        row = {"kind": b["kind"]}
        for k in ("R", "L", "C"):
            if k in b:
                row[k] = float(b[k])
        table.append(row)
    res["element_table"] = table

    net = L.netlist_from_branches(branches, subckt="fit_model",
                                  title=f"synthesised RLC model of {PART} (order {ORDER})")
    (NET / "fit_model.sp").write_text(net, encoding="ascii")
    print(f"     netlist -> {NET/'fit_model.sp'}")

    # ---- 3. simulate both circuits in ngspice ----------------------------
    S_our, _ = L.y_parameters(net + "\nX1 p1 p2 fit_model\n", f, OUT / "ng", tag="ourfit")
    mod = (DATA / f"{PART}.mod").read_text()
    body = re.sub(r"^\*.*$", "", mod, flags=re.M)
    S_vendor, _ = L.y_parameters(body + f"\nX1 p1 p2 {PART}_DC0V_25degC\n",
                                 f, OUT / "ng", tag="vendor")
    S_phys = L.s_from_zseries(Zp, z0)

    print("  3. ngspice comparisons (S11 linear / S21 dB):")
    for tag, model, ref in (("our model vs analytic RLC", S_our, S_phys),
                            ("our model vs s2p", S_our, S),
                            ("vendor model vs s2p", S_vendor, S)):
        a11 = float(np.max(np.abs(model[:, 0, 0] - ref[:, 0, 0])))
        a21 = db_rms(model, ref, (0, 1))
        print(f"     {tag:26s} max|dS11| {a11:.3e} (lin), "
              f"|dS21| {a21[0]:.4f} dB rms / {a21[1]:.4f} dB max")

    res["ng_our_vs_phys"] = {"max_abs_dS11": float(np.max(np.abs(S_our[:, 0, 0] - S_phys[:, 0, 0])))}
    res["our_vs_data"] = {"S11_max_abs": float(np.max(np.abs(S_our[:, 0, 0] - S[:, 0, 0]))),
                          "S11_max_rel": float(np.max(np.abs(S_our[:, 0, 0] - S[:, 0, 0])
                                                      / np.maximum(np.abs(S[:, 0, 0]), 1e-12))),
                          "S21_db_rms": db_rms(S_our, S, (0, 1))[0],
                          "S21_db_max": db_rms(S_our, S, (0, 1))[1],
                          "S11_db_rms": db_rms(S_our, S, (0, 0))[0]}
    res["vendor_vs_data"] = {"S11_max_abs": float(np.max(np.abs(S_vendor[:, 0, 0] - S[:, 0, 0]))),
                             "S21_db_rms": db_rms(S_vendor, S, (0, 1))[0],
                             "S21_db_max": db_rms(S_vendor, S, (0, 1))[1],
                             "S11_db_rms": db_rms(S_vendor, S, (0, 0))[0]}
    print(f"     our    : |dS21| rms {res['our_vs_data']['S21_db_rms']:.4f} dB, "
          f"max {res['our_vs_data']['S21_db_max']:.4f} dB, "
          f"|dS11| max {res['our_vs_data']['S11_max_abs']:.2e}")
    print(f"     vendor : |dS21| rms {res['vendor_vs_data']['S21_db_rms']:.4f} dB, "
          f"max {res['vendor_vs_data']['S21_db_max']:.4f} dB, "
          f"|dS11| max {res['vendor_vs_data']['S11_max_abs']:.2e}")

    # ---- 4. self resonance ------------------------------------------------
    def srf(Zz):
        """Series resonance = where the reactance changes sign (Im Z: - to +).

        Do NOT take argmin(|Z|): the bottom of a low-ESR resonance is flat within
        the frequency grid, so argmin jumps between neighbouring points and the
        number looks wrong even when the models agree to 0.001 dB.
        """
        im = np.imag(Zz)
        idx = np.where(np.diff(np.sign(im)) > 0)[0]
        if len(idx) == 0:
            return float(f[int(np.argmin(np.abs(Zz)))])
        i = idx[0]
        # linear interpolation of the zero crossing in log-frequency
        w = im[i] / (im[i] - im[i + 1])
        return float(np.exp(np.log(f[i]) + w * (np.log(f[i + 1]) - np.log(f[i]))))
    res["srf_data_hz"] = srf(Zs)
    res["srf_our_hz"] = srf(Zp)
    print(f"  4. series resonance: data {res['srf_data_hz']/1e6:.3f} MHz, "
          f"ours {res['srf_our_hz']/1e6:.3f} MHz")

    # ---- 5. error vs order ------------------------------------------------
    curve = []
    for order in (6, 8, 10, 12, 16, 20, 24, 28, 32):
        mm = VectorFitter(VFConfig(weighting="relative", n_iter_initial=6,
                                   n_iter_final=2, seed_probe=True)).fit(
            f, Zs.reshape(-1, 1, 1), pole_frequency_grid(f, order))
        zz = model_z(mm, f)
        r = np.abs(zz - Zs) / np.abs(Zs)
        sy = L.rlc_synthesis(f, Zs, mm.poles)
        rp = np.abs(sy["Zfit"] - Zs) / np.abs(Zs)
        curve.append({"order": int(mm.n_poles),
                      "vf_global": float(np.linalg.norm(zz - Zs) / np.linalg.norm(Zs)),
                      "vf_median": float(np.median(r)),
                      "rlc_median": float(np.median(rp)),
                      "rlc_max": float(np.max(rp)),
                      "n_branches": len(sy["branches"])})
        print(f"     order {mm.n_poles:3d}: VF median {np.median(r):.2e}  "
              f"RLC median {np.median(rp):.2e}  branches {len(sy['branches'])}")
    res["order_curve"] = curve

    (OUT / "part1_results.json").write_text(json.dumps(res, indent=2, default=float))
    np.savez(OUT / "part1_arrays.npz", f=f, S=S, S_our=S_our, S_vendor=S_vendor,
             Zs=Zs, Zm=Zm, Zp=Zp, poles=np.asarray(m.poles))
    print(f"\nwrote {OUT/'part1_results.json'}")


if __name__ == "__main__":
    main()
