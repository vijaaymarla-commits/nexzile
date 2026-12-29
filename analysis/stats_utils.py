"""Dependency-free statistical inference library (pure NumPy + stdlib math).

Implemented without scipy so all hypothesis tests, confidence intervals, bootstrap
ranges, and Difference-in-Differences regressions run reproducibly under Rule #6.
"""

from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np


# Standard normal critical values for common confidence levels.
_Z_TABLE = {
    0.90: 1.6448536269514722,
    0.95: 1.959963984540054,
    0.99: 2.5758293035489004,
}


def _normal_sf(abs_z: float) -> float:
    """Two-sided p-value from standard normal |z|."""
    return math.erfc(abs_z / math.sqrt(2.0))


def _gamma_inc_p(a: float, x: float) -> float:
    """Regularized lower incomplete gamma P(a, x) via series expansion (x < a + 1)."""
    if x <= 0.0:
        return 0.0
    gln = math.lgamma(a)
    ap = a
    summ = 1.0 / a
    delta = summ
    for _ in range(200):
        ap += 1.0
        delta *= x / ap
        summ += delta
        if abs(delta) < abs(summ) * 1e-13:
            break
    return summ * math.exp(-x + a * math.log(x) - gln)


def _gamma_inc_q(a: float, x: float) -> float:
    """Regularized upper incomplete gamma Q(a, x) via continued fraction (x >= a + 1)."""
    gln = math.lgamma(a)
    fpmin = 1e-300
    b = x + 1.0 - a
    c = 1.0 / fpmin
    d = 1.0 / b if abs(b) > fpmin else 1.0 / fpmin
    h = d
    for i in range(1, 201):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-13:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi2_sf(stat: float, df: int) -> float:
    """Exact upper-tail p-value P(Chi2_df >= stat)."""
    if df <= 0:
        raise ValueError("Degrees of freedom must be positive.")
    if stat <= 0.0:
        return 1.0
    a = df / 2.0
    x = stat / 2.0
    if x < a + 1.0:
        return max(0.0, min(1.0, 1.0 - _gamma_inc_p(a, x)))
    return max(0.0, min(1.0, _gamma_inc_q(a, x)))


def wilson_ci(successes: int, total: int, confidence: float = 0.95) -> Tuple[float, float]:
    """Wilson score confidence interval for a binomial proportion."""
    if total <= 0:
        return (float("nan"), float("nan"))
    z = _Z_TABLE.get(round(confidence, 2), 1.959963984540054)
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def two_proportion_z_test(
    succ_a: int,
    n_a: int,
    succ_b: int,
    n_b: int,
    confidence: float = 0.95,
) -> Dict[str, object]:
    """Two-sided pooled z-test comparing p_b - p_a with unpooled Wald CI."""
    if n_a <= 0 or n_b <= 0:
        raise ValueError("Sample sizes must be positive.")
    p_a = succ_a / n_a
    p_b = succ_b / n_b
    diff = p_b - p_a
    pooled = (succ_a + succ_b) / (n_a + n_b)
    se_pooled = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a + 1.0 / n_b))
    z = diff / se_pooled if se_pooled > 0 else 0.0
    p_val = _normal_sf(abs(z)) if se_pooled > 0 else 1.0

    z_crit = _Z_TABLE.get(round(confidence, 2), 1.959963984540054)
    se_unpooled = math.sqrt((p_a * (1.0 - p_a)) / n_a + (p_b * (1.0 - p_b)) / n_b)
    ci_low = diff - z_crit * se_unpooled
    ci_high = diff + z_crit * se_unpooled

    return {
        "n_a": int(n_a),
        "n_b": int(n_b),
        "rate_a": float(p_a),
        "rate_b": float(p_b),
        "diff_b_minus_a": float(diff),
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "z_stat": float(z),
        "p_value": float(p_val),
        "significant_05": bool(p_val < 0.05),
        "plain_english": (
            f"Group B ({p_b*100:.2f}%) vs Group A ({p_a*100:.2f}%): difference "
            f"{diff*100:+.2f} pp (95% CI [{ci_low*100:+.2f}, {ci_high*100:+.2f}] pp, "
            f"p={p_val:.4g}). "
            + (
                "Difference is unlikely to be pure chance, though business materiality "
                "and experiment validity must also be checked."
                if p_val < 0.05
                else "Observed difference could easily be due to random chance; evidence "
                     "does not support claiming a reliable shift."
            )
        ),
    }


def chi_square_srm(observed: Sequence[int], expected_ratios: Sequence[float]) -> Dict[str, object]:
    """Chi-square goodness-of-fit test for Sample Ratio Mismatch (SRM)."""
    obs = np.asarray(observed, dtype=float)
    ratios = np.asarray(expected_ratios, dtype=float)
    if obs.size < 2 or obs.size != ratios.size:
        raise ValueError("observed and expected_ratios must have matching length >= 2.")
    if np.any(ratios <= 0) or obs.sum() <= 0:
        raise ValueError("Expected ratios and total count must be positive.")
    expected = obs.sum() * (ratios / ratios.sum())
    chi2 = float(np.sum(((obs - expected) ** 2) / expected))
    df = int(obs.size - 1)
    p_val = chi2_sf(chi2, df)
    srm_flagged = bool(p_val < 0.001)
    return {
        "observed": [int(x) for x in obs.tolist()],
        "expected": [round(float(x), 2) for x in expected.tolist()],
        "chi2_stat": chi2,
        "df": df,
        "p_value": float(p_val),
        "srm_flagged_001": srm_flagged,
        "plain_english": (
            f"SRM check chi2={chi2:.2f} (df={df}, p={p_val:.4g}). "
            + (
                "WARNING: Severe Sample Ratio Mismatch detected (p < 0.001); treat "
                "experimental treatment effects as untrustworthy until assignment bug is resolved."
                if srm_flagged
                else "No strong evidence of Sample Ratio Mismatch at p < 0.001."
            )
        ),
    }


def chi_square_independence(contingency_table: Sequence[Sequence[float]]) -> Dict[str, object]:
    """Pearson chi-square test of independence on an r x c count table."""
    mat = np.asarray(contingency_table, dtype=float)
    if mat.ndim != 2 or mat.shape[0] < 2 or mat.shape[1] < 2:
        raise ValueError("Contingency table must be at least 2x2.")
    total = mat.sum()
    if total <= 0:
        raise ValueError("Contingency table total must be positive.")
    row_sums = mat.sum(axis=1, keepdims=True)
    col_sums = mat.sum(axis=0, keepdims=True)
    expected = (row_sums @ col_sums) / total
    if np.any(expected == 0):
        raise ValueError("Zero expected cell encountered; collapse sparse categories first.")
    chi2 = float(np.sum(((mat - expected) ** 2) / expected))
    df = int((mat.shape[0] - 1) * (mat.shape[1] - 1))
    p_val = chi2_sf(chi2, df)
    return {
        "chi2_stat": chi2,
        "df": df,
        "p_value": float(p_val),
        "min_expected": float(expected.min()),
        "significant_05": bool(p_val < 0.05),
    }


def bootstrap_diff_means(
    values_a: Sequence[float],
    values_b: Sequence[float],
    n_boot: int = 2000,
    seed: int = 20261229,
    confidence: float = 0.95,
) -> Dict[str, float]:
    """Deterministic percentile bootstrap CI for mean(B) - mean(A)."""
    a = np.asarray(values_a, dtype=float)
    b = np.asarray(values_b, dtype=float)
    a = a[~np.isnan(a)]
    b = b[~np.isnan(b)]
    if a.size == 0 or b.size == 0:
        raise ValueError("Both groups must contain non-NaN values.")
    rng = np.random.default_rng(seed)
    idx_a = rng.integers(0, a.size, size=(n_boot, a.size))
    idx_b = rng.integers(0, b.size, size=(n_boot, b.size))
    diffs = b[idx_b].mean(axis=1) - a[idx_a].mean(axis=1)
    alpha = (1.0 - confidence) / 2.0
    low, high = np.quantile(diffs, [alpha, 1.0 - alpha])
    return {
        "mean_a": float(a.mean()),
        "mean_b": float(b.mean()),
        "diff_b_minus_a": float(b.mean() - a.mean()),
        "ci_low": float(low),
        "ci_high": float(high),
    }


def did_ols_hc1(
    y: Sequence[float],
    treated: Sequence[int],
    post: Sequence[int],
) -> Dict[str, object]:
    """2x2 Difference-in-Differences OLS with heteroskedasticity-robust (HC1) SEs.

    Model: y = b0 + b1*treated + b2*post + b3*(treated*post) + e
    b3 is the DiD estimate under parallel-trends assumption.
    """
    yv = np.asarray(y, dtype=float)
    tv = np.asarray(treated, dtype=float)
    pv = np.asarray(post, dtype=float)
    if not (yv.size == tv.size == pv.size) or yv.size < 8:
        raise ValueError("Arrays must have equal length >= 8 for DiD regression.")
    inter = tv * pv
    X = np.column_stack([np.ones_like(yv), tv, pv, inter])
    n, k = X.shape
    xtx = X.T @ X
    xtx_inv = np.linalg.pinv(xtx)
    beta = xtx_inv @ (X.T @ yv)
    resid = yv - X @ beta

    # HC1 sandwich variance matrix.
    meat = (X * (resid[:, None] ** 2)).T @ X
    dof_scale = n / max(1, (n - k))
    vcov = dof_scale * (xtx_inv @ meat @ xtx_inv)
    se = np.sqrt(np.maximum(np.diag(vcov), 0.0))

    did_est = float(beta[3])
    did_se = float(se[3])
    z = did_est / did_se if did_se > 0 else 0.0
    p_val = _normal_sf(abs(z)) if did_se > 0 else 1.0
    ci_low = did_est - 1.959963984540054 * did_se
    ci_high = did_est + 1.959963984540054 * did_se

    return {
        "n_obs": int(n),
        "coef_intercept": float(beta[0]),
        "coef_treated": float(beta[1]),
        "coef_post": float(beta[2]),
        "did_estimate": did_est,
        "did_se_hc1": did_se,
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "z_stat": float(z),
        "p_value": float(p_val),
        "significant_05": bool(p_val < 0.05),
        "plain_english": (
            f"DiD estimate = {did_est:+.4f} (95% CI [{ci_low:+.4f}, {ci_high:+.4f}], "
            f"p={p_val:.4g}). Causal interpretation requires parallel pre-treatment trends "
            "between treated and control groups."
        ),
    }


def mix_rate_decomposition(
    counts_q2: Dict[str, float],
    arpu_q2: Dict[str, float],
    counts_q3: Dict[str, float],
    arpu_q3: Dict[str, float],
) -> Dict[str, float]:
    """Symmetric Kitagawa / Oaxaca-style Mix vs Rate decomposition of ARPU change."""
    segs = sorted(set(counts_q2) | set(counts_q3))
    n2 = sum(counts_q2.values())
    n3 = sum(counts_q3.values())
    if n2 <= 0 or n3 <= 0:
        raise ValueError("Segment totals must be positive in both quarters.")
    w2 = {s: counts_q2.get(s, 0.0) / n2 for s in segs}
    w3 = {s: counts_q3.get(s, 0.0) / n3 for s in segs}
    r2 = {s: arpu_q2.get(s, 0.0) for s in segs}
    r3 = {s: arpu_q3.get(s, 0.0) for s in segs}

    arpu2 = sum(w2[s] * r2[s] for s in segs)
    arpu3 = sum(w3[s] * r3[s] for s in segs)
    rate_effect = sum(((w2[s] + w3[s]) / 2.0) * (r3[s] - r2[s]) for s in segs)
    mix_effect = sum(((r2[s] + r3[s]) / 2.0) * (w3[s] - w2[s]) for s in segs)

    return {
        "arpu_q2": float(arpu2),
        "arpu_q3": float(arpu3),
        "total_delta": float(arpu3 - arpu2),
        "rate_effect": float(rate_effect),
        "mix_effect": float(mix_effect),
        "check_residual": float((arpu3 - arpu2) - (rate_effect + mix_effect)),
    }
