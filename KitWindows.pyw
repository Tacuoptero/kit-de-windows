"""Kit de Windows: la ventana. El trabajo de verdad está en kit.py; las explicaciones, en programas.json."""
import ctypes
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from itertools import combinations
from pathlib import Path
from tkinter import font as tkfont
from tkinter import filedialog, messagebox, ttk

import iconos
from ajustes import Ajustes, este_windows
from formatear import ANTES, DESPUES
from kit import PORTABLE, Fallo, Kit, firmas, sitio

CONGELADO = getattr(sys, "frozen", False)
RECURSOS = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
RAIZ = Path(sys.executable).parent if CONGELADO else Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "mi kit")
FUENTE, FUERTE, FINA = "Segoe UI", "Segoe UI Semibold", "Segoe UI Light"
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
C = dict(noche="#0a1426", fondo="#0e1b33", ficha="#132443", encima="#172b50", elegido="#1f3a6b", borde="#2a4270",
         texto="#e8eef8", sec="#a6b8d6", claro="#8fb8ff", boton="#1c3158", boton_act="#26416f", apagado="#6b80a6",
         acento="#2a62d0", acento_act="#2355b8", ok="#8fd3b6", error="#ff9d94")
TEXTO_ESTADO = {"falta": ("Falta", "texto"), "viejo": ("Actualizable", "claro"), "puesto": ("Lo tienes", "sec")}


def preparar_carpeta():
    """Si el .exe está solo, crea a su lado la carpeta de datos con la lista de programas."""
    datos = RAIZ / "datos"
    datos.mkdir(parents=True, exist_ok=True)
    if not (datos / "programas.json").exists():
        shutil.copyfile(RECURSOS / "programas.json", datos / "programas.json")


def megas(tam):
    """1536000000 → «1,4 GB»."""
    m = tam / 1024 ** 2
    return f"{m / 1024:.1f} GB".replace(".", ",") if m >= 1000 else f"{m:.0f} MB" if m >= 1 else f"{max(tam / 1024, 1):.0f} KB"


def al_pasar(fila, pintar):
    """Llama a pintar(True) al entrar en la fila y a pintar(False) al salir de ella entera, no al pisar su texto."""
    def salir(ev):
        x, y = ev.x_root - fila.winfo_rootx(), ev.y_root - fila.winfo_rooty()
        if not (0 <= x < fila.winfo_width() and 0 <= y < fila.winfo_height()):
            pintar(False)
    fila.bind("<Enter>", lambda ev: pintar(True))
    fila.bind("<Leave>", salir)


class Ventana(tk.Tk):
    def __init__(self):
        super().__init__()
        self.withdraw()
        self.title("Kit de Windows")
        self.iconbitmap(default=str(RECURSOS / "icono.ico"))
        self.configure(bg=C["fondo"])
        self.k = Kit(RAIZ)
        self.ajustes = Ajustes(self.k)
        self.guardados = self.ajustes.guardados()
        self.por_nombre = {p["nombre"]: p for p in self.k.programas}
        self.e = self.winfo_fpixels("1i") / 96
        self.escala = min((100, 125, 150, 200), key=lambda x: abs(x - self.e * 100))
        self.dibujos, self.filas, self.marcas, self.motivos = {}, {}, {}, {}
        self.cola = queue.Queue()
        self.trabajando = self.parar = False
        self.actual = None
        self.paso = None    # el paso de la guía desde el que se ha abierto otra ventana
        self.portables = self.k.portables
        self.estilos()
        self.construir()
        self.refrescar(marcar=True)
        self.elegir(self.orden[0])
        ancho = min(self.px(1180), self.winfo_screenwidth() - 40)     # la medida que coge si se deja de maximizar
        alto = min(self.px(800), self.winfo_screenheight() - self.px(80))
        self.geometry(f"{ancho}x{alto}+{(self.winfo_screenwidth() - ancho) // 2}"
                      f"+{max(0, (self.winfo_screenheight() - alto) // 2 - self.px(35))}")
        self.minsize(min(self.px(1080), ancho), min(self.px(690), alto))
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.barra_oscura(self)
        self.icono_nitido()
        self.state("zoomed")
        self.lienzo.focus_set()
        self.after(100, self.atender)
        self.mirar_firmas()
        visto = self.k.datos / "bienvenida vista.txt"
        if not visto.exists():
            try:
                visto.write_text("Si borras este archivo, la explicación del principio vuelve a salir.", encoding="utf-8")
            except OSError:
                pass
            self.after(200, lambda: QueEs(self, primera=True))

    @staticmethod
    def barra_oscura(ventana):
        """Barra de título oscura y, en Windows 11, azul noche."""
        ventana.update_idletasks()
        marco = ctypes.windll.user32.GetParent(ventana.winfo_id())
        for atributo, valor in ((20, 1), (35, 0x26140A)):
            v = ctypes.c_int(valor)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(marco, atributo, ctypes.byref(v), 4)

    def icono_nitido(self):
        """La barra de tareas encoge el icono grande y lo deja borroso: se le da ya a su tamaño."""
        u = ctypes.WinDLL("user32")
        u.LoadImageW.restype = ctypes.c_void_p
        u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
        marco = u.GetParent(self.winfo_id())
        for cual, lado in ((0, 16), (1, 24)):
            icono = u.LoadImageW(None, str(RECURSOS / "icono.ico"), 1, self.px(lado), self.px(lado), 0x10)
            if icono:
                u.SendMessageW(marco, 0x80, cual, icono)

    def px(self, n):
        return round(n * self.e)

    def dibujo(self, nombre):
        if nombre not in self.dibujos:
            ruta = RECURSOS / "iconos" / str(self.escala) / f"{nombre}.png"
            n = nombre.removesuffix("_grande")
            if not ruta.exists() and n in self.por_nombre:
                ruta = self.icono_propio(n, self.px(64 if nombre != n else 24)) or ruta.with_name(
                    "programa_grande.png" if nombre != n else "programa.png")
            self.dibujos[nombre] = tk.PhotoImage(master=self, file=ruta) if ruta.exists() else ""
        return self.dibujos[nombre]

    def icono_propio(self, n, lado):
        """El icono de un programa añadido por el usuario: se saca de su .exe la primera vez y se guarda en el kit."""
        ruta = self.k.datos / "iconos" / f"{n}_{lado}.png"
        if ruta.exists():
            return ruta
        # El del instalador, el último: muchos llevan un dibujo cualquiera que no es el del programa.
        for exe in (self.k.lugares.get(n, ("", ""))[1], ruta.with_name(f"{n}.ico"), self.k.archivo(n)):
            try:
                if exe and Path(exe).suffix.lower() in (".exe", ".ico") and iconos.sacar(exe, lado, ruta):
                    return ruta
            except OSError:
                pass    # un disco protegido: se queda el dibujo de siempre
        return None

    # ---------- aspecto ----------
    def estilos(self):
        st, px = ttk.Style(self), self.px
        st.theme_use("clam")
        st.configure(".", background=C["fondo"], foreground=C["texto"], font=(FUENTE, 10))
        st.configure("Vertical.TScrollbar", background=C["boton_act"], troughcolor=C["fondo"], bordercolor=C["fondo"],
                     arrowcolor=C["sec"], lightcolor=C["boton_act"], darkcolor=C["boton_act"])
        st.configure("Horizontal.TProgressbar", background=C["claro"], troughcolor=C["boton"], bordercolor=C["boton"],
                     lightcolor=C["claro"], darkcolor=C["claro"], thickness=px(4))

    def fondo_boton(self, nombre, fondo, ancho, alto):
        """El dibujo de un botón a su medida y ya mezclado con lo que tiene detrás, para que pintarlo no cueste nada."""
        clave = nombre, fondo, ancho, alto
        if clave not in self.dibujos:
            im = self.dibujo(nombre)
            w, h, x, y = im.width(), im.height(), ancho // 2, alto // 2
            nuevo = tk.PhotoImage(master=self, width=ancho, height=alto)
            nuevo.put(fondo, to=(0, 0, ancho, alto))
            for de, a in (((0, 0, x, y), (0, 0)), ((w - ancho + x, 0, w, y), (x, 0)),
                          ((0, h - alto + y, x, h), (0, y)), ((w - ancho + x, h - alto + y, w, h), (x, y))):
                self.tk.call(nuevo, "copy", im, "-from", *de, "-to", *a)
            self.dibujos[clave] = nuevo
        return self.dibujos[clave]

    def opaco(self, nombre, fondo):
        im = self.dibujo(nombre)
        return self.fondo_boton(nombre, fondo, im.width(), im.height()) if im else ""

    def boton(self, padre, texto, orden, clase="boton", fino=False):
        return Boton(self, padre, texto, orden, clase, fino)

    def etiqueta(self, padre, texto="", tam=10, color="texto", fuente=FUENTE, **mas):
        return tk.Label(padre, text=texto, bg=padre["bg"], fg=C[color], font=(fuente, tam), bd=0, padx=0, pady=0, **mas)

    def marco(self, padre, color="fondo", **mas):
        return tk.Frame(padre, bg=C[color], **mas)

    def construir(self):
        px = self.px
        cabeza = self.marco(self, "noche")
        cabeza.pack(fill="x")
        botones = self.marco(cabeza, "noche", padx=px(28))
        botones.pack(side="right", fill="y")
        self.btn_resumen = self.boton(botones, "Resumen", lambda: Resumen(self))
        self.btn_guia = self.boton(botones, "Guía para reinstalar", lambda: Guia(self))
        self.btn_config = self.boton(botones, "Mi configuración", lambda: Configuracion(self))
        self.btn_novedades = self.boton(botones, "Buscar versiones", self.buscar_novedades)
        self.de_arriba = [self.btn_resumen, self.btn_guia, self.btn_config, self.btn_novedades]
        for b, ayuda in zip(self.de_arriba, (
                "Todo lo que llevas en el kit: cuánto ocupa cada programa, en qué carpeta está y de dónde se copia su "
                "configuración.",
                "Una lista de tareas para no olvidarte de nada antes y después de reinstalar Windows. Solo es una lista: "
                "no borra ni instala nada.",
                "Guarda una copia de cómo tienes puestos tus programas (tema, atajos, carpetas…) para ponerla luego en un "
                "Windows nuevo. Se abre una ventana y eliges allí.",
                "Mira si los instaladores que guarda el kit tienen una versión más nueva y te los enseña. No descarga nada "
                "hasta que tú lo digas.")):
            b.pack(side="left", padx=(px(8), 0))
            Ayuda(b, ayuda)
        self.titulo = t = tk.Canvas(cabeza, bg=C["noche"], highlightthickness=0, height=px(96), width=px(452))
        t.pack(side="left")
        t.create_image(px(56), px(48), image=self.dibujo("kit"))
        self.txt_nombre = [t.create_text(0, px(38), text=texto, fill=C[color], anchor="w")
                           for texto, color in (("Kit de ", "texto"), ("Windows", "claro"))]
        self.txt_resumen = t.create_text(px(108), px(69), font=(FUENTE, 9), fill=C["sec"], anchor="w")
        self.btn_que_es = self.boton(t, "¿Qué es esto?", lambda: QueEs(self), fino=True)
        self.txt_que_es = t.create_window(0, px(39), window=self.btn_que_es, anchor="w")
        self.ajustar_titulo(px(452))
        t.bind("<Configure>", lambda ev: self.ajustar_titulo(ev.width))
        self.marco(self, "borde", height=1).pack(fill="x")

        pie = self.marco(self, "noche", padx=px(28), pady=px(13))
        pie.pack(fill="x", side="bottom")
        self.btn_instalar = self.boton(pie, "Instalar", self.instalar, "acento")
        self.btn_instalar.pack(side="right")
        Ayuda(self.btn_instalar, "Abre uno tras otro los instaladores de los programas marcados. Los portables se copian a "
                                 "tu carpeta Programas. No hace falta internet.")
        self.btn_parar = self.boton(pie, "Parar", self.pedir_parar)
        medio = self.marco(pie, "noche")
        medio.pack(side="left", fill="x", expand=True, padx=(0, px(20)))
        self.lbl_mensaje = self.etiqueta(medio, "", 10, "sec", anchor="w", justify="left")
        self.lbl_mensaje.pack(fill="x")
        medio.bind("<Configure>", lambda ev: self.lbl_mensaje.configure(wraplength=max(ev.width // 40 * 40, 100)))
        self.progreso = ttk.Progressbar(medio, mode="determinate")

        self.construir_ficha()
        self.bind("<Configure>", lambda ev: ev.widget is self and self.ensanchar_ficha(ev.width))

        izquierda = self.marco(self)
        izquierda.pack(side="left", fill="both", expand=True)
        filtros = self.marco(izquierda, padx=px(28))
        filtros.pack(fill="x", pady=(px(16), 0))
        self.etiqueta(filtros, "Seleccionar", 9, "sec").pack(side="left", padx=(0, px(10)))
        self.finos = []
        for texto, orden, ayuda in (
                ("Los que me faltan", {"falta"}, "Marca los que no están en este PC."),
                ("Faltan o están anticuados", {"falta", "viejo"},
                 "Marca los que no están en este PC y los que tienes en una versión más antigua que la del kit."),
                ("Ninguno", set(), "Quita todas las marcas.")):
            b = self.boton(filtros, texto, lambda o=orden: self.marcar(o), fino=True)
            b.pack(side="left", padx=(0, px(6)))
            self.finos.append(b)
            Ayuda(b, ayuda)
        self.btn_anadir = self.boton(filtros, "Añadir programas", self.anadir, fino=True)
        self.btn_anadir.pack(side="right")
        Ayuda(self.btn_anadir, "Busca cualquier otro programa, o elige entre los que ya tienes en este PC, para llevarlo en el "
                               "kit.")
        self.finos.append(self.btn_anadir)
        self.izquierda = izquierda
        self.construir_lista(izquierda)

    def ajustar_titulo(self, ancho):
        """En una pantalla estrecha el nombre se encoge, para que «¿Qué es esto?» se vea entero."""
        t, px = self.titulo, self.px
        for tam in (24, 22, 20, 18, 16, 14):
            x = px(106)
            for pieza, fuente in zip(self.txt_nombre, (FINA, FUERTE)):
                t.itemconfigure(pieza, font=(fuente, tam))
                t.coords(pieza, x, px(38))
                x = t.bbox(pieza)[2]
            if x + px(14) + self.btn_que_es.winfo_reqwidth() <= ancho:
                break
        t.coords(self.txt_que_es, x + px(14), px(39))

    # ---------- la lista ----------
    def construir_lista(self, padre):
        """Toda la lista es un solo dibujo: con una pieza por texto e icono, cambiar el tamaño iba a tirones."""
        px = self.px
        self.lienzo = t = tk.Canvas(padre, bg=C["fondo"], highlightthickness=0, yscrollincrement=px(20), takefocus=1)
        t.pack(fill="both", expand=True, pady=(px(4), 0))
        self.barra = ttk.Scrollbar(padre, command=t.yview)
        t.configure(yscrollcommand=self.barra.set)
        grupos = {}
        for p in self.k.programas:
            grupos.setdefault(p["grupo"], []).append(p["nombre"])
        self.orden, self.grupos = [], []
        for nombre, programas in grupos.items():
            self.grupos.append((t.create_text(0, 0, text=nombre, anchor="w", fill=C["claro"], font=(FUERTE, 11)), programas))
            for n in programas:
                self.filas[n] = dict(
                    x=0, y=0, fondo=t.create_rectangle(0, 0, 0, 0, fill=C["fondo"], outline=C["fondo"]),
                    casilla=t.create_image(0, 0, image=self.dibujo("casilla_0"), anchor="w"),
                    icono=t.create_image(0, 0, image=self.dibujo(n), anchor="w"),
                    nombre=t.create_text(0, 0, text=self.corto(n), anchor="w", fill=C["texto"], font=(FUENTE, 10)),
                    estado=t.create_text(0, 0, anchor="e", fill=C["sec"], font=(FUENTE, 9)))
                self.marcas.setdefault(n, False)
                self.orden.append(n)
        # Una fila mide lo justo para el nombre más largo y el estado más largo.
        letra, chica = tkfont.Font(root=self, family=FUENTE, size=10), tkfont.Font(root=self, family=FUENTE, size=9)
        self.ancho_fila = (px(76 + 18 + 22) + max(letra.measure(self.corto(n)) for n in self.orden)
                           + chica.measure("Sin descargar"))
        self.alto_lista, self.encima, self.reparto, self.alto_fila = px(600), None, None, px(34)
        t.bind("<Configure>", self.colocar)
        t.bind("<Motion>", lambda ev: self.pasar(self.en_que_fila(ev)[0]))
        t.bind("<Leave>", lambda ev: self.pasar(None))
        t.bind("<Button-1>", self.pulsar)
        t.bind("<Double-Button-1>", lambda ev: (n := self.en_que_fila(ev)[0]) and self.alternar(n))
        t.bind("<FocusIn>", lambda ev: self.pintar(self.actual))
        t.bind("<FocusOut>", lambda ev: self.pintar(self.actual))
        t.bind("<space>", lambda ev: self.alternar(self.actual))
        t.bind("<Down>", lambda ev: self.saltar(1))
        t.bind("<Up>", lambda ev: self.saltar(-1))
        self.bind_all("<MouseWheel>", self.rueda)

    def rehacer_lista(self, elegir=None):
        """Después de añadir o quitar programas."""
        self.lienzo.destroy()
        self.barra.destroy()
        self.por_nombre = {p["nombre"]: p for p in self.k.programas}
        self.marcas = {n: x for n, x in self.marcas.items() if n in self.por_nombre}
        self.filas.clear()
        self.k.estados()    # dónde está cada uno en este PC, para coger de ahí su icono
        antes, self.actual = elegir or self.actual, None
        self.construir_lista(self.izquierda)
        self.refrescar()
        self.elegir(antes if antes in self.por_nombre else self.orden[0])
        self.lienzo.focus_set()

    @staticmethod
    def corto(n):
        return n if len(n) < 27 else n[:25] + "…"

    def repartir(self, columnas):
        """Los grupos en columnas, en su orden y lo más igualadas que se pueda: [[grupo, …], …]."""
        pesa = [len(programas) + 1.3 for _, programas in self.grupos]
        cortes = min(combinations(range(1, len(pesa)), columnas - 1),
                     key=lambda c: max(sum(pesa[a:b]) for a, b in zip((0, *c), (*c, len(pesa)))))
        return [self.grupos[a:b] for a, b in zip((0, *cortes), (*cortes, len(pesa)))]

    def colocar(self, ev=None):
        """Reparte la lista en las columnas que quepan. Si al cambiar de tamaño no cambia el reparto, no se mueve nada."""
        px, t = self.px, self.lienzo
        ancho, alto = (ev.width, ev.height) if ev else (t.winfo_width(), t.winfo_height())
        margen, util = px(16), ancho - px(32)
        n = max(1, min(4, len(self.grupos), util // self.ancho_fila))
        aire = min((util - n * self.ancho_fila) // n, px(56)) // px(8) * px(8)
        reparto = n, max(aire, 0)
        if reparto != self.reparto:
            self.reparto = reparto
            altos = []
            for i, grupos in enumerate(self.repartir(n)):
                x, y = margen + i * (self.ancho_fila + reparto[1]), px(4)
                for titulo, programas in grupos:
                    t.coords(titulo, x + px(12), y + px(24))
                    y += px(40)
                    for p in programas:
                        f, medio = self.filas[p], y + self.alto_fila // 2
                        f["x"], f["y"] = x, y
                        t.coords(f["fondo"], x, y, x + self.ancho_fila, y + self.alto_fila - 1)
                        t.coords(f["casilla"], x + px(12), medio)
                        t.coords(f["icono"], x + px(41), medio)
                        t.coords(f["nombre"], x + px(76), medio)
                        t.coords(f["estado"], x + self.ancho_fila - px(18), medio)
                        y += self.alto_fila
                altos.append(y)
            self.alto_lista = max(altos) + px(10)
            t.configure(scrollregion=(0, 0, 1, self.alto_lista))
        hay_barra = self.alto_lista > alto
        if hay_barra != bool(self.barra.winfo_manager()):
            if hay_barra:
                self.barra.place(in_=t, relx=1, rely=0, relheight=1, anchor="ne")
            else:
                self.barra.place_forget()
                t.yview_moveto(0)

    def en_que_fila(self, ev):
        """(programa, si está sobre su casilla) de donde está el ratón."""
        x, y = self.lienzo.canvasx(ev.x), self.lienzo.canvasy(ev.y)
        for n, f in self.filas.items():
            if f["x"] <= x < f["x"] + self.ancho_fila and f["y"] <= y < f["y"] + self.alto_fila:
                return n, x - f["x"] < self.px(38)
        return None, False

    def pasar(self, n):
        if n != self.encima:
            antes, self.encima = self.encima, n
            for x in (antes, n):
                if x:
                    self.pintar(x)
            self.lienzo.configure(cursor="hand2" if n else "")

    def pulsar(self, ev):
        n, casilla = self.en_que_fila(ev)
        self.lienzo.focus_set()
        if n:
            self.elegir(n)
            if casilla:
                self.alternar(n)

    def construir_ficha(self):
        """La ficha de la derecha: qué es el programa elegido y cómo ponerlo."""
        px = self.px
        self.ficha = f = self.marco(self, "ficha", padx=px(28), pady=px(24), width=px(400))
        f.pack(side="right", fill="y")
        f.pack_propagate(False)
        self.ancho_ficha, self.alto_ficha, ancho = px(400), 0, px(344)
        f.bind("<Configure>", lambda ev: self.otra_altura(ev.height))
        arriba = self.marco(f, "ficha")
        arriba.pack(fill="x")
        self.f_icono = self.etiqueta(arriba)
        self.f_icono.pack(side="left", padx=(0, px(16)))
        self.f_nombre = self.etiqueta(arriba, "", 20, fuente=FINA, anchor="w", justify="left", wraplength=ancho - px(84))
        self.f_nombre.pack(side="left", fill="x")
        self.f_uso = self.etiqueta(f, "", 11, "claro", FUERTE, justify="left", wraplength=ancho)
        self.f_uso.pack(anchor="w", pady=(px(18), px(8)))
        self.f_explica = self.etiqueta(f, "", 10, justify="left", wraplength=ancho)
        self.f_explica.pack(anchor="w")
        self.f_consejo = self.etiqueta(f, "", 10, "sec", justify="left", wraplength=ancho)
        self.f_consejo.pack(anchor="w", pady=(px(10), 0))
        abajo = self.marco(f, "ficha")
        abajo.pack(side="bottom", fill="x")
        self.btn_web = self.boton(abajo, "Abrir su web", self.abrir_web, fino=True)
        self.btn_quitar = self.boton(abajo, "Quitar del kit", self.quitar, fino=True)
        self.btn_quitar.pack(side="right")
        self.btn_web.pack(side="left")
        self.f_versiones = self.etiqueta(f, "", 9, "sec", justify="left", wraplength=ancho)
        self.f_versiones.pack(side="bottom", anchor="w", pady=(0, px(10)))
        self.f_motivo = self.etiqueta(f, "", 10, "error", FUERTE, justify="left", wraplength=ancho)
        self.f_modo = self.marco(f, "ficha")
        self.f_modo.pack(anchor="w", fill="x", pady=(px(22), 0))
        self.btn_bajar = self.boton(f, "Descargar ahora", lambda: self.descargar_uno(self.actual), fino=True)
        self.etiqueta(self.f_modo, "Cómo ponerlo", 10, fuente=FUERTE).pack(anchor="w", pady=(0, px(6)))
        self.f_unico = self.etiqueta(self.f_modo, "", 10, "sec", justify="left", wraplength=ancho)
        self.opciones = {}
        for portable, titulo, nota in ((False, "Instalado", "Con su instalador, como un programa normal."),
                                       (True, "Portable", "Se copia a tu carpeta Programas, sin instalar nada.")):
            o = self.marco(self.f_modo, "ficha", padx=px(10), pady=px(7), highlightthickness=1,
                           highlightbackground=C["borde"], highlightcolor=C["claro"], takefocus=1, cursor="hand2")
            redondo = self.etiqueta(o, image=self.dibujo("opcion_0"))
            redondo.grid(row=0, column=0, padx=(0, px(10)))
            t = self.etiqueta(o, titulo, 10, fuente=FUERTE)
            t.grid(row=0, column=1, sticky="w")
            d = self.etiqueta(o, nota, 9, "sec")
            d.grid(row=1, column=1, sticky="w")
            for w in (o, redondo, t, d):
                w.bind("<Button-1>", lambda ev, x=portable: self.poner_modo(x))
            o.bind("<space>", lambda ev, x=portable: self.poner_modo(x))
            self.opciones[portable] = (o, redondo, t, d)

    def ensanchar_ficha(self, ancho):
        """Con la ventana grande, la ficha también lo es: el texto respira y ocupa menos líneas."""
        nuevo = self.px(520 if ancho >= self.px(1560) else 400)
        if nuevo != self.ancho_ficha:
            self.ancho_ficha = nuevo
            self.ficha.configure(width=nuevo)
            for w in (self.f_uso, self.f_explica, self.f_consejo, self.f_versiones, self.f_motivo, self.f_unico):
                w.configure(wraplength=nuevo - self.px(56))
            self.f_nombre.configure(wraplength=nuevo - self.px(140))

    def otra_altura(self, alto):
        if alto != self.alto_ficha:
            self.alto_ficha = alto
            if self.actual:
                self.after_idle(self.ajustar_ficha)

    def rueda(self, ev):
        if self.alto_lista > self.lienzo.winfo_height() and ev.widget.winfo_toplevel() is self:
            self.lienzo.yview_scroll(-round(ev.delta / 60), "units")

    # ---------- elegir y marcar ----------
    def pintar(self, n):
        color = C["elegido"] if n == self.actual else C["encima"] if n == self.encima else C["fondo"]
        con_foco = n == self.actual and self.focus_get() is self.lienzo
        t, f = self.lienzo, self.filas[n]
        t.itemconfigure(f["fondo"], fill=color, outline=C["claro"] if con_foco else color)
        t.itemconfigure(f["icono"], image=self.opaco(n, color))
        casilla = f"casilla_{int(self.marcas[n])}{'_apagada' if self.trabajando else ''}"
        t.itemconfigure(f["casilla"], image=self.opaco(casilla, color))

    def elegir(self, n):
        antes, self.actual = self.actual, n
        if antes and antes != n:
            self.pintar(antes)
        self.pintar(n)
        self.pintar_ficha()

    def saltar(self, cuanto):
        i = self.orden.index(self.actual) + cuanto
        if 0 <= i < len(self.orden):
            n = self.orden[i]
            self.elegir(n)
            y = self.filas[n]["y"]
            if y < self.lienzo.canvasy(0) or y + self.alto_fila > self.lienzo.canvasy(self.lienzo.winfo_height()):
                self.lienzo.yview_moveto(max(0, y - self.px(60)) / self.alto_lista)

    def clave(self, n):
        """Con qué nombre está en el kit lo que se va a poner: el instalador o la portable."""
        return n + PORTABLE if n in self.portables and self.por_nombre[n]["portable"] else n

    def alternar(self, n):
        if self.trabajando:
            return
        if not self.k.archivo(self.clave(n)):
            return self.mensaje(f"{n} aún no está descargado. Pulsa «Descargar ahora» en su ficha, a la derecha.", "claro")
        self.marcas[n] = not self.marcas[n]
        self.contar()

    def marcar(self, cuales):
        for n in self.marcas:
            self.marcas[n] = self.estados[n][0] in cuales and bool(self.k.archivo(self.clave(n)))
        self.contar()

    def contar(self):
        for n in self.marcas:
            self.pintar(n)
        n = sum(self.marcas.values())
        self.btn_instalar.configure(text=f"Instalar {n} programa{'s' * (n != 1)}" if n else "Instalar",
                                    state="normal" if n and not self.trabajando else "disabled")

    def poner_modo(self, portable):
        if self.trabajando:
            return
        try:
            self.k.elegir_portable(self.actual, portable)
        except OSError:
            pass   # un USB protegido: vale para esta vez y ya está
        if not self.k.archivo(self.clave(self.actual)):
            self.marcas[self.actual] = False
        self.refrescar()
        self.contar()
        self.opciones[portable][0].focus_set()
        self.pintar_ficha()

    def pintar_ficha(self):
        n, px = self.actual, self.px
        p = self.por_nombre[n]
        self.f_icono.configure(image=self.dibujo(n + "_grande"))
        for w, texto in ((self.f_nombre, n), (self.f_uso, p["uso"]), (self.f_explica, p["explica"]),
                         (self.f_consejo, p["consejo"])):
            w.configure(text=texto)
        self.btn_web.configure(state="normal" if p["web"] else "disabled")
        for o in self.opciones.values():
            o[0].pack_forget()
        self.f_unico.pack_forget()
        if p["portable"]:
            for portable, (o, redondo, *resto) in self.opciones.items():
                si = portable == (n in self.portables)
                o.pack(fill="x", pady=(0, px(6)))
                redondo.configure(image=self.dibujo(f"opcion_{int(si)}{'_apagada' if self.trabajando else ''}"))
                for w in (o, redondo, *resto):
                    w.configure(bg=C["elegido"] if si else C["ficha"])
        else:
            self.f_unico.configure(text={
                "portable": "Es un ejecutable suelto: se copia a tu carpeta Programas y no instala nada.",
                "propio": "Es un ejecutable suelto: se copia a tu carpeta Programas y no instala nada.",
                "herramienta": "Se copia a tu carpeta Programas\\Herramientas."}.get(
                    "instalador" if p.get("abrir") else p["tipo"], "En el kit solo va con su instalador."))
            self.f_unico.pack(anchor="w")
        estado, tengo = self.estados[n]
        clave = self.clave(n)
        v = self.k.versiones[clave]["Version"] if self.k.archivo(clave) else ""
        self.btn_bajar.pack_forget()
        if not v:
            self.btn_bajar.pack(anchor="w", pady=(px(10), 0), after=self.f_modo)
        for b in (self.btn_bajar, self.btn_quitar):
            b.configure(state="disabled" if self.trabajando or len(self.por_nombre) < 2 and b is self.btn_quitar else "normal")
        if p["tipo"] == "propio" and v:
            v = "del " + self.fecha(datetime.strptime(v, "%Y-%m-%d %H%M"))
        lineas = [f"En el kit: {v}, {megas(self.k.pesa(clave))}" if v else "En el kit: sin descargar"]
        if v:
            papeles = self.k.versiones[clave]
            if papeles.get("De"):
                lineas.append(f"Descargado de: {papeles['De']}")
            if "Firma" in papeles:
                lineas.append(f"Firmado por: {papeles['Firma']}" if papeles["Firma"] else "Sin firma digital")
        lineas.append(f"En este PC: {'no está' if estado == 'falta' else tengo or 'sí'}")
        if n in self.guardados:
            lineas.append(f"Copia de su configuración: {self.fecha(datetime.fromisoformat(self.guardados[n]['fecha']))}")
        if n in self.motivos:
            self.f_motivo.configure(text=self.motivos[n][0].upper() + self.motivos[n][1:] + ".")
            self.f_motivo.pack(side="bottom", anchor="w", pady=(0, px(8)), after=self.f_versiones)
        else:
            self.f_motivo.pack_forget()
        self.datos_ficha = "\n".join(lineas)
        self.ajustar_ficha()

    def ajustar_ficha(self):
        """Si falta alto, se va quitando lo menos importante: elegir cómo ponerlo y los avisos se ven siempre."""
        px, notas = self.px, [o[3] for o in self.opciones.values()]
        self.f_consejo.pack(anchor="w", pady=(px(10), 0), after=self.f_explica)
        self.f_modo.pack_configure(pady=(px(22), 0))
        self.f_versiones.configure(text=self.datos_ficha)
        for nota in notas:
            nota.grid()
        for quitar in (self.f_consejo.pack_forget, lambda: self.f_modo.pack_configure(pady=(px(10), 0)),
                       lambda: [nota.grid_remove() for nota in notas],
                       lambda: self.f_versiones.configure(text=self.datos_ficha.split("\n")[0]), None):
            self.update_idletasks()
            if quitar is None or all(not w.winfo_manager() or w.winfo_height() >= w.winfo_reqheight()
                                     for w in (self.f_modo, self.btn_bajar)):
                break
            quitar()

    def abrir_web(self):
        webbrowser.open(self.por_nombre[self.actual]["web"])

    # ---------- estado ----------
    @staticmethod
    def fecha(d):
        return f"{d.day} de {MESES[d.month - 1]} de {d.year}"

    def refrescar(self, marcar=False):
        self.estados = self.k.estados()
        for n in self.filas:
            if n in self.motivos:
                self.poner_estado(n, "Ha fallado", "error")
            elif not self.k.archivo(self.clave(n)):
                self.poner_estado(n, "Sin descargar", "apagado")
            else:
                self.poner_estado(n, *TEXTO_ESTADO[self.estados[n][0]])
        if marcar:
            self.marcar({"falta"})
        resumen = f"{len(self.k.programas)} programas."
        if self.k.registro.exists():
            cuando = datetime.fromtimestamp(self.k.registro.stat().st_mtime)
            resumen += f" Puesto al día el {self.fecha(cuando)}."
        self.titulo.itemconfigure(self.txt_resumen, text=resumen)
        sin = sum(not self.k.archivo(self.clave(n)) for n in self.filas)
        if sin == len(self.filas):
            self.mensaje("El kit aún está vacío: estos programas son sugerencias. Pulsa «Buscar versiones» y elige cuáles "
                         "descargar.", "claro")
        elif not self.lbl_mensaje["text"]:
            self.mensaje("Marca los programas que quieras y pulsa «Instalar». Pincha en uno para leer qué es.")

    def poner_estado(self, n, texto, color="sec"):
        if n in self.filas:
            self.lienzo.itemconfigure(self.filas[n]["estado"], text=texto, fill=C[color])

    def mensaje(self, texto, color="sec"):
        self.lbl_mensaje.configure(text=texto, fg=C[color])

    def mirar_firmas(self):
        """Completa quién firma cada instalador que se guardó antes de que el kit lo mirase."""
        if faltan := self.k.sin_mirar():
            def hilo():
                res = firmas(faltan.values())
                self.cola.put(("firmas", {n: (r, res[r]) for n, r in faltan.items() if r in res}))
            threading.Thread(target=hilo, daemon=True).start()

    # ---------- trabajo ----------
    def empezar(self, hilo, total):
        self.trabajando, self.parar = True, False
        self.hechos, self.fallos = 0, []
        self.motivos.clear()
        for w in [*self.de_arriba, self.btn_que_es, *self.finos]:
            w.configure(state="disabled")
        self.contar()
        self.pintar_ficha()
        self.btn_parar.configure(state="normal", text="Parar")
        self.btn_parar.pack(side="right", padx=(0, self.px(10)))
        self.progreso.configure(maximum=total, value=0)
        self.progreso.pack(fill="x", pady=(self.px(8), 0))

        def correr():
            try:
                hilo()
            except Exception as e:   # que la ventana no se quede esperando para siempre
                self.cola.put(("fallo", "El kit", str(e)))
            self.cola.put(("fin",))
        threading.Thread(target=correr, daemon=True).start()

    def pedir_parar(self):
        self.parar = True
        self.btn_parar.configure(state="disabled", text="Parando…")

    def buscar_novedades(self):
        self.modo = "mirar"
        self.novedades = Novedades(self)

        def hilo():
            self.pendientes = self.k.mirar(lambda n, e, d="": self.cola.put((e, n, d)), lambda: self.parar)
        self.pendientes = []
        self.empezar(hilo, len(self.k.programas))

    def descargar(self, pendientes):
        self.modo, self.nuevos = "actualizar", 0
        self.mensaje("Descargando…")
        self.empezar(lambda: self.k.bajar(pendientes, lambda n, e, d="": self.cola.put((e, n, d)), lambda: self.parar),
                     len(pendientes))

    def descargar_uno(self, n):
        """Lo que falta de un programa, desde su ficha."""
        self.modo, self.nuevos = "actualizar", 0
        self.mensaje(f"Descargando {n}…")

        def hilo():
            avisa = lambda x, e, d="": e in ("fallo", "bajando", "nuevo") and self.cola.put((e, x, d))
            self.k.bajar(self.k.mirar(avisa, lambda: self.parar, solo={n}), avisa, lambda: self.parar)
        self.empezar(hilo, 1)

    def anadir(self):
        if self.trabajando:
            return
        Anadir(self)

    def anadir_estos(self, elegidos):
        """elegidos: fichas de winget. Se apuntan, se descargan y, si alguno no se puede, se quita."""
        self.modo, self.nuevos, self.anadidos = "anadir", 0, []
        self.mensaje("Preparando la descarga…")

        def hilo():
            avisa = lambda x, e, d="": e in ("fallo", "bajando", "nuevo") and self.cola.put((e, x, d))
            for f in elegidos:
                if self.parar:
                    break
                try:
                    self.anadidos.append(self.k.anadir(f["ident"], f))
                except (Fallo, OSError) as e:
                    self.cola.put(("fallo", f["nombre"], str(e)))
            nuevos = set(self.anadidos)
            self.k.bajar(self.k.mirar(avisa, lambda: self.parar, solo=nuevos), avisa, lambda: self.parar)
            for n in list(self.anadidos):
                if not self.k.archivo(n):
                    self.k.quitar(n)
                    self.anadidos.remove(n)
        self.empezar(hilo, len(elegidos))

    def anadir_archivo(self):
        ruta = filedialog.askopenfilename(parent=self, title="Elige el programa",
                                          filetypes=[("Programas e instaladores", "*.exe *.msi")])
        if not ruta:
            return
        instalador = ruta.lower().endswith(".msi") or messagebox.askyesno(
            "Añadir un archivo", f"{Path(ruta).name}\n\n¿Es un instalador?\n\nSí: en el Windows nuevo se abrirá para "
            "instalarlo.\nNo: es un programa que funciona tal cual y solo hay que copiarlo.")
        try:
            n = self.k.anadir_archivo(ruta, instalador)
        except (Fallo, OSError) as e:
            return self.mensaje(f"No se ha añadido: {e}.", "error")
        self.rehacer_lista(n)
        self.mensaje(f"{n} ya está en el kit.", "ok")

    def quitar(self):
        n = self.actual
        if self.trabajando or not messagebox.askyesno(
                "Quitar del kit", f"¿Quitar {n} del kit?\n\nSe borra su instalador de la carpeta del kit. Si lo tienes "
                "instalado en este PC, ahí se queda.", icon="warning", default="no"):
            return
        i = self.orden.index(n)
        try:
            self.k.quitar(n)
        except OSError as e:
            return self.mensaje(f"No lo he podido quitar: {e.strerror or e}.", "error")
        self.rehacer_lista((self.orden[i + 1:] or self.orden[-2:-1])[0])
        for c in [c for c in self.dibujos if (c[0] if isinstance(c, tuple) else c) in (n, n + "_grande")]:
            del self.dibujos[c]     # si se vuelve a añadir, que mire su icono otra vez
        self.mensaje(f"{n} ya no está en el kit.", "ok")

    def instalar(self):
        elegidos = [p for p in self.k.programas if self.marcas[p["nombre"]]]
        self.modo, self.instalados = "instalar", []

        def hilo():
            for i, p in enumerate(elegidos):
                if self.parar:
                    break
                n = p["nombre"]
                self.cola.put(("instalando", n, f"{i + 1} de {len(elegidos)}"))
                try:
                    self.k.instalar(p, self.clave(n) != n)
                    self.cola.put(("instalado", n, ""))
                except (Fallo, OSError) as e:
                    self.cola.put(("fallo", n, str(e)))
        self.empezar(hilo, len(elegidos))

    def volver(self, mensaje="", color="ok", hecho=False):
        """Si lo que acaba de terminar se abrió desde la guía, vuelve a ella, al mismo paso."""
        paso, self.paso = self.paso, None
        if paso:
            Guia(self, paso, mensaje, color, hecho)

    # ---------- configuración de los programas ----------
    def elegir_guardar(self):
        otro = [x["fecha"] for x in self.guardados.values() if x["windows"] != este_windows()]
        if otro and not messagebox.askyesno(
                "Guardar una copia", "La copia que hay en el kit es de otro Windows, del "
                f"{self.fecha(datetime.fromisoformat(max(otro)))}.\n\nSi acabas de reinstalar, pulsa «No» y usa antes "
                "«Ponerla en este PC».\n\n¿Quieres cambiarla por la de este Windows?", icon="warning", default="no"):
            return Configuracion(self)
        cosas = [(n, n, d["que"], True, True) for n, d in self.ajustes.lista.items() if self.estados[n][0] != "falta"]
        self.elegir_programas("Guardar una copia", "Se guarda en el kit cómo tienes ahora estos programas. No cambia nada en "
                              "ellos ni copia contraseñas.", cosas, "Guardar copia de", "guardar", "Guardando la copia…")

    def elegir_poner(self):
        cosas = []
        for n, x in self.guardados.items():
            esta = self.estados[n][0] != "falta"
            cosas.append((n, n, f"Copia del {self.fecha(datetime.fromisoformat(x['fecha']))}" if esta
                          else "Instálalo antes: no está en este PC", esta, esta))
        self.elegir_programas("Poner mi configuración", "Los programas que marques quedarán como estaban al hacer la copia. "
                              "Ciérralos antes. Lo que tengan ahora no se pierde: se aparta en tu carpeta Programas.",
                              cosas, "Ponerla en", "recuperar", "Poniendo tu configuración…")

    def elegir_programas(self, titulo, texto, cosas, accion, modo, mensaje):
        mitad = (len(cosas) + 1) // 2
        Eleccion(self, titulo, texto, (cosas[:mitad], cosas[mitad:]), accion,
                 lambda elegidos: self.trabajar_ajustes(modo, elegidos, mensaje))

    def trabajar_ajustes(self, modo, nombres, mensaje):
        self.modo, self.apartados = modo, []
        self.mensaje(mensaje, "texto")

        def hilo():
            for n in nombres:
                if self.parar:
                    break
                try:
                    if (res := getattr(self.ajustes, modo)(n)) is not False:
                        self.cola.put((modo, n, res if res == "apartado" else ""))
                except (Fallo, OSError, ValueError) as e:
                    self.cola.put(("fallo", n, str(e)))
        self.empezar(hilo, len(nombres))

    def atender(self):
        try:
            while True:
                self.suceso(*self.cola.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self.atender)

    def suceso(self, que, clave="", detalle=""):
        if que == "fin":
            return self.terminar()
        if que == "firmas":
            try:
                self.k.apuntar_firmas(clave)
            except OSError:
                pass    # un USB protegido: se vuelve a mirar la próxima vez
            return self.pintar_ficha()
        n = clave.removesuffix(PORTABLE)
        if self.modo == "mirar":
            if que != "buscando":
                self.hechos += 1
                self.progreso.configure(value=self.hechos)
            return self.novedades.suceso(que, clave, detalle)
        if que == "instalando":
            self.elegir(n)
            self.poner_estado(n, "Instalando…", "claro")
            con_instalador = self.por_nombre[n]["tipo"] in ("instalador", "github") and self.clave(n) == n
            self.mensaje(f"{detalle}: {n}. " + ("Se abre su instalador; al cerrarlo, sigue el próximo. Si al final ofrece abrir el programa, "
                                                "quita esa marca."
                                                if con_instalador else "Copiando…"), "texto")
        elif que == "bajando":
            self.poner_estado(n, "Descargando…", "claro")
            self.mensaje(f"Descargando {clave} {detalle}…", "texto")
        else:
            self.hechos += 1
            self.progreso.configure(value=self.hechos)
            if que == "fallo":
                self.fallos.append(clave)
                self.motivos[n] = detalle or "ha fallado"
                self.poner_estado(n, "Ha fallado", "error")
            elif n not in self.motivos:
                self.nuevos = getattr(self, "nuevos", 0) + (que == "nuevo")
                if que == "instalado":
                    self.instalados.append(n)
                    self.marcas[n] = False      # los demás se quedan como los dejó el usuario
                if detalle == "apartado":
                    self.apartados.append(n)
                self.poner_estado(n, {"nuevo": "Actualizado", "instalado": "Hecho", "guardar": "Copia guardada",
                                      "recuperar": "Configuración puesta"}.get(que, "Al día"),
                                  "sec" if que in ("aldia", "igual") else "ok")

    def terminar(self):
        self.trabajando = False
        self.progreso.pack_forget()
        self.btn_parar.pack_forget()
        for w in [*self.de_arriba, self.btn_que_es, *self.finos]:
            w.configure(state="normal")
        self.guardados = self.ajustes.guardados()
        if self.modo == "mirar":
            self.contar()
            self.mensaje("")
            self.refrescar()
            self.pintar_ficha()
            return self.novedades.terminar(self.pendientes) if self.novedades.winfo_exists() else self.volver()
        if self.modo == "anadir":
            self.rehacer_lista(self.anadidos[0] if self.anadidos else None)
        self.refrescar(marcar=self.modo == "actualizar")
        self.contar()
        n = self.hechos - len(self.fallos)
        if self.modo == "actualizar":
            bien = f"Instaladores nuevos en el kit: {self.nuevos}. En tu PC no ha cambiado nada." if self.nuevos else ""
        elif self.modo == "anadir":
            bien = f"Ya {'está' if len(self.anadidos) == 1 else 'están'} en el kit: {', '.join(self.anadidos)}." if self.anadidos else ""
            if dudosos := [x for x in self.anadidos if self.k.dudoso(x)]:
                self.fallos.append(dudosos[0])
                self.motivos[dudosos[0]] = ("no viene de la web de su autor ni lleva su firma. Puede ser bueno, pero no lo puedo "
                                            "asegurar: compáralo con su web o quítalo del kit")
                self.poner_estado(dudosos[0], "Sin comprobar", "error")
        elif self.modo == "guardar":
            bien = f"Copia guardada en el kit: la configuración de {n} programa{'s' * (n != 1)}, sin contraseñas." if n else ""
        elif self.modo == "recuperar":
            bien = f"Configuración puesta en {n} programa{'s' * (n != 1)}." if n else ""
            if self.apartados:
                bien += (f" La que tenía{'n' * (len(self.apartados) > 1)} {', '.join(self.apartados)} está en Programas, "
                         "«_Ajustes anteriores».")
        else:
            bien = {0: "", 1: "Un programa puesto."}.get(n, f"{n} programas puestos.")
        if self.parar:
            bien = "Parado. " + bien
        if self.fallos:
            texto = f"{bien} {'Mira esto antes de fiarte' if self.fallos[-1] in getattr(self, 'anadidos', ()) else 'No ha podido ser'}: "
            texto = f"{texto}{', '.join(self.fallos)}.".strip()
            primero = self.fallos[0].removesuffix(PORTABLE)
            self.mensaje(f"{texto} Elígelo en la lista para ver por qué." if primero in self.filas
                         else f"{texto} Motivo: {self.motivos[primero]}.", "error")
            if primero in self.filas:
                self.elegir(primero)
                texto += f" {'Motivo' if len(self.fallos) == 1 else primero}: {self.motivos[primero]}."
        else:
            texto = bien
            self.mensaje(bien, "ok")
        self.pintar_ficha()
        if self.modo == "instalar":
            return Resumen(self, [*self.instalados, *(x.removesuffix(PORTABLE) for x in self.fallos)])
        self.volver(texto, "error" if self.fallos else "ok", hecho=n > 0 and not self.fallos and not self.parar)

    def cerrar(self):
        if self.trabajando and not messagebox.askyesno(
                "Kit de Windows", "Todavía está trabajando. ¿Cerrar de todas formas?", icon="warning"):
            return
        self.destroy()


class Boton(tk.Label):
    """Un botón redondeado y ligero: los de serie tardan cuatro veces más en pintarse."""
    def __init__(self, v, padre, texto, orden, clase, fino):
        self.v, self.orden, self.clase, self.fino, self.fondo = v, orden, clase, fino, padre["bg"]
        self.letra = tkfont.Font(root=v, family=FUENTE if fino else FUERTE, size=9 if fino else 10)
        self.activo, self.encima, self.hundido = True, False, False
        super().__init__(padre, bg=self.fondo, bd=0, padx=0, pady=0, highlightthickness=0, compound="center",
                         font=self.letra, takefocus=1)
        self.configure(text=texto)
        for que, nombre, valor in (("<Enter>", "encima", True), ("<Leave>", "encima", False), ("<ButtonPress-1>", "hundido", True)):
            self.bind(que, lambda ev, n=nombre, x=valor: self.poner(n, x))
        self.bind("<ButtonRelease-1>", self.soltar)
        for que in ("<FocusIn>", "<FocusOut>"):
            self.bind(que, lambda ev: self.pintar())
        for que in ("<space>", "<Return>"):
            self.bind(que, lambda ev: self.pulsar())

    def configure(self, text=None, state=None, **mas):
        if state:
            self.activo = state != "disabled"
            mas |= dict(takefocus=int(self.activo), cursor="hand2" if self.activo else "")
        if text is not None:
            mas["text"] = text
            lado, alto = (13, 28) if self.fino else (17, 36)
            self.medida = self.letra.measure(text) + 2 * self.v.px(lado), self.v.px(alto)
        res = super().configure(**mas)
        self.pintar()
        return res

    def pintar(self):
        como = ("boton_apagado" if not self.activo else self.clase + "_pulsado" if self.hundido and self.encima
                else self.clase + "_encima" if self.encima else self.clase + "_foco" if self.focus_get() is self else self.clase)
        color = C["apagado"] if not self.activo else "#ffffff" if self.clase == "acento" else C["texto"]
        super().configure(image=self.v.fondo_boton(como, self.fondo, *self.medida), fg=color)

    def poner(self, nombre, valor):
        setattr(self, nombre, valor)
        self.pintar()

    def soltar(self, ev):
        vale = self.hundido and self.encima
        self.poner("hundido", False)
        if vale:
            self.pulsar()

    def pulsar(self):
        if self.activo:
            self.orden()


class Ayuda:
    """El mensajito que sale al dejar el ratón encima de un botón."""
    def __init__(self, boton, texto):
        self.boton, self.texto, self.globo, self.espera = boton, texto, None, None
        boton.bind("<Enter>", lambda ev: self.esperar(), add="+")
        for que in ("<Leave>", "<ButtonPress>", "<Destroy>"):
            boton.bind(que, lambda ev: self.quitar(), add="+")

    def esperar(self):
        self.quitar()
        self.espera = self.boton.after(350, self.mostrar)

    def mostrar(self):
        self.espera = None
        v, b = self.boton._root(), self.boton
        if v.winfo_containing(*v.winfo_pointerxy()) is not b:    # al cerrarse otra ventana llegan avisos falsos
            return
        self.globo = g = tk.Toplevel(v, bg=C["borde"], padx=1, pady=1)
        g.withdraw()
        g.overrideredirect(True)
        g.attributes("-topmost", True)
        dentro = v.marco(g, "encima", padx=v.px(12), pady=v.px(9))
        dentro.pack()
        v.etiqueta(dentro, self.texto, 9, justify="left", wraplength=v.px(300)).pack()
        g.update_idletasks()
        x = min(b.winfo_rootx() + v.px(3), v.winfo_rootx() + v.winfo_width() - g.winfo_reqwidth() - v.px(12))
        y = b.winfo_rooty() + b.winfo_height() + v.px(4)
        if y + g.winfo_reqheight() > v.winfo_rooty() + v.winfo_height():
            y = b.winfo_rooty() - g.winfo_reqheight() - v.px(4)
        g.geometry(f"+{x}+{y}")
        g.deiconify()

    def quitar(self):
        if self.espera:
            self.boton.after_cancel(self.espera)
        if self.globo:
            self.globo.destroy()
        self.espera = self.globo = None


class Dialogo(tk.Toplevel):
    """Lo común de las ventanas pequeñas: título, explicación, cuerpo y botones abajo."""
    def __init__(self, v, titulo, texto):
        super().__init__(v, bg=C["fondo"], padx=v.px(28), pady=v.px(20))
        self.withdraw()
        self.title(titulo)
        self.transient(v)
        self.resizable(False, False)
        self.v = v
        v.etiqueta(self, titulo, 20, fuente=FINA).pack(anchor="w")
        self.lbl_texto = v.etiqueta(self, texto, 10, "sec", justify="left", wraplength=v.px(800))
        self.lbl_texto.pack(anchor="w", pady=(v.px(4), v.px(8)))
        self.cuerpo = v.marco(self)
        self.cuerpo.pack(fill="x")
        self.pie = v.marco(self)
        self.pie.pack(fill="x", pady=(v.px(14), 0))
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.bind("<Escape>", lambda ev: self.cerrar())

    def mostrar(self, foco=None):
        v = self.v
        v.barra_oscura(self)
        x = v.winfo_rootx() + (v.winfo_width() - self.winfo_reqwidth()) // 2
        y = v.winfo_rooty() + (v.winfo_height() - self.winfo_reqheight()) // 2
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.grab_set()
        (foco or self).focus_set()

    def cerrar(self):
        self.destroy()

    def columnas(self, ancho):
        res = []
        for i in (0, 1):
            col = self.v.marco(self.cuerpo)
            col.grid(row=0, column=i, sticky="new", padx=(self.v.px(16) * i, 0))
            col.columnconfigure(0, weight=1)
            self.cuerpo.columnconfigure(i, minsize=self.v.px(ancho))
            res.append(col)
        return res

    def fila(self, col, partes, al_pulsar):
        """Hace que una fila entera se ilumine y se pueda pulsar, con el ratón o con la barra espaciadora."""
        f = partes[0]
        f.configure(highlightthickness=1, highlightbackground=C["fondo"], highlightcolor=C["claro"], takefocus=1, cursor="hand2")

        def pintar(encima):
            color = C["encima"] if encima else C["fondo"]
            for w in partes:
                w.configure(bg=color)
            f.configure(highlightbackground=color)
        al_pasar(f, pintar)
        for w in partes:
            w.bind("<Button-1>", lambda ev: al_pulsar())
        f.bind("<space>", lambda ev: al_pulsar())


class Eleccion(Dialogo):
    """Elegir programas de una lista antes de hacer algo con ellos. cosas: (clave, nombre, nota, marcado, se puede)."""
    def __init__(self, v, titulo, texto, columnas, accion, avisar):
        super().__init__(v, titulo, texto)
        self.accion, self.avisar, self.marcas, self.casillas = accion, avisar, {}, {}
        px = v.px
        for col, cosas in zip(self.columnas(400), columnas):
            for clave, nombre, nota, marcado, activo in cosas:
                f = v.marco(col, padx=px(10), pady=px(5))
                f.pack(fill="x")
                casilla, icono = v.etiqueta(f), v.etiqueta(f, image=v.dibujo(clave))
                casilla.grid(row=0, column=0, rowspan=2, padx=(0, px(10)))
                icono.grid(row=0, column=1, rowspan=2, padx=(0, px(12)))
                t = v.etiqueta(f, nombre, 10, "texto" if activo else "apagado", FUERTE)
                t.grid(row=0, column=2, sticky="w")
                d = v.etiqueta(f, nota, 9, "sec")
                d.grid(row=1, column=2, sticky="w")
                self.marcas[clave], self.casillas[clave] = marcado, (casilla, activo)
                if activo:
                    self.fila(col, (f, casilla, icono, t, d), lambda c=clave: self.alternar(c))
        self.btn = v.boton(self.pie, accion, self.aceptar, "acento")
        self.btn.pack(side="right")
        v.boton(self.pie, "Cancelar", self.cerrar).pack(side="right", padx=px(8))
        self.contar()
        self.mostrar()

    def alternar(self, clave):
        self.marcas[clave] = not self.marcas[clave]
        self.contar()

    def contar(self):
        for c, (casilla, activo) in self.casillas.items():
            casilla.configure(image=self.v.dibujo(f"casilla_{int(self.marcas[c])}{'' if activo else '_apagada'}"))
        n = sum(self.marcas.values())
        self.btn.configure(text=f"{self.accion} {n} programa{'s' * (n != 1)}", state="normal" if n else "disabled")

    def cerrar(self):
        self.destroy()
        Configuracion(self.v)

    def aceptar(self):
        self.destroy()
        self.avisar([c for c, si in self.marcas.items() if si])


class Configuracion(Dialogo):
    """Explica qué es la copia de la configuración y ofrece las dos cosas que se pueden hacer con ella."""
    def __init__(self, v):
        super().__init__(v, "Mi configuración", "Cada programa recuerda cómo lo tienes puesto: el tema, los atajos, las "
                         "carpetas de descarga… Al reinstalar Windows, eso se pierde. Aquí guardas una copia y luego la "
                         "pones en el Windows nuevo, para que los programas estén como los dejaste.")
        px, hay = v.px, v.guardados
        fecha = v.fecha(datetime.fromisoformat(max(x["fecha"] for x in hay.values()))) if hay else ""
        bloques = (
            ("1. Guardar una copia", "Antes de reinstalar Windows, o cuando quieras.",
             "Solo lee tus programas: no cambia nada en ellos. Las contraseñas y los historiales no se copian.",
             f"Última copia: {fecha}, {len(hay)} programas." if hay else "Todavía no has guardado ninguna copia.",
             "Elegir qué guardar", v.elegir_guardar, True),
            ("2. Ponerla en este PC", "Después de reinstalar Windows.",
             "Deja tus programas como estaban al hacer la copia. Tienen que estar ya instalados.",
             f"Se pondría la copia del {fecha}." if hay else "Podrás usarlo cuando tengas una copia.",
             "Elegir dónde ponerla", v.elegir_poner, bool(hay)))
        for col, (titulo, cuando, que, estado, boton, orden, activo) in zip(self.columnas(392), bloques):
            f = v.marco(col, "ficha", padx=px(22), pady=px(18))
            f.pack(fill="both", expand=True)
            v.etiqueta(f, titulo, 13, fuente=FUERTE).pack(anchor="w")
            for texto, color, arriba in ((cuando, "claro", 6), (que, "texto", 8), (estado, "sec", 12)):
                v.etiqueta(f, texto, 10, color, justify="left", wraplength=px(344)).pack(anchor="w", pady=(px(arriba), 0))
            b = v.boton(f, boton, lambda o=orden: (self.destroy(), o()))
            b.configure(state="normal" if activo else "disabled")
            b.pack(anchor="w", pady=(px(16), 0))
        v.etiqueta(self.cuerpo, "Cómo funciona", 13, fuente=FUERTE).grid(row=1, column=0, sticky="w", pady=(px(22), px(2)))
        como = v.marco(self.cuerpo)
        como.grid(row=2, column=0, columnspan=2, sticky="ew")
        pesa = f" Todos juntos ocupan {v.ajustes.ocupa()} KB." if hay else ""
        for i, (titulo, texto) in enumerate((
                ("Dónde se guarda la copia", f"Dentro del kit, en {v.ajustes.carpeta}. Hay una carpeta por programa. Si llevas "
                 "el kit en un USB, la copia va con él."),
                ("Qué archivos son", "Los mismos en los que cada programa apunta sus opciones. Son pequeños y casi todos de "
                 "texto." + pesa + " Tus documentos, fotos y vídeos no entran aquí."),
                ("Cómo vuelven a su sitio", "Cada programa busca sus opciones siempre en la misma carpeta de Windows. El kit "
                 "deja allí la copia y, la próxima vez que lo abres, el programa la encuentra."))):
            como.columnconfigure(i, weight=1, uniform="como")
            v.etiqueta(como, titulo, 10, "claro", FUERTE).grid(row=0, column=i, sticky="w", pady=(px(4), px(3)))
            v.etiqueta(como, texto, 10, justify="left", wraplength=px(248)).grid(row=1, column=i, sticky="nw")
        ver = v.boton(self.pie, "Ver la carpeta", lambda: os.startfile(v.ajustes.carpeta))
        ver.configure(state="normal" if hay else "disabled")
        ver.pack(side="left")
        v.boton(self.pie, "Volver a la guía" if v.paso else "Cerrar", self.cerrar).pack(side="right")
        self.mostrar()

    def cerrar(self):
        self.destroy()
        self.v.volver()


class Guia(Dialogo):
    """La lista de tareas para reinstalar Windows. Marcar solo tacha; los botones abren lo que toque."""
    def __init__(self, v, paso="", mensaje="", color="ok", hecho=False):
        super().__init__(v, "Guía para reinstalar Windows", "Una lista de tareas para no olvidarte de nada. Las haces tú, a tu "
                         "ritmo, y marcas las que vayas terminando. Marcar no pone nada en marcha. Lo marcado se guarda en el "
                         "kit, para seguir después en el Windows nuevo.")
        self.archivo = v.k.datos / "lista para formatear.json"
        try:
            self.hechos = set(json.loads(self.archivo.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            self.hechos = set()
        px, self.casillas, filas = v.px, {}, {}
        for col, (titulo, pasos) in zip(self.columnas(440), (("Antes de borrar el PC", ANTES), ("Con el Windows nuevo", DESPUES))):
            v.etiqueta(col, titulo, 11, "claro", FUERTE).pack(anchor="w", padx=px(10), pady=(px(8), px(4)))
            for i, (clave, texto, nota, boton, abre) in enumerate(pasos, 1):
                linea = v.marco(col)
                linea.pack(fill="x")
                if boton:
                    v.boton(linea, boton, lambda a=abre, c=clave: self.abrir(a, c), fino=True).pack(side="right", padx=(px(8), 0))
                f = v.marco(linea, padx=px(10), pady=px(5))
                f.pack(side="left", fill="x", expand=True)
                casilla = v.etiqueta(f)
                casilla.grid(row=0, column=0, rowspan=2, padx=(0, px(12)))
                t = v.etiqueta(f, f"{i}. {texto}", 10, fuente=FUERTE)
                t.grid(row=0, column=1, sticky="w")
                d = v.etiqueta(f, nota, 9, "sec")
                d.grid(row=1, column=1, sticky="w")
                self.casillas[clave] = casilla, t
                filas[clave] = f
                self.fila(col, (f, casilla, t, d), lambda c=clave: self.alternar(c))
        if mensaje:
            v.etiqueta(self, mensaje, 10, color, justify="left", wraplength=px(860)).pack(
                anchor="w", padx=px(10), pady=(px(12), 0), before=self.pie)
        self.lbl_cuenta = v.etiqueta(self.pie, "", 10, "sec")
        self.lbl_cuenta.pack(side="left")
        v.boton(self.pie, "Cerrar", self.cerrar).pack(side="right")
        self.btn_cero = v.boton(self.pie, "Desmarcar todo", self.vaciar)
        self.btn_cero.pack(side="right", padx=px(8))
        if hecho:
            self.hechos.add(paso)
            self.apuntar()
        self.pintar()
        self.mostrar(filas.get(paso))    # el paso del que se viene queda enmarcado

    def pintar(self):
        for c, (casilla, t) in self.casillas.items():
            casilla.configure(image=self.v.dibujo(f"casilla_{int(c in self.hechos)}"))
            t.configure(fg=C["sec" if c in self.hechos else "texto"])
        n = len(self.hechos & set(self.casillas))
        self.lbl_cuenta.configure(text=f"{n} de {len(self.casillas)} hechas", fg=C["sec"])
        self.btn_cero.configure(state="normal" if n else "disabled")

    def apuntar(self):
        self.pintar()
        try:
            self.archivo.write_text(json.dumps(sorted(self.hechos)), encoding="utf-8")
        except OSError:
            self.lbl_cuenta.configure(text="No puedo apuntarlo: el kit está en un disco protegido.", fg=C["error"])

    def alternar(self, clave):
        self.hechos ^= {clave}
        self.apuntar()

    def vaciar(self):
        self.hechos.clear()
        self.apuntar()

    def abrir(self, que, paso):
        if que in ("novedades", "configuracion"):
            self.destroy()
            self.v.paso = paso
            return self.v.buscar_novedades() if que == "novedades" else Configuracion(self.v)
        try:
            os.startfile({"kit": self.v.k.raiz, "casa": Path.home()}.get(que, que))
        except OSError:
            self.lbl_cuenta.configure(text="Windows no lo ha podido abrir.", fg=C["error"])


class Deslizante:
    """Un lienzo con barra para listas largas dentro de una ventana pequeña."""
    def __init__(self, v, padre, ancho, alto):
        self.v = v
        marco = v.marco(padre)
        marco.pack(fill="both", expand=True)
        self.t = tk.Canvas(marco, bg=C["fondo"], highlightthickness=0, width=v.px(ancho + 20), height=v.px(alto),
                           yscrollincrement=v.px(20), takefocus=0)
        self.t.pack(side="left", fill="both", expand=True)
        self.barra = ttk.Scrollbar(marco, command=self.t.yview)
        self.t.configure(yscrollcommand=self.barra.set)
        self.cabe = True
        self.t.bind("<MouseWheel>", lambda ev: self.cabe or self.t.yview_scroll(-round(ev.delta / 60), "units"))

    def medir(self, alto):
        self.cabe = alto <= self.t.winfo_reqheight()
        self.t.configure(scrollregion=(0, 0, 1, max(alto, 1)))
        self.t.yview_moveto(0)
        if self.cabe:
            self.barra.place_forget()
        else:
            self.barra.place(in_=self.t, relx=1, rely=0, relheight=1, anchor="ne")

    def ver(self, y, alto):
        """Mueve la lista lo justo para que se vea esa fila."""
        arriba, hueco = self.t.canvasy(0), self.t.winfo_height()
        if y < arriba or y + alto > arriba + hueco:
            self.t.yview_moveto((y if y < arriba else y + alto - hueco) / float(self.t["scrollregion"].split()[3]))

    def texto(self, x, y, texto, tam=10, color="texto", fuente=FUENTE, **mas):
        return self.t.create_text(self.v.px(x), y, text=texto, fill=C[color], font=(fuente, tam), **{"anchor": "w", **mas})


class Anadir(Dialogo):
    """Buscar programas en el catálogo de Microsoft, o elegir entre los que ya están en el PC."""
    def __init__(self, v):
        super().__init__(v, "Añadir programas", "Se buscan en winget, el catálogo de Microsoft, que revisa lo que entra. Antes de "
                         "descargar nada verás quién publica cada uno y de dónde viene.")
        px = v.px
        arriba = v.marco(self.cuerpo)
        arriba.pack(fill="x", pady=(px(4), px(12)))
        caja = v.marco(arriba, "ficha", highlightthickness=1, highlightbackground=C["borde"], highlightcolor=C["claro"],
                       padx=px(10), pady=px(7))
        caja.pack(side="left", fill="x", expand=True, padx=(0, px(8)))
        self.caja = tk.Entry(caja, bg=C["ficha"], fg=C["texto"], insertbackground=C["texto"], bd=0, highlightthickness=0,
                             font=(FUENTE, 11), selectbackground=C["acento"])
        self.caja.pack(fill="x")
        v.boton(arriba, "Buscar", self.buscar).pack(side="left")
        self.btn_pc = v.boton(arriba, "Los que ya tengo en este PC", self.del_pc)
        self.btn_pc.pack(side="left", padx=(px(8), 0))
        self.lbl_que = v.etiqueta(self.cuerpo, "", 10, "claro", FUERTE, anchor="w")
        self.lbl_que.pack(fill="x", pady=(0, px(6)))
        self.lista = Deslizante(v, self.cuerpo, 820, 372)
        self.elegidos, self.filas, self.vez, self.cola, self.encima = {}, [], 0, queue.Queue(), None
        self.btn = v.boton(self.pie, "Seguir", self.aceptar, "acento")
        self.btn.pack(side="right")
        v.boton(self.pie, "Cancelar", self.cerrar).pack(side="right", padx=px(8))
        v.boton(self.pie, "Añadir un archivo mío", self.archivo).pack(side="left")
        t = self.lista.t
        t.bind("<Button-1>", lambda ev: self.pulsar(self.cual(ev)))
        t.bind("<Motion>", lambda ev: self.pasar(self.cual(ev)))
        t.bind("<Leave>", lambda ev: self.pasar(None))
        self.caja.bind("<Return>", lambda ev: self.buscar())
        t.configure(takefocus=1)
        t.bind("<FocusIn>", lambda ev: self.encima is None and self.mover(1))
        t.bind("<Down>", lambda ev: self.mover(1))
        t.bind("<Up>", lambda ev: self.mover(-1))
        t.bind("<space>", lambda ev: self.pulsar(self.encima))
        self.contar()
        self.mostrar(self.caja)
        self.del_pc()
        self.atender()

    def pedir(self, espera, titulo, orden):
        """Pregunta a winget sin parar la ventana. Si entretanto se pide otra cosa, la respuesta vieja se ignora."""
        self.vez += 1
        vez = self.vez
        self.lbl_que.configure(text=espera, fg=C["sec"])
        self.pintar([])

        def hilo():
            try:
                self.cola.put((vez, titulo, orden(), ""))
            except Exception as e:
                self.cola.put((vez, titulo, [], str(e)))
        threading.Thread(target=hilo, daemon=True).start()

    def atender(self):
        try:
            while True:
                vez, titulo, filas, error = self.cola.get_nowait()
                if vez == self.vez and titulo is None:
                    self.destroy()
                    return Comprobar(self.v, filas)
                if vez == self.vez:
                    self.lbl_que.configure(text=f"{error[0].upper()}{error[1:]}." if error else titulo(len(filas)),
                                           fg=C["error" if error else "claro"])
                    self.pintar(filas)
        except queue.Empty:
            pass
        self.reloj = self.after(100, self.atender)

    def destroy(self):
        self.after_cancel(self.reloj)
        super().destroy()

    def del_pc(self):
        self.pedir("Mirando qué tienes instalado…", lambda n: f"En este PC y todavía no en el kit: {n}" if n else
                   "Todo lo que reconozco de este PC ya está en el kit. Busca otro por su nombre.", self.v.k.los_de_este_pc)

    def buscar(self):
        texto = self.caja.get().strip()
        if len(texto) < 2:
            return self.lbl_que.configure(text="Escribe al menos dos letras del nombre.", fg=C["claro"])
        self.pedir(f"Buscando «{texto}»…", lambda n: f"Resultados de «{texto}»: {n}" + (", los 100 primeros" if n > 100 else "")
                   if n else f"No hay ninguno llamado «{texto}». Prueba con otro nombre o añade tú el archivo.",
                   lambda: self.v.k.buscar(texto))

    def pintar(self, filas):
        t, px = self.lista.t, self.v.px
        t.delete("all")
        dentro = {p["origen"].lower() for p in self.v.k.programas}
        self.filas, self.encima = [], None
        for i, (nombre, ident, version) in enumerate(filas[:100]):
            y, esta = i * px(34), ident.lower() in dentro
            medio = y + px(17)
            fondo = t.create_rectangle(0, y, px(812), y + px(33), fill=C["fondo"], outline=C["fondo"])
            casilla = t.create_image(px(10), medio, anchor="w")
            self.lista.texto(40, medio, nombre if len(nombre) < 46 else nombre[:45] + "…", color="apagado" if esta else "texto")
            self.lista.texto(400, medio, ident if len(ident) < 40 else ident[:39] + "…", 9, "apagado" if esta else "sec")
            self.lista.texto(800, medio, "Ya está en el kit" if esta else version[:22], 9, "sec", anchor="e")
            self.filas.append((nombre, ident, fondo, casilla, esta))
            self.casilla(i)
        self.lista.medir(len(self.filas) * px(34))

    def casilla(self, i):
        nombre, ident, fondo, casilla, esta = self.filas[i]
        self.lista.t.itemconfigure(casilla, image=self.v.dibujo("casilla_1_apagada" if esta else
                                                                f"casilla_{int(ident in self.elegidos)}"))

    def cual(self, ev):
        i = int(self.lista.t.canvasy(ev.y) // self.v.px(34))
        return i if 0 <= i < len(self.filas) and not self.filas[i][-1] else None

    def pasar(self, i):
        if i != self.encima:
            for x, color in ((self.encima, C["fondo"]), (i, C["encima"])):
                if x is not None and x < len(self.filas):
                    self.lista.t.itemconfigure(self.filas[x][2], fill=color, outline=color)
            self.encima = i
            self.lista.t.configure(cursor="hand2" if i is not None else "")

    def mover(self, cuanto):
        i = (-1 if self.encima is None else self.encima) + cuanto
        while 0 <= i < len(self.filas) and self.filas[i][-1]:   # los que ya están en el kit se saltan
            i += cuanto
        if 0 <= i < len(self.filas):
            self.pasar(i)
            self.lista.ver(i * self.v.px(34), self.v.px(34))

    def pulsar(self, i):
        if i is None:
            return
        nombre, ident, *_ = self.filas[i]
        if self.elegidos.pop(ident, None) is None:
            self.elegidos[ident] = nombre
        self.casilla(i)
        self.contar()

    def contar(self):
        n = len(self.elegidos)
        self.btn.configure(text=f"Seguir con {n}" if n else "Seguir", state="normal" if n else "disabled")

    def aceptar(self):
        """Antes de descargar nada, se leen las fichas y se enseña de quién es cada uno."""
        elegidos = list(self.elegidos.items())
        self.vez += 1
        vez = self.vez
        self.btn.configure(state="disabled")
        self.lbl_que.configure(text="Leyendo quién los publica…", fg=C["sec"])

        def una(x):
            try:
                return self.v.k.ficha(x[0])
            except (Fallo, OSError) as e:
                return dict(ident=x[0], nombre=x[1], error=str(e))

        def hilo():
            with ThreadPoolExecutor(4) as grupo:
                self.cola.put((vez, None, list(grupo.map(una, elegidos)), ""))
        threading.Thread(target=hilo, daemon=True).start()

    def archivo(self):
        self.destroy()
        self.v.anadir_archivo()


class Comprobar(Dialogo):
    """Quién publica cada programa elegido, para no llevarse uno que solo se le parece."""
    def __init__(self, v, fichas):
        bien = [f for f in fichas if "error" not in f]
        super().__init__(v, "¿Es el que buscas?" if len(fichas) == 1 else "¿Son los que buscas?", "Mira que el autor y la web te "
                         "suenen. Si dudas, abre su web. Todavía no se ha descargado nada.")
        px, alto = v.px, 112
        lista = Deslizante(v, self.cuerpo, 780, min(len(fichas) * alto, 460))
        t = lista.t
        for i, f in enumerate(fichas):
            y = i * px(alto)
            if i:
                t.create_line(px(4), y, px(776), y, fill=C["borde"])
            lista.texto(4, y + px(20), f["nombre"], 13, fuente=FUERTE)
            if "error" in f:
                lista.texto(4, y + px(46), f"No se añade: {f['error']}.", 10, "error")
                continue
            for j, (que, dato, nota, color) in enumerate((
                    ("Lo publica", f["autor"] or "No lo dice", "", "sec"),
                    ("Su web", sitio(f["web"]) or "No la dice", "", "sec"),
                    ("Se descarga de", sitio(f["descarga"]) or "No lo dice", *(("Es de su autor", "ok") if f["suyo"] else
                     ("Otro servidor: al llegar miro su firma", "claro"))))):
                y2 = y + px(45 + j * 21)
                lista.texto(4, y2, que, 10, "sec")
                x = lista.texto(130, y2, dato if len(dato) < 50 else dato[:49] + "…")
                if nota:
                    lista.texto(470, y2, nota, 10, color, FUERTE)
                if j == 1 and f["web"].startswith("http"):
                    t.itemconfigure(x, fill=C["claro"], font=(FUENTE, 10, "underline"))
                    t.tag_bind(x, "<Button-1>", lambda ev, w=f["web"]: webbrowser.open(w))
                    t.tag_bind(x, "<Enter>", lambda ev: t.configure(cursor="hand2"))
                    t.tag_bind(x, "<Leave>", lambda ev: t.configure(cursor=""))
        lista.medir(len(fichas) * px(alto))
        self.btn = v.boton(self.pie, "Sí, descargar" if len(bien) < 2 else f"Sí, descargar los {len(bien)}",
                           lambda: (self.destroy(), v.anadir_estos(bien)), "acento")
        self.btn.configure(state="normal" if bien else "disabled")
        self.btn.pack(side="right")
        v.boton(self.pie, "Volver a buscar", self.cerrar).pack(side="right", padx=px(8))
        self.mostrar()

    def cerrar(self):
        self.destroy()
        Anadir(self.v)


class Resumen(Dialogo):
    """Qué lleva el kit, cuánto ocupa y dónde está cada cosa. Tras instalar, solo lo que se acaba de poner."""
    def __init__(self, v, solo=None):
        k = v.k
        nombres = list(dict.fromkeys(solo)) if solo else [p["nombre"] for p in k.programas]
        nombres = [n for n in nombres if n in v.por_nombre]
        total = sum(k.pesa(n) + k.pesa(n + PORTABLE) for n in v.por_nombre)
        if solo:
            mal = sum(n in v.motivos for n in nombres)
            texto = f"Programas puestos en este PC: {len(nombres) - mal}." + (f" No ha podido ser con {mal}." if mal else "")
        else:
            texto = (f"{len(nombres)} programas que ocupan {megas(total)}. Pincha en una ruta para abrir su carpeta.")
        super().__init__(v, "Resumen de la instalación" if solo else "Resumen del kit", texto)
        px, self.lista = v.px, Deslizante(v, self.cuerpo, 860, min(max(len(nombres), 3) * 102, 480))
        t, letra = self.lista.t, tkfont.Font(root=v, family=FUENTE, size=9)
        for i, n in enumerate(nombres):
            y, clave = i * px(102), v.clave(n)
            if i:
                t.create_line(px(4), y, px(846), y, fill=C["borde"])
            t.create_image(px(4), y + px(51), image=v.dibujo(n + "_grande"), anchor="w")
            self.lista.texto(88, y + px(20), n, 12, fuente=FUERTE)
            archivo, mal = k.archivo(clave), v.motivos.get(n)
            estado, color = (("No ha podido ser", "error") if mal else ("Instalado", "ok") if solo else
                             (megas(k.pesa(clave)) if archivo else "Sin descargar", "claro" if archivo else "apagado"))
            self.lista.texto(844, y + px(20), estado, 11, color, FUERTE, anchor="e")
            aqui = k.lugares.get(n, ("",))[0]
            if n in v.ajustes.lista:
                sitio = v.ajustes.sitio(n)
                hay = f"copia del {v.fecha(datetime.fromisoformat(v.guardados[n]['fecha']))}" if n in v.guardados else "sin copia"
            else:
                sitio, hay = "", "El kit no sabe copiar la de este programa"
            filas = (("Motivo" if mal else "Instalador", f"{mal[0].upper()}{mal[1:]}." if mal else str(archivo or "Sin descargar"),
                      "" if mal else archivo, ""),
                     ("En este PC", aqui or ("Sí, pero Windows no dice dónde" if v.estados[n][0] != "falta" else "No está instalado"),
                      aqui, ""),
                     ("Configuración", sitio or hay, sitio if Path(sitio or "?").exists() else "", hay if sitio else ""))
            for j, (que, ruta, abre, nota) in enumerate(filas):
                alto = y + px(42 + j * 19)
                self.lista.texto(88, alto, que, 9, "sec")
                hueco = px(740 - 184) - (letra.measure(nota) if nota else 0) + px(90)
                while letra.measure(ruta) > hueco:      # se recorta por el medio, para ver el disco y el archivo
                    corte = len(ruta) // 2
                    ruta = ruta[:corte - 2] + "…" + ruta[corte + 1:]
                enlace = self.lista.texto(184, alto, ruta, 9, "texto" if abre or (mal and not j) else "sec")
                if nota:
                    self.lista.texto(844, alto, nota, 9, "sec", anchor="e")
                if abre:
                    t.tag_bind(enlace, "<Button-1>", lambda ev, x=str(abre): self.abrir(x))
                    t.tag_bind(enlace, "<Enter>", lambda ev, x=enlace: (t.itemconfigure(x, fill=C["claro"]),
                                                                        t.configure(cursor="hand2")))
                    t.tag_bind(enlace, "<Leave>", lambda ev, x=enlace: (t.itemconfigure(x, fill=C["texto"]),
                                                                        t.configure(cursor="")))
        self.lista.medir(len(nombres) * px(102))
        v.boton(self.pie, "Cerrar", self.cerrar).pack(side="right")
        if solo and any(n in v.guardados and n not in v.motivos for n in nombres):
            v.boton(self.pie, "Poner mi configuración", lambda: (self.destroy(), v.elegir_poner()), "acento").pack(
                side="right", padx=px(8))
        sobra = [] if solo else k.sobrantes()
        if sobra:
            tam = megas(sum(map(k.pesa, sobra)))
            v.boton(self.pie, f"Liberar {tam}", lambda: self.liberar(sobra, tam)).pack(side="left")
            v.etiqueta(self.pie, f"Hay {len(sobra)} programas guardados dos veces, instalador y portable.", 9, "sec").pack(
                side="left", padx=px(12))
        self.mostrar()

    @staticmethod
    def abrir(ruta):
        r = Path(ruta)
        if r.is_file():
            subprocess.Popen(f'explorer /select,"{r}"')
        else:
            os.startfile(r)

    def liberar(self, sobra, tam):
        if messagebox.askyesno("Liberar espacio", f"Se borran del kit {len(sobra)} archivos que no usas ({tam}):\n\n"
                               f"{', '.join(sobra)}.\n\nSe queda la forma que tienes elegida en cada programa. Si un día "
                               "quieres la otra, se vuelve a descargar.", parent=self):
            try:
                self.v.k.quitar_sobrantes()
            except OSError as e:
                self.v.mensaje(f"No he podido borrar alguno: {e.strerror or e}.", "error")
            self.destroy()
            self.v.refrescar()
            Resumen(self.v)


class QueEs(Dialogo):
    """Qué es la aplicación, contado para quien la abre por primera vez."""
    def __init__(self, v, primera=False):
        super().__init__(v, "¿Qué es el Kit de Windows?", "Una carpeta con los instaladores de tus programas. Cuando estrenes o "
                         "reinstales Windows, los pones todos desde aquí, sin ir buscándolos uno a uno por internet.")
        px, k = v.px, v.k
        total = sum(x.stat().st_size for x in k.carpeta.glob("*") if x.is_file()) if k.carpeta.exists() else 0
        app = f"La aplicación pesa solo {megas(Path(sys.executable).stat().st_size)}. " if CONGELADO else "La aplicación pesa muy poco. "
        cosas = (
            ("¿Qué puedo hacer?", "Instalar tus programas uno tras otro, añadir los que quieras, tenerlos al día y llevarte "
             "cómo los tienes configurados."),
            ("¿Se instala en mi PC?", "No. Es un solo archivo, KitWindows.exe, y guarda todo lo suyo en su misma carpeta. Para "
             "quitarlo, borra la carpeta. Los programas que hayas instalado con él se quedan."),
            ("¿Por qué ocupa tanto la carpeta?", app + (f"Los otros {megas(total)} son los instaladores de tus programas: van "
             "dentro para que funcione sin internet." if total else "La carpeta irá creciendo al descargar instaladores: van "
             "dentro para que funcione sin internet.")),
            ("¿Qué cambia en mi PC?", "Nada hasta que tú lo confirmes. Buscar versiones o añadir programas solo descarga "
             "archivos a esta carpeta; no los instala."),
            ("¿De dónde salen los programas?", "De sus autores, a través de winget, el catálogo que revisa Microsoft, o de "
             "GitHub. Se comprueba que el archivo no está alterado y verás quién lo firma."),
            ("¿Puedo llevármelo?", "Sí. Copia la carpeta entera a un USB o a otro disco antes de reinstalar: el disco C: se "
             "borra."))
        cuerpo = v.marco(self.cuerpo)
        cuerpo.pack(fill="x")
        for i, (pregunta, respuesta) in enumerate(cosas):
            f = v.marco(cuerpo)
            f.grid(row=i // 2, column=i % 2, sticky="new", padx=(0, px(32)) if i % 2 == 0 else 0, pady=(px(10), px(6)))
            v.etiqueta(f, pregunta, 12, "claro", FUERTE).pack(anchor="w")
            v.etiqueta(f, respuesta, 10, justify="left", wraplength=px(384)).pack(anchor="w", pady=(px(4), 0))
        if primera:
            v.etiqueta(self.pie, "Puedes volver a leer esto en «¿Qué es esto?», arriba.", 9, "sec").pack(side="left")
        else:
            v.boton(self.pie, "Ver la carpeta", lambda: os.startfile(k.raiz)).pack(side="left")
        v.boton(self.pie, "Empezar" if primera else "Cerrar", self.cerrar, "acento" if primera else "boton").pack(side="right")
        self.mostrar()


class Novedades(Dialogo):
    """Qué instaladores del kit tienen versión nueva. Primero mira y enseña; descargar lo decide el usuario."""
    def __init__(self, v):
        super().__init__(v, "Versiones nuevas", "Preguntando en los sitios oficiales qué versión es la última. Todavía no se "
                         "descarga nada…")
        px, self.marcas, self.filas, self.hay, self.mal, self.pendientes = v.px, {}, {}, {}, {}, None
        nombres = [p["nombre"] for p in v.k.programas]
        lado = v.dibujo("casilla_0").width()
        self.vacio = tk.PhotoImage(master=self, width=lado, height=lado)
        mitad = (len(nombres) + 1) // 2
        for col, parte in zip(self.columnas(400), (nombres[:mitad], nombres[mitad:])):
            for n in parte:
                f = v.marco(col, padx=px(10), pady=px(2), highlightthickness=1, highlightbackground=C["fondo"])
                f.pack(fill="x")
                casilla, icono = v.etiqueta(f, image=v.dibujo("casilla_0_apagada")), v.etiqueta(f, image=v.dibujo(n))
                nombre, estado = v.etiqueta(f, n, 10), v.etiqueta(f, "Mirando…", 9, "apagado")
                casilla.pack(side="left", padx=(0, px(10)))
                icono.pack(side="left", padx=(0, px(10)))
                nombre.pack(side="left")
                estado.pack(side="right")
                self.filas[n] = f, casilla, icono, nombre, estado
        self.btn = v.boton(self.pie, "Descargar", self.aceptar, "acento")
        self.btn.configure(state="disabled")
        self.btn.pack(side="right")
        self.btn_cerrar = v.boton(self.pie, "Cancelar", self.cerrar)
        self.btn_cerrar.pack(side="right", padx=px(8))
        self.mostrar()

    def suceso(self, que, clave, detalle):
        n = clave.removesuffix(PORTABLE)
        if not self.winfo_exists() or que == "buscando":
            return
        if n not in self.filas:
            return self.lbl_texto.configure(text=f"No he podido mirar: {detalle}", fg=C["error"])
        if que == "hay":
            tengo = self.v.k.versiones[clave]["Version"] if self.v.k.archivo(clave) else ""
            propio = self.v.por_nombre[n]["tipo"] == "propio"
            self.hay[n] = "Más nueva en este PC" if propio else f"{tengo} → {detalle}" if tengo else f"Sin descargar: {detalle}"
        elif que == "fallo":
            self.mal[n] = detalle
        texto, color = ((self.hay[n], "claro") if n in self.hay else ("No he podido mirarla", "error") if n in self.mal
                        else ("Ya tiene la última", "sec"))
        self.filas[n][-1].configure(text=texto, fg=C[color])

    def terminar(self, pendientes):
        if not self.winfo_exists():
            return
        self.pendientes = pendientes
        nuevos = dict.fromkeys(x[0].removesuffix(PORTABLE) for x in pendientes)
        for n in nuevos:
            # Lo que ya llevas se renueva; lo que nunca has descargado, lo eliges tú.
            self.marcas[n] = any(x[0].removesuffix(PORTABLE) == n and self.v.k.archivo(x[0]) for x in pendientes)
            self.fila(None, self.filas[n], lambda n=n: self.alternar(n))
        for n, f in self.filas.items():
            if n not in nuevos:
                f[1].configure(image=self.vacio)
        if nuevos:
            texto = ("Elige qué instaladores quieres descargar al kit. Se bajan de sus sitios oficiales y no se instala "
                     "nada en tu PC.")
        else:
            texto = "" if self.mal else "No hace falta descargar nada: el kit ya tiene la última versión de todo."
            self.btn.pack_forget()
            self.btn_cerrar.configure(text="Volver a la guía" if self.v.paso else "Cerrar")
        if self.mal:
            texto = f"{texto} De {len(self.mal)} no he podido mirar la versión: {next(iter(self.mal.values()))}.".strip()
        self.lbl_texto.configure(text=texto)
        self.contar()

    def alternar(self, n):
        self.marcas[n] = not self.marcas[n]
        self.contar()

    def contar(self):
        for n, si in self.marcas.items():
            self.filas[n][1].configure(image=self.v.dibujo(f"casilla_{int(si)}"))
        n = sum(self.marcas.values())
        self.btn.configure(text=f"Descargar {n} instalador{'es' * (n != 1)}", state="normal" if n else "disabled")

    def aceptar(self):
        self.destroy()
        self.v.descargar([x for x in self.pendientes if self.marcas[x[0].removesuffix(PORTABLE)]])

    def cerrar(self):
        self.destroy()
        if self.pendientes is None:
            self.v.pedir_parar()    # cuando acabe de parar, la ventana principal vuelve a la guía si toca
        else:
            self.v.volver(hecho=not self.pendientes and not self.mal)


if __name__ == "__main__":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    try:
        preparar_carpeta()
        Ventana().mainloop()
    except OSError as error:
        ctypes.windll.user32.MessageBoxW(None, f"No puedo usar la carpeta del kit ({RAIZ}):\n\n{error}",
                                         "Kit de Windows", 0x10)
