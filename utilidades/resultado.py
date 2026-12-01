"""
utilidades/resultado.py
Contenedor común de salida para TODOS los métodos (Interpolación y EDO).
La vista (interfaz/vista_resultado.py) solo sabe mostrar este objeto, así que
cualquier método nuevo se integra devolviendo un ResultadoMetodo.
"""
from dataclasses import dataclass, field
from typing import Callable, List, Tuple


@dataclass
class ResultadoMetodo:
    titulo: str                              # nombre del método
    columnas: List[str]                      # 1) encabezados de la tabla
    filas: List[List[str]]                   #    filas ya formateadas como texto
    dibujar: Callable                        # 2) función dibujar(ax) -> None (Matplotlib)
    resultado_principal: str                 # 3) resultado destacado (ej. "P(3) = 27")
    detalles: List[Tuple[str, str]] = field(default_factory=list)  # (etiqueta, texto)
    codigo: str = ""                         # 4) código fuente del algoritmo ejecutado
    notas: List[str] = field(default_factory=list)                 # advertencias