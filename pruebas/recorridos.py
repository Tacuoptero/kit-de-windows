"""Recorre la guía como lo haría una persona y comprueba que siempre se vuelve a su paso. No toca el kit ni el PC."""
import ctypes, importlib.machinery, importlib.util, json, shutil, sys, time
from pathlib import Path
from PIL import ImageGrab
R = Path(__file__).parent.parent; sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "pruebas")); from copia import copia; KIT = copia(sys.argv[2] if len(sys.argv) > 2 else R / "mi kit"); S = Path(sys.argv[1]); sys.argv = ["x", str(KIT)]
ctypes.windll.shcore.SetProcessDpiAwareness(1)
l = importlib.machinery.SourceFileLoader("v", str(R / "KitWindows.pyw")); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("v", l)); l.exec_module(m)
D = S / "recorrido"; shutil.rmtree(D, ignore_errors=True); D.mkdir()
v = m.Ventana(); v.state("normal"); v.update(); v.k.datos = D; v.ajustes.carpeta = D / "ajustes"; v.guardados = {}; mal = 0
def ok(c, q):
    global mal; mal += not c; print("OK   " if c else "MAL  ", q)
def ventana():
    v.update(); h = [x for x in v.winfo_children() if isinstance(x, m.Dialogo)]; assert len(h) < 2, h; return h[0] if h else None
def pulsa(texto, n=0):
    def todos(w):
        for h in w.winfo_children(): yield h; yield from todos(h)
    [b for b in todos(ventana()) if isinstance(b, m.Boton) and b["text"].startswith(texto)][n].pulsar(); v.update()
def espera(seg=25):
    t = time.time()
    while v.trabajando and time.time() - t < seg: v.update(); time.sleep(.01)
    v.update(); time.sleep(.15); v.update()
def en_guia(paso, hecho):
    g = ventana(); f = g.focus_lastfor() if isinstance(g, m.Guia) else None
    return f is not None and g.casillas[paso][0].master is f and (paso in g.hechos) == hecho
def foto(n):
    w = ventana(); w.attributes("-topmost", 1); v.update(); time.sleep(.3); v.update(); x, y = w.winfo_rootx(), w.winfo_rooty()
    ImageGrab.grab((x, y - 32, x + w.winfo_width(), y + w.winfo_height()), all_screens=True).save(S / f"{n}.png"); print("     ", n, w.winfo_width(), w.winfo_height())
def mirar(res, tarda=0):
    def f(avisa, parar):
        for p in v.k.programas: avisa(p["nombre"], "hay" if any(x[0] == p["nombre"] for x in res) else "aldia", "9")
        t = time.time()
        while time.time() - t < tarda and not parar(): time.sleep(.01)
        return [] if parar() else res
    return f
G = lambda: m.Guia(v)
G(); v.k.mirar = mirar([]); pulsa("Ver versiones"); espera(); pulsa("Volver a la guía"); ok(en_guia("kit", True), "versiones: todo al día, vuelve al paso 1 y lo marca")
ventana().vaciar(); v.k.mirar = mirar([("VLC", "winget:x", False, "9", None)]); pulsa("Ver versiones"); espera(); pulsa("Cancelar"); ok(en_guia("kit", False), "versiones: cancelar vuelve al paso 1 sin marcarlo")
v.k.bajar = lambda p, avisa, parar: avisa("VLC", "nuevo", "9"); pulsa("Ver versiones"); espera(); pulsa("Descargar 1"); espera(); ok(en_guia("kit", True), "versiones: al terminar la descarga vuelve al paso 1")
ventana().vaciar(); v.k.bajar = lambda p, avisa, parar: avisa("VLC", "fallo", "sin red"); pulsa("Ver versiones"); espera(); pulsa("Descargar 1"); espera(); ok(en_guia("kit", False), "versiones: si falla, vuelve sin marcarlo y lo cuenta"); foto("k3_fallo")
v.k.mirar = mirar([], 5); pulsa("Ver versiones"); pulsa("Cancelar"); espera(); ok(en_guia("kit", False), "versiones: cancelar a medias también vuelve")
pulsa("Abrir"); foto("k1_config"); pulsa("Volver a la guía"); ok(en_guia("config", False), "configuración: cerrar vuelve al paso 2")
pulsa("Abrir"); pulsa("Elegir qué"); pulsa("Cancelar"); ok(isinstance(ventana(), m.Configuracion), "configuración: cancelar da un solo paso atrás")
pulsa("Elegir qué"); pulsa("Guardar copia"); espera(); ok(en_guia("config", True), "configuración: al guardar vuelve al paso 2 y lo marca"); foto("k2_guia")
hecho = []; v.ajustes.recuperar = lambda n: hecho.append(n)
pulsa("Abrir", 2); foto("k4_config"); pulsa("Elegir dónde"); pulsa("Ponerla en"); espera(); ok(en_guia("ajustes", True) and len(hecho) > 5, f"configuración: al ponerla (simulado en {len(hecho)}) vuelve al paso 4")
def falla(n): raise m.Fallo("está abierto: ciérralo y vuelve a probar")
ventana().vaciar(); v.ajustes.recuperar = falla; pulsa("Abrir", 2); pulsa("Elegir dónde"); pulsa("Ponerla en"); espera(); ok(en_guia("ajustes", False), "configuración: si falla, vuelve sin marcarlo")
ventana().cerrar(); ok(ventana() is None and v.paso is None, "cerrar la guía deja la ventana principal")
v.k.mirar = mirar([]); v.buscar_novedades(); espera(); pulsa("Cerrar"); ok(ventana() is None, "desde la ventana principal, se vuelve a la principal")
m.Configuracion(v); pulsa("Elegir qué"); pulsa("Guardar copia"); espera(); ok(ventana() is None and "Copia guardada" in v.lbl_mensaje["text"], "guardar desde la principal también se queda en ella")
# Al terminar de instalar, las marcas se quedan como las dejó el usuario
def cierra():
    w = ventana(); w and w.cerrar(); v.update()
v.estados = {x: ("falta", "") for x in v.estados}; v.k.estados = lambda: {x: ("puesto", "1") if x in ya else ("falta", "") for x in v.por_nombre}; ya = set()
def pon(p, portable):
    if p["nombre"] == "VLC": raise m.Fallo("cancelado")
    ya.add(p["nombre"])
v.k.instalar = pon; v.marcar(set()); v.marcas.update({"VLC": True, "7-Zip": True, "Everything": True}); v.contar(); v.instalar(); espera(); cierra()
ok([x for x in v.marcas if v.marcas[x]] == ["VLC"] and v.btn_instalar["text"] == "Instalar 1 programa", "instalar: quita la marca de los puestos, deja el que falló y no marca otros")
v.ajustes.recuperar = lambda n: "nuevo"; v.trabajar_ajustes("recuperar", ["VLC", "Everything"], ""); espera(); ok("anteriores" not in v.lbl_mensaje["text"] and "2 programas" in v.lbl_mensaje["text"], "configuración: si no había nada antes, no dice que lo ha guardado")
v.ajustes.recuperar = lambda n: "apartado" if n == "VLC" else "nuevo"; v.trabajar_ajustes("recuperar", ["VLC", "Everything"], ""); espera(); ok("La que tenía VLC está en" in v.lbl_mensaje["text"], "configuración: si había, dice de cuál")
# Pantallas pequeñas: nada cortado, con aviso rojo en todos
v.motivos = {x: "está abierto: ciérralo (mira también junto al reloj) y vuelve a probar" for x in v.por_nombre}; v.minsize(1, 1)
for an, al in ((1024, 697), (984, 688), (1280, 640), (1366, 705)):
    v.geometry(f"{v.px(an)}x{v.px(al)}+20+20"); v.update(); time.sleep(.1); v.update(); cortados = []
    for x in v.por_nombre:
        v.elegir(x); v.update()
        if v.f_modo.winfo_height() < v.f_modo.winfo_reqheight(): cortados.append(x)
    b = v.btn_que_es; ok(not cortados and b.winfo_x() + b.winfo_reqwidth() <= v.titulo.winfo_width(), f"pantalla de {an} x {al}: cabecera y fichas enteras {cortados}")
    if an == 1024: v.elegir("VLC"); v.attributes("-topmost", 1); v.update(); time.sleep(.3); v.update(); ImageGrab.grab((v.winfo_rootx(), v.winfo_rooty(), v.winfo_rootx() + v.winfo_width(), v.winfo_rooty() + v.winfo_height()), all_screens=True).save(S / "k8_pequena.png"); v.attributes("-topmost", 0)
v.k.datos = KIT / "datos"
while v.k.sin_mirar(): v.update(); time.sleep(.05)
v.destroy(); shutil.rmtree(D); shutil.rmtree(KIT); print("\nTODO BIEN" if not mal else f"\n{mal} MAL"); sys.exit(bool(mal))
