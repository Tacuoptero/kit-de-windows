"""Abre la ventana con el kit de verdad y la fotografía en las ventanas de añadir y de resumen. No instala nada."""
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
def ventana(abrir, nombre):
    abrir(); l = [x for x in v.winfo_children() if isinstance(x, m.Dialogo)][-1]; l.attributes("-topmost", 1); v.update(); time.sleep(.3); v.update()
    x, y = l.winfo_rootx(), l.winfo_rooty(); ImageGrab.grab((x, y - 32, x + l.winfo_width(), y + l.winfo_height()), all_screens=True).save(S / f"{nombre}.png"); print(nombre, l.winfo_width(), l.winfo_height()); return l
# Qué es, resumen (del kit y tras instalar) y añadir
ventana(lambda: m.QueEs(v, True), "n1_que_es").destroy(); ventana(lambda: m.Resumen(v), "n2_resumen").destroy()
v.guardados = v.ajustes.guardados(); v.motivos["ShareX"] = "cancelado o con error (código 1602)"; ventana(lambda: m.Resumen(v, ["VLC", "ShareX", "7-Zip"]), "n3_instalado").destroy(); v.motivos.clear()
def hasta(l, texto):
    t = time.time()
    while not l.lbl_que["text"].startswith(texto) and time.time() - t < 30: v.update(); time.sleep(.02)
    print("    ", l.lbl_que["text"], round(time.time() - t, 1), "s")
l = ventana(lambda: m.Anadir(v), "n4_anadir"); hasta(l, "En este PC"); l.caja.insert(0, "discord"); l.buscar(); hasta(l, "Resultados"); g = l.lista.t.event_generate; l.lista.t.focus_force(); v.update(); g("<space>"); [g("<Down>") for _ in range(20)]; g("<space>"); v.update(); print("con el teclado:", len(l.elegidos) == 2 and l.lista.t.canvasy(0) > 0); ventana(lambda: 0, "n5_discord"); l.elegidos.clear(); l.caja.delete(0, "end"); l.caja.insert(0, "sumatrapdf"); l.buscar(); hasta(l, "Resultados de «suma"); l.pulsar([x[1] for x in l.filas].index("SumatraPDF.SumatraPDF"))
l.pulsar(0) if not l.elegidos else 0; l.elegidos["Discord.Discord"] = "Discord"; l.elegidos["No.Existe"] = "Uno que no existe"; l.aceptar(); t = time.time()
while not isinstance(v.winfo_children()[-1], m.Comprobar) and time.time() - t < 20: v.update(); time.sleep(.02)
c = ventana(lambda: 0, "n8_comprobar"); c.destroy(); v.anadir_estos([v.k.ficha("SumatraPDF.SumatraPDF")]); print("al añadir trabaja:", v.trabajando)
while v.trabajando: v.update(); time.sleep(.02)
foto("n6_anadido"); print("añadido:", v.actual, v.k.archivo("SumatraPDF"), v.lbl_mensaje["text"])
m.messagebox.askyesno = lambda *a, **k: True; v.quitar(); foto("n7_quitado"); print("quitado:", "SumatraPDF" not in v.filas, v.k.archivo("SumatraPDF"), v.actual)
while v.k.sin_mirar(): v.update(); time.sleep(.05)
v.destroy(); shutil.rmtree(KIT)
