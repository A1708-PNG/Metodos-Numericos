import inspect
import math

import numpy as np
import sympy as sp

from metodos.euler import euler
from metodos.rkf45 import rkf45
from metodos.runge_kutta import TABLEROS, cargar_tablero, rk_explicito
from metodos.taylor import derivadas_totales, taylor
from utilidades.resultado import ResultadoMetodo
from utilidades.validacion import ErrorEntrada, parsear_expresion, parsear_numero

MAX_PASOS = 5000   # tope para que la tabla y la gráfica sigan siendo ágiles

# ═════════════════════════════════════════════════════════════════════════════
# B) UTILIDADES
# ═════════════════════════════════════════════════════════════════════════════

_T, _Y = sp.symbols("t y")


def _parsear(texto, nombre, variables):
    """Punto único de lectura de funciones. Para usar utilidades/parser.py, cambia solo esta línea."""
    return parsear_expresion(texto, nombre, variables)


def fmt(v, dig=8):
    return "" if v is None else f"{float(v):.{dig}g}"


def armar_codigo(funciones, ejemplo):
    """Script modular listo para ejecutar: imports + código fuente + ejemplo con los datos usados."""
    try:
        cuerpo = "\n\n\n".join(inspect.getsource(f).rstrip() for f in funciones)
    except (OSError, TypeError):
        cuerpo = "# (no se pudo leer el código fuente de este método)"
    return ("import math\nimport numpy as np\nimport sympy as sp\n\n\n" + cuerpo
            + "\n\n\n# ── Ejemplo con los datos ingresados ──\n" + ejemplo.strip() + "\n")


def _funcion_numerica(expr):
    """expr(t, y) de sympy -> función de Python f(t, y) -> float."""
    fn = sp.lambdify((_T, _Y), expr, "numpy")

    def f(t, y):
        with np.errstate(all="ignore"):
            return float(fn(t, y))
    return f


def _solucion_exacta(expr):
    fn = sp.lambdify(_T, expr, "numpy")

    def ex(tt):
        tt = np.atleast_1d(np.asarray(tt, dtype=float))
        with np.errstate(all="ignore"):
            return np.asarray(fn(tt), dtype=float) * np.ones_like(tt)
    return ex


def _leer_problema(v):
    """Lee y valida f(t,y), t0, y0, tf y la solución exacta opcional."""
    expr = _parsear(v.get("f"), "f(t, y)", ("t", "y"))
    t0 = parsear_numero(v.get("t0"), "t₀")
    y0 = parsear_numero(v.get("y0"), "y(t₀)")
    tf = parsear_numero(v.get("tf"), "t final")
    if tf <= t0:
        raise ErrorEntrada("t final debe ser mayor que t₀.")
    txt_ex = (v.get("exacta") or "").strip()
    exacta = _parsear(txt_ex, "Solución exacta y(t)", ("t",)) if txt_ex else None

    f = _funcion_numerica(expr)
    try:
        inicial = f(t0, y0)
    except (ZeroDivisionError, OverflowError, TypeError, ValueError) as exc:
        raise ErrorEntrada(f"f(t, y) no se puede evaluar en (t₀, y₀) = ({t0:g}, {y0:g}).") from exc
    if not math.isfinite(inicial):
        raise ErrorEntrada(f"f(t, y) no es finita en (t₀, y₀) = ({t0:g}, {y0:g}).")
    return dict(expr=expr, f=f, t0=t0, y0=y0, tf=tf, exacta=exacta,
                ex=_solucion_exacta(exacta) if exacta is not None else None,
                expr_txt=sp.sstr(expr), exacta_txt=sp.sstr(exacta) if exacta is not None else None)


def _leer_paso(v, p, nombre="Paso h"):
    h = parsear_numero(v.get("h"), nombre)
    if h <= 0:
        raise ErrorEntrada(f"«{nombre}» debe ser positivo.")
    n = int(np.ceil((p["tf"] - p["t0"]) / h - 1e-9))
    if n > MAX_PASOS:
        raise ErrorEntrada(f"Con h = {h:g} serían {n} pasos (máximo {MAX_PASOS}). Aumenta h.")
    return h, n


def _ejecutar_seguro(algoritmo, *args, **kwargs):
    """Ejecuta el algoritmo traduciendo fallos numéricos a mensajes claros y detectando divergencia."""
    try:
        res = algoritmo(*args, **kwargs)
    except (ZeroDivisionError, OverflowError, TypeError, ValueError) as exc:
        raise ErrorEntrada(
            f"No se pudo evaluar f(t, y) durante el cálculo ({exc.__class__.__name__}: {exc}). "
            "Revisa la función o reduce el paso.") from exc
    except RuntimeError as exc:
        raise ErrorEntrada(str(exc)) from exc
    if not np.all(np.isfinite(res[1])):
        raise ErrorEntrada("La solución diverge (aparecen valores infinitos o NaN). "
                           "Reduce h o revisa f(t, y).")
    return res


def _errores(p, ts, ys):
    """|y_exacta(t_i) − y_i| para cada nodo, o None si no hay solución exacta."""
    if p["ex"] is None:
        return None
    return np.abs(p["ex"](ts) - np.asarray(ys, dtype=float))


def _dibujar_edo(ax, p, ts, ys, titulo, etiqueta="Aproximación"):
    """Curva aproximada y(t) + nodos + (opcional) solución exacta + punto final en verde."""
    if p["ex"] is not None:
        tt = np.linspace(p["t0"], p["tf"], 400)
        ax.plot(tt, p["ex"](tt), "--", color="gray", lw=1.6, label="Solución exacta")
    ax.plot(ts, ys, "-", color="#1f6aa5", lw=2, label=etiqueta)
    if len(ts) <= 150:
        ax.scatter(ts, ys, color="crimson", s=30, zorder=5, label="Pasos calculados")
    ax.scatter([ts[-1]], [ys[-1]], marker="o", s=110, color="#2ca02c", edgecolors="black",
               zorder=6, label=f"y({fmt(ts[-1], 6)}) ≈ {fmt(ys[-1], 6)}")
    ax.set_title(titulo)
    ax.set_xlabel("t")
    ax.set_ylabel("y(t)")
    ax.legend(loc="best")


def _ejemplo_base(p):
    return (f't, y = sp.symbols("t y")\n'
            f'f = sp.lambdify((t, y), sp.sympify("{p["expr_txt"]}"), "numpy")\n'
            f't0, y0, tf = {p["t0"]!r}, {p["y0"]!r}, {p["tf"]!r}\n')


def _tabla_paso_fijo(ts, ys, hs, nombres_extra, valores_extra, err):
    cols = ["i", "tᵢ", "yᵢ", "h"] + nombres_extra + ["tᵢ₊₁", "yᵢ₊₁"]
    if err is not None:
        cols.append("|Error| en tᵢ₊₁")
    filas = []
    for i in range(len(hs)):
        fila = [str(i), fmt(ts[i]), fmt(ys[i]), fmt(hs[i])] + [fmt(x) for x in valores_extra[i]]
        fila += [fmt(ts[i + 1]), fmt(ys[i + 1])]
        if err is not None:
            fila.append(fmt(err[i + 1], 4))
        filas.append(fila)
    return cols, filas


def _detalles_comunes(p, ts, ys, h, n, orden_txt, err):
    det = [("Problema", f"y' = {p['expr_txt']},   y({fmt(p['t0'])}) = {fmt(p['y0'])},   "
                        f"t ∈ [{fmt(p['t0'])}, {fmt(p['tf'])}]"),
           ("Discretización", f"h = {fmt(h)}  →  {n} pasos"),
           ("Orden del error global", orden_txt)]
    if err is not None:
        exacto = float(p["ex"](ts[-1])[0])
        det.append(("Comparación con la solución exacta",
                    f"y({fmt(ts[-1])}) exacta = {fmt(exacto, 10)}\n"
                    f"|error| en t final = {err[-1]:.3e}\n"
                    f"|error| máximo en los nodos = {np.max(err):.3e}"))
    return det


# ═════════════════════════════════════════════════════════════════════════════
# C) CAPA DE SERVICIO (lo que llama la interfaz)
# ═════════════════════════════════════════════════════════════════════════════


def ejecutar_euler(v):
    p = _leer_problema(v)
    h, n = _leer_paso(v, p)
    ts, ys, hs, ks = _ejecutar_seguro(euler, p["f"], p["t0"], p["y0"], p["tf"], h)
    err = _errores(p, ts, ys)

    cols, filas = _tabla_paso_fijo(ts, ys, hs, ["f(tᵢ, yᵢ)"], [[k] for k in ks], err)
    ejemplo = _ejemplo_base(p) + (
        f"ts, ys, hs, pendientes = euler(f, t0, y0, tf, {h!r})\n"
        f"print('y(tf) ≈', ys[-1])\n")
    return ResultadoMetodo(
        titulo="Método de Euler",
        columnas=cols, filas=filas,
        dibujar=lambda ax: _dibujar_edo(ax, p, ts, ys, "Método de Euler"),
        resultado_principal=f"y({fmt(ts[-1])}) ≈ {fmt(ys[-1], 10)}",
        detalles=_detalles_comunes(p, ts, ys, h, n, "O(h)  (método de orden 1)", err),
        codigo=armar_codigo([euler], ejemplo),
    )


def ejecutar_taylor(v):
    p = _leer_problema(v)
    h, n = _leer_paso(v, p)
    try:
        orden = int(str(v.get("orden", "")).strip())
    except ValueError as exc:
        raise ErrorEntrada("El orden de Taylor debe ser un entero (2, 3 o 4).") from exc
    if not 1 <= orden <= 6:
        raise ErrorEntrada("El orden de Taylor debe estar entre 1 y 6.")

    ders = derivadas_totales(p["expr"], _T, _Y, orden)           # símbolos con sympy
    derivs = [_funcion_numerica(d) for d in ders]                 # -> funciones numéricas
    ts, ys, hs, valores = _ejecutar_seguro(taylor, derivs, p["t0"], p["y0"], p["tf"], h)
    err = _errores(p, ts, ys)

    etiquetas = ["f", "f′", "f″", "f‴"] + [f"D^{k}f" for k in range(4, 12)]
    cols, filas = _tabla_paso_fijo(ts, ys, hs, etiquetas[:orden], valores, err)

    lineas = []
    for k, d in enumerate(ders):
        try:
            d = sp.simplify(d)
        except Exception:
            pass
        lineas.append(f"{etiquetas[k]}(t, y) = {sp.sstr(d)}")
    detalles = _detalles_comunes(p, ts, ys, h, n, f"O(h^{orden})  (Taylor de orden {orden})", err)
    detalles.insert(1, ("Derivadas totales (sympy)", "\n".join(lineas)))
    detalles.insert(2, ("Fórmula", "yᵢ₊₁ = yᵢ + " + " + ".join(
        f"h{'^' + str(k + 1) if k else ''}/{math.factorial(k + 1)}·{etiquetas[k]}"
        if k else "h·f" for k in range(orden))))

    ejemplo = _ejemplo_base(p) + (
        f"ds = derivadas_totales(sp.sympify(\"{p['expr_txt']}\"), t, y, {orden})\n"
        f"derivs = [sp.lambdify((t, y), g, 'numpy') for g in ds]\n"
        f"ts, ys, hs, D = taylor(derivs, t0, y0, tf, {h!r})\n"
        f"print('y(tf) ≈', ys[-1])\n")
    return ResultadoMetodo(
        titulo=f"Taylor de orden {orden}",
        columnas=cols, filas=filas,
        dibujar=lambda ax: _dibujar_edo(ax, p, ts, ys, f"Método de Taylor de orden {orden}"),
        resultado_principal=f"y({fmt(ts[-1])}) ≈ {fmt(ys[-1], 10)}",
        detalles=detalles,
        codigo=armar_codigo([derivadas_totales, taylor], ejemplo),
    )


def ejecutar_runge_kutta(v):
    p = _leer_problema(v)
    h, n = _leer_paso(v, p)
    variante = (v.get("variante") or "").strip()
    if variante not in TABLEROS:
        raise ErrorEntrada(f"Variante de Runge-Kutta desconocida: «{variante}».")
    A, b, c = cargar_tablero(variante)
    orden = TABLEROS[variante]["orden"]

    ts, ys, hs, K = _ejecutar_seguro(rk_explicito, p["f"], p["t0"], p["y0"], p["tf"], h, A, b, c)
    err = _errores(p, ts, ys)
    cols, filas = _tabla_paso_fijo(ts, ys, hs, [f"k{j + 1}" for j in range(len(b))], K, err)

    detalles = _detalles_comunes(p, ts, ys, h, n, f"O(h^{orden})  ({variante})", err)
    detalles.insert(1, ("Tablero de Butcher", TABLEROS[variante]["texto"]))

    ejemplo = _ejemplo_base(p) + TABLEROS[variante]["texto"] + (
        f"\nts, ys, hs, K = rk_explicito(f, t0, y0, tf, {h!r}, A, b, c)\n"
        f"print('y(tf) ≈', ys[-1])\n")
    return ResultadoMetodo(
        titulo=f"Runge-Kutta ({variante})",
        columnas=cols, filas=filas,
        dibujar=lambda ax: _dibujar_edo(ax, p, ts, ys, f"Runge-Kutta: {variante}"),
        resultado_principal=f"y({fmt(ts[-1])}) ≈ {fmt(ys[-1], 10)}",
        detalles=detalles,
        codigo=armar_codigo([rk_explicito], ejemplo),
    )


def ejecutar_rkf45(v):
    p = _leer_problema(v)
    h0 = parsear_numero(v.get("h"), "Paso inicial h₀")
    tol = parsear_numero(v.get("tol"), "Tolerancia")
    if h0 <= 0:
        raise ErrorEntrada("«Paso inicial h₀» debe ser positivo.")
    if tol <= 0:
        raise ErrorEntrada("«Tolerancia» debe ser positiva.")

    ts, ys, reg = _ejecutar_seguro(rkf45, p["f"], p["t0"], p["y0"], p["tf"], h0, tol)
    err_nodos = _errores(p, ts, ys)

    cols = (["n", "tₙ", "yₙ", "h"] + [f"k{j}" for j in range(1, 7)]
            + ["y₄ (orden 4)", "y₅ (orden 5)", "|y₅ − y₄|", "Estado", "h siguiente"])
    if p["ex"] is not None:
        cols.append("|Error real| (y₅)")
    filas = []
    for idx, (t, y, h, k, y4, y5, e, ok, h_sig) in enumerate(reg, 1):
        fila = [str(idx), fmt(t), fmt(y), fmt(h)] + [fmt(x) for x in k]
        fila += [fmt(y4), fmt(y5), f"{e:.3e}", "✔ aceptado" if ok else "✘ rechazado", fmt(h_sig)]
        if p["ex"] is not None:
            fila.append(f"{abs(float(p['ex'](t + h)[0]) - y5):.3e}" if ok else "")
        filas.append(fila)

    aceptados = [r for r in reg if r[7]]
    rechazados = len(reg) - len(aceptados)
    pasos = [r[2] for r in aceptados]
    detalles = [
        ("Problema", f"y' = {p['expr_txt']},   y({fmt(p['t0'])}) = {fmt(p['y0'])},   "
                     f"t ∈ [{fmt(p['t0'])}, {fmt(p['tf'])}]"),
        ("Control de paso", f"tolerancia = {tol:g},  h₀ = {fmt(h0)}\n"
                            "h_nuevo = h·min(5, max(0.1, 0.9·(tol/|y₅−y₄|)^(1/5)))"),
        ("Resumen", f"pasos aceptados = {len(aceptados)},  rechazados = {rechazados}\n"
                    f"h mínimo = {fmt(min(pasos))},  h máximo = {fmt(max(pasos))}\n"
                    f"error local máximo aceptado = {max(r[6] for r in aceptados):.3e}"),
    ]
    if err_nodos is not None:
        exacto = float(p["ex"](ts[-1])[0])
        detalles.append(("Comparación con la solución exacta",
                         f"y({fmt(ts[-1])}) exacta = {fmt(exacto, 10)}\n"
                         f"|error| en t final = {err_nodos[-1]:.3e}\n"
                         f"|error| máximo en los nodos = {np.max(err_nodos):.3e}"))

    ejemplo = _ejemplo_base(p) + (
        f"ts, ys, registros = rkf45(f, t0, y0, tf, h0={h0!r}, tol={tol!r})\n"
        f"print('y(tf) ≈', ys[-1], ' con', len(ts) - 1, 'pasos aceptados')\n")
    return ResultadoMetodo(
        titulo="Runge-Kutta-Fehlberg (RKF45)",
        columnas=cols, filas=filas,
        dibujar=lambda ax: _dibujar_edo(ax, p, ts, ys, "RKF45 (paso adaptativo)"),
        resultado_principal=f"y({fmt(ts[-1])}) ≈ {fmt(ys[-1], 10)}",
        detalles=detalles,
        codigo=armar_codigo([rkf45], ejemplo),
        notas=([f"{rechazados} paso(s) fueron rechazados y recalculados con un h menor."]
               if rechazados else []),
    )