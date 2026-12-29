"""Equation (1) of the paper by least squares with absorbed fixed effects and errors clustered by user."""
import numpy as np, pandas as pd


def demean(M, groups, tol=1e-12, maxit=1000):
    """Partial out several sets of fixed effects by alternating projections."""
    M = M.astype(float).copy()
    for _ in range(maxit):
        old = M.copy()
        for g in groups:
            M -= pd.DataFrame(M).groupby(g.values).transform("mean").values
        if np.max(np.abs(M - old)) < tol:
            return M
    raise SystemExit("fixed effects did not converge")


def did(p, y, s):
    """Return the coefficient on D, its clustered standard error, N, users, and the mean of y."""
    p = p.copy()
    p["treated_t"] = p["treated"] * p["t"]
    if s["effects"] == "eq1":
        X = ["D", "treated_t"]; fe = [p["key"], p["day"]]
    elif s["effects"] == "notes":
        X = ["D", "t", "treated_t"]; fe = [p["key"], p["dow"]]
    else:
        raise SystemExit("effects must be eq1 or notes")
    Z = demean(p[[y] + X].values, fe)
    yy, XX = Z[:, 0], Z[:, 1:]
    XtX_inv = np.linalg.pinv(XX.T @ XX)
    b = XtX_inv @ XX.T @ yy
    e = yy - XX @ b
    n, k = XX.shape
    G = p["key"].nunique()
    other = p["day"].nunique() - 1 if s["effects"] == "eq1" else p["dow"].nunique() - 1
    if s["small_sample"] == "reghdfe":
        K = k + other + 1                       # user effects nested in the clusters are not counted
    elif s["small_sample"] == "areg":
        K = k + other + G                       # every user effect counted
    else:
        raise SystemExit("small_sample must be reghdfe or areg")
    S = pd.DataFrame(XX * e[:, None]).groupby(p["key"].values).sum().values
    V = XtX_inv @ (S.T @ S) @ XtX_inv * (G / (G - 1)) * ((n - 1) / (n - K))
    return {"b": b[0], "se": float(np.sqrt(V[0, 0])), "N": n, "users": G, "mean": p[y].mean(), "coef": dict(zip(X, b))}
