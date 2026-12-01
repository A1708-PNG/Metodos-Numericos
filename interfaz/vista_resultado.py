import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from utilidades.resultado import ResultadoMetodo

PESTANAS = ("Tabla", "Gráfica", "Resultado", "Código")
COLOR_ENCABEZADO = "#1f6aa5"
FILA_PAR, FILA_IMPAR = "#ffffff", "#eef3f8"


class VistaResultado(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._res = None

        self._selector = ctk.CTkSegmentedButton(
            self, values=list(PESTANAS), command=self._mostrar_pestana)
        self._selector.grid(row=0, column=0, pady=(0, 8))

        contenedor = ctk.CTkFrame(self, fg_color="transparent")
        contenedor.grid(row=1, column=0, sticky="nsew")
        contenedor.grid_columnconfigure(0, weight=1)
        contenedor.grid_rowconfigure(0, weight=1)

        self._pestanas = {
            "Tabla": self._crear_tabla(contenedor),
            "Gráfica": self._crear_grafica(contenedor),
            "Resultado": self._crear_resultado(contenedor),
            "Código": self._crear_codigo(contenedor),
        }
        for marco in self._pestanas.values():
            marco.grid(row=0, column=0, sticky="nsew")
        self._selector.set("Tabla")
        self._mostrar_pestana("Tabla")

    # ── construcción de cada pestaña ────────────────────────────────────────
    def _crear_tabla(self, padre):
        marco = ctk.CTkFrame(padre, fg_color="transparent")
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)

        # Nota: 'clam' es el tema ttk que respeta el color de los encabezados.
        # Solo afecta a widgets ttk; los de customtkinter se dibujan por su cuenta.
        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure("Met.Treeview", rowheight=28, font=("Segoe UI", 11),
                         background="#ffffff", fieldbackground="#ffffff",
                         foreground="#111111", bordercolor="#9aa5b1")
        estilo.map("Met.Treeview", background=[("selected", "#cfe3f5")],
                   foreground=[("selected", "#000000")])
        estilo.configure("Met.Treeview.Heading", background=COLOR_ENCABEZADO,
                         foreground="white", font=("Segoe UI", 11, "bold"),
                         relief="flat", padding=6)
        estilo.map("Met.Treeview.Heading", background=[("active", "#2a7bbd")])

        self._tabla = ttk.Treeview(marco, style="Met.Treeview", show="headings",
                                   selectmode="browse")
        sy = ttk.Scrollbar(marco, orient="vertical", command=self._tabla.yview)
        sx = ttk.Scrollbar(marco, orient="horizontal", command=self._tabla.xview)
        self._tabla.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self._tabla.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        self._tabla.tag_configure("par", background=FILA_PAR)
        self._tabla.tag_configure("impar", background=FILA_IMPAR)
        return marco

    def _crear_grafica(self, padre):
        marco = ctk.CTkFrame(padre, fg_color="transparent")
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        self._fig = Figure(figsize=(6, 4), dpi=100)
        self._ax = self._fig.add_subplot(111)
        self._canvas = FigureCanvasTkAgg(self._fig, master=marco)
        self._canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        barra = NavigationToolbar2Tk(self._canvas, marco, pack_toolbar=False)
        barra.update()
        barra.grid(row=1, column=0, sticky="ew")
        return marco

    def _crear_resultado(self, padre):
        marco = ctk.CTkFrame(padre, fg_color="transparent")
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(1, weight=1)

        tarjeta = ctk.CTkFrame(marco, corner_radius=12, fg_color=("#d6e8f7", "#1f3b57"))
        tarjeta.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(tarjeta, text="RESULTADO FINAL", anchor="w",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=("#1f6aa5", "#8fc1ec")).pack(fill="x", padx=16, pady=(10, 0))
        self._lbl_principal = ctk.CTkLabel(
            tarjeta, text="—", anchor="w", justify="left",
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"))
        self._lbl_principal.pack(fill="x", padx=16, pady=(0, 12))
        tarjeta.bind("<Configure>",
                     lambda e: self._lbl_principal.configure(wraplength=max(e.width - 40, 100)))

        self._txt_detalles = ctk.CTkTextbox(marco, wrap="word",
                                            font=ctk.CTkFont(family="Consolas", size=13))
        self._txt_detalles.grid(row=1, column=0, sticky="nsew")
        ctk.CTkButton(marco, text="Copiar resultado", width=150,
                      command=self._copiar_resultado).grid(row=2, column=0, sticky="e", pady=(8, 0))
        return marco

    def _crear_codigo(self, padre):
        marco = ctk.CTkFrame(padre, fg_color="transparent")
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        self._txt_codigo = ctk.CTkTextbox(marco, wrap="none",
                                          font=ctk.CTkFont(family="Consolas", size=13))
        self._txt_codigo.grid(row=0, column=0, sticky="nsew")
        ctk.CTkButton(marco, text="Copiar código", width=150,
                      command=lambda: self._copiar(self._txt_codigo.get("1.0", "end").rstrip())
                      ).grid(row=1, column=0, sticky="e", pady=(8, 0))
        return marco

    # ── API pública ─────────────────────────────────────────────────────────
    def mostrar(self, res: ResultadoMetodo):
        self._res = res
        self._llenar_tabla(res.columnas, res.filas)
        self._dibujar(res)
        self._lbl_principal.configure(text=res.resultado_principal)
        partes = [f"▸ {et}\n   {txt.replace(chr(10), chr(10) + '   ')}" for et, txt in res.detalles]
        partes += [f"⚠ {n}" for n in res.notas]
        self._set_texto(self._txt_detalles, "\n\n".join(partes))
        self._set_texto(self._txt_codigo, res.codigo)
        self._selector.set("Tabla")
        self._mostrar_pestana("Tabla")

    def limpiar(self):
        self._res = None
        self._llenar_tabla([], [])
        self._ax.clear()
        self._canvas.draw_idle()
        self._lbl_principal.configure(text="—")
        self._set_texto(self._txt_detalles, "")
        self._set_texto(self._txt_codigo, "")

    # ── internos ────────────────────────────────────────────────────────────
    def _mostrar_pestana(self, nombre):
        for clave, marco in self._pestanas.items():
            if clave == nombre:
                marco.grid()
            else:
                marco.grid_remove()

    def _llenar_tabla(self, columnas, filas):
        t = self._tabla
        t.delete(*t.get_children())
        ids = [f"c{i}" for i in range(len(columnas))]
        t["columns"] = ids
        fuente = tkfont.Font(family="Segoe UI", size=11)
        for i, (cid, nombre) in enumerate(zip(ids, columnas)):
            anchos = [fuente.measure(nombre) + 36] + [fuente.measure(str(f[i])) + 28 for f in filas]
            t.heading(cid, text=nombre)
            t.column(cid, width=min(max(anchos + [80]), 460), minwidth=60,
                     anchor="center", stretch=False)
        for k, fila in enumerate(filas):
            t.insert("", "end", values=fila, tags=("par" if k % 2 == 0 else "impar",))

    def _dibujar(self, res):
        self._ax.clear()
        try:
            res.dibujar(self._ax)
            self._ax.grid(True, alpha=0.3)
            self._fig.tight_layout()
        except Exception as exc:  # una gráfica fallida no debe tumbar la interfaz
            self._ax.clear()
            self._ax.text(0.5, 0.5, f"No se pudo graficar:\n{exc}", ha="center", va="center",
                          transform=self._ax.transAxes)
        self._canvas.draw_idle()

    @staticmethod
    def _set_texto(caja, texto):
        caja.configure(state="normal")
        caja.delete("1.0", "end")
        caja.insert("1.0", texto)
        caja.configure(state="disabled")

    def _copiar(self, texto):
        self.clipboard_clear()
        self.clipboard_append(texto)

    def _copiar_resultado(self):
        if self._res:
            cuerpo = "\n".join(f"{et}: {txt}" for et, txt in self._res.detalles)
            self._copiar(f"{self._res.resultado_principal}\n{cuerpo}")