"""Guardar en el kit los ajustes de los programas y devolverlos después. Nunca se guardan contraseñas ni claves."""
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import tomllib
import winreg
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree

from kit import SIN_VENTANA, Fallo, programas_instalados

SECRETO = r"passw|passphrase|pwd|secret|token|api[_-]?key|oauth|credential|cookie|private[_-]?key|security[_-]?context|verifier"

# base: dónde guarda sus ajustes. portable: dónde los guarda su versión portable, si es otro sitio.
# quitar: campos que tampoco se guardan (historiales). secciones: apartados enteros de un .ini que se saltan.
# que: lo que se le cuenta al usuario que se guarda.
LISTA = {
    "Everything": dict(que="Columnas, atajos y opciones de búsqueda",
        exe="everything.exe", base="{APPDATA}/Everything", portable="{PROGRAMAS}/Everything",
                       archivos=["Everything.ini"]),
    "RustyFiles": dict(que="Aspecto, columnas y accesos fijados",
        exe="rustyfiles.exe", base="{APPDATA}/rustyfiles",
                       archivos=["settings.toml", "directlook.toml", "folder-columns.json", "layouts.json",
                                 "start-pins.json", "tags.json"]),
    "LibreOffice": dict(que="Opciones, autocorrección, autotexto y macros",
        exe="soffice.bin", base="{APPDATA}/LibreOffice/4/user", quitar="Histories",
                        archivos=["registrymodifications.xcu", "autocorr", "autotext", "basic"]),
    "Argus": dict(que="Columnas y aspecto",
        exe="argus.exe", base="{APPDATA}/dev.argus.taskmanager", archivos=["preferences.json", "settings.json"]),
    "VLC": dict(que="Preferencias de vídeo, audio y subtítulos",
        exe="vlc.exe", base="{APPDATA}/vlc", archivos=["vlcrc", "vlc-qt-interface.ini"], secciones=["RecentsMRL"]),
    "Feishin": dict(que="Opciones del reproductor y de la ventana",
        exe="feishin.exe", base="{APPDATA}/feishin", archivos=["config.json"]),
    "ShareX": dict(que="Atajos de teclado y opciones de captura",
        exe="sharex.exe", base="{DOCUMENTOS}/ShareX", portable="{PROGRAMAS}/ShareX/ShareX",
                   archivos=["ApplicationConfig.json", "HotkeysConfig.json"], quitar="^RecentTasks$"),
    "Inkscape": dict(que="Preferencias, atajos, paletas y plantillas",
        exe="inkscape.exe", base="{APPDATA}/inkscape",
                     archivos=["preferences.xml", "dialogs-state-ex.ini", "keys", "palettes", "templates"]),
    "LocalSend": dict(que="Nombre de este PC y color",
        exe="localsend_app.exe", base="{APPDATA}/LocalSend", archivos=["settings.json"],
                      quitar="receive_history"),
    "qBittorrent": dict(que="Carpetas de descarga, límites y opciones",
        exe="qbittorrent.exe", base="{APPDATA}/qBittorrent", archivos=["qBittorrent.ini", "categories.json"],
                        quitar="History"),
    "WinSCP": dict(que="Tus conexiones, sin la contraseña",
        exe="winscp.exe", registro=r"Software\Martin Prikryl\WinSCP 2", quitar="AuthenticationEmail",
                   ramas=["Sessions", "SshHostKeys", r"Configuration\Interface"]),
}
CON_TEXTO = {".json", ".ini", ".xcu", ".xml", ".toml", ""}


def documentos():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
        return Path(os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0]))


def este_windows():
    """Una marca que cambia al reinstalar Windows, para no pisar los ajustes buenos con los de un Windows vacío."""
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0,
                        winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
        return hashlib.sha256(winreg.QueryValueEx(k, "MachineGuid")[0].encode()).hexdigest()[:16]


def abiertos():
    """Los .exe abiertos por el usuario (no los servicios: Everything tiene uno siempre en marcha)."""
    r = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, creationflags=SIN_VENTANA,
                       stdin=subprocess.DEVNULL)
    return {f[0].lower() for f in csv.reader(r.stdout.decode("oem", "replace").splitlines()) if len(f) > 3 and f[3] != "0"}


def limpiar(ruta, quitar="", secciones=()):
    """El contenido del archivo sin contraseñas, claves ni historiales."""
    fuera = re.compile(f"{SECRETO}|{quitar}" if quitar else SECRETO, re.I)
    tipo = ruta.suffix.lower()
    try:
        if tipo == ".json":
            def poda(o):
                if isinstance(o, dict):
                    return {k: poda(v) for k, v in o.items() if not fuera.search(k)}
                return [poda(x) for x in o] if isinstance(o, list) else o
            return json.dumps(poda(json.loads(ruta.read_text(encoding="utf-8-sig"))), ensure_ascii=False,
                              indent=2).encode("utf-8")
        texto = ruta.read_bytes().decode("utf-8", "surrogateescape")
        queda, saltando = [], False
        for linea in texto.splitlines(keepends=True):
            if tipo == ".xcu":
                if any(fuera.search(x) for x in re.findall(r'oor:(?:path|name)="([^"]*)"', linea)):
                    continue
            elif tipo != ".xml":
                if m := re.match(r"\[(.+?)\]", linea):
                    saltando = m.group(1) in secciones
                if saltando or ("=" in linea and fuera.search(linea.split("=")[0])):
                    continue
            queda.append(linea)
        texto = "".join(queda)
        if tipo == ".toml":
            tomllib.loads(texto)
        elif tipo in (".xcu", ".xml"):
            ElementTree.fromstring(texto)
        return texto.encode("utf-8", "surrogateescape")
    except (ValueError, ElementTree.ParseError):
        raise Fallo(f"no entiendo su archivo {ruta.name}")


def cambiar_usuario(datos, antes, ahora):
    """Si la carpeta del usuario se llama de otra forma en el Windows nuevo, corrige las rutas."""
    if antes.lower() == ahora.lower():
        return datos
    texto = datos.decode("utf-8", "surrogateescape")
    for barra in ("\\\\", "\\", "/", "%5C"):
        nueva = ahora.replace("\\", barra)
        texto = re.sub(re.escape(antes.replace("\\", barra)) + r"(?![\w.-])", lambda m: nueva, texto, flags=re.I)
    return texto.encode("utf-8", "surrogateescape")


class Ajustes:
    def __init__(self, kit, lugares=None, lista=LISTA):
        self.kit, self.conocidos = kit, lista
        self.carpeta = kit.datos / "ajustes"
        self.casa = str(Path.home())
        self.lugares = lugares or dict(APPDATA=os.environ["APPDATA"], DOCUMENTOS=str(documentos()))
        self.lugares["PROGRAMAS"] = str(kit.destino)

    @property
    def lista(self):
        """Los programas del kit de los que se sabe qué copiar. Uno añadido a mano puede traerlo en su campo «config»."""
        return {p["nombre"]: d for p in self.kit.programas if (d := p.get("config") or self.conocidos.get(p["nombre"]))
                and {"que", "exe"} <= d.keys() and ("registro" in d or {"base", "archivos"} <= d.keys())}

    def sitio(self, n):
        """Dónde tiene el programa su configuración, para enseñárselo al usuario."""
        d = self.lista[n]
        return f"Registro de Windows: {d['registro']}" if "registro" in d else str(self._base(n))

    def guardados(self):
        """{programa: {fecha, windows, casa}} de lo que hay guardado en el kit."""
        res = {}
        for n in self.lista:
            try:
                res[n] = json.loads((self.carpeta / n / "guardado.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
        return res

    def ocupa(self):
        """Cuántos KB ocupa toda la copia."""
        return round(sum(x.stat().st_size for x in self.carpeta.rglob("*") if x.is_file()) / 1024)

    def _base(self, n):
        d = self.lista[n]
        base = d["base"]
        if "portable" in d and (self.kit.destino / n).is_dir():
            p = next(p for p in self.kit.programas if p["nombre"] == n)
            if not any(re.search(p["detectar"], x) for x, *_ in programas_instalados()):
                base = d["portable"]
        propio = self.kit.escritorio if (self.kit.escritorio / n).is_dir() else self.kit.destino
        return Path(base.format(**self.lugares, PROPIO=propio))

    # ---------- guardar ----------
    def _recoger(self, n, limpio=True):
        """{ruta relativa: contenido} de lo que el programa tiene ahora mismo."""
        d, res = self.lista[n], {}
        quitar = d.get("quitar", "")
        if "registro" in d:
            valores = []
            for rama in d["ramas"]:
                self._leer_registro(d["registro"], rama, re.compile(f"{SECRETO}|{quitar}", re.I) if limpio else None, valores)
            return {"registro.json": json.dumps(valores, ensure_ascii=False, indent=1).encode("utf-8")} if valores else {}
        base = self._base(n)
        for a in d["archivos"]:
            ruta = base / a
            if ruta.is_dir():
                res |= {x.relative_to(base).as_posix(): x.read_bytes() for x in ruta.rglob("*") if x.is_file()}
            elif ruta.is_file():
                res[a] = limpiar(ruta, quitar, d.get("secciones", ())) if limpio else ruta.read_bytes()
        return res

    def _leer_registro(self, raiz, rama, fuera, valores):
        try:
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{raiz}\\{rama}")
        except FileNotFoundError:
            return
        with k:
            subclaves, cuantos, _ = winreg.QueryInfoKey(k)
            for i in range(cuantos):
                nombre, valor, tipo = winreg.EnumValue(k, i)
                if not (fuera and fuera.search(nombre)):
                    valores.append([rama, nombre, tipo, valor.hex() if isinstance(valor, bytes) else valor])
            for i in range(subclaves):
                self._leer_registro(raiz, f"{rama}\\{winreg.EnumKey(k, i)}", fuera, valores)

    def guardar(self, n):
        """Guarda los ajustes de un programa. Devuelve False si no tiene ninguno (y deja lo que ya hubiera)."""
        archivos = self._recoger(n)
        if not archivos:
            return False
        nueva, final = self.carpeta / f"{n}.nuevo", self.carpeta / n
        shutil.rmtree(nueva, ignore_errors=True)
        self._escribir(nueva / "archivos", archivos)
        (nueva / "guardado.json").write_text(json.dumps(dict(
            fecha=datetime.now().isoformat(timespec="minutes"), windows=este_windows(), casa=self.casa)), encoding="utf-8")
        shutil.rmtree(final, ignore_errors=True)
        os.replace(nueva, final)
        return True

    @staticmethod
    def _escribir(base, archivos):
        for nombre, datos in archivos.items():
            ruta = base / nombre
            ruta.parent.mkdir(parents=True, exist_ok=True)
            parcial = ruta.with_name(ruta.name + ".parcial")
            parcial.write_bytes(datos)
            os.replace(parcial, ruta)

    # ---------- recuperar ----------
    def recuperar(self, n):
        """Devuelve los ajustes a su sitio. Lo que hubiera se aparta antes en Programas\\_Ajustes anteriores: dice si lo había."""
        d = self.lista[n]
        info = self.guardados().get(n)
        if not info:
            raise Fallo("no hay ajustes suyos guardados")
        if d["exe"] in abiertos():
            raise Fallo("está abierto: ciérralo (mira también junto al reloj) y vuelve a probar")
        origen = self.carpeta / n / "archivos"
        nuevos = {x.relative_to(origen).as_posix(): x.read_bytes() for x in origen.rglob("*") if x.is_file()}
        nuevos = {a: cambiar_usuario(b, info["casa"], self.casa) if Path(a).suffix.lower() in CON_TEXTO else b
                  for a, b in nuevos.items()}
        de_antes = self._recoger(n, limpio=False)
        if de_antes:
            cuando = datetime.now().strftime("%Y-%m-%d %H%M%S")
            self._escribir(self.kit.destino / "_Ajustes anteriores" / cuando / n, de_antes)
        if "registro" not in d:
            self._escribir(self._base(n), nuevos)
            return "apartado" if de_antes else "nuevo"
        for rama, nombre, tipo, valor in json.loads(nuevos["registro.json"]):
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{d['registro']}\\{rama}") as k:
                binario = tipo == winreg.REG_BINARY and isinstance(valor, str)
                winreg.SetValueEx(k, nombre, 0, tipo, bytes.fromhex(valor) if binario else valor)
        return "apartado" if de_antes else "nuevo"
