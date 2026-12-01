"""
build_part2.py -- Part 2 of the deck: what changes when the S-parameter file is big.

Case study: a real 4-port channel, 2002 points, DC-40 GHz (16 responses).
  * adaptive order search (Adding & Skimming) vs fixed order
  * passivity: sigma_max before / after enforcement
  * the delay wall: why a pole-residue fit stops improving on a long channel

Writes out/part2_results.json and out/part2_arrays.npz
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r"C:\Users\z3312\code\idem_research")

import sparam_lib as L  # noqa: E402
from idem_replica.core.adaptive import AdaptiveFitter, AdaptiveConfig  # noqa: E402
from idem_replica.core.passivity import (  # noqa: E402
    enforce_passivity, passivity_violation, singular_values,
)
from idem_replica.core.vector_fitting import (  # noqa: E402
    VectorFitter, VFConfig, pole_frequency_grid,
)

DER = pathlib.Path(r"C:\Users\z3312\code\idem_research")
SRC = DER / "idem_refs" / "idem_4port_adaptive_model.s4p"
OUT = PROJ / "out"
OUT.mkdir(exist_ok=True)


def sigma_max(S):
    """Largest singular value of S(jw) for every frequency."""
    return np.array([np.linalg.svd(S[k], compute_uv=False)[0] for k in range(len(S))])


def main():
    f, S, z0 = L.load_s2p(SRC)
    P = S.shape[1]
    print(f"data: {SRC.name}  {P} ports  {len(f)} pts  {f[0]:.3e}..{f[-1]/1e9:.1f} GHz")

    res = {"file": SRC.name, "ports": int(P), "points": int(len(f)),
           "f_start_hz": float(f[0]), "f_stop_hz": float(f[-1]),
           "n_responses": int(P * P), "z0": z0}

    smax_data = sigma_max(S)
    res["data_sigma_max"] = float(smax_data.max())
    res["data_is_passive"] = bool(smax_data.max() <= 1.0 + 1e-9)
    print(f"  data sigma_max = {smax_data.max():.6f}  passive={res['data_is_passive']}")

    # ---- 1. adaptive order search ---------------------------------------
    cfg = AdaptiveConfig(target_tol=1e-3, min_order=4, max_order=120,
                         order_step=2, vf_config=VFConfig(weighting="relative"))
    af = AdaptiveFitter(cfg)
    t0 = time.time()
    m_adapt = af.fit(f, S)
    dt = time.time() - t0
    hist = list(af.history)
    res["adaptive"] = {"order": int(m_adapt.n_poles), "seconds": float(dt),
                       "rel_rms": float(m_adapt.rms_error(f, S)),
                       "n_passes": len(hist)}
    print(f"  adaptive: order {m_adapt.n_poles}, rel rms {res['adaptive']['rel_rms']:.3e}, "
          f"{dt:.1f} s, {len(hist)} passes")

    # the pass history, for a slide curve
    res["adaptive_history"] = [
        {"pass": i, "order": int(h.get("order", 0)),
         "err": float(h.get("err", h.get("error", np.nan)))}
        for i, h in enumerate(hist) if isinstance(h, dict)
    ]

    # ---- 2. fixed order sweep -------------------------------------------
    fixed = []
    for order in (8, 12, 16, 20, 30, 40, 60, 80, 120):
        mm = VectorFitter(VFConfig(weighting="relative", n_iter_initial=6,
                                   n_iter_final=2, seed_probe=True)).fit(
            f, S, pole_frequency_grid(f, order))
        sm = sigma_max(np.array([mm.evaluate_s(2j * np.pi * ff) for ff in f]))
        fixed.append({"order": int(mm.n_poles),
                      "rel_rms": float(mm.rms_error(f, S)),
                      "sigma_max": float(sm.max())})
        print(f"    fixed order {mm.n_poles:3d}: rel rms {fixed[-1]['rel_rms']:.3e}  "
              f"sigma_max {sm.max():.4f}")
    res["fixed_order"] = fixed

    # ---- 3. passivity enforcement ---------------------------------------
    # pick the lowest-order model that still looks "accurate" but violates
    target = min((x for x in fixed if x["sigma_max"] > 1.0),
                 key=lambda x: x["order"], default=None)
    if target is None:
        target = fixed[0]
    order_for_pass = target["order"]
    m_low = VectorFitter(VFConfig(weighting="relative", n_iter_initial=6,
                                  n_iter_final=2, seed_probe=True)).fit(
        f, S, pole_frequency_grid(f, order_for_pass))
    grid = np.linspace(max(f[1], 1e3), f[-1], 4000)
    v_before = passivity_violation(m_low, grid)
    t0 = time.time()
    m_env = enforce_passivity(m_low, grid, margin=1e-3)
    dt_env = time.time() - t0
    v_after = passivity_violation(m_env, grid)
    dS = np.max(np.abs(np.array([m_env.evaluate_s(2j * np.pi * ff)
                                 for ff in grid])
                       - np.array([m_low.evaluate_s(2j * np.pi * ff) for ff in grid])))
    res["passivity"] = {
        "order": int(order_for_pass),
        "violation_before": float(v_before),
        "violation_after": float(v_after),
        "max_delta_S": float(dS),
        "ratio_delta_to_violation": float(dS / v_before) if v_before > 0 else 0.0,
        "seconds": float(dt_env),
        "rel_rms_before": float(m_low.rms_error(f, S)),
        "rel_rms_after": float(m_env.rms_error(f, S)),
    }
    print(f"  passivity: order {order_for_pass}, violation {v_before:.3e} -> {v_after:.3e}, "
          f"max|dS| {dS:.3e}, rms {res['passivity']['rel_rms_before']:.2e} -> "
          f"{res['passivity']['rel_rms_after']:.2e}")

    smax_before = sigma_max(np.array([m_low.evaluate_s(2j * np.pi * ff) for ff in f]))
    smax_after = sigma_max(np.array([m_env.evaluate_s(2j * np.pi * ff) for ff in f]))

    # ---- 4. the delay wall ----------------------------------------------
    # a long channel: pure delay + a little loss, so the phase winds many times
    fd = np.logspace(7, np.log10(4e10), 800)
    tau = 3.34e-9
    H = np.exp(-2j * np.pi * fd * tau) * np.exp(-fd / 2e10)
    Sd = np.zeros((len(fd), 1, 1), complex)
    Sd[:, 0, 0] = 0.02 * np.exp(-2j * np.pi * fd * tau)     # S11 small
    # build a 2-port: through with delay, weak reflection
    Sd = np.zeros((len(fd), 2, 2), complex)
    Sd[:, 0, 0] = Sd[:, 1, 1] = 0.02 * H / np.abs(H) * np.exp(-fd / 2e10)
    Sd[:, 0, 1] = Sd[:, 1, 0] = H
    delay_curve = []
    for order in (10, 20, 40, 80, 160):
        mm = VectorFitter(VFConfig(weighting="relative", n_iter_initial=6,
                                   n_iter_final=2, seed_probe=True)).fit(
            fd, Sd, pole_frequency_grid(fd, order))
        delay_curve.append({"order": int(mm.n_poles),
                            "rel_rms": float(mm.rms_error(fd, Sd))})
        print(f"    delay channel order {mm.n_poles:3d}: rel rms "
              f"{delay_curve[-1]['rel_rms']:.3e}")
    res["delay"] = {"tau_s": tau, "phase_cycles_dc_to_40ghz": float(tau * 4e10),
                    "curve": delay_curve}

    # ---- save ------------------------------------------------------------
    (OUT / "part2_results.json").write_text(json.dumps(res, indent=2, default=float))
    np.savez(OUT / "part2_arrays.npz", f=f, smax_data=smax_data,
             smax_before=smax_before, smax_after=smax_after,
             fd=fd, delay_curve_orders=np.array([c["order"] for c in delay_curve]),
             delay_curve_err=np.array([c["rel_rms"] for c in delay_curve]))
    print(f"\nwrote {OUT/'part2_results.json'}")


if __name__ == "__main__":
    main()
