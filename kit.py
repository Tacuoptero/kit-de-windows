"""La parte del kit que hace el trabajo, sin ventana: saber qué hay, actualizarlo e instalarlo."""
import ctypes
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
import winreg
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from ctypes import wintypes
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import iconos

SIN_VENTANA = 0x08000000
AGENTE = {"User-Agent": "KitWindows"}
# 1638 = ya hay una versión igual o más nueva; 1641 y 3010 = bien, pero pide reiniciar.
SALIDAS_BUENAS = {0, 1638, 1641, 3010}
PORTABLE = " portable"            # la portable de VLC se apunta como «VLC portable»
CAMPOS = ("nombre", "grupo", "tipo", "origen", "uso", "explica", "consejo", "web", "detectar", "portable", "exe", "argumentos")
MIOS = "Añadidos por mí"
# Piezas que instala el propio Windows u otros programas: no tiene sentido ofrecer llevárselas.
PIEZAS = r"^Microsoft\.(VCRedist|DotNet|AppInstaller|WindowsAppRuntime|UI\.Xaml|VCLibs|Edge|OneDrive|Teams\.Free|WSL)"
NOTA = "version-del-kit.txt"      # en cada carpeta portable, para saber qué versión es


class Fallo(Exception):
    """Algo que se le puede contar al usuario tal cual."""


def escritorio():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
        return Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))


def huella(ruta):
    with open(ruta, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest().upper()


def numeros(version):
    return [int(x) for x in re.findall(r"\d+", version)]


def mas_vieja(a, b):
    """¿La versión a es anterior a la b? («1.21» y «1.21.0» son la misma)."""
    a, b = numeros(a), numeros(b)
    n = max(len(a), len(b))
    return a + [0] * (n - len(a)) < b + [0] * (n - len(b))


def programas_instalados():
    """[(nombre, versión, carpeta, icono)] de lo que Windows tiene apuntado como instalado."""
    clave = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    lista = []
    for raiz, vista in ((winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY),
                        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
                        (winreg.HKEY_CURRENT_USER, 0)):
        try:
            k = winreg.OpenKey(raiz, clave, 0, winreg.KEY_READ | vista)
        except OSError:
            continue
        with k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                try:
                    with winreg.OpenKey(k, winreg.EnumKey(k, i)) as s:
                        def lee(que):
                            try:
                                return str(winreg.QueryValueEx(s, que)[0]).strip()
                            except OSError:
                                return ""
                        nombre = str(winreg.QueryValueEx(s, "DisplayName")[0])
                        icono = re.sub(r",-?\d+$", "", lee("DisplayIcon")).strip('"')
                        carpeta = lee("InstallLocation").strip('"') or (str(Path(icono).parent) if icono else "")
                        lista.append((nombre, lee("DisplayVersion"), carpeta, icono))
                except OSError:
                    pass
    return lista


def firmas(rutas):
    """{ruta: quién la firma}. "" = sin una firma que Windows reconozca; None = su firma dice que el archivo está alterado."""
    rutas = [str(x) for x in rutas]
    if not rutas:
        return {}
    orden = ("$ProgressPreference='SilentlyContinue';[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
             "foreach($r in ($env:KIT_RUTAS -split '\\|')){$f=Get-AuthenticodeSignature -LiteralPath $r;"
             "$n=if($f.SignerCertificate){$f.SignerCertificate.GetNameInfo('SimpleName',$false)};\"$($f.Status)|$n\"}")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", orden], capture_output=True, creationflags=SIN_VENTANA,
                       stdin=subprocess.DEVNULL, env={**os.environ, "KIT_RUTAS": "|".join(rutas)})
    lineas = r.stdout.decode("utf-8", "replace").lstrip("\ufeff").splitlines()
    if len(lineas) != len(rutas):
        return {}
    res = {}
    for ruta, linea in zip(rutas, lineas):
        estado, nombre = linea.split("|", 1)
        res[ruta] = nombre.strip() if estado == "Valid" else None if estado in ("HashMismatch", "NotTrusted") else ""
    return res


def sitio(url):
    """De dónde es una dirección, para enseñárselo a una persona: «brave.com», «github.com/brave»."""
    partes = urlsplit(url)
    host = (partes.hostname or "").removeprefix("www.")
    if host == "github.com" and partes.path.strip("/"):
        host += "/" + partes.path.strip("/").split("/")[0]
    return host


def es_del_autor(descarga, webs):
    """¿Se descarga de la misma web que el autor da como suya, o de su cuenta de GitHub?"""
    def dominio(host):
        partes = host.split("/")[0].split(".")
        return ".".join(partes[-3 if len(partes) > 2 and len(partes[-2]) <= 3 and len(partes[-1]) == 2 else -2:])
    simple = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
    de, suyos = sitio(descarga), [sitio(w) for w in webs if w]
    if de.startswith("github.com/"):
        cuenta = simple(de.split("/")[1])
        return any(simple(s.split("/")[1]) == cuenta if s.startswith("github.com/") else
                   simple(dominio(s).split(".")[0]) == cuenta for s in suyos)
    return bool(de) and dominio(de) in [dominio(s) for s in suyos if not s.startswith("github.com/")]


def firma_su_autor(firma, autor):
    """¿El nombre de la firma es el del autor? «Valve Corp.» y «Valve Corporation», sí."""
    palabras = lambda x: [y for y in re.findall(r"\w+", x.lower()) if y not in ("the", "inc", "llc", "ltd", "gmbh", "corp")]
    a, b = palabras(firma), palabras(autor)
    return bool(a and b) and a[0] == b[0]


def orden_de(archivo, argumentos=""):
    """(programa, argumentos) para abrir un instalador. Los .msi, sin la casilla de abrir el programa al terminar."""
    if not str(archivo).lower().endswith(".msi"):
        return str(archivo), argumentos
    return "msiexec.exe", f'/i "{archivo}" WIXUI_EXITDIALOGOPTIONALCHECKBOX="" {argumentos}'.strip()


def lanzar_y_esperar(archivo, argumentos=""):
    """Abre un instalador como si le dieras doble clic (con su permiso de administrador) y espera a que se cierre."""
    class Datos(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    # El .exe de PyInstaller cambia dónde se buscan las DLL y los hijos lo heredan: se deja como estaba.
    kernel.SetDllDirectoryW(None)
    ruta, argumentos = orden_de(archivo, argumentos)
    d = Datos(cbSize=ctypes.sizeof(Datos), fMask=0x40 | 0x100, lpFile=ruta, lpParameters=argumentos or None, nShow=1)
    if not shell.ShellExecuteExW(ctypes.byref(d)):
        error = ctypes.get_last_error()
        raise Fallo("no has dado permiso" if error == 1223 else f"Windows no lo ha podido abrir (error {error})")
    if not d.hProcess:
        raise Fallo("se ha abierto, pero no puedo saber cuándo termina")
    try:
        kernel.WaitForSingleObject(d.hProcess, 0xFFFFFFFF)
        codigo = wintypes.DWORD()
        kernel.GetExitCodeProcess(d.hProcess, ctypes.byref(codigo))
        return codigo.value
    finally:
        kernel.CloseHandle(d.hProcess)


def anadir_al_path(carpeta, clave="Environment"):
    """Añade la carpeta al PATH del usuario sin tocar lo que ya hubiera."""
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, clave, 0, winreg.KEY_READ | winreg.KEY_WRITE) as k:
        try:
            actual = winreg.QueryValueEx(k, "Path")[0]
        except FileNotFoundError:
            actual = ""
        partes = [p for p in actual.split(";") if p]
        if str(carpeta).lower() in (p.lower() for p in partes):
            return
        winreg.SetValueEx(k, "Path", 0, winreg.REG_EXPAND_SZ, ";".join(partes + [str(carpeta)]))
    # Avisar a Windows, para que los programas que se abran ahora ya lo vean.
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 2000, None)


class Kit:
    def __init__(self, raiz, destino=None, accesos=None, clave_path="Environment"):
        self.raiz = Path(raiz)
        self.carpeta = self.raiz / "programas"
        self.datos = self.raiz / "datos"
        self.registro = self.datos / "versiones.json"
        self.escritorio = escritorio()
        self.destino = Path(destino) if destino else Path.home() / "Programas"
        self.accesos = Path(accesos) if accesos else self.escritorio
        self.clave_path = clave_path
        self.programas = [{**dict.fromkeys(CAMPOS, ""), **p}
                          for p in json.loads((self.datos / "programas.json").read_text(encoding="utf-8-sig"))]
        self.lugares = {}   # {programa: (carpeta, icono)} de los que están en este PC
        try:
            self.portables = set(json.loads((self.datos / "elecciones.json").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            self.portables = set()
        self.versiones = {}
        if self.registro.exists():
            for v in json.loads(self.registro.read_text(encoding="utf-8-sig")):
                self.versiones[v["Nombre"]] = v

    # ---------- qué hay ----------
    def archivo(self, nombre):
        v = self.versiones.get(nombre)
        ruta = self.carpeta / v["Archivo"] if v else None
        return ruta if ruta and ruta.exists() else None

    def estados(self):
        """{nombre: (estado, versión instalada)}; estado = falta | viejo | puesto."""
        instalados = programas_instalados()
        res, self.lugares = {}, {}
        for p in self.programas:
            n = p["nombre"]
            if p["tipo"] == "herramienta":
                propia = self.destino / "Herramientas" / f"{n}.exe"
                hay = str(propia) if propia.exists() else shutil.which(n)
                if hay:
                    self.lugares[n] = (str(Path(hay).parent), hay)
                res[n] = ("puesto" if hay else "falta", "")
                continue
            tengo = []
            for nombre, version, *donde in instalados:
                if p["detectar"] and (m := re.search(p["detectar"], nombre)):
                    tengo.append(m.group(1) if m.groups() else version)
                    if donde and any(donde):
                        self.lugares[n] = tuple(donde)
            clave = n
            if not tengo and (self.destino / n).is_dir():
                nota = self.destino / n / NOTA
                tengo = [nota.read_text(encoding="utf-8") if nota.exists() else ""]
                exe = next(iter(sorted((self.destino / n).rglob(p["exe"] or f"{n}.exe"), key=lambda x: len(x.parts))), "")
                self.lugares[n] = (str(self.destino / n), str(exe))
                clave = n + PORTABLE if p["portable"] else n
            if not tengo and p["tipo"] == "propio" and (self.escritorio / p["origen"]).exists():
                tengo = [""]
                self.lugares[n] = (str((self.escritorio / p["origen"]).parent), str(self.escritorio / p["origen"]))
            if not tengo:
                res[n] = ("falta", "")
                continue
            mejor = max(tengo, key=numeros)
            v = self.versiones.get(clave)
            res[n] = ("viejo" if v and numeros(mejor) and mas_vieja(mejor, v["Version"]) else "puesto", mejor)
        return res

    def pesa(self, nombre):
        archivo = self.archivo(nombre)
        return archivo.stat().st_size if archivo else 0

    # ---------- la lista de programas ----------
    def _guardar_json(self, nombre, datos):
        ruta = self.datos / nombre
        nuevo = ruta.with_suffix(".tmp")
        nuevo.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(nuevo, ruta)

    def elegir_portable(self, nombre, portable):
        (self.portables.add if portable else self.portables.discard)(nombre)
        self._guardar_json("elecciones.json", sorted(self.portables))

    @staticmethod
    def _tabla(texto):
        """[(nombre, id, versión)] de lo que escribe winget al buscar o al hacer lista. Vale en cualquier idioma."""
        lineas = [x.split("\r")[-1] for x in texto.replace("\r\n", "\n").split("\n")]
        raya = next((i for i, x in enumerate(lineas) if re.fullmatch(r"-{20,}\s*", x)), 0)
        if not raya:
            return []
        inicio = [m.start() for m in re.finditer(r"\S+", lineas[raya - 1])] + [None]
        filas = []
        for x in lineas[raya + 1:]:
            # Las letras chinas o japonesas ocupan dos huecos: se rellenan para que las columnas cuadren.
            x = "".join(c + "\0" * (unicodedata.east_asian_width(c) in "WF") for c in x)
            nombre, ident, version = (x[a:b].replace("\0", "").strip() for a, b in zip(inicio[:3], inicio[1:4]))
            if nombre and re.fullmatch(r"[^\s…]+\.[^\s…]+", ident):
                filas.append((nombre, ident, version))
        return filas

    def _winget_listo(self):
        if not shutil.which("winget"):
            raise Fallo("a este Windows le falta winget: actualiza «Instalador de aplicación» en Microsoft Store")

    def buscar(self, texto):
        """[(nombre, id, versión)] de los programas del catálogo de Microsoft (winget) que se llaman así."""
        self._winget_listo()
        codigo, salida = self._winget("search", texto, exacto=False)
        filas = self._tabla(salida)
        if codigo and not filas and codigo & 0xFFFFFFFF != 0x8A150014:     # 14 = no hay ninguno
            raise Fallo("no he podido buscar; mira si tienes internet")

        def orden(fila):
            """Primero el que se llama justo así; las versiones de prueba y las raras, detrás del bueno."""
            nombre, ident, busco = fila[0].lower(), fila[1].lower(), texto.lower().strip()
            prueba = r"\b(beta|dev|developer|nightly|canary|preview|alpha|insiders?|pre-?release|rc)\b"
            rara = bool(re.search(prueba + r"|\b(arm64|x86|msix)\b", nombre + " " + ident)) and not re.search(prueba, busco)
            justo = nombre == busco or ident.split(".")[-1] == busco.replace(" ", "")
            return (not justo, rara, not nombre.startswith(busco), busco not in nombre, len(ident))
        return sorted(filas, key=orden)

    def los_de_este_pc(self):
        """[(nombre, id, versión)] de lo instalado en este PC que winget conoce y no está en el kit."""
        self._winget_listo()
        dentro = {p["origen"].split("|")[0].lower() for p in self.programas}
        filas = self._tabla(self._winget("list", exacto=False)[1])
        return sorted({x[1]: x for x in filas if x[1].lower() not in dentro and not re.search(PIEZAS, x[1])
                       and not any(p["detectar"] and re.search(p["detectar"], x[0]) for p in self.programas)}.values(),
                      key=lambda x: x[0].lower())

    def ficha(self, ident):
        """Lo que el catálogo cuenta de un programa: {nombre, autor, explica, web, webs, descarga, suyo}."""
        self._winget_listo()
        codigo, texto = self._winget("show", "--id", ident)
        titulo = re.search(rf"^\S+ (.+) \[{re.escape(ident)}\]", texto, re.M | re.I)
        if codigo or not titulo:
            raise Fallo("no he podido leer su ficha; mira si tienes internet")

        def campo(*nombres):
            m = re.search(rf"^(?:{'|'.join(nombres)}):[ ]*(.*(?:\n  .*)*)", texto, re.M)
            return " ".join(m.group(1).split()) if m else ""
        explica = campo("Description", "Descripción")
        if len(explica) > 420:
            explica = explica[:420].rsplit(" ", 1)[0] + "…"
        web = campo("Homepage", "Página principal", "Página de inicio")
        webs = [x for x in (web, campo("Publisher Url", "Dirección URL del editor", "URL del editor")) if x.startswith("http")]
        # La dirección va justo encima de su huella: así se encuentra en cualquier idioma.
        m = re.search(r"(https?://\S+)\s*\n[^\n]*SHA256", texto)
        descarga = m.group(1) if m else ""
        return dict(ident=ident, nombre=titulo.group(1), autor=campo("Publisher", "Editor", "Publicador", "Anunciante"),
                    explica=explica, web=web, webs=webs, descarga=descarga, suyo=es_del_autor(descarga, webs))

    def anadir(self, ident, ficha=None):
        """Apunta en la lista un programa de winget. Devuelve su nombre."""
        f = ficha or self.ficha(ident)
        n = self._apuntar(f["nombre"], tipo="instalador", origen=ident, uso=f"De {f['autor']}" if f["autor"] else "",
                          explica=f["explica"] or "Su autor no ha escrito ninguna descripción.", web=f["web"], autor=f["autor"], suyo=f["suyo"])
        try:
            iconos.de_la_web(f["webs"], self.datos / "iconos" / f"{n}.ico")
        except OSError:
            pass    # sin icono de su web se usa el del instalador
        return n

    def anadir_archivo(self, ruta, instalador):
        """Apunta un .exe o .msi del usuario. Si es instalador se abrirá; si no, se copiará tal cual."""
        ruta = Path(ruta)
        n = self._apuntar(re.sub(r"[-_ ]*(setup|installer|instalador|x64|win64|v?\d+(\.\d+)+)", "", ruta.stem, flags=re.I)
                          or ruta.stem, tipo="propio", origen=str(ruta), abrir=instalador, uso="Un archivo tuyo",
                          explica="Lo has añadido tú desde este PC. Si cambias el original, el kit cogerá el nuevo al buscar "
                          "versiones.")
        version = datetime.fromtimestamp(ruta.stat().st_mtime).strftime("%Y-%m-%d %H%M")
        try:
            firma = firmas([ruta]).get(str(ruta), "")
            if firma is None:
                raise OSError(0, "su firma dice que el archivo está alterado")
            self._poner(n, version, ruta, copiar=True, modo={"Firma": firma})
        except OSError as e:
            self.quitar(n)
            raise Fallo(f"no lo he podido copiar: {e.strerror or e}")
        return n

    def _apuntar(self, nombre, **datos):
        nombre = " ".join(re.sub(r'[<>:"/\\|?*]', " ", nombre).split()).strip(". ") or "Programa"
        if any(p["nombre"].lower() == nombre.lower() for p in self.programas):
            raise Fallo(f"ya hay un programa llamado {nombre} en el kit")
        self.programas.append({**dict.fromkeys(CAMPOS, ""), "nombre": nombre, "grupo": MIOS,
                               "detectar": rf"(?i)^{re.escape(nombre)}(?!\w)", **datos})
        self._guardar_json("programas.json", self.programas)
        return nombre

    def dudoso(self, nombre):
        """¿Ni se descargó de la web de su autor ni lleva su firma? Solo de los añadidos desde el catálogo."""
        p, v = next(p for p in self.programas if p["nombre"] == nombre), self.versiones.get(nombre, {})
        return "autor" in p and not p.get("suyo") and not firma_su_autor(v.get("Firma", ""), p["autor"])

    def quitar(self, nombre):
        """Lo quita del kit con sus archivos. No toca lo que haya instalado en el PC."""
        self.programas = [p for p in self.programas if p["nombre"] != nombre]
        self._guardar_json("programas.json", self.programas)
        self.portables.discard(nombre)
        self._soltar([nombre, nombre + PORTABLE])
        for x in (self.datos / "iconos").glob("*.*"):
            if re.fullmatch(re.escape(nombre) + r"(_\d+\.png|\.ico)", x.name):
                x.unlink()

    def _soltar(self, claves):
        for c in claves:
            if v := self.versiones.pop(c, None):
                (self.carpeta / v["Archivo"]).unlink(missing_ok=True)
        self._guardar()

    def sobrantes(self):
        """Lo que está dos veces: la portable de lo que se instala, o el instalador de lo que se lleva portable."""
        res = []
        for p in self.programas:
            n = p["nombre"]
            usa, otra = (n + PORTABLE, n) if n in self.portables else (n, n + PORTABLE)
            if p["portable"] and self.archivo(usa) and self.archivo(otra):
                res.append(otra)
        return res

    def quitar_sobrantes(self):
        self._soltar(self.sobrantes())

    # ---------- actualizar el kit ----------
    def _guardar(self):
        nuevo = self.registro.with_suffix(".tmp")
        nuevo.write_text(json.dumps(sorted(self.versiones.values(), key=lambda v: v["Nombre"].lower()),
                                    ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(nuevo, self.registro)

    def sin_mirar(self):
        """Los instaladores guardados por versiones del kit que aún no miraban la firma: {nombre: ruta}."""
        return {n: str(f) for n, v in self.versiones.items() if "Firma" not in v and (f := self.archivo(n))
                and f.suffix.lower() in (".exe", ".msi")}

    def apuntar_firmas(self, nuevas):
        """nuevas: {nombre: (ruta, firma)}. No cambia la fecha en que se puso al día el kit."""
        for n, (ruta, firma) in nuevas.items():
            if str(self.archivo(n)) == ruta:
                self.versiones[n]["Firma"] = firma or ""
        antes = self.registro.stat()
        self._guardar()
        os.utime(self.registro, ns=(antes.st_atime_ns, antes.st_mtime_ns))

    def _al_dia(self, nombre, version):
        return bool(self.archivo(nombre)) and self.versiones[nombre]["Version"] == version

    def _poner(self, nombre, version, origen, copiar=False, modo=None):
        """Pone el archivo nuevo en su sitio y solo entonces quita el anterior."""
        self.carpeta.mkdir(exist_ok=True)
        archivo = f"{nombre} {version}{Path(origen).suffix}"
        final = self.carpeta / archivo
        if copiar:
            parcial = final.with_name(final.name + ".parcial")
            shutil.copy2(origen, parcial)
            os.replace(parcial, final)
        else:
            os.replace(origen, final)
        antes = self.versiones.get(nombre)
        self.versiones[nombre] = {"Nombre": nombre, "Version": version, "Archivo": archivo, "SHA256": huella(final),
                                  **(modo or {})}
        self._guardar()
        if antes and antes["Archivo"] != archivo:
            (self.carpeta / antes["Archivo"]).unlink(missing_ok=True)

    @staticmethod
    def _winget(*args, exacto=True):
        # Con varios a la vez, winget falla de vez en cuando al arrancar: se le dan tres oportunidades.
        for intento in range(3):
            time.sleep(intento * 1.5)
            r = subprocess.run(["winget", *args, *(["--exact"] if exacto else []), "--source", "winget", "--accept-source-agreements",
                                "--disable-interactivity"], capture_output=True, creationflags=SIN_VENTANA,
                               stdin=subprocess.DEVNULL)
            if r.returncode in (0, 0x8A150014):     # bien, o no hay ninguno que se llame así
                break
        return r.returncode, r.stdout.decode("utf-8", "replace")

    def _tareas(self):
        """[(nombre, origen, portable)] de todo lo que se baja de fuera."""
        for p in self.programas:
            if p["portable"] and p["nombre"] in self.portables:     # cada uno, solo de la forma elegida
                yield p["nombre"] + PORTABLE, p["portable"], True
            elif p["tipo"] != "propio":
                de = "" if p["origen"].startswith("github:") else "github:" if p["tipo"] == "github" else "winget:"
                yield p["nombre"], de + p["origen"], False

    @staticmethod
    def _cual(origen, portable):
        """Lo que se le pide a winget. «Autor.Programa|portable» = de ese programa, su archivo de ese tipo."""
        ident, _, tipo = origen.partition("|")
        tipo = tipo or ("zip" if portable else "")
        return ["--id", ident, *(["--installer-type", tipo] if tipo else [])]

    @staticmethod
    def _modo(carpeta):
        """Cómo se pone lo descargado, según la ficha que winget deja a su lado."""
        ficha = next(iter(carpeta.glob("*.yaml")), None)
        if not ficha:
            return {}
        texto = ficha.read_text(encoding="utf-8", errors="replace")
        lee = lambda x: m.group(1).strip("'\" ") if (m := re.search(rf"^[ -]*{x}: *(.+)$", texto, re.M)) else ""
        tipo, dentro, exe = lee("InstallerType"), lee("NestedInstallerType"), lee("RelativeFilePath")
        de = {"De": sitio(lee("InstallerUrl"))}
        if tipo == "portable" or dentro == "portable":
            return de | {"Modo": "portable", "Exe": re.split(r"[\\/]", exe)[-1]}
        return de | {"Modo": "zip", "Exe": exe} if tipo == "zip" else de

    def _papeles(self, archivo, origen):
        """De dónde viene lo descargado y quién lo firma. Lanza Fallo si está alterado."""
        res = self._modo(archivo.parent)
        if origen.startswith("github:"):
            res["De"] = "github.com/" + origen[7:].split("/")[0]
        if archivo.suffix.lower() in (".exe", ".msi"):
            firma = firmas([archivo]).get(str(archivo), "")
            if firma is None:
                raise Fallo("su firma dice que el archivo está alterado; no lo guardo")
            res["Firma"] = firma
        return res

    def _consultar(self, origen, portable):
        """(versión, datos para descargarla)."""
        sitio, origen = origen.split(":", 1)
        if sitio == "github":
            repo, patron = origen.split("|")
            pet = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/latest", headers=AGENTE)
            try:
                with urllib.request.urlopen(pet, timeout=30) as r:
                    ultima = json.load(r)
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    raise Fallo("GitHub solo deja preguntar unas cuantas veces por hora; prueba dentro de un rato")
                raise Fallo(f"GitHub no responde bien ahora mismo (error {e.code})")
            except urllib.error.URLError:
                raise Fallo("no hay conexión con GitHub; mira si tienes internet")
            for a in ultima["assets"]:
                if fnmatch.fnmatch(a["name"], patron):
                    return re.sub(r"^\D+", "", ultima["tag_name"]), a
            raise Fallo("la última versión no trae el archivo que busco")
        codigo, texto = self._winget("show", *self._cual(origen, portable))
        m = re.search(r"^Versi[^:\n]{1,3}:\s*(\S+)", texto, re.M)
        if codigo or not m:
            raise Fallo("no he podido consultar su versión")
        return m.group(1), None

    def _descargar(self, origen, portable, version, datos, carpeta):
        carpeta.mkdir(parents=True)
        if origen.startswith("github:"):
            destino = carpeta / datos["name"]
            with urllib.request.urlopen(urllib.request.Request(datos["browser_download_url"], headers=AGENTE),
                                        timeout=60) as r, open(destino, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if (datos.get("digest") or "").lower() != "sha256:" + huella(destino).lower():
                raise Fallo("lo descargado no coincide con la huella que publica GitHub")
            return destino
        codigo, texto = self._winget("download", *self._cual(origen.split(":", 1)[1], portable), "--version", version,
                                     "--download-directory", str(carpeta), "--skip-dependencies",
                                     "--accept-package-agreements")
        bajados = [x for x in carpeta.iterdir() if x.suffix.lower() in (".exe", ".msi", ".zip")]
        if any(x.suffix.lower().startswith((".msix", ".appx")) for x in carpeta.iterdir()):
            raise Fallo("es una app de Microsoft Store y no se puede llevar en el kit")
        if codigo or len(bajados) != 1:
            lineas = [x.strip() for x in texto.splitlines() if x.strip()]
            raise Fallo("no se ha podido descargar" + (f": {lineas[-1]}" if lineas else ""))
        return bajados[0]

    def mirar(self, avisa=lambda nombre, estado, detalle="": None, parar=lambda: False, solo=None):
        """Pregunta qué hay de nuevo, sin descargar nada. avisa(nombre, buscando|hay|aldia|igual|fallo, detalle).

        Devuelve lo que se podría bajar: [(nombre, origen, portable, versión, datos)]. solo = mirar solo esos programas.
        """
        hay_winget = shutil.which("winget")
        pendientes = []
        with ThreadPoolExecutor(5) as grupo:
            espera = {}
            for n, origen, portable in self._tareas():
                if solo is not None and n.removesuffix(PORTABLE) not in solo:
                    continue
                if origen.startswith("winget:") and not hay_winget:
                    avisa(n, "fallo", "a este Windows le falta winget: actualiza «Instalador de aplicación» "
                                      "en Microsoft Store")
                    continue
                avisa(n, "buscando")
                espera[grupo.submit(self._consultar, origen, portable)] = n, origen, portable
            for f in as_completed(espera):
                if parar():
                    grupo.shutdown(wait=False, cancel_futures=True)
                    return []
                n, origen, portable = espera[f]
                try:
                    version, datos = f.result()
                except (Fallo, OSError, ValueError, KeyError) as e:
                    avisa(n, "fallo", str(e))
                    continue
                if self._al_dia(n, version):
                    avisa(n, "aldia", version)
                else:
                    pendientes.append((n, origen, portable, version, datos))
                    avisa(n, "hay", version)
        for p in self.programas:
            if p["tipo"] != "propio" or (solo is not None and p["nombre"] not in solo):
                continue
            n, exe = p["nombre"], self.escritorio / p["origen"]
            if not exe.exists():
                avisa(n, "igual" if self.archivo(n) else "fallo", f"no lo encuentro en este PC: {exe}")
                continue
            version = datetime.fromtimestamp(exe.stat().st_mtime).strftime("%Y-%m-%d %H%M")
            # Nunca cambiar la del kit por una más antigua que haya en otro PC.
            if self.archivo(n) and self.versiones[n]["Version"] >= version:
                avisa(n, "aldia", version)
            else:
                pendientes.append((n, "propio:", False, version, exe))
                avisa(n, "hay", version)
        return pendientes

    def bajar(self, pendientes, avisa=lambda nombre, estado, detalle="": None, parar=lambda: False):
        """Descarga lo que haya encontrado mirar(). avisa(nombre, bajando|nuevo|fallo, detalle)."""
        temporal = self.raiz / "_descargando"
        shutil.rmtree(temporal, ignore_errors=True)
        temporal.mkdir()

        def uno(n, origen, portable, version, datos):
            if parar():
                raise Fallo("parado")
            avisa(n, "bajando", version)
            if origen == "propio:":
                return datos, {"Firma": firmas([datos]).get(str(datos)) or ""}
            archivo = self._descargar(origen, portable, version, datos, temporal / n)
            return archivo, self._papeles(archivo, origen)
        try:
            with ThreadPoolExecutor(4) as grupo:
                espera = {grupo.submit(uno, *x): x for x in pendientes}
                for f in as_completed(espera):
                    n, origen, _, version, _ = espera[f]
                    try:
                        archivo, papeles = f.result()
                        self._poner(n, version, archivo, copiar=origen == "propio:", modo=papeles)
                        avisa(n, "nuevo", version)
                    except (Fallo, OSError) as e:
                        avisa(n, "fallo", str(e))
        finally:
            shutil.rmtree(temporal, ignore_errors=True)

    # ---------- instalar ----------
    def instalar(self, p, portable=False):
        """Instala o copia un programa. Lanza Fallo si no ha podido."""
        n = p["nombre"]
        clave = n + PORTABLE if portable else n
        archivo = self.archivo(clave)
        if not archivo:
            raise Fallo("no está descargado")
        v = self.versiones[clave]
        if huella(archivo) != v["SHA256"]:
            raise Fallo("el archivo está dañado; no lo abro")
        if p["tipo"] == "herramienta":
            self._sacar_exes(archivo, self.destino / "Herramientas")
            anadir_al_path(self.destino / "Herramientas", self.clave_path)
        elif v.get("Modo") == "zip":    # un instalador metido en un .zip
            with tempfile.TemporaryDirectory(prefix="kit ") as t:
                with zipfile.ZipFile(archivo) as z:
                    z.extractall(t)
                self._abrir(Path(t) / v["Exe"], p["argumentos"])
        elif portable or p["tipo"] == "portable" or v.get("Modo") == "portable" or (p["tipo"] == "propio" and not p.get("abrir")):
            carpeta = self.destino / n
            carpeta.mkdir(parents=True, exist_ok=True)
            if archivo.suffix.lower() == ".exe":
                exe = carpeta / f"{n}.exe"
                shutil.copy2(archivo, exe)
            else:
                self._extraer(archivo, carpeta)
                hay = sorted(carpeta.rglob(p["exe"] or v.get("Exe") or "*.exe"), key=lambda x: len(x.parts))
                if not hay:
                    raise Fallo("dentro no está su programa")
                exe = hay[0]
            if p["tipo"] != "propio":
                (carpeta / NOTA).write_text(v["Version"], encoding="utf-8")
            self._acceso_directo(n, exe)
        else:
            self._abrir(archivo, p["argumentos"])

    @staticmethod
    def _abrir(instalador, argumentos):
        codigo = lanzar_y_esperar(instalador, argumentos)
        if codigo not in SALIDAS_BUENAS:
            raise Fallo(f"cancelado o con error (código {codigo})")

    @staticmethod
    def _extraer(origen, carpeta):
        """Descomprime encima de lo que haya (así una portable conserva sus ajustes), sin la carpeta que lo envuelve."""
        with tempfile.TemporaryDirectory(dir=carpeta.parent, prefix="_sacando ") as t:
            t = Path(t)
            if origen.suffix.lower() == ".zip":
                with zipfile.ZipFile(origen) as z:
                    z.extractall(t)
            else:   # el tar de Windows también abre 7z
                r = subprocess.run([Path(os.environ["SystemRoot"]) / "System32/tar.exe", "-xf", origen, "-C", t],
                                   creationflags=SIN_VENTANA, stdin=subprocess.DEVNULL, capture_output=True)
                if r.returncode:
                    raise Fallo("este Windows no ha podido abrir el .7z")
            dentro = list(t.iterdir())
            base = dentro[0] if len(dentro) == 1 and dentro[0].is_dir() else t
            shutil.copytree(base, carpeta, dirs_exist_ok=True)

    @staticmethod
    def _sacar_exes(origen, carpeta):
        carpeta.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(origen) as z:
            for i in z.infolist():
                nombre = Path(i.filename).name
                if nombre.lower().endswith(".exe"):
                    with z.open(i) as a, open(carpeta / nombre, "wb") as b:
                        shutil.copyfileobj(a, b, 1 << 20)

    def _acceso_directo(self, nombre, exe):
        lnk = self.accesos / f"{nombre}.lnk"
        if lnk.exists():   # no pisar uno que ya tengas
            return
        orden = ("$a=(New-Object -ComObject WScript.Shell).CreateShortcut($env:KIT_LNK);"
                 "$a.TargetPath=$env:KIT_EXE;$a.WorkingDirectory=(Split-Path $env:KIT_EXE);$a.Save()")
        subprocess.run(["powershell", "-NoProfile", "-Command", orden], creationflags=SIN_VENTANA,
                       env={**os.environ, "KIT_LNK": str(lnk), "KIT_EXE": str(exe)}, stdin=subprocess.DEVNULL)
        if not lnk.exists():
            raise Fallo(f"copiado en {exe.parent}, pero sin acceso directo")
