"""
sparam_lib.py -- shared machinery for the S-parameter -> equivalent-circuit deck.

Everything here is used by the slide figures, so the numbers on the slides are
produced by this file and nothing is hand-typed.

Key modelling decision
----------------------
The Murata MLCC data is a 2-port with Z11 == Z12 == Z21 == Z22 to machine
precision: it is a pure SERIES two-terminal element.  That matters because

  * the S -> Z conversion is singular for such a network (the Z matrix is rank 1),
    so we extract the series impedance from the ratio Zs = 2*Z0*S11/S21 instead;
  * the equivalent circuit is a chain of series branches, which is exactly the
    topology Murata's own .mod file uses -- so the comparison is apples to apples.
"""

from __future__ import annotations

import numpy as np
import skrf as rf

try:                                   # same directory; used only for grouping
    from vfit import pole_groups
except ImportError:                    # pragma: no cover - fallback for odd cwd
    def pole_groups(poles):
        poles = np.asarray(poles, complex)
        groups, used = [], np.zeros(len(poles), bool)
        for i, p in enumerate(poles):
            if used[i]:
                continue
            used[i] = True
            if abs(p.imag) < 1e-10:
                groups.append(np.array([p]))
            else:
                d = np.abs(poles - np.conj(p))
                d[used] = np.inf
                j = int(np.argmin(d))
                used[j] = True
                groups.append(np.array([p, poles[j]]))
        return groups


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------
def load_s2p(path):
    """Return (f [Hz], S (N,2,2), z0) from a Touchstone file."""
    net = rf.Network(str(path))
    return net.f, net.s, float(np.real(np.ravel(net.z0)[0]))


def series_impedance(S, z0=50.0):
    """Impedance of a series two-terminal element, from S11/S21.

    For an ideal series Zs between two Z0 ports:
        S11 = S22 = Zs/(2 Z0 + Zs),   S21 = S12 = 2 Z0/(2 Z0 + Zs)
    hence S11 + S21 = 1 and
        Zs = 2 Z0 * S11 / S21 .
    Using the ratio (instead of inverting I-S) keeps full double precision even
    when Zs is 1e4 ohm or 1e-2 ohm.
    """
    S11, S21 = S[:, 0, 0], S[:, 0, 1]
    return 2.0 * z0 * S11 / S21


def series_admittance(S, z0=50.0):
    return 1.0 / series_impedance(S, z0)


# ---------------------------------------------------------------------------
# pole -> RLC branch synthesis
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# constrained ("physically realisable") synthesis
# ---------------------------------------------------------------------------
def rlc_synthesis(f, Z, poles, *, allow_series_c=True, positive=True):
    """Fit a SERIES-CHAIN RLC network to Z(f) using a pole set from VF.

    Model class (each column is one physical branch of the chain):

        1/s                  series capacitor          1/(sC)
        1/(s+alpha)          parallel R||C              R = r/alpha, C = 1/r
        2s/(s^2+2a s+w0^2)   parallel R||L||C           C = 1/(2r), R = r/a, L = 2r/w0^2
        1                    series resistor
        s                    series inductor

    Why this is not the same as the textbook "poles -> RLC" recipe: a free
    pole-residue fit is free to put ANY residue on a pole, but a parallel RLC
    branch can only produce a numerator proportional to s (the "Foster
    condition" a*alpha == b*beta).  Restricting each branch to its single
    physical degree of freedom is what makes the result manufacturable -- and it
    is also what makes a NEGATIVE least-squares solution appear when the pole set
    is not the physical one, hence the optional non-negativity constraint.

    Returns a dict with the branch list and the achieved fit.
    """
    f = np.asarray(f, float)
    Z = np.asarray(Z, complex)
    s = 2j * np.pi * f
    cols, kinds = [], []

    if allow_series_c:
        cols.append(1.0 / s)
        kinds.append({"kind": "Cser"})

    for p in pole_groups(np.asarray(poles, complex)):
        if len(p) == 2 and p[0].imag < 0:
            p = np.array([p[1], p[0]])
        pole = p[0]
        if len(p) == 1 or abs(pole.imag) < 1e-9 * abs(pole):
            a = -pole.real
            if a <= 0:
                continue
            cols.append(1.0 / (s + a))
            kinds.append({"kind": "RC", "alpha": a})
        else:
            a, b = -pole.real, pole.imag
            w0sq = a * a + b * b
            cols.append(2.0 * s / (s * s + 2 * a * s + w0sq))
            kinds.append({"kind": "RLC", "alpha": a, "w0sq": w0sq})

    cols.append(np.ones_like(s))
    kinds.append({"kind": "Rser"})
    cols.append(s)
    kinds.append({"kind": "Lser"})

    A = np.array(cols).T
    Ar = np.vstack([A.real, A.imag])
    yr = np.concatenate([Z.real, Z.imag])
    # column equilibration is ESSENTIAL here: the branches span 1e-12 .. 1e6
    cn = np.linalg.norm(Ar, axis=0)
    cn[cn == 0] = 1.0
    if positive:
        from scipy.optimize import nnls
        x, _ = nnls(Ar / cn, yr, maxiter=50000)
        x = x / cn
    else:
        x, *_ = np.linalg.lstsq(Ar / cn, yr, rcond=None)
        x = x / cn

    branches = []
    for k, xk in zip(kinds, x):
        if xk <= 0:
            continue
        if k["kind"] == "Cser":
            branches.append({"kind": "Cser", "C": 1.0 / xk})
        elif k["kind"] == "RC":
            branches.append({"kind": "RC", "R": xk / k["alpha"], "C": 1.0 / xk})
        elif k["kind"] == "RLC":
            C = 1.0 / (2 * xk)
            branches.append({"kind": "RLC", "C": C,
                             "R": xk / k["alpha"],
                             "L": 2 * xk / k["w0sq"]})
        elif k["kind"] == "Rser":
            branches.append({"kind": "Rser", "R": xk})
        elif k["kind"] == "Lser":
            branches.append({"kind": "Lser", "L": xk})

    Zfit = A @ x
    return {"branches": branches, "coeffs": x, "kinds": kinds, "Zfit": Zfit}


def netlist_from_branches(branches, subckt="fit_model", n1="p1", n2="p2", title=""):
    """Emit a SPICE subcircuit for a series chain of RLC branches."""
    lines = [f"* {title}" if title else "* synthesised series RLC chain"]
    lines.append(f".subckt {subckt} {n1} {n2}")
    # the chain must START at n1; internal nodes get their own names so they can
    # never collide with the port names
    node = n1
    for i, br in enumerate(branches, start=1):
        nxt = f"x{i}"
        k = br["kind"]
        if k == "Cser":
            lines.append(f"C{i} {node} {nxt} {br['C']:.6e}")
        elif k == "RC":
            lines.append(f"R{i} {node} {nxt} {br['R']:.6e}")
            lines.append(f"C{i} {node} {nxt} {br['C']:.6e}")
        elif k == "RLC":
            lines.append(f"R{i} {node} {nxt} {br['R']:.6e}")
            lines.append(f"L{i} {node} {nxt} {br['L']:.6e}")
            lines.append(f"C{i} {node} {nxt} {br['C']:.6e}")
        elif k == "Rser":
            lines.append(f"R{i} {node} {nxt} {br['R']:.6e}")
        elif k == "Lser":
            lines.append(f"L{i} {node} {nxt} {br['L']:.6e}")
        else:
            continue
        node = nxt
    # close the chain: the last node must reach port 2 through a 0 V source, NOT
    # through a resistor -- the chain is a SERIES connection, so any resistor here
    # would simply be in series with the whole DUT and open the circuit.
    lines.append(f"Vclose {node} {n2} dc 0")
    lines.append(f".ends {subckt}")
    return "\n".join(lines)


def branches_to_netlist(branches, subckt="fit_model", n1="p1", n2="p2"):
    """Backwards-compatible alias."""
    return netlist_from_branches(branches, subckt, n1, n2)


# ---------------------------------------------------------------------------
# ngspice: extract the 2x2 Y matrix, then S
# ---------------------------------------------------------------------------
NGSPICE = r"C:\Users\z3312\tools\agent-spice-solvers\bin\ngspice.exe"


def _run_ngspice(netlist: str, workdir, tag="run"):
    import subprocess
    import pathlib
    workdir = pathlib.Path(workdir).resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    cir = workdir / f"{tag}.cir"
    cir.write_text(netlist, encoding="ascii", errors="replace")
    proc = subprocess.run([NGSPICE, "-b", str(cir)], capture_output=True,
                          text=True, timeout=600, cwd=str(workdir))
    return proc


def y_parameters(netlist_body: str, f, workdir, tag="run", z0=50.0, dec=200):
    """Drive the 2-port with 1 V sources, short the other port, read currents.

    Y11 = i1/v1 with v2 = 0 ; Y21 = i2/v1 with v2 = 0 ; etc.
    Returns S computed as S = (I - z0*Y)(I + z0*Y)^-1.

    ngspice can only sweep linearly or logarithmically, but vendor S-parameter
    files are usually log-spaced with a non-integer number of points per decade
    (this Murata file: 401 points over 7.78 decades = 51.4 pts/dec). So we sweep
    densely (200 pts/decade) and interpolate onto the data grid. Interpolating a
    smoother-and-denser curve is accurate; forcing the sweeps to coincide is not
    possible.
    """
    import pathlib
    f = np.asarray(f, float)
    n = len(f)
    Y = np.zeros((n, 2, 2), dtype=complex)
    f_lo, f_hi = f[f > 0][0], f[-1]

    for col in (0, 1):
        v = [0.0, 0.0]
        v[col] = 1.0
        body = f"""
* Y-parameter extraction, driven port {col+1}
{netlist_body}
V1 p1 0 dc 0 ac {v[0]}
V2 p2 0 dc 0 ac {v[1]}
.control
set noaskquit
ac dec {dec} {f_lo:.6e} {f_hi:.6e}
set wr_singlescale
set wr_vecnames
wrdata {tag}_y{col}.txt i(V1) i(V2)
quit
.endc
.end
"""
        proc = _run_ngspice(body, workdir, tag=f"{tag}_y{col}")
        path = pathlib.Path(workdir).resolve() / f"{tag}_y{col}.txt"
        if not path.exists():
            raise RuntimeError(f"ngspice produced no output\n{proc.stdout[-3000:]}\n{proc.stderr[-3000:]}")
        dat = np.loadtxt(path, skiprows=1)
        # wrdata writes one header row, then  freq  Re(i1) Im(i1)  Re(i2) Im(i2)
        # SPICE signs i(V) as current flowing OUT of the source's + node, i.e.
        # the negative of the current entering the network -- hence the minus.
        fs = dat[:, 0]
        i1 = -(dat[:, 1] + 1j * dat[:, 2])
        i2 = -(dat[:, 3] + 1j * dat[:, 4])
        # resample onto the caller's grid (log-frequency interpolation)
        lf, lfs = np.log(f), np.log(fs)
        i1 = np.interp(lf, lfs, i1.real) + 1j * np.interp(lf, lfs, i1.imag)
        i2 = np.interp(lf, lfs, i2.real) + 1j * np.interp(lf, lfs, i2.imag)
        Y[:, 0, col] = i1
        Y[:, 1, col] = i2

    I = np.eye(2)
    S = np.array([np.linalg.solve(I + z0 * Y[k], I - z0 * Y[k]) for k in range(n)])
    return S, Y


def s_from_zseries(Zs, z0=50.0):
    """S-parameters of a series two-terminal impedance between two z0 ports."""
    S11 = Zs / (2 * z0 + Zs)
    S21 = 2 * z0 / (2 * z0 + Zs)
    n = len(Zs)
    S = np.zeros((n, 2, 2), dtype=complex)
    S[:, 0, 0] = S11
    S[:, 1, 1] = S11
    S[:, 0, 1] = S21
    S[:, 1, 0] = S21
    return S


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-30))
