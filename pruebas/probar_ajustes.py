"""Prueba ajustes.py en una carpeta temporal y una clave de registro de prueba. No toca los ajustes de verdad."""
import json, shutil, sys, tempfile, winreg
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import ajustes
from ajustes import Ajustes, LISTA
from kit import Kit, Fallo
R = Path(__file__).parent.parent; T = Path(tempfile.mkdtemp(prefix="kit ajustes ")); mal = 0
def ok(c, que):
    global mal; mal += not c; print("OK   " if c else "MAL  ", que)
def borra(c):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, c) as k: subs = [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except OSError: return
    for s in subs: borra(c + "\\" + s)
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, c)
(T / "kit/datos").mkdir(parents=True); shutil.copy(R / "programas.json", T / "kit/datos")
CL = r"Software\KitWindowsPrueba2"; borra(CL)
lista = {**LISTA, "WinSCP": {**LISTA["WinSCP"], "registro": CL}}
k = Kit(T / "kit", T / "Programas", T / "acc"); k.escritorio = T / "Esc"
A = T / "App"; D = T / "Doc"
a = Ajustes(k, dict(APPDATA=str(A), DOCUMENTOS=str(D)), lista); a.casa = r"C:\Users\ana"
def pon(r, t): r.parent.mkdir(parents=True, exist_ok=True); r.write_text(t, encoding="utf-8")
ajustes.programas_instalados = lambda: [("Everything 1.4", "1"), ("ShareX", "1")]
ajustes.abiertos = lambda: set()
QB = A / "qBittorrent/qBittorrent.ini"
pon(QB, "[Preferences]\nDownloads\\SavePath=C:\\\\Users\\\\ana\\\\Baja\nWebUI\\Password_PBKDF2=XXSECRETO\nOtro=C:/Users/anabel/x\n[Network]\nCookies=XXSECRETO\nProxy\\Password=XXSECRETO\n")
pon(D / "ShareX/ApplicationConfig.json", json.dumps({"Tema": "azul", "RecentTasks": ["XXSECRETO"], "T": [{"AIOptions": {"OpenAIAPIKey": "XXSECRETO", "Modelo": "m"}}], "ProxySettings": {"Password": "XXSECRETO", "Host": "h"}}))
pon(D / "ShareX/UploadersConfig.json", "XXSECRETO"); pon(A / "LocalSend/settings.json", json.dumps({"flutter.ls_security_context": "XXSECRETO", "flutter.ls_show_token": "XXSECRETO", "flutter.ls_receive_history": ["XXSECRETO"], "flutter.ls_alias": "pc"}))
pon(A / "vlc/vlcrc", "[lua]\nhttp-password=XXSECRETO\n[core]\nvolume-step=5\n"); pon(A / "vlc/vlc-qt-interface.ini", "[General]\na=1\n[RecentsMRL]\nlist=XXSECRETO\n[Help]\nb=2\n")
pon(A / "LibreOffice/4/user/registrymodifications.xcu", '<?xml version="1.0"?>\n<oor:items xmlns:oor="u">\n<item oor:path="/org.openoffice.Office.Histories/x"><prop oor:name="T"><value>XXSECRETO</value></prop></item>\n<item oor:path="/a"><prop oor:name="Tema"><value>1</value></prop></item>\n</oor:items>')
pon(A / "Everything/Everything.ini", "roto_no=1\n"); pon(A / "rustyfiles/settings.toml", "roto = [\n"); pon(A / "inkscape/keys/mio.xml", "<k/>")
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CL + r"\Sessions\casa") as c:
    for n, t, v in (("HostName", 1, "h"), ("Password", 1, "XXSECRETO"), ("LocalDirectory", 1, "C:%5CUsers%5Cana%5Cx"), ("Puerto", 4, 22), ("Bin", 3, b"\x01\x02")): winreg.SetValueEx(c, n, 0, t, v)
res = {}
for n in lista:
    try: res[n] = a.guardar(n)
    except Fallo as e: res[n] = str(e)
ok(res["qBittorrent"] is True and res["Feishin"] is False and "settings.toml" in res["RustyFiles"], "guarda lo que hay, salta lo que no y avisa de un archivo roto")
todo = b"".join(x.read_bytes() for x in a.carpeta.rglob("*") if x.is_file())
ok(b"XXSECRETO" not in todo, "ninguna contraseña, clave ni historial llega al kit")
ok(b"volume-step=5" in todo and b'"Modelo"' in todo and b"b=2" in todo and b"Tema" in todo and b"ls_alias" in todo, "lo demás sí se guarda")
ok(not list(a.carpeta.glob("*.nuevo")), "sin restos a medias")
# «Windows nuevo»: otro usuario, otra carpeta y todo vacío
A2 = T / "App2"; D2 = T / "Doc2"; b = Ajustes(k, dict(APPDATA=str(A2), DOCUMENTOS=str(D2)), lista); b.casa = r"C:\Users\Ana Ruiz"; borra(CL)
como = {b.recuperar(n) for n in b.guardados()}
t = (A2 / "qBittorrent/qBittorrent.ini").read_text()
ok("C:\\\\Users\\\\Ana Ruiz\\\\Baja" in t and "C:/Users/anabel/x" in t, "cambia la carpeta de usuario sin tocar otra parecida")
with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CL + r"\Sessions\casa") as c: g = lambda n: winreg.QueryValueEx(c, n)[0]; v = [g("HostName"), g("LocalDirectory"), g("Puerto"), g("Bin")]
ok(v == ["h", "C:%5CUsers%5CAna Ruiz%5Cx", 22, b"\x01\x02"], "WinSCP: conexiones de vuelta, con su tipo")
ok((A2 / "inkscape/keys/mio.xml").exists() and json.loads((D2 / "ShareX/ApplicationConfig.json").read_text())["Tema"] == "azul", "carpetas y ShareX en su sitio")
ok(not (k.destino / "_Ajustes anteriores").exists() and como == {"nuevo"}, "si no había nada, no aparta nada ni lo dice")
pon(QB.parent.parent.parent / "App2/qBittorrent/qBittorrent.ini", "lo de ahora"); como = b.recuperar("qBittorrent")
ant = list((k.destino / "_Ajustes anteriores").rglob("qBittorrent.ini"))
ok(len(ant) == 1 and ant[0].read_text() == "lo de ahora" and como == "apartado", "lo que hubiera queda apartado, y lo dice")
ajustes.abiertos = lambda: {"vlc.exe"}
try: b.recuperar("VLC"); r = ""
except Fallo as e: r = str(e)
ok("abierto" in r, "con el programa abierto no toca nada y lo dice")
antes = (a.carpeta / "qBittorrent/archivos/qBittorrent.ini").read_bytes(); shutil.rmtree(A / "qBittorrent")
ok(a.guardar("qBittorrent") is False and (a.carpeta / "qBittorrent/archivos/qBittorrent.ini").read_bytes() == antes, "si ya no tiene ajustes, conserva los guardados")
ajustes.programas_instalados = lambda: []; (k.destino / "ShareX").mkdir(parents=True)
ok(b._base("ShareX") == k.destino / "ShareX/ShareX" and b._base("Everything") == A2 / "Everything", "si es la portable, va a su carpeta")
ok(set(LISTA) <= {p["nombre"] for p in k.programas}, "todos están en la lista del kit")
k.programas += [dict(nombre="Mio", config=dict(que="x", exe="m.exe", base="{APPDATA}/Mio", archivos=["a.json"])), dict(nombre="Mal", config=dict(que="x"))]; pon(A / "Mio/a.json", '{"Tema": 1, "Password": "XXSECRETO"}')
ok(a.guardar("Mio") and json.loads((a.carpeta / "Mio/archivos/a.json").read_text()) == {"Tema": 1} and "Mal" not in a.lista, "un programa añadido puede traer su config, también sin contraseñas")
borra(CL); shutil.rmtree(T, ignore_errors=True)
print("\nTODO BIEN" if not mal else f"\n{mal} MAL"); sys.exit(bool(mal))
