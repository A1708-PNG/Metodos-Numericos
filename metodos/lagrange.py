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




def lagrange(xs, ys):
    """Interpolación de Lagrange. Devuelve (bases L_i(x), P(x) expandido)."""
    x = sp.Symbol("x")
    n = len(xs)
    bases = []
    for i in range(n):
        L = sp.Integer(1)
        for j in range(n):
            if j != i:
                L *= (x - xs[j]) / (xs[i] - xs[j])
        bases.append(sp.expand(L))
    P = sp.expand(sum(float(ys[i]) * bases[i] for i in range(n)))
    return bases, P


def ejecutar_lagrange(v):
    xs, ys, xe = leer_puntos(v)
    n = len(xs)
    x = sp.Symbol("x")
    bases, P = lagrange(xs, ys)
    ye = float(P.subs(x, xe))

    columnas = ["i", "xᵢ", "yᵢ", "Lᵢ(x)", "Lᵢ(x*)", "yᵢ·Lᵢ(x*)"]
    filas, suma = [], 0.0
    for i in range(n):
        Li = float(bases[i].subs(x, xe))
        suma += ys[i] * Li
        filas.append([str(i), fmt(xs[i]), fmt(ys[i]), poly_a_texto(bases[i]), fmt(Li), fmt(ys[i] * Li)])
    filas.append(["Σ", "", "", "", fmt(sum(float(b.subs(x, xe)) for b in bases)), fmt(suma)])

    ejemplo = f"""
xs = {xs}
ys = {ys}
bases, P = lagrange(xs, ys)
x = sp.Symbol("x")
print("P(x) =", P)
print("P({fmt(xe)}) =", P.subs(x, {xe!r}))
"""
    return ResultadoMetodo(
        titulo="Interpolación de Lagrange",
        columnas=columnas, filas=filas,
        dibujar=lambda ax: dibujar_interpolacion(ax, xs, ys, curva_desde_expr(P), xe, ye,
                                    "Interpolación de Lagrange"),
        resultado_principal=f"P({fmt(xe)}) = {fmt(ye, 10)}",
        detalles=[("Polinomio P(x) = Σ yᵢ·Lᵢ(x)", "P(x) = " + poly_a_texto(P)),
                  ("Grado máximo", str(n - 1)),
                  ("Comprobación", "Σ Lᵢ(x*) debe valer 1 (última fila de la tabla).")],
        codigo=armar_codigo([lagrange], ejemplo),
        notas=nota_extrapolacion(xs, xe),
    )