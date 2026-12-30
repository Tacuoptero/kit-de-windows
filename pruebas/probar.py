"""Prueba kit.py en una carpeta temporal, con instaladores falsos. No instala nada ni toca tu PATH."""
import json, os, shutil, subprocess, sys, tempfile, time, winreg, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import kit
from kit import Kit, Fallo
import iconos

T = Path(tempfile.mkdtemp(prefix="kit prueba ")); R = T / "mi kit"; (R / "datos").mkdir(parents=True); (R / "programas").mkdir(); (T / "accesos").mkdir()
mal = 0
def ok(c, que):
    global mal; mal += not c; print("OK   " if c else "MAL  ", que)
def falso(nombre, codigo_c):
    f = T / "a.cs"; f.write_text("class A{static int Main(string[] a){" + codigo_c + "}}")
    csc = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
    subprocess.run([csc, "/nologo", f"/out:{R / 'programas' / nombre}", str(f)], check=True, creationflags=kit.SIN_VENTANA)
def prog(nombre, tipo="instalador", **mas): return {**dict(nombre=nombre, grupo="g", tipo=tipo, origen="x", uso="", explica="", consejo="", web="", detectar="", portable="", exe="", argumentos=""), **mas}
(R / "datos/programas.json").write_text(json.dumps([prog("Uno", argumentos="PrependPath=1"), prog("Dos", portable="winget:x", exe="dos*.exe"), prog("Roto"), prog("Porta", "portable"), prog("herra", "herramienta"), prog("Vacio")]), encoding="utf-8")
with zipfile.ZipFile(R / "programas/Dos portable 1.zip", "w") as z: z.writestr("Dos-1/dos64.exe", "v1"); z.writestr("Dos-1/lib/a.dll", "a")
# Uno deja otro programa abierto 12 s y apunta sus argumentos; Dos sale como cancelado.
falso("Uno 1.exe", 'System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo("ping","-n 12 127.0.0.1"){CreateNoWindow=true,UseShellExecute=false});System.IO.File.WriteAllText(@"%s",string.Join(" ",a));return 0;' % (T / "args.txt"))
falso("Dos 1.exe", "return 1602;"); falso("Roto 1.exe", "return 0;"); falso("Porta 1.exe", "return 0;")
with zipfile.ZipFile(R / "programas/herra 1.zip", "w") as z: z.writestr("x/bin/herra.exe", "hola"); z.writestr("x/leeme.txt", "no")
vs = [dict(Nombre=n, Version="1", Archivo=a, SHA256=kit.huella(R / "programas" / a)) for n, a in (("Uno", "Uno 1.exe"), ("Dos", "Dos 1.exe"), ("Roto", "Roto 1.exe"), ("Porta", "Porta 1.exe"), ("herra", "herra 1.zip"), ("Dos portable", "Dos portable 1.zip"))]
(R / "datos/versiones.json").write_text(json.dumps(vs), encoding="utf-8-sig")
with open(R / "programas/Roto 1.exe", "ab") as f: f.write(b"x")
CL = rf"Software\KitWindowsPrueba{os.getpid()}"
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CL) as c: winreg.SetValueEx(c, "Path", 0, winreg.REG_EXPAND_SZ, r"%USERPROFILE%\a;C:\b;")
k = Kit(R, T / "destino", T / "accesos", CL); P = {p["nombre"]: p for p in k.programas}
def falla(n, portable=False):
    try: k.instalar(P[n], portable); return ""
    except Fallo as e: return str(e)
t = time.time(); r = falla("Uno"); s = time.time() - t
ok(r == "" and s < 9, f"espera al instalador y no al programa que deja abierto ({s:.1f} s)")
ok((T / "args.txt").read_text() == "PrependPath=1", "le pasa sus argumentos")
r = falla("Dos"); ok("1602" in r, "un cancelado se cuenta como cancelado" + ("" if "1602" in r else f": ha dicho «{r}»"))
ok("dañado" in falla("Roto"), "un archivo dañado no se abre")
ok("descargado" in falla("Vacio"), "uno sin descargar lo dice")
ok(falla("Porta") == "" and (T / "destino/Porta/Porta.exe").exists() and (T / "accesos/Porta.lnk").exists(), "portable copiado y con acceso directo")
D = T / "destino/Dos"
ok(falla("Dos", True) == "" and (D / "dos64.exe").read_text() == "v1" and (D / "lib/a.dll").exists() and (T / "accesos/Dos.lnk").exists(), "portable en zip: extraída sin la carpeta de fuera")
ok(k.estados()["Dos"] == ("puesto", "1"), "sabe qué versión portable tienes")
(D / "ajustes.ini").write_text("mío"); falla("Dos", True)
ok((D / "ajustes.ini").read_text() == "mío" and not list(D.parent.glob("_sacando*")), "al repetir conserva los ajustes y no deja restos")
z7 = T / "p.7z"; subprocess.run([r"C:\Windows\System32\tar.exe", "-a", "-cf", str(z7), "-C", str(D), "dos64.exe"], check=True); Kit._extraer(z7, T / "destino/siete") if (T / "destino/siete").mkdir() is None else 0
ok((T / "destino/siete/dos64.exe").exists(), "también abre .7z")
falla("herra"); falla("herra")
with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CL) as c: v = winreg.QueryValueEx(c, "Path")
ok(v == (rf"%USERPROFILE%\a;C:\b;{T / 'destino' / 'Herramientas'}", winreg.REG_EXPAND_SZ), "PATH: añade una sola vez y respeta lo que había")
ok([x.name for x in (T / "destino/Herramientas").iterdir()] == ["herra.exe"], "del zip solo saca los .exe")
winreg.DeleteKey(winreg.HKEY_CURRENT_USER, CL)
ok(k.estados()["Porta"][0] == "puesto" and k.estados()["Uno"][0] == "falta", "distingue lo puesto de lo que falta")
ok(kit.mas_vieja("8.54", "8.70") and not kit.mas_vieja("1.21", "1.21.0") and not kit.mas_vieja("6.3.0.0", "6.3") and kit.mas_vieja("26.8.1.1", "26.8.4.1"), "compara versiones")

# Actualizar con descargas simuladas
k.portables = {"Dos"}; real_t = Kit._tareas
Kit._tareas = lambda self: [(n, "github:" + n, x) for n, o, x in real_t(self)]
def cons(self, o, x):
    n = o[7:]
    if n == "herra": raise Fallo("sin red")
    return ("2" if n in ("Uno", "Roto", "Dos portable") else "1"), None
def desc(self, o, x, v, d, c):
    c.mkdir(parents=True)
    if o == "github:Roto": raise Fallo("corte")
    f = c / ("x.zip" if x else "x.exe"); f.write_text("nuevo"); return f
real = Kit._consultar, Kit._descargar; Kit._consultar, Kit._descargar = cons, desc
av = {}; apunta = lambda n, e, d="": av.__setitem__(n, e)
antes = sorted(x.name for x in (R / "programas").iterdir()); pend = k.mirar(apunta)
ok(av == {"Uno": "hay", "Dos portable": "hay", "Roto": "hay", "Porta": "aldia", "herra": "fallo", "Vacio": "hay"} and len(pend) == 4 and antes == sorted(x.name for x in (R / "programas").iterdir()), "mirar dice qué hay nuevo y no descarga nada")
ok(k.mirar(parar=lambda: True) == [], "se puede parar mientras mira")
k.bajar(pend, apunta); Kit._consultar, Kit._descargar = real
ok(av == {"Uno": "nuevo", "Dos portable": "nuevo", "Roto": "fallo", "Porta": "aldia", "herra": "fallo", "Vacio": "nuevo"}, f"avisos al actualizar")
hay = sorted(x.name for x in (R / "programas").iterdir())
ok(hay == ["Dos 1.exe", "Dos portable 2.zip", "Porta 1.exe", "Roto 1.exe", "Uno 2.exe", "Vacio 1.exe", "herra 1.zip"], "quita la vieja solo si llegó la nueva")
ok(k.estados()["Dos"][0] == "viejo", "avisa si la portable se ha quedado antigua")
ok(Kit(R).versiones["Uno"]["Version"] == "2" and not (R / "_descargando").exists(), "lo deja apuntado y sin restos")
import urllib.error, urllib.request
def corta(*x, **y): raise urllib.error.HTTPError("u", 403, "rate limit exceeded", {}, None)
abre, urllib.request.urlopen = urllib.request.urlopen, corta
try: k._consultar("github:a/b|c", False); r = ""
except Fallo as e: r = str(e)
urllib.request.urlopen = abre; ok("dentro de un rato" in r, "si GitHub se cansa, lo dice claro")
# Añadir y quitar programas, con lo que diría winget en inglés y en español
k = Kit(R, T / "destino", T / "accesos", CL); real_w, k._winget_listo = Kit._winget, lambda: None; web, kit.iconos.de_la_web = kit.iconos.de_la_web, lambda *a: False
tabla = "   - \r   \\ \rNombre        Id               Versión  Origen\n" + "-" * 44 + "\n微信          Tencent.WeChat   4.1      winget\nDiscord       Discord.Discord  1.0.9    winget\n2 paquetes disponibles.\n"
ok(k._tabla(tabla) == [("微信", "Tencent.WeChat", "4.1"), ("Discord", "Discord.Discord", "1.0.9")] and k._tabla("No hay nada.") == [], "entiende la lista de winget, también con letras chinas")
fichas = {"Discord.Discord": "Encontrado Discord [Discord.Discord]\nVersión: 1\nEditor: Discord Inc.\nDescripción:\n  Para hablar.\n  Y más.\nPágina principal: https://d.com/x\nLicencia: x\nInstalador:\n  Dirección: https://cdn.d.com/a.exe\n  SHA256 de instalador: AB\n", "Malo.Malo": "Found a:/b\\..* [Malo.Malo]\nVersion: 1\n"}
Kit._winget = staticmethod(lambda *a, **x: (0, fichas[a[2]]) if a[2] in fichas else (1, ""))
n = k.anadir("Discord.Discord"); p = Kit(R).programas[-1]
ok(n == "Discord" and p["explica"] == "Para hablar. Y más." and p["web"] == "https://d.com/x" and p["suyo"] and p["uso"] == "De Discord Inc." and p["grupo"] == kit.MIOS, "añade un programa con su descripción y lo guarda")
def pega(f, *a):
    try: f(*a); return ""
    except Fallo as e: return str(e)
ok(kit.es_del_autor("https://github.com/brave/x/a.exe", ["https://brave.com/download"]) and not kit.es_del_autor("https://github.com/otro/brave/a.exe", ["https://brave.com"]) and not kit.es_del_autor("https://brave.com.malo.net/a.exe", ["https://brave.com"]) and not kit.es_del_autor("https://malo.co.uk/a", ["https://bueno.co.uk"]) and not kit.es_del_autor("", []), "distingue la web del autor de una que se le parece")
ok(kit.firma_su_autor("Valve Corp.", "Valve Corporation") and not kit.firma_su_autor("", "Valve") and not kit.firma_su_autor("Otro SL", "Valve"), "compara la firma con el autor")
Kit._winget = staticmethod(lambda *a, **x: (0, "Name                 Id                   Version\n" + "-" * 50 + "\n" + "\n".join(f"{a:<21}{b:<21}1" for a, b in (("Brave Beta", "Brave.Brave.Beta"), ("Brave Tool", "Otro.Tool"), ("Brave", "Brave.Brave")))))
ok([x[1] for x in k.buscar("brave")] == ["Brave.Brave", "Otro.Tool", "Brave.Brave.Beta"], "al buscar, el bueno sale primero y las betas al final"); Kit._winget = staticmethod(lambda *a, **x: (0, fichas[a[2]]) if a[2] in fichas else (1, ""))
f = shutil.copy(sys.executable, T / "bueno.exe"); g = T / "malo.exe"; d = bytearray(Path(f).read_bytes()); d[2000] ^= 255; g.write_bytes(d); r = kit.firmas([f, g, R / "programas/Porta 1.exe"])
ok("Python" in r[str(f)] and r[str(g)] is None and r[str(R / "programas/Porta 1.exe")] == "", "lee quién firma y descubre un archivo alterado")
ok("alterado" in pega(k.anadir_archivo, g, True), "un archivo alterado no entra en el kit")
ok("ya hay" in pega(k.anadir, "Discord.Discord") and "ficha" in pega(k.anadir, "No.Existe") and len(k.programas) == 7, "no lo añade dos veces, ni uno que no existe")
ok(Kit._cual("A.B", False) == ["--id", "A.B"] and Kit._cual("A.B", True)[-1] == "zip" and Kit._cual("A.B|portable", False) == ["--id", "A.B", "--installer-type", "portable"], "se puede pedir un archivo concreto de un programa («A.B|portable»)")
class _K: programas = [prog("G", "portable", origen="github:a/b|c.7z"), prog("H", "github", origen="a/b|c.exe"), prog("W", origen="A.B")]; portables = set()
ok([x[1] for x in real_t(_K)] == ["github:a/b|c.7z", "github:a/b|c.exe", "winget:A.B"], "una portable puede venir de GitHub")
n = k.anadir("Malo.Malo"); ok(not set('/\\:*') & set(n) and ".." not in n, f"un nombre raro no se sale de la carpeta («{n}»)"); Kit._winget = real_w
shutil.copy(R / "programas/Porta 1.exe", T / "MiJuego_Setup_v1.2.exe"); n = k.anadir_archivo(T / "MiJuego_Setup_v1.2.exe", True)
ok(n == "MiJuego" and k.archivo(n) and k.instalar(k.programas[-1]) is None and not (T / "destino/MiJuego").exists(), "un instalador propio se abre, no se copia")
shutil.copy(R / "programas/Porta 1.exe", T / "suelto.exe"); n = k.anadir_archivo(T / "suelto.exe", False); k.instalar(k.programas[-1])
ok((T / "destino/suelto/suelto.exe").exists() and k.mirar(solo={"suelto"}) == [], "un programa suelto se copia tal cual")
with zipfile.ZipFile(R / "programas/Uno 9.zip", "w") as z: z.write(R / "programas/Porta 1.exe", "dentro/pon.exe")
k.versiones["Uno"] = dict(Nombre="Uno", Version="9", Archivo="Uno 9.zip", SHA256=kit.huella(R / "programas/Uno 9.zip"), Modo="zip", Exe="dentro/pon.exe")
ok(k.instalar(k.programas[0]) is None, "abre un instalador que viene dentro de un .zip")
f = k.archivo("suelto"); k.quitar("suelto"); ok(not f.exists() and "suelto" not in [p["nombre"] for p in Kit(R).programas] and (T / "destino/suelto/suelto.exe").exists(), "quitar borra lo del kit y no lo instalado")
k.portables = {"Dos"}; s = k.sobrantes(); k.quitar_sobrantes(); ok(s == ["Dos"] and k.archivo("Dos portable") and not k.archivo("Dos"), "libera solo la forma que no usas")
o = kit.orden_de(r"D:\Un kit\V 1.msi", "X=1"); ok(o == ("msiexec.exe", r'/i "D:\Un kit\V 1.msi" WIXUI_EXITDIALOGOPTIONALCHECKBOX="" X=1') and kit.orden_de("a.exe", "/S") == ("a.exe", "/S"), "un .msi se abre sin la casilla de abrir el programa al terminar")
# La lista de verdad
RK = Path(__file__).parent.parent; sys.path.insert(0, str(RK)); lista = json.loads((RK / "programas.json").read_text(encoding="utf-8"))
ok(all(p["uso"] and p["explica"] and p["tipo"] in ("instalador", "github", "portable", "herramienta", "propio") and bool(p["portable"] or p["tipo"] == "portable" and p["exe"]) == bool(p["exe"]) for p in lista) and len({p["nombre"] for p in lista}) == len(lista), f"los {len(lista)} programas tienen explicación y datos completos")
ok(all((RK / f"iconos/{e}/{p['nombre']}{g}.png").exists() for p in lista for e in (100, 125, 150, 200) for g in ("", "_grande")), "todos tienen icono")
ok(iconos.sacar(sys.executable, 48, T / "i/x.png") and (T / "i/x.png").read_bytes()[:4] == b"\x89PNG" and not iconos.sacar(T / "p.7z", 48, T / "i/y.png"), "saca el icono de un .exe")
time.sleep(max(0, 13 - (time.time() - t))); shutil.rmtree(T, ignore_errors=True)
print("\nTODO BIEN" if not mal else f"\n{mal} MAL"); sys.exit(bool(mal))
