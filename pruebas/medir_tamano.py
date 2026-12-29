"""Cuánto tarda la ventana en recolocarse y repintarse cada vez que cambia de tamaño. Uso: medir_tamano.py [qué quitar]"""
import ctypes, importlib.machinery, importlib.util, sys, time, statistics
from pathlib import Path
R = Path(__file__).parent.parent; sys.path.insert(0, str(R)); quitar = sys.argv[1:] ; sys.argv = ["x", str(R / "mi kit")]
ctypes.windll.shcore.SetProcessDpiAwareness(1)
l = importlib.machinery.SourceFileLoader("v", str(R / "KitWindows.pyw")); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("v", l)); l.exec_module(m)
v = m.Ventana(); v.attributes("-topmost", 1)
for _ in range(20): v.update(); time.sleep(.01)
def todos(w):
    yield w
    for h in w.winfo_children(): yield from todos(h)
if "botones" in quitar:
    for w in todos(v):
        if isinstance(w, m.Boton): w.pack_forget()
if "cabecera" in quitar: v.titulo.delete("all")
if "iconos" in quitar:
    for f in v.filas.values(): v.lienzo.itemconfigure(f["icono"], image=""); v.lienzo.itemconfigure(f["casilla"], image="")
if "lista" in quitar: v.lienzo.pack_forget()
if "ficha" in quitar: v.ficha.pack_forget()
v.update(); u = ctypes.windll.user32; h = u.GetParent(v.winfo_id()); t = []
for i in range(60):
    k = i % 60; k = k if k < 30 else 60 - k
    a = time.perf_counter(); u.SetWindowPos(h, 0, 0, 0, 1100 + k * 12, 740 + k * 5, 0x16); v.update(); t.append((time.perf_counter() - a) * 1000)
print(f"{'sin ' + ' '.join(quitar) if quitar else 'todo':28} media {statistics.mean(t):5.1f} ms   peor {max(t):5.1f} ms"); v.destroy()
