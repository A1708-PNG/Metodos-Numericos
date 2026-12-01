import inspect
import customtkinter as ctk
from utilidades.parser import texto_a_funcion, derivar_texto
from interfaz.widgets import Tabla, Grafica, VisorCodigo, Arbol, formato
import tkinter as tk
import traceback
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence
from interfaz.vista_resultado import VistaResultado
from utilidades.resultado import ResultadoMetodo
from utilidades.validacion import ErrorEntrada
from metodos.edo import TABLEROS  # o desde metodos.runge_kutta si ahí está
from metodos.interpolacion import (
    ejecutar_hermite,
    ejecutar_lagrange,
    ejecutar_newton,
    ejecutar_spline,
)
from metodos.edo import (
    ejecutar_euler,
    ejecutar_taylor,
    ejecutar_runge_kutta,
    ejecutar_rkf45,
)

class PanelMetodo(ctk.CTkFrame):
    def __init__(self, master, metodos):
        super().__init__(master, fg_color="transparent")
        self.metodos = metodos
        self.entradas = {}

        izquierda = ctk.CTkFrame(self, width=280)
        izquierda.pack(side="left", fill="y", padx=10, pady=10)

        ctk.CTkLabel(izquierda, text="Método").pack(anchor="w", padx=10, pady=(10, 0))
        self.selector = ctk.CTkOptionMenu(izquierda, values=list(metodos),
                                          command=self.cambiar_metodo)
        self.selector.pack(fill="x", padx=10, pady=5)

        self.zona_campos = ctk.CTkFrame(izquierda, fg_color="transparent")
        self.zona_campos.pack(fill="x")

        ctk.CTkButton(izquierda, text="Calcular", command=self.calcular).pack(
            fill="x", padx=10, pady=(15, 5))
        ctk.CTkButton(izquierda, text="Limpiar", fg_color="gray",
                      command=self.limpiar).pack(fill="x", padx=10, pady=5)

        self.mensaje = ctk.CTkLabel(izquierda, text="", text_color="#e05555",
                                    wraplength=240, justify="left")
        self.mensaje.pack(fill="x", padx=10, pady=10)

        self.resultados = ctk.CTkTabview(self)
        self.resultados.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        for nombre in ["Tabla", "Gráfica", "Resultado", "Código"]:
            self.resultados.add(nombre)

        self.tabla = Tabla(self.resultados.tab("Tabla"))
        self.tabla.pack(fill="both", expand=True)
        self.grafica = Grafica(self.resultados.tab("Gráfica"))
        self.grafica.pack(fill="both", expand=True)
        self.texto_resultado = ctk.CTkLabel(self.resultados.tab("Resultado"), text="",
                                            font=("", 18), justify="left")
        self.texto_resultado.pack(pady=30)
        self.codigo = VisorCodigo(self.resultados.tab("Código"))
        self.codigo.pack(fill="both", expand=True)
        self.arbol = None   # la pestaña Árbol solo aparece en los métodos que la usan

        self.cambiar_metodo(self.selector.get())

    def _pestana_arbol(self, mostrar):
        if mostrar and self.arbol is None:
            self.resultados.add("Árbol")
            self.arbol = Arbol(self.resultados.tab("Árbol"))
            self.arbol.pack(fill="both", expand=True)
        elif not mostrar and self.arbol is not None:
            self.resultados.delete("Árbol")
            self.arbol = None

    def cambiar_metodo(self, nombre):
        self._pestana_arbol(self.metodos[nombre].get("arbol", False))
        for w in self.zona_campos.winfo_children():
            w.destroy()
        self.entradas = {}
        for campo, ejemplo in self.metodos[nombre]["campos"].items():
            ctk.CTkLabel(self.zona_campos, text=campo).pack(anchor="w", padx=10, pady=(8, 0))
            entrada = ctk.CTkEntry(self.zona_campos)
            entrada.insert(0, ejemplo)
            entrada.pack(fill="x", padx=10)
            self.entradas[campo] = entrada
        self.limpiar()

    def leer_valores(self):
        # La llave de cada valor es la primera palabra del campo: "f'(x) (opcional)" -> "f'(x)"
        valores = {}
        for campo, entrada in self.entradas.items():
            clave = campo.split()[0]
            texto = entrada.get().strip()

            if clave == "f'(x)" and texto == "":
                # Derivada automática: se calcula con SymPy y se muestra en el campo
                texto = derivar_texto(self.entradas["f(x)"].get().strip())
                entrada.insert(0, texto)

            if texto == "":
                if "opcional" in campo:
                    valores[clave] = None
                    continue
                raise ValueError(f"Falta llenar el campo '{campo}'")

            if clave.endswith("(x)"):
                valores[clave] = texto_a_funcion(texto)
            else:
                try:
                    valores[clave] = float(texto)
                except ValueError:
                    raise ValueError(f"El campo '{campo}' debe ser un número")
        return valores

    def calcular(self):
        self.limpiar()
        nombre = self.selector.get()
        info = self.metodos[nombre]
        try:
            valores = self.leer_valores()
            res = info["funcion"](*valores.values())
        except ValueError as e:
            self.mensaje.configure(text=str(e))
            return
        except Exception as e:
            self.mensaje.configure(text=f"Error: {e}")
            return

        self.tabla.mostrar(res["columnas"], res["tabla"],
                           res.get("signo", []), res.get("resaltar", []))

        r = res["resultado"]
        if isinstance(r, list):
            lineas = ["Raíces:"] + [f"   x{i + 1} = {formato(z)}" for i, z in enumerate(r)]
        else:
            lineas = [f"Resultado: {formato(r)}"]
        lineas.append(f"Error: {res['error']:.3e}")
        if "iteraciones" in res:
            lineas.append(f"Iteraciones: {res['iteraciones']}")
        if "estado" in res:
            lineas.append(f"Estado: {res['estado']}")
        if res.get("extra"):
            lineas += [""] + res["extra"]
        self.texto_resultado.configure(text="\n".join(lineas))

        self.codigo.mostrar(inspect.getsource(info["funcion"]))

        try:
            self.graficar(valores, res, nombre)
        except Exception:
            pass  # si la gráfica falla, los demás resultados se siguen viendo

        if self.arbol is not None and "nodos" in res:
            self.arbol.dibujar(res["nodos"], res["niveles_arbol"], nombre)

    def graficar(self, valores, res, nombre):
        r = res["resultado"]
        if res.get("tipo") == "derivada":
            self.grafica.graficar_derivada(valores["f(x)"], res["x0"], res["puntos"],
                                           r, res["exacta"], nombre)
        elif res.get("tipo") == "integral":
            self.grafica.graficar_integral(valores["f(x)"], res["piezas"], nombre)
        elif "f(x)" in valores:
            lista = r if isinstance(r, list) else [r]
            marcas = [complex(z).real for z in lista if abs(complex(z).imag) < 1e-9]
            if "rango" in res:
                a, b = res["rango"]
            elif valores.get("a") is not None and valores.get("b") is not None:
                a, b = valores["a"], valores["b"]
            elif marcas:
                a, b = min(marcas) - 2, max(marcas) + 2
            else:
                a, b = -5, 5
            self.grafica.graficar_funcion(valores["f(x)"], a, b, marcas, nombre,
                                          res.get("lineas"), res.get("intervalo"))
        elif "g(x)" in valores:
            self.grafica.graficar_punto_fijo(valores["g(x)"], r, nombre,
                                             res.get("rango"), res.get("lineas"))

    def limpiar(self):
        self.tabla.limpiar()
        self.grafica.limpiar()
        self.texto_resultado.configure(text="")
        self.codigo.mostrar("")
        self.mensaje.configure(text="")
        if self.arbol is not None:
            self.arbol.limpiar()


@dataclass
class Campo:
    clave: str                                  # clave en el dict que recibe ejecutar()
    etiqueta: str
    defecto: str = ""                           # valor de ejemplo precargado
    opciones: Optional[Sequence[str]] = None    # si existe -> menú desplegable
    ayuda: str = ""


@dataclass
class MetodoUI:
    nombre: str
    campos: List[Campo]
    ejecutar: Callable[[Dict[str, str]], ResultadoMetodo]
    descripcion: str = ""


class PanelModulo(ctk.CTkFrame):
    ANCHO_LATERAL = 270

    def __init__(self, master, metodos: List[MetodoUI]):
        super().__init__(master, fg_color="transparent")
        self._metodos = {m.nombre: m for m in metodos}
        self._actual = metodos[0]
        self._vars: Dict[str, tk.StringVar] = {}
        self._memoria: Dict[str, Dict[str, str]] = {}   # valores por método al cambiar de uno a otro

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        lateral = ctk.CTkScrollableFrame(self, width=self.ANCHO_LATERAL, fg_color="transparent")
        lateral.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        ctk.CTkLabel(lateral, text="Método", anchor="w").pack(fill="x")
        self._selector = ctk.CTkOptionMenu(lateral, values=list(self._metodos),
                                           command=self._cambiar_metodo)
        self._selector.pack(fill="x", pady=(2, 4))
       # self._lbl_desc = ctk.CTkLabel(lateral, text="", anchor="w", justify="left",
       #                               wraplength=self.ANCHO_LATERAL - 30, text_color="gray",
       #                               font=ctk.CTkFont(size=11))
       # self._lbl_desc.pack(fill="x")

        self._marco_campos = ctk.CTkFrame(lateral, fg_color="transparent")
        self._marco_campos.pack(fill="x", pady=(4, 8))

        ctk.CTkButton(lateral, text="Calcular", command=self.calcular).pack(fill="x", pady=(6, 4))
        fila = ctk.CTkFrame(lateral, fg_color="transparent")
        fila.pack(fill="x")
        fila.grid_columnconfigure((0, 1), weight=1)
        #ctk.CTkButton(fila, text="Ejemplo", fg_color="#5b7083", hover_color="#46586a",
        #              command=self.cargar_ejemplo).grid(row=0, column=0, sticky="ew", padx=(0, 3))
        ctk.CTkButton(fila, text="Limpiar", fg_color="gray50", hover_color="gray35",
                      command=self.limpiar).grid(row=0, column=1, sticky="ew", padx=(3, 0))

        self._lbl_error = ctk.CTkLabel(lateral, text="", anchor="w", justify="left",
                                       wraplength=self.ANCHO_LATERAL - 30, text_color="#d9534f")
        self._lbl_error.pack(fill="x", pady=(10, 0))

        self.vista = VistaResultado(self)
        self.vista.grid(row=0, column=1, sticky="nsew")

        self._construir_campos()

    # ── campos dinámicos ────────────────────────────────────────────────────
    def _construir_campos(self):
        metodo = self._actual
        for w in self._marco_campos.winfo_children():
            w.destroy()
        self._vars = {}
        guardado = self._memoria.get(metodo.nombre, {})
        self._lbl_desc.configure(text=metodo.descripcion)

        for campo in metodo.campos:
            ctk.CTkLabel(self._marco_campos, text=campo.etiqueta, anchor="w").pack(fill="x", pady=(8, 0))
            var = tk.StringVar(value=guardado.get(campo.clave, campo.defecto))
            if campo.opciones:
                widget = ctk.CTkOptionMenu(self._marco_campos, values=list(campo.opciones),
                                           variable=var)
            else:
                widget = ctk.CTkEntry(self._marco_campos, textvariable=var)
                widget.bind("<Return>", lambda _e: self.calcular())
            widget.pack(fill="x")
            #if campo.ayuda:
            #    ctk.CTkLabel(self._marco_campos, text=campo.ayuda, anchor="w", justify="left",
            #                 wraplength=self.ANCHO_LATERAL - 30, text_color="gray",
            #                 font=ctk.CTkFont(size=11)).pack(fill="x")
            self._vars[campo.clave] = var

    def _cambiar_metodo(self, nombre):
        self._memoria[self._actual.nombre] = {k: v.get() for k, v in self._vars.items()}
        self._actual = self._metodos[nombre]
        self._lbl_error.configure(text="")
        self._construir_campos()
        self.vista.limpiar()

    # ── acciones ────────────────────────────────────────────────────────────
    def calcular(self):
        self._lbl_error.configure(text="")
        valores = {k: v.get() for k, v in self._vars.items()}
        try:
            resultado = self._actual.ejecutar(valores)
        except ErrorEntrada as exc:
            self._mostrar_error(str(exc))
            return
        except ArithmeticError as exc:
            self._mostrar_error(f"Error numérico: {exc}")
            return
        except Exception as exc:  # error inesperado: se informa y se deja el detalle en consola
            traceback.print_exc()
            self._mostrar_error(f"Error inesperado ({exc.__class__.__name__}): {exc}")
            return
        self.vista.mostrar(resultado)

    def cargar_ejemplo(self):
        self._memoria.pop(self._actual.nombre, None)
        self._lbl_error.configure(text="")
        self._construir_campos()

    def limpiar(self):
        for campo in self._actual.campos:
            if not campo.opciones:
                self._vars[campo.clave].set("")
        self._lbl_error.configure(text="")
        self.vista.limpiar()

    def _mostrar_error(self, texto):
        self._lbl_error.configure(text="⚠ " + texto)


_AYUDA_LISTA = "Separados por coma. Acepta expresiones: pi/2, sqrt(2)…"

METODOS_INTERPOLACION = [
    MetodoUI(
        nombre="Diferencias divididas de Newton",
        descripcion="Polinomio en forma de Newton a partir de la tabla de diferencias divididas.",
        ejecutar=ejecutar_newton,
        campos=[
            Campo("xs", "Nodos x", "1, 2, 4, 5", ayuda=_AYUDA_LISTA),
            Campo("ys", "Valores y", "1, 8, 64, 125"),
            Campo("x_eval", "Evaluar en x =", "3"),
        ],
    ),
    MetodoUI(
        nombre="Interpolación de Lagrange",
        descripcion="Polinomio como suma de yᵢ·Lᵢ(x) con los polinomios base de Lagrange.",
        ejecutar=ejecutar_lagrange,
        campos=[
            Campo("xs", "Nodos x", "1, 2, 4, 5", ayuda=_AYUDA_LISTA),
            Campo("ys", "Valores y", "1, 8, 64, 125"),
            Campo("x_eval", "Evaluar en x =", "3"),
        ],
    ),
    MetodoUI(
        nombre="Interpolación de Hermite",
        descripcion="Ajusta valores y pendientes en cada nodo (grado ≤ 2n−1).",
        ejecutar=ejecutar_hermite,
        campos=[
            Campo("xs", "Nodos x", "0, 1, 2", ayuda=_AYUDA_LISTA),
            Campo("ys", "Valores y", "0, 1, 8"),
            Campo("dys", "Derivadas y'", "0, 3, 12"),
            Campo("fx", "f(x) (opcional)", "",
                  ayuda="Si lo escribes (ej. x^3), y e y' se calculan automáticamente con sympy "
                        "y se ignoran los dos campos anteriores."),
            Campo("x_eval", "Evaluar en x =", "1.5"),
        ],
    ),
    MetodoUI(
        nombre="Trazadores cúbicos (Splines)",
        descripcion="Un polinomio cúbico por tramo, con S, S' y S'' continuas.",
        ejecutar=ejecutar_spline,
        campos=[
            Campo("xs", "Nodos x", "0, 1, 2, 3, 4", ayuda=_AYUDA_LISTA),
            Campo("ys", "Valores y", "0, 0.8415, 0.9093, 0.1411, -0.7568"),
            Campo("frontera", "Condición de frontera", "Natural",
                  opciones=("Natural", "Sujeto")),
            Campo("dfa", "f'(x₀) (solo sujeto)", "1"),
            Campo("dfb", "f'(xₙ) (solo sujeto)", "-0.6536"),
            Campo("x_eval", "Evaluar en x =", "2.5"),
        ],
    ),
]


class PanelInterpolacion(PanelModulo):
    def __init__(self, master):
        super().__init__(master, METODOS_INTERPOLACION)


# Valores de ejemplo (y' = y - t² + 1, y(0) = 0.5, solución exacta conocida)
_F = "y - t^2 + 1"
_EXACTA = "(t+1)^2 - 0.5*exp(t)"


def _campos_edo(extra_antes_de_h=(), h=("Paso h", "0.2"), extra_despues_de_h=()):
    """Campos comunes del problema de valor inicial; cada método añade los suyos."""
    return [
        Campo("f", "f(t, y)   [ y' = f(t, y) ]", _F),
        Campo("t0", "t₀", "0"),
        Campo("y0", "y(t₀)", "0.5"),
        Campo("tf", "t final", "2"),
        *extra_antes_de_h,
        Campo("h", h[0], h[1]),
        *extra_despues_de_h,
        Campo("exacta", "Solución exacta y(t) (opcional)", _EXACTA),
    ]


METODOS_EDO = [
    MetodoUI(
        nombre="Método de Euler",
        descripcion="y₍ᵢ₊₁₎ = yᵢ + h·f(tᵢ, yᵢ). Orden 1.",
        ejecutar=ejecutar_euler,
        campos=_campos_edo(),
    ),
    MetodoUI(
        nombre="Taylor de orden superior",
        descripcion="Usa derivadas totales de f calculadas con sympy.",
        ejecutar=ejecutar_taylor,
        campos=_campos_edo(extra_antes_de_h=[
            Campo("orden", "Orden de Taylor", "3", opciones=("2", "3", "4"))]),
    ),
    MetodoUI(
        nombre="Runge-Kutta",
        descripcion="Métodos explícitos definidos por su tablero de Butcher.",
        ejecutar=ejecutar_runge_kutta,
        campos=_campos_edo(extra_antes_de_h=[
            Campo("variante", "Variante", "RK4 · Clásico", opciones=tuple(TABLEROS))]),
    ),
    MetodoUI(
        nombre="Runge-Kutta-Fehlberg (RKF45)",
        descripcion="Paso adaptativo con estimación de error |y₅ − y₄|.",
        ejecutar=ejecutar_rkf45,
        campos=_campos_edo(h=("Paso inicial h₀", "0.5"),
                           extra_despues_de_h=[Campo("tol", "Tolerancia", "1e-5")]),
    ),
]


class PanelEDO(PanelModulo):
    def __init__(self, master):
        super().__init__(master, METODOS_EDO)
