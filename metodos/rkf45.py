import numpy as np

def rkf45(f, t0, y0, tf, h0, tol, hmin=1e-10, max_pasos=5000):
    """
    Runge-Kutta-Fehlberg 4(5) con paso adaptativo.
    Estima el error local con |y5 - y4|; si es ≤ tol acepta el paso (avanza con y5)
    y en cualquier caso ajusta h con  h_nuevo = h·min(5, max(0.1, 0.9·(tol/err)^(1/5))).
    Devuelve (ts, ys, registros); cada registro es
        (t, y, h, [k1..k6], y4, y5, error, aceptado, h_siguiente).
    """
    c = [0, 1 / 4, 3 / 8, 12 / 13, 1, 1 / 2]
    A = [[],
         [1 / 4],
         [3 / 32, 9 / 32],
         [1932 / 2197, -7200 / 2197, 7296 / 2197],
         [439 / 216, -8, 3680 / 513, -845 / 4104],
         [-8 / 27, 2, -3544 / 2565, 1859 / 4104, -11 / 40]]
    b4 = [25 / 216, 0, 1408 / 2565, 2197 / 4104, -1 / 5, 0]
    b5 = [16 / 135, 0, 6656 / 12825, 28561 / 56430, -9 / 50, 2 / 55]

    t, y, h = t0, y0, h0
    ts, ys, registros = [t0], [y0], []
    while t < tf - 1e-12:
        if len(registros) >= max_pasos:
            raise RuntimeError(f"Se superó el máximo de {max_pasos} intentos de paso. "
                               "Aumenta la tolerancia o el paso mínimo.")
        h = min(h, tf - t)
        k = []
        for j in range(6):
            yj = y + h * sum(A[j][l] * k[l] for l in range(j))
            k.append(f(t + c[j] * h, yj))
        y4 = y + h * sum(b4[j] * k[j] for j in range(6))
        y5 = y + h * sum(b5[j] * k[j] for j in range(6))
        error = abs(y5 - y4)
        aceptado = error <= tol
        q = 0.9 * (tol / error) ** 0.2 if error > 0 else 5.0
        h_sig = h * min(5.0, max(0.1, q))
        registros.append((t, y, h, k, y4, y5, error, aceptado, h_sig))
        if aceptado:
            t = tf if abs(tf - (t + h)) < 1e-12 else t + h
            y = y5
            ts.append(t)
            ys.append(y)
        elif h_sig < hmin:
            raise RuntimeError(f"El paso necesario ({h_sig:.2e}) es menor que hmin = {hmin:g}. "
                               "La tolerancia es demasiado exigente o la solución es singular.")
        h = h_sig
    return ts, ys, registros