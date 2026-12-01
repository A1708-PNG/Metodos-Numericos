from metodos.hermite import ejecutar_hermite, hermite
from metodos.lagrange import ejecutar_lagrange, lagrange
from metodos.newton import ejecutar_newton, newton_dd
from metodos.spline import (
    ejecutar_spline,
    evaluar_spline,
    resolver_gauss,
    spline_cubico,
)

__all__ = [
    "ejecutar_hermite", "hermite",
    "ejecutar_lagrange", "lagrange",
    "ejecutar_newton", "newton_dd",
    "ejecutar_spline", "spline_cubico", "evaluar_spline", "resolver_gauss",
]