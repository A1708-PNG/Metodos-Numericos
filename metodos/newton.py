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




def newton_dd(xs, ys):
    """Diferencias divididas de Newton. Devuelve (tabla, P(x) expandido)."""
    n = len(xs)
    tabla = np.zeros((n, n))
    tabla[:, 0] = ys
    for j in range(1, n):
        for i in range(n - j):
            tabla[i, j] = (tabla[i + 1, j - 1] - tabla[i, j - 1]) / (xs[i + j] - xs[i])

    x = sp.Symbol("x")
    P, producto = sp.Float(tabla[0, 0]), sp.Integer(1)
    for j in range(1, n):
        producto *= (x - xs[j - 1])
        P += float(tabla[0, j]) * producto
    return tabla, sp.expand(P)


def ejecutar_newton(v):
    xs, ys, xe = leer_puntos(v)
    n = len(xs)
    x = sp.Symbol("x")
    tabla, P = newton_dd(xs, ys)
    ye = float(P.subs(x, xe))

    columnas = ["i", "xᵢ", "f[xᵢ]"] + [f"Orden {j}" for j in range(1, n)]
    filas = [[str(i), fmt(xs[i])] + [fmt(tabla[i, j]) if i <= n - 1 - j else "" for j in range(n)]
             for i in range(n)]

    coef = [tabla[0, j] for j in range(n)]
    forma, prod = fmt(coef[0]), ""
    for j in range(1, n):
        prod += f"(x - {fmt(xs[j - 1])})"
        forma += f" + ({fmt(coef[j])})·{prod}"

    ejemplo = f"""
xs = {xs}
ys = {ys}
tabla, P = newton_dd(xs, ys)
x = sp.Symbol("x")
print("P(x) =", P)
print("P({fmt(xe)}) =", P.subs(x, {xe!r}))
"""
    return ResultadoMetodo(
        titulo="Diferencias divididas de Newton",
        columnas=columnas, filas=filas,
        dibujar=lambda ax: dibujar_interpolacion(ax, xs, ys, curva_desde_expr(P), xe, ye,
                                    "Interpolación de Newton"),
        resultado_principal=f"P({fmt(xe)}) = {fmt(ye, 10)}",
        detalles=[("Forma de Newton", "P(x) = " + forma),
                  ("Polinomio expandido", "P(x) = " + poly_a_texto(P)),
                  ("Grado máximo", str(n - 1))],
        codigo=armar_codigo([newton_dd], ejemplo),
        notas=nota_extrapolacion(xs, xe),
    )