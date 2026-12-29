"""Las capturas del README, con un PC inventado. Uso: capturas.py <carpeta> <kit con instaladores>"""
import ctypes, shutil, importlib.machinery, importlib.util, sys, time
from pathlib import Path
from PIL import ImageGrab
R = Path(__file__).parent.parent; sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "pruebas")); from copia import copia; KIT = copia(sys.argv[2] if len(sys.argv) > 2 else R / "mi kit"); S = Path(sys.argv[1]); sys.argv = ["x", str(KIT)]
ctypes.windll.shcore.SetProcessDpiAwareness(1)
l = importlib.machinery.SourceFileLoader("v", str(R / "KitWindows.pyw")); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("v", l)); l.exec_module(m)
import json
LISTA = json.loads((R / "programas.json").read_text(encoding="utf-8")); vers = json.loads((KIT / "datos/versiones.json").read_text(encoding="utf-8-sig"))
mios = [dict(nombre="Discord", grupo=m.kit.MIOS if hasattr(m, "kit") else "Añadidos por mí", tipo="instalador", origen="Discord.Discord", uso="De Discord Inc.", explica="Discord is the easiest way to talk over voice, video, and text.", web="https://discord.com", detectar="")]
(KIT / "datos/programas.json").write_text(json.dumps(LISTA + mios), encoding="utf-8")
suyos = {p["nombre"] for p in LISTA}
(KIT / "datos/versiones.json").write_text(json.dumps([v for v in vers if v["Nombre"].removesuffix(" portable") in suyos and not v["Nombre"].endswith(" portable")]), encoding="utf-8")
for x in (KIT / "datos/ajustes").iterdir():
    if x.name not in suyos: shutil.rmtree(x)
from kit import Kit
def estados(self):
    res = {}; self.lugares = {}
    for i, p in enumerate(self.programas):
        n = p["nombre"]; e = ("puesto", "viejo", "puesto", "falta", "puesto")[i % 5]; res[n] = (e, "" if e == "falta" else "1.0")
        if e != "falta": self.lugares[n] = (rf"C:\Program Files\{n}", "")
    return res
Kit.estados = estados; CASA = str(Path.home())
limpio = lambda t: str(t).replace(str(KIT), r"E:\KitWindows").replace(CASA, r"C:\Users\ana")
t1, t2 = m.Deslizante.texto, m.Ventana.etiqueta
m.Deslizante.texto = lambda self, x, y, texto, *a, **k: t1(self, x, y, limpio(texto), *a, **k)
m.Ventana.etiqueta = lambda self, padre, texto="", *a, **k: t2(self, padre, limpio(texto), *a, **k)
v = m.Ventana(); v.state("normal"); v.update(); v.geometry("1560x780+60+60"); v.update(); time.sleep(.3); v.update()
def foto(n):
    v.attributes("-topmost", 1); v.lift(); v.update(); time.sleep(.3); v.update()
    x, y = v.winfo_rootx(), v.winfo_rooty(); ImageGrab.grab((x, y - 32, x + v.winfo_width(), y + v.winfo_height()), all_screens=True).save(S / f"{n}.png")
def ventana(abrir, nombre):
    abrir(); l = [x for x in v.winfo_children() if isinstance(x, m.Dialogo)][-1]; l.attributes("-topmost", 1); v.update(); time.sleep(.3); v.update()
    x, y = l.winfo_rootx(), l.winfo_rooty(); ImageGrab.grab((x, y - 32, x + l.winfo_width(), y + l.winfo_height()), all_screens=True).save(S / f"{nombre}.png"); print(nombre, l.winfo_width(), l.winfo_height()); return l
v.elegir("VLC"); foto("01_principal"); ventana(lambda: m.Resumen(v), "03_resumen").destroy(); ventana(lambda: m.Configuracion(v), "04_configuracion").destroy(); ventana(lambda: m.Guia(v), "05_guia").destroy()
l = ventana(lambda: m.Anadir(v), "02_anadir"); l.caja.insert(0, "obs studio"); l.buscar(); t = time.time()
while not l.lbl_que["text"].startswith("Resultados") and time.time() - t < 30: v.update(); time.sleep(.02)
l.pulsar(0); ventana(lambda: 0, "02_anadir"); l.elegidos["Discord.Discord"] = "Discord"; l.aceptar(); t = time.time()
while not isinstance(v.winfo_children()[-1], m.Comprobar) and time.time() - t < 20: v.update(); time.sleep(.02)
ventana(lambda: 0, "07_comprobar").destroy()
while v.k.sin_mirar(): v.update(); time.sleep(.05)
ventana(lambda: m.QueEs(v), "06_que_es").destroy()
v.destroy(); shutil.rmtree(KIT)
