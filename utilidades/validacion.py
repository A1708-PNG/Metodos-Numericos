"""
utilidades/validacion.py
Lectura y validación de entradas de texto de la interfaz.
Todas las funciones lanzan ErrorEntrada con un mensaje claro para el usuario.
"""
import math
import re

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

_TRANSFORMACIONES = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,  # permite escribir x^2 en lugar de x**2
)

_FUNCIONES = {
    "pi": sp.pi, "e": sp.E,
    "sen": sp.sin, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "ln": sp.log, "log": sp.log,
    "sqrt": sp.sqrt, "raiz": sp.sqrt, "abs": sp.Abs,
}


class ErrorEntrada(ValueError):
    """Error de validación mostrado tal cual al usuario."""


def parsear_expresion(texto, nombre, variables=("x",)):
    """Convierte texto en una expresión de sympy. Solo admite las variables dadas."""
    texto = (texto or "").strip()
    if not texto:
        raise ErrorEntrada(f"El campo «{nombre}» está vacío.")
    simbolos = {v: sp.Symbol(v) for v in variables}
    try:
        expr = sp.sympify(parse_expr(
            texto,
            local_dict={**_FUNCIONES, **simbolos},
            transformations=_TRANSFORMACIONES,
        ))
    except Exception as exc:  # sintaxis inválida, paréntesis sin cerrar, etc.
        raise ErrorEntrada(
            f"Sintaxis inválida en «{nombre}»: «{texto}» ({exc.__class__.__name__})."
        ) from exc
    desconocidas = expr.free_symbols - set(simbolos.values())
    if desconocidas:
        nombres = ", ".join(sorted(str(s) for s in desconocidas))
        permitidas = ", ".join(variables) if variables else "ninguna"
        raise ErrorEntrada(
            f"«{nombre}» usa símbolos no permitidos ({nombres}). Variables válidas: {permitidas}."
        )
    return expr


def _a_float(expr, nombre):
    try:
        valor = float(expr)
    except (TypeError, ValueError) as exc:
        raise ErrorEntrada(f"«{nombre}» no es un número real válido.") from exc
    if not math.isfinite(valor):
        raise ErrorEntrada(f"«{nombre}» debe ser un número finito.")
    return valor


def parsear_numero(texto, nombre):
    """Un número real. Acepta expresiones constantes: pi/2, sqrt(2), 1e-3..."""
    return _a_float(parsear_expresion(texto, nombre, variables=()), nombre)


def parsear_lista(texto, nombre):
    """Lista de reales separada por comas/punto y coma (o por espacios si no hay comas)."""
    texto = (texto or "").strip()
    if not texto:
        raise ErrorEntrada(f"El campo «{nombre}» está vacío.")
    if re.search(r"[;,]", texto):
        partes = [p.strip() for p in re.split(r"[;,]", texto)]
    else:
        partes = texto.split()
    if any(p == "" for p in partes):
        raise ErrorEntrada(f"«{nombre}» tiene un elemento vacío (¿coma de más?).")
    return [parsear_numero(p, f"{nombre} (elemento {k})") for k, p in enumerate(partes, 1)]


def validar_puntos(xs, *series, minimo=2):
    """
    Comprueba que xs y cada serie tengan la misma longitud y que los nodos sean
    distintos. Devuelve (xs, *series) ordenadas por x creciente.
    """
    n = len(xs)
    if n < minimo:
        raise ErrorEntrada(f"Se necesitan al menos {minimo} nodos (ingresaste {n}).")
    for s in series:
        if len(s) != n:
            raise ErrorEntrada(
                f"Cantidad de datos distinta: hay {n} nodos x pero otro campo tiene {len(s)} valores."
            )
    if len(set(xs)) != n:
        raise ErrorEntrada("Los nodos x deben ser distintos (hay valores repetidos).")
    orden = sorted(range(n), key=lambda i: xs[i])
    return tuple([serie[i] for i in orden] for serie in (xs,) + series)


def evaluar_seguro(expr, simbolo, valor, nombre="f"):
    """Evalúa expr en simbolo=valor y garantiza un real finito."""
    try:
        r = complex(expr.subs(simbolo, valor).evalf())
    except (TypeError, ValueError) as exc:
        raise ErrorEntrada(f"«{nombre}» no está definida en {simbolo} = {valor:g}.") from exc
    if abs(r.imag) > 1e-12 or not math.isfinite(r.real):
        raise ErrorEntrada(f"«{nombre}» no da un real finito en {simbolo} = {valor:g}.")
    return r.real