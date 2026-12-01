import math

import numpy as np
import sympy as sp


def derivadas_totales(expr, t, y, orden):
    """[f, Df, D²f, ...] con D = ∂/∂t + f·∂/∂y (derivada total a lo largo de la solución)."""
    derivadas = [expr]
    for _ in range(orden - 1):
        derivadas.append(sp.diff(derivadas[-1], t) + sp.diff(derivadas[-1], y) * expr)
    return derivadas


def taylor(derivs, t0, y0, tf, h):
    """
    Taylor de orden p = len(derivs):
        y_{i+1} = y_i + Σ_{k=0}^{p-1} h^{k+1}/(k+1)! · D^k f(t_i, y_i)
    derivs = [f, Df, D²f, ...] como funciones de (t, y). Devuelve (ts, ys, hs, valores_de_D).
    """
    n = int(np.ceil((tf - t0) / h - 1e-9))
    ts, ys, hs, valores = [t0], [y0], [], []
    for i in range(n):
        t, y = ts[-1], ys[-1]
        hi = min(h, tf - t)
        d = [g(t, y) for g in derivs]
        incremento = sum(hi ** (k + 1) / math.factorial(k + 1) * d[k] for k in range(len(d)))
        ts.append(tf if i == n - 1 else t + hi)
        ys.append(y + incremento)
        hs.append(hi)
        valores.append(d)
    return ts, ys, hs, valores