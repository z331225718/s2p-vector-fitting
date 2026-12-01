"""
vfit.py -- A small, correct Vector Fitting implementation for teaching.

Two-stage structure, deliberately:

  STAGE 1 (pole hunting, complex arithmetic)
      Fit  F(s) ~ sum c_k/(s-a_k) + d + s*h   by iterating
          sum c_k*phi_k(s) + d + s*h  =  (sum ct_k*phi_k(s) + 1) * F(s)
      with phi_k = 1/(s-a_k), everything complex.  The new poles are the ZEROS
      of sigma(s) = sum ct_k*phi_k(s) + 1, i.e. the eigenvalues of
      (diag(a) - ones * ct^T).  Nothing else.  This is the whole of VF.

  STAGE 2 (make it realisable)
      Freeze the poles, then re-solve the numerator with a REAL basis so that
      complex poles carry conjugate-symmetric residues.  Only then can the model
      be built from R, L, C.  (A model with complex residues still reproduces
      the data perfectly -- it just cannot be manufactured.)

Why the equation in stage 1 is linear: multiplying by sigma(s) replaces the
nonlinear "poles are unknown" problem by a linear problem in ALL coefficients.
The poles drop out of the equation; they come back as the zeros of sigma.

Reference: B. Gustavsen, A. Semlyen, "Rational approximation of frequency domain
responses by vector fitting", IEEE Trans. Power Delivery 14(3), 1052-1061, 1999.
"""

from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# real-basis helpers (stage 2 and model evaluation)
# ---------------------------------------------------------------------------
def pole_groups(poles: np.ndarray) -> list[np.ndarray]:
    """Split a conjugate-symmetric pole array into coefficient groups."""
    poles = np.asarray(poles, dtype=complex)
    groups: list[np.ndarray] = []
    used = np.zeros(len(poles), dtype=bool)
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


def basis(s: np.ndarray, groups: list[np.ndarray]) -> np.ndarray:
    """Real-coefficient basis: 1 column per real pole, 2 per conjugate pair.

    Pair:  B_e = 1/(s-p) + 1/(s-p*)      (complex)
           B_o = j*(1/(s-p) - 1/(s-p*))  (real)
    and  c_e*B_e + c_o*B_o = (c_e+j c_o)/(s-p) + (c_e-j c_o)/(s-p*)
    -- i.e. real coefficients in, conjugate-symmetric residues out.
    """
    B = np.zeros((len(s), 2 * len(groups)), dtype=complex)
    for k, g in enumerate(groups):
        if len(g) == 1:
            B[:, 2 * k] = 1.0 / (s - g[0])
        else:
            p = g[0]
            t1 = 1.0 / (s - p)
            t2 = 1.0 / (s - np.conj(p))
            B[:, 2 * k] = t1 + t2
            B[:, 2 * k + 1] = 1j * (t1 - t2)
    return B


# ---------------------------------------------------------------------------
# the fitter
# ---------------------------------------------------------------------------
class VectorFitting:
    """Minimal Vector Fitting with a complete record of the iterations.

    Attributes after fit()
    ----------------------
    poles_s        : final poles in rad/s
    terms          : [(pole, residue)] with conjugate-symmetric residues
    d, h           : constant and s-proportional terms
    pole_history   : list of pole arrays (rad/s), one per relocation pass
    err_history    : relative RMS error after each pass
    move_history   : max relative pole movement in each pass
    """

    def __init__(self, n_poles: int = 12, n_iter: int = 10,
                 verbose: bool = False, rel_tol: float = 1e-9):
        self.n_poles = int(n_poles) + (int(n_poles) % 2)
        self.n_iter = n_iter
        self.verbose = verbose
        self.rel_tol = rel_tol
        self.pole_history: list[np.ndarray] = []
        self.err_history: list[float] = []
        self.move_history: list[float] = []

    # -- seeding ------------------------------------------------------------
    def init_poles(self, f) -> np.ndarray:
        """Conjugate pairs, imaginary parts log-spaced across the band."""
        f = np.asarray(f, float)
        f = f[f > 0]
        n_pairs = self.n_poles // 2
        w = 2 * np.pi * np.logspace(np.log10(f.min()), np.log10(f.max()), 2 * n_pairs)
        w = w.reshape(n_pairs, 2).mean(axis=1) if len(w) >= 2 * n_pairs else w[:n_pairs]
        out = []
        for b in w[:n_pairs]:
            out += [complex(-b / 100.0, b), complex(-b / 100.0, -b)]
        return np.array(out)

    # -- one pole-relocation pass (complex arithmetic) ----------------------
    def _pass(self, s, y, poles):
        phi = 1.0 / (s[:, None] - poles[None, :])          # (N, K)
        n, K = phi.shape
        # unknowns: [c (K), d, h, ct (K)]  complex -> 2K+2
        A = np.hstack([phi, np.ones((n, 1)), s[:, None], -y[:, None] * phi])
        rhs = y.copy()
        # column equilibration: 1/(s-a) spans many decades near a resonance
        col = np.linalg.norm(A, axis=0)
        col[col == 0] = 1.0
        x, *_ = np.linalg.lstsq(A / col, rhs, rcond=None)
        x = x / col
        ct = x[-K:]

        new = np.linalg.eigvals(np.diag(poles) - np.ones((K, 1)) @ ct[None, :])
        new = new[np.real(new) < 0]
        return self._force_conjugate(new, poles)

    @staticmethod
    def _force_conjugate(cands, previous):
        """Turn an arbitrary stable eigenvalue set into an exactly realisable one.

        Three traps here, each of which silently ruins the model:

        1. A conjugate pair must be represented by ONE pole plus its mirror; the
           eigen-solver returns both members, so mirror the ones we keep.
        2. A REAL pole must be allowed to stay real.  A series RC branch has a
           real pole; forcing every group to be a pair means the model can never
           represent it and the fit stalls at a large error even though the rest
           of the poles are exact.
        3. Candidates must be selected by PROXIMITY TO THE PREVIOUS POLES, not by
           modulus.  VF is a local iteration: poles move a little per pass.  Pick
           by "smallest |p|" instead and a low-frequency candidate that appeared
           by chance displaces a legitimate high-frequency pole, and the error
           jumps back up after having converged.
        """
        n = len(previous)
        if len(cands) == 0:
            return previous.copy()

        # score every candidate by its distance to the closest previous pole
        d = np.min(np.abs(cands[:, None] - previous[None, :]), axis=1)
        taken = np.zeros(len(cands), bool)
        out: list[complex] = []

        for idx in np.argsort(d):
            if len(out) >= n:
                break
            if taken[idx]:
                continue
            p = cands[idx]
            # never accept a pole that nearly coincides with one already kept:
            # two almost-equal poles make the residue solve rank-deficient.
            if any(abs(p - q) / max(abs(p), 1e-30) < 1e-3 for q in out):
                continue
            if abs(p.imag) <= 1e-9 * max(abs(p), 1e-30):
                if len(out) <= n - 1:
                    out.append(complex(p.real, 0.0))
                    taken[idx] = True
            else:
                if len(out) <= n - 2:
                    q = np.conj(p)
                    dm = np.abs(cands - q)
                    dm[taken] = np.inf
                    j = int(np.argmin(dm))
                    if dm[j] < 1e-6 * abs(p):      # partner present
                        out += [p, cands[j]]
                        taken[j] = True
                    else:                          # mirror it ourselves
                        out += [p, q]
                    taken[idx] = True

        for p in previous:                          # pad if the set came up short
            if len(out) >= n:
                break
            if all(abs(p - q) / max(abs(p), 1e-30) > 1e-3 for q in out):
                if abs(p.imag) < 1e-9:
                    out.append(complex(p.real, 0.0))
                elif p.imag > 0 and len(out) <= n - 2:
                    out += [p, np.conj(p)]

        while len(out) < n:
            out.append(complex(-1.0, 0.0))
        # stable ordering: real poles first, then pairs by resonance frequency
        reals = [p for p in out if abs(p.imag) < 1e-30]
        pairs = [p for p in out if p.imag > 1e-30]
        pairs.sort(key=lambda z: z.imag)
        res = reals + pairs + [np.conj(p) for p in pairs]
        return np.array(res[:n]) if len(res) >= n else np.array(out[:n])

    # -- stage 2: real coefficients at fixed poles --------------------------
    def _real_residues(self, s, y, poles):
        groups = pole_groups(poles)
        B = basis(s, groups)
        n, ncol = B.shape
        A = np.zeros((2 * n, ncol + 2))
        A[:n, :ncol] = B.real
        A[:n, ncol] = 1.0
        A[n:, :ncol] = B.imag
        A[n:, ncol + 1] = s.imag
        rhs = np.concatenate([y.real, y.imag])
        x, *_ = np.linalg.lstsq(A, rhs, rcond=None)
        return x, groups

    def _eval_real(self, s, x, groups):
        B = basis(s, groups)
        ncol = B.shape[1]
        return B @ x[:ncol] + x[ncol] + s * x[ncol + 1]

    # -- driver -------------------------------------------------------------
    def fit(self, f, y):
        f = np.asarray(f, float)
        y = np.asarray(y, complex)
        w0 = 2 * np.pi * np.sqrt(max(f.min(), 1e-9) * f.max())
        self._w0 = w0
        s = 2j * np.pi * f / w0                       # scaled frequency
        poles = self.init_poles(f) / w0

        self.pole_history = [poles * w0]
        self.err_history, self.move_history = [], []

        for it in range(self.n_iter):
            new = self._pass(s, y, poles)
            x, groups = self._real_residues(s, y, new)
            err = np.linalg.norm(self._eval_real(s, x, groups) - y) / np.linalg.norm(y)
            # order-independent convergence metric: how far did the pole SET move
            move = float(np.max(np.min(np.abs(new[:, None] - poles[None, :])
                                       / np.abs(poles)[None, :], axis=1)))
            self.err_history.append(float(err))
            self.move_history.append(float(move))
            if self.verbose:
                print(f"  pass {it + 1:2d}  rel-rms={err:.3e}  max pole move={move:.2e}")
            poles = new
            self.pole_history.append(poles * w0)
            if move < self.rel_tol:
                break

        self.poles = poles
        self.coeffs, self.groups = self._real_residues(s, y, poles)
        self.poles_s = poles * w0
        self.d = self.coeffs[-2]
        self.h = self.coeffs[-1] / w0
        return self

    def model(self, f):
        s = 2j * np.pi * np.asarray(f, float) / self._w0
        return self._eval_real(s, self.coeffs, self.groups)

    # -- (pole, residue) list in the physical s-domain ----------------------
    def rational_terms(self):
        w0 = self._w0
        terms = []
        for k, g in enumerate(self.groups):
            ce, co = self.coeffs[2 * k], self.coeffs[2 * k + 1]
            if len(g) == 1:
                terms.append((complex(g[0] * w0), ce * w0))
            else:
                terms.append((complex(g[0] * w0), complex(ce, co) * w0))
        return terms, self.d, self.h
