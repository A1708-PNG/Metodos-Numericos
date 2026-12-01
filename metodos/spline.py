import numpy as np
import sympy as sp

from metodos.interp_comun import (
    armar_codigo,
    curva_desde_expr,
    dibujar_interpolacion,
    fmt,
    leer_puntos,
    nota_extrapolacion,
    poly_a_texto,
)
from utilidades.resultado import ResultadoMetodo
from utilidades.validacion import ErrorEntrada, parsear_numero



def resolver_gauss(A, b):
    """Eliminación gaussiana con pivoteo parcial y sustitución regresiva."""
    A = np.array(A, dtype=float)
    b = np.array(b, dtype=float)
    n = len(b)
    for k in range(n - 1):
        p = k + int(np.argmax(np.abs(A[k:, k])))
        if abs(A[p, k]) < 1e-14:
            raise ValueError("Sistema singular: no se puede construir el trazador.")
        if p != k:
            A[[k, p]] = A[[p, k]]
            b[[k, p]] = b[[p, k]]
        for i in range(k + 1, n):
            m = A[i, k] / A[k, k]
            A[i, k:] -= m * A[k, k:]
            b[i] -= m * b[k]
    if abs(A[n - 1, n - 1]) < 1e-14:
        raise ValueError("Sistema singular: no se puede construir el trazador.")
    sol = np.zeros(n)
    for i in range(n - 1, -1, -1):
        sol[i] = (b[i] - A[i, i + 1:] @ sol[i + 1:]) / A[i, i]
    return sol


def spline_cubico(xs, ys, frontera="natural", dfa=0.0, dfb=0.0):
    """
    Trazador cúbico S_i(x) = a_i + b_i (x-x_i) + c_i (x-x_i)^2 + d_i (x-x_i)^3.
    frontera = "natural" (S''=0 en los extremos) o "sujeto" (S'(x0)=dfa, S'(xn)=dfb).
    Devuelve (a, b, c, d) con un coeficiente por tramo.
    """
    n = len(xs) - 1
    h = [xs[i + 1] - xs[i] for i in range(n)]
    A = np.zeros((n + 1, n + 1))
    r = np.zeros(n + 1)
    if frontera == "natural":
        A[0, 0] = 1.0
        A[n, n] = 1.0
    else:
        A[0, 0], A[0, 1] = 2 * h[0], h[0]
        r[0] = 3 * (ys[1] - ys[0]) / h[0] - 3 * dfa
        A[n, n - 1], A[n, n] = h[n - 1], 2 * h[n - 1]
        r[n] = 3 * dfb - 3 * (ys[n] - ys[n - 1]) / h[n - 1]
    for i in range(1, n):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 3 * (ys[i + 1] - ys[i]) / h[i] - 3 * (ys[i] - ys[i - 1]) / h[i - 1]

    c = resolver_gauss(A, r)
    a = [float(v) for v in ys[:n]]
    b = [(ys[i + 1] - ys[i]) / h[i] - h[i] * (2 * c[i] + c[i + 1]) / 3 for i in range(n)]
    d = [(c[i + 1] - c[i]) / (3 * h[i]) for i in range(n)]
    return a, b, [float(v) for v in c[:n]], d


def evaluar_spline(xs, a, b, c, d, xv):
    """Evalúa el trazador en xv (escalar o arreglo); fuera de rango extrapola con el tramo extremo."""
    xs = np.asarray(xs, dtype=float)
    xv = np.atleast_1d(np.asarray(xv, dtype=float))
    i = np.clip(np.searchsorted(xs, xv, side="right") - 1, 0, len(xs) - 2)
    t = xv - xs[i]
    return (np.asarray(a)[i] + np.asarray(b)[i] * t
            + np.asarray(c)[i] * t ** 2 + np.asarray(d)[i] * t ** 3)


def ejecutar_spline(v):
    xs, ys, xe = leer_puntos(v)
    n = len(xs) - 1
    sujeto = "sujeto" in (v.get("frontera") or "").lower()
    frontera = "sujeto" if sujeto else "natural"
    dfa = parsear_numero(v.get("dfa"), "f'(x₀)") if sujeto else 0.0
    dfb = parsear_numero(v.get("dfb"), "f'(xₙ)") if sujeto else 0.0

    try:
        a, b, c, d = spline_cubico(xs, ys, frontera, dfa, dfb)
    except ValueError as exc:
        raise ErrorEntrada(str(exc)) from exc
    ye = float(evaluar_spline(xs, a, b, c, d, xe)[0])
    tramo = int(np.clip(np.searchsorted(xs, xe, side="right") - 1, 0, n - 1))

    x = sp.Symbol("x")
    trozos = [sp.expand(a[i] + b[i] * (x - xs[i]) + c[i] * (x - xs[i]) ** 2 + d[i] * (x - xs[i]) ** 3)
              for i in range(n)]

    columnas = ["i", "Intervalo [xᵢ, xᵢ₊₁]", "aᵢ", "bᵢ", "cᵢ", "dᵢ"]
    filas = [[str(i), f"[{fmt(xs[i], 6)}, {fmt(xs[i + 1], 6)}]",
              fmt(a[i]), fmt(b[i]), fmt(c[i]), fmt(d[i])] for i in range(n)]

    lineas = [f"S{i}(x) = {poly_a_texto(trozos[i])}    para x ∈ [{fmt(xs[i], 6)}, {fmt(xs[i + 1], 6)}]"
              for i in range(n)]
    tipo = (f"Sujeto (S'(x₀) = {fmt(dfa)}, S'(xₙ) = {fmt(dfb)})" if sujeto
            else "Natural (S''(x₀) = S''(xₙ) = 0)")

    ejemplo = f"""
xs = {xs}
ys = {ys}
a, b, c, d = spline_cubico(xs, ys, frontera="{frontera}", dfa={dfa!r}, dfb={dfb!r})
print("S({fmt(xe)}) =", evaluar_spline(xs, a, b, c, d, {xe!r})[0])
"""
    return ResultadoMetodo(
        titulo="Trazadores cúbicos (Splines)",
        columnas=columnas, filas=filas,
        dibujar=lambda ax: dibujar_interpolacion(
            ax, xs, ys, lambda xx: evaluar_spline(xs, a, b, c, d, xx), xe, ye,
            f"Trazador cúbico {frontera}", nombre="S"),
        resultado_principal=f"S({fmt(xe)}) = {fmt(ye, 10)}   (tramo {tramo})",
        detalles=[("Tipo de frontera", tipo),
                  ("Polinomios por tramo", "\n".join(lineas)),
                  ("Forma local", "Sᵢ(x) = aᵢ + bᵢ(x−xᵢ) + cᵢ(x−xᵢ)² + dᵢ(x−xᵢ)³")],
        codigo=armar_codigo([resolver_gauss, spline_cubico, evaluar_spline], ejemplo),
        notas=nota_extrapolacion(xs, xe),
    )