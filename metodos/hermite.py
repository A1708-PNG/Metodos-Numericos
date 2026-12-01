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
from utilidades.validacion import (
    evaluar_seguro,
    parsear_expresion,
    parsear_lista,
    parsear_numero,
    validar_puntos,
)



def hermite(xs, ys, dys):
    """
    Interpolación de Hermite por diferencias divididas con nodos repetidos.
    Devuelve (z, Q, P(x)) con z los nodos duplicados y Q la tabla triangular.
    """
    n = len(xs)
    m = 2 * n
    z = np.zeros(m)
    Q = np.zeros((m, m))
    for i in range(n):
        z[2 * i] = z[2 * i + 1] = xs[i]
        Q[2 * i, 0] = Q[2 * i + 1, 0] = ys[i]
        Q[2 * i + 1, 1] = dys[i]                      # f[x_i, x_i] = f'(x_i)
        if i != 0:
            Q[2 * i, 1] = (Q[2 * i, 0] - Q[2 * i - 1, 0]) / (z[2 * i] - z[2 * i - 1])
    for j in range(2, m):
        for i in range(j, m):
            Q[i, j] = (Q[i, j - 1] - Q[i - 1, j - 1]) / (z[i] - z[i - j])

    x = sp.Symbol("x")
    P, producto = sp.Float(Q[0, 0]), sp.Integer(1)
    for k in range(1, m):
        producto *= (x - float(z[k - 1]))
        P += float(Q[k, k]) * producto
    return z, Q, sp.expand(P)


def ejecutar_hermite(v):
    xs = parsear_lista(v.get("xs"), "Nodos x")
    xe = parsear_numero(v.get("x_eval"), "Evaluar en x")
    fx_txt = (v.get("fx") or "").strip()
    x = sp.Symbol("x")

    if fx_txt:  # y e y' automáticos con sympy
        f = parsear_expresion(fx_txt, "f(x)", ("x",))
        df = sp.diff(f, x)
        ys = [evaluar_seguro(f, x, xi, "f(x)") for xi in xs]
        dys = [evaluar_seguro(df, x, xi, "f'(x)") for xi in xs]
        origen = f"y e y' calculados con sympy:  f(x) = {f},  f'(x) = {df}"
    else:
        ys = parsear_lista(v.get("ys"), "Valores y")
        dys = parsear_lista(v.get("dys"), "Derivadas y'")
        origen = "y e y' ingresados manualmente"
    xs, ys, dys = validar_puntos(xs, ys, dys)
    n = len(xs)

    z, Q, P = hermite(xs, ys, dys)
    ye = float(P.subs(x, xe))
    dP = sp.diff(P, x)
    err_y = max(abs(float(P.subs(x, xi)) - yi) for xi, yi in zip(xs, ys))
    err_d = max(abs(float(dP.subs(x, xi)) - di) for xi, di in zip(xs, dys))

    m = 2 * n
    columnas = ["i", "zᵢ", "Q[i,0]"] + [f"Q[i,{j}]" for j in range(1, m)]
    filas = [[str(i), fmt(z[i])] + [fmt(Q[i, j]) if j <= i else "" for j in range(m)]
             for i in range(m)]

    ejemplo = f"""
xs  = {xs}
ys  = {ys}
dys = {dys}
z, Q, P = hermite(xs, ys, dys)
x = sp.Symbol("x")
print("P(x) =", P)
print("P({fmt(xe)}) =", P.subs(x, {xe!r}))
"""
    return ResultadoMetodo(
        titulo="Interpolación de Hermite",
        columnas=columnas, filas=filas,
        dibujar=lambda ax: dibujar_interpolacion(ax, xs, ys, curva_desde_expr(P), xe, ye,
                                    "Interpolación de Hermite", dys=dys),
        resultado_principal=f"H({fmt(xe)}) = {fmt(ye, 10)}",
        detalles=[("Polinomio de Hermite", "H(x) = " + poly_a_texto(P)),
                  ("Grado máximo", str(m - 1)),
                  ("Origen de y, y'", origen),
                  ("Verificación", f"máx|H(xᵢ) − yᵢ| = {err_y:.2e}   ·   máx|H'(xᵢ) − y'ᵢ| = {err_d:.2e}")],
        codigo=armar_codigo([hermite], ejemplo),
        notas=nota_extrapolacion(xs, xe),
    )