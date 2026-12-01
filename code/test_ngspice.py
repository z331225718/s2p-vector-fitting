"""Correctness gate for the ngspice path: known network -> known S."""
import sys
import numpy as np

sys.path.insert(0, r"C:\Users\z3312\code\workspace\sparam-vf-training\code")
import sparam_lib as L  # noqa: E402

WD = r"C:\Users\z3312\code\workspace\sparam-vf-training\out\ngspice_test"


def test_series_rlc():
    # series R + L + C between the two ports, values picked to resonate at 100 MHz
    R, Lv, Cv = 1.0, 1.0e-8, 2.533e-10
    f = np.logspace(6, 9, 41)          # vendor files are log-spaced; match that
    body = f"""
.subckt dut p1 p2
R1 p1 11 {R}
L1 11 12 {Lv}
C1 12 p2 {Cv}
.ends dut
X1 p1 p2 dut
"""
    S, Y = L.y_parameters(body, f, WD, tag="rlc")
    Zs = R + 1j * 2 * np.pi * f * Lv + 1 / (1j * 2 * np.pi * f * Cv)
    Sref = L.s_from_zseries(Zs)
    err = np.max(np.abs(S - Sref))
    print(f"  max |S_ngspice - S_analytic| = {err:.3e}")
    # and the series-impedance ratio formula must invert exactly
    Zs_back = L.series_impedance(S, 50.0)
    print(f"  max |Zs_back - Zs| / |Zs| = {np.max(np.abs(Zs_back - Zs) / np.abs(Zs)):.3e}")
    assert err < 1e-6, err
    assert np.max(np.abs(Zs_back - Zs) / np.abs(Zs)) < 1e-6
    print("  PASS  series RLC")


def test_official_murata_model():
    """The Murata .mod file as shipped -> does it reproduce its own s2p?"""
    import re
    mod = open(r"C:\Users\z3312\code\workspace\sparam-vf-training\data\GRM155R71C104KA88.mod").read()
    body = re.sub(r"^\*.*$", "", mod, flags=re.M)          # strip comments
    body = re.sub(r"^\s*$", "", body, flags=re.M)
    f, S, z0 = L.load_s2p(r"C:\Users\z3312\code\workspace\sparam-vf-training\data\GRM155R71C104KA88.s2p")
    keep = f <= 6e9
    f, S = f[keep], S[keep]
    Ssim, _ = L.y_parameters(body + "\nX1 p1 p2 GRM155R71C104KA88_DC0V_25degC\n", f, WD, tag="murata")
    d = L.db(Ssim[:, 0, 0]) - L.db(S[:, 0, 0])
    print(f"  official .mod vs its own s2p: max |dS11| = {np.max(np.abs(d)):.2f} dB, "
          f"rms = {np.sqrt(np.mean(d**2)):.2f} dB")
    return f, S, Ssim


if __name__ == "__main__":
    print("[1] ngspice S-parameter extraction vs analytic")
    test_series_rlc()
    print("[2] Murata official SPICE model vs its own s2p")
    test_official_murata_model()
    print("\nDONE")

