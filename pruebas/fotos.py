"""Abre la ventana con el kit de verdad y la fotografía en varios estados. No instala nada."""
import ctypes, shutil, importlib.machinery, importlib.util, sys, time
from pathlib import Path
from PIL import ImageGrab
R = Path(__file__).parent.parent; sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "pruebas")); from copia import copia; KIT = copia(sys.argv[2] if len(sys.argv) > 2 else R / "mi kit"); S = Path(sys.argv[1]); sys.argv = ["x", str(KIT)]
ctypes.windll.shcore.SetProcessDpiAwareness(1)
l = importlib.machinery.SourceFileLoader("v", str(R / "KitWindows.pyw")); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("v", l)); l.exec_module(m)
v = m.Ventana(); v.state("normal"); v.update(); time.sleep(.3); v.update()
def foto(n):
    v.attributes("-topmost", 1); v.lift(); v.update(); time.sleep(.3); v.update()
    x, y = v.winfo_rootx(), v.winfo_rooty(); ImageGrab.grab((x, y - 32, x + v.winfo_width(), y + v.winfo_height()), all_screens=True).save(S / f"{n}.png")
v.elegir("VLC"); v.portables.add("VLC"); v.pintar_ficha(); foto("a_vlc")
mal = []
for n in v.orden:   # ¿cabe la ficha de todos?
    v.elegir(n); v.update(); fin = v.f_modo.winfo_y() + v.f_modo.winfo_height()
    if fin > v.f_versiones.winfo_y() or v.btn_bajar.winfo_ismapped() and v.btn_bajar.winfo_y() + v.btn_bajar.winfo_height() > v.f_versiones.winfo_y(): mal.append((n, fin - v.f_versiones.winfo_y()))
print("ventana", v.winfo_width(), v.winfo_height(), "lista", v.alto_lista, "reparto", v.reparto, "fichas que no caben:", mal)
# El resaltado: encendido en cualquier punto de la fila, apagado al salir.
f = v.filas["Core Temp"]; t = v.lienzo; t.yview_moveto(0); v.update(); y = f["y"] + 15; color = lambda: t.itemcget(f["fondo"], "fill"); r = []
for x in (t.coords(f["nombre"])[0] + 5, t.coords(f["estado"])[0] - 5, f["x"] + 60): t.event_generate("<Motion>", x=int(x), y=y); v.update(); r.append(color() == m.C["encima"])
t.event_generate("<Motion>", x=int(v.filas["Krokiet"]["x"]) + 100, y=v.filas["Krokiet"]["y"] + 15); v.update(); r.append(color() == m.C["fondo"]); t.event_generate("<Leave>"); v.update(); r.append(v.encima is None); print("resaltado bien:", all(r))
antes = v.marcas["Core Temp"]; cas = int(f["x"]) + 18; t.event_generate("<Button-1>", x=cas, y=y); v.update(); una = v.marcas["Core Temp"] != antes; t.event_generate("<Button-1>", x=cas + 120, y=y); v.update(); print("casilla y selección bien:", una and v.actual == "Core Temp" and v.marcas["Core Temp"] != antes)
t.event_generate("<Button-1>", x=cas, y=y); v.update(); v.elegir("Krokiet"); t.event_generate("<Motion>", x=cas + 80, y=y)
v.btn_config.poner("encima", True); foto("a2_raton"); v.btn_config.poner("encima", False)
v.state("zoomed"); v.update(); time.sleep(.3); foto("b_grande"); print("maximizada: reparto", v.reparto); v.state("normal"); v.update(); v.geometry("1080x690"); v.elegir("Everything"); foto("b_pequena"); v.geometry("1180x800"); v.update()
def ventana(abrir, nombre):
    abrir(); l = [x for x in v.winfo_children() if isinstance(x, m.Dialogo)][-1]; l.attributes("-topmost", 1); v.update(); time.sleep(.3); v.update()
    x, y = l.winfo_rootx(), l.winfo_rooty(); ImageGrab.grab((x, y - 32, x + l.winfo_width(), y + l.winfo_height()), all_screens=True).save(S / f"{nombre}.png"); print(nombre, l.winfo_width(), l.winfo_height()); return l
real = v.k.datos; v.k.datos = S; (S / "lista para formatear.json").unlink(missing_ok=True)
l = ventana(lambda: m.Guia(v), "e_guia"); l.alternar("kit"); l.alternar("llevar"); l.destroy(); l = ventana(lambda: m.Guia(v), "e_guia"); print("recuerda lo tachado:", l.hechos == {"kit", "llevar"}); l.destroy(); v.k.datos = real
# Un botón propio: pulsa, se arrepiente al salir, y apagado no hace nada
veces = []; b = m.Boton(v, v, "x", lambda: veces.append(1), "boton", False); g = b.event_generate; b.place(x=5, y=5); v.update()
g("<Enter>"); g("<ButtonPress-1>"); g("<ButtonRelease-1>"); g("<ButtonPress-1>"); g("<Leave>"); g("<ButtonRelease-1>"); g("<Enter>"); b.configure(state="disabled"); g("<ButtonPress-1>"); g("<ButtonRelease-1>"); b.pulsar(); print("botón bien:", len(veces) == 1); b.destroy()
# Mensaje de ayuda
b = v.btn_novedades; donde = v.winfo_containing; v.winfo_containing = lambda *a: b; b.event_generate("<Enter>"); t = time.time()
while time.time() - t < .7: v.update(); time.sleep(.02)
h = [x for x in v.winfo_children() if isinstance(x, m.tk.Toplevel)]; print("ayuda visible:", len(h) == 1 and h[0].winfo_viewable()); x, y = v.winfo_rootx(), v.winfo_rooty(); ImageGrab.grab((x, y, x + v.winfo_width(), y + 300), all_screens=True).save(S / "h_ayuda.png"); b.event_generate("<Leave>"); v.winfo_containing = donde; v.update()
# Guardar de verdad la configuración, pero en la carpeta de fotos y no en el kit
v.ajustes.carpeta = S / "ajustes"; shutil.rmtree(S / "ajustes", ignore_errors=True); v.guardados = {}
ventana(lambda: m.Configuracion(v), "f1_config").destroy(); l = ventana(v.elegir_guardar, "f2_guardar"); l.aceptar()
while v.trabajando: v.update(); time.sleep(.02)
foto("f3_guardado"); ventana(lambda: m.Configuracion(v), "f4_config").destroy(); ventana(v.elegir_poner, "g_poner").destroy(); shutil.rmtree(S / "ajustes")
# Mirar versiones de verdad, con internet; se finge que el kit tiene un VLC viejo y no se descarga nada
v.portables.discard("VLC"); v.k.versiones["VLC"]["Version"] = "3.0.20"; t = time.time(); v.buscar_novedades(); l = v.novedades; ventana(lambda: 0, "i1_mirando")
while v.trabajando: v.update(); time.sleep(.02)
print("mirar tarda", round(time.time() - t), "s", l.hay, l.mal); ventana(lambda: 0, "i2_novedades"); l.destroy()
v.guardados = {}; v.modo, v.instalados = "instalar", []; v.empezar(lambda: time.sleep(1.2), 4); v.suceso("instalando", "7-Zip", "2 de 4"); v.suceso("fallo", "Krokiet", "el archivo está dañado; no lo abro"); foto("c_trabajando")
while v.trabajando: v.update(); time.sleep(.02)
[x.destroy() for x in v.winfo_children() if isinstance(x, m.Dialogo)]; foto("d_fallo")
while v.k.sin_mirar(): v.update(); time.sleep(.05)
v.destroy(); shutil.rmtree(KIT)
