import inspect

import numpy as np
import sympy as sp

from utilidades.validacion import parsear_lista, parsear_numero, validar_puntos


def fmt(v, dig=8):
    """Número -> texto con cifras significativas; vacío si es None."""
    return "" if v is None else f"{float(v):.{dig}g}"


def redondear_expr(expr, dig=6):
    """Redondea los coeficientes flotantes; los que quedan enteros pasan a Integer."""
    reemplazos = {}
    for num in expr.atoms(sp.Float):
        r = round(float(num), dig)
        reemplazos[num] = sp.Integer(int(r)) if r == int(r) else sp.Float(r)
    return expr.xreplace(reemplazos)


def poly_a_texto(expr, dig=6):
    return sp.sstr(redondear_expr(expr, dig)).replace("**", "^")


def armar_codigo(funciones, ejemplo):
    """Script modular listo para ejecutar: imports + código fuente + ejemplo con los datos usados."""
    try:
        cuerpo = "\n\n\n".join(inspect.getsource(f).rstrip() for f in funciones)
    except (OSError, TypeError):
        cuerpo = "# (no se pudo leer el código fuente de este método)"
    return ("import numpy as np\nimport sympy as sp\n\n\n" + cuerpo
            + "\n\n\n# ── Ejemplo con los datos ingresados ──\n" + ejemplo.strip() + "\n")


def curva_desde_expr(expr):
    x = sp.Symbol("x")
    f = sp.lambdify(x, expr, "numpy")
    return lambda xx: np.asarray(f(xx), dtype=float) * np.ones_like(xx)


def dibujar_interpolacion(ax, xs, ys, curva, xe, ye, titulo, nombre="P", dys=None):
    """Puntos originales + curva interpolada + punto evaluado (círculo verde) (+ tangentes en Hermite)."""
    xmin, xmax = min(min(xs), xe), max(max(xs), xe)
    margen = 0.08 * ((xmax - xmin) or 1.0)
    xx = np.linspace(xmin - margen, xmax + margen, 600)
    ax.plot(xx, curva(xx), lw=2, color="#1f6aa5", label=f"{nombre}(x)")
    ylim = ax.get_ylim()
    if dys is not None:
        dx = 0.05 * ((xmax - xmin) or 1.0)
        for k, (xi, yi, di) in enumerate(zip(xs, ys, dys)):
            ax.plot([xi - dx, xi + dx], [yi - di * dx, yi + di * dx], color="darkorange",
                    lw=2.2, label="Pendiente y' dada" if k == 0 else None)
        ax.set_ylim(ylim)
    ax.scatter(xs, ys, color="crimson", zorder=5, s=45, label="Puntos originales")
    ax.scatter([xe], [ye], marker="o", s=110, color="#2ca02c", edgecolors="black", zorder=6,
               label=f"{nombre}({fmt(xe, 6)}) = {fmt(ye, 6)}")
    ax.set_title(titulo)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.legend(loc="best")


def leer_puntos(v):
    xs = parsear_lista(v.get("xs"), "Nodos x")
    ys = parsear_lista(v.get("ys"), "Valores y")
    xe = parsear_numero(v.get("x_eval"), "Evaluar en x")
    xs, ys = validar_puntos(xs, ys)
    return xs, ys, xe


def nota_extrapolacion(xs, xe):
    if xe < min(xs) or xe > max(xs):
        return [f"x = {fmt(xe)} está fuera del intervalo [{fmt(min(xs))}, {fmt(max(xs))}]: "
                "el valor es una extrapolación y puede ser poco confiable."]
    return []