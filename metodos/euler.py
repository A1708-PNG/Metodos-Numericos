import numpy as np


def euler(f, t0, y0, tf, h):
    """Euler explícito: y_{i+1} = y_i + h·f(t_i, y_i). Devuelve (ts, ys, hs, pendientes)."""
    n = int(np.ceil((tf - t0) / h - 1e-9))
    ts, ys, hs, pendientes = [t0], [y0], [], []
    for i in range(n):
        t, y = ts[-1], ys[-1]
        hi = min(h, tf - t)                       # el último paso se acorta para caer en tf
        k1 = f(t, y)
        ts.append(tf if i == n - 1 else t + hi)
        ys.append(y + hi * k1)
        hs.append(hi)
        pendientes.append(k1)
    return ts, ys, hs, pendientes