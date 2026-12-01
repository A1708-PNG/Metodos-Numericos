import numpy as np


def rk_explicito(f, t0, y0, tf, h, A, b, c):
    """
    Runge-Kutta explícito de s etapas con tablero de Butcher (A, b, c):
        k_j = f(t + c_j·h,  y + h·Σ_{l<j} A[j][l]·k_l),     y_{i+1} = y_i + h·Σ b_j·k_j
    Devuelve (ts, ys, hs, K) con K[i] = [k_1, ..., k_s] del paso i.
    """
    s = len(b)
    n = int(np.ceil((tf - t0) / h - 1e-9))
    ts, ys, hs, K = [t0], [y0], [], []
    for i in range(n):
        t, y = ts[-1], ys[-1]
        hi = min(h, tf - t)
        k = []
        for j in range(s):
            yj = y + hi * sum(A[j][l] * k[l] for l in range(j))
            k.append(f(t + c[j] * hi, yj))
        ts.append(tf if i == n - 1 else t + hi)
        ys.append(y + hi * sum(b[j] * k[j] for j in range(s)))
        hs.append(hi)
        K.append(k)
    return ts, ys, hs, K


# Tableros de Butcher de los Runge-Kutta explícitos disponibles (texto = fuente única de verdad)
TABLEROS = {
    "RK2 · Punto medio": dict(orden=2, texto=(
        "A = [[0, 0], [1/2, 0]]\nb = [0, 1]\nc = [0, 1/2]")),
    "RK2 · Heun": dict(orden=2, texto=(
        "A = [[0, 0], [1, 0]]\nb = [1/2, 1/2]\nc = [0, 1]")),
    "RK3 · Kutta": dict(orden=3, texto=(
        "A = [[0, 0, 0], [1/2, 0, 0], [-1, 2, 0]]\nb = [1/6, 2/3, 1/6]\nc = [0, 1/2, 1]")),
    "RK4 · Clásico": dict(orden=4, texto=(
        "A = [[0, 0, 0, 0], [1/2, 0, 0, 0], [0, 1/2, 0, 0], [0, 0, 1, 0]]\n"
        "b = [1/6, 1/3, 1/3, 1/6]\nc = [0, 1/2, 1/2, 1]")),
    "RK4 · Regla 3/8": dict(orden=4, texto=(
        "A = [[0, 0, 0, 0], [1/3, 0, 0, 0], [-1/3, 1, 0, 0], [1, -1, 1, 0]]\n"
        "b = [1/8, 3/8, 3/8, 1/8]\nc = [0, 1/3, 2/3, 1]")),
}


def cargar_tablero(nombre):
    """Convierte el texto del tablero en listas (A, b, c)."""
    ns = {}
    exec(TABLEROS[nombre]["texto"], {"__builtins__": {}}, ns)   # constantes propias, sin entradas del usuario
    return ns["A"], ns["b"], ns["c"]