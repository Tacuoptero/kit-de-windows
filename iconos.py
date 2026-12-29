"""El icono de un programa: de su .exe o de la web de su autor. Sin más ayuda que Windows."""
import ctypes
import re
import struct
import urllib.request
import zlib
from ctypes import wintypes
from urllib.parse import urljoin, urlsplit


class _Info(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("x", wintypes.DWORD), ("y", wintypes.DWORD),
                ("mascara", wintypes.HBITMAP), ("color", wintypes.HBITMAP)]


class _Cabecera(ctypes.Structure):
    _fields_ = [("tam", wintypes.DWORD), ("ancho", wintypes.LONG), ("alto", wintypes.LONG), ("planos", wintypes.WORD),
                ("bits", wintypes.WORD), ("resto", wintypes.DWORD * 6)]


def _pixeles(dib, mapa, lado):
    cab = _Cabecera(ctypes.sizeof(_Cabecera), lado, -lado, 1, 32)
    datos = ctypes.create_string_buffer(lado * lado * 4)
    gdi = ctypes.WinDLL("gdi32")
    gdi.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
                              ctypes.c_void_p, wintypes.UINT]
    bien = gdi.GetDIBits(dib, mapa, 0, lado, datos, ctypes.byref(cab), 0)
    return bytearray(datos.raw) if bien else None


def sacar(archivo, lado, destino):
    """Guarda en destino el icono de un .exe (o .ico) a lado x lado. Devuelve si ha podido."""
    usuario, gdi = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    usuario.GetDC.restype = wintypes.HDC
    usuario.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    usuario.GetIconInfo.argtypes = [wintypes.HICON, ctypes.c_void_p]
    usuario.DestroyIcon.argtypes = [wintypes.HICON]
    gdi.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    icono, info = wintypes.HICON(), _Info()
    if usuario.PrivateExtractIconsW(str(archivo), 0, lado, lado, ctypes.byref(icono), None, 1, 0) != 1 or not icono:
        return False
    dc = usuario.GetDC(None)
    try:
        if not usuario.GetIconInfo(icono, ctypes.byref(info)) or not info.color:
            return False
        color, mascara = _pixeles(dc, info.color, lado), _pixeles(dc, info.mascara, lado)
    finally:
        usuario.ReleaseDC(None, dc)
        usuario.DestroyIcon(icono)
        for x in (info.color, info.mascara):
            if x:
                gdi.DeleteObject(x)
    if not color:
        return False
    if not any(color[3::4]):    # los iconos antiguos no traen transparencia: la dice su máscara
        color[3::4] = bytes(0 if m else 255 for m in mascara[0::4])
    color[0::4], color[2::4] = color[2::4], color[0::4]     # Windows guarda azul-verde-rojo
    filas = b"".join(b"\0" + bytes(color[y * lado * 4:(y + 1) * lado * 4]) for y in range(lado))

    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 6, 0, 0, 0))
                        + trozo(b"IDAT", zlib.compress(filas, 9)) + trozo(b"IEND", b""))
    return True


def _leer(url):
    if urlsplit(url).scheme != "https":
        raise ValueError(url)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 KitWindows"}), timeout=8) as r:
        return r.read(1 << 20), r.url


def _como_ico(datos):
    """Los mismos datos en formato .ico, o nada si no son un icono ni un PNG cuadrado que se vea bien."""
    if datos[:4] == b"\0\0\1\0":
        return datos
    if datos[:8] == b"\x89PNG\r\n\x1a\n":
        ancho, alto = struct.unpack(">II", datos[16:24])
        if ancho == alto and 32 <= ancho <= 1024:
            return struct.pack("<HHHBBBBHHII", 0, 1, 1, ancho % 256 if ancho < 256 else 0, alto % 256 if alto < 256 else 0,
                               0, 0, 1, 32, len(datos), 22) + datos
    return None


def de_la_web(webs, destino):
    """Guarda en destino (.ico) el icono de la primera web que lo dé. En GitHub, el de su autor. Devuelve si ha podido."""
    for web in filter(None, webs):
        partes = urlsplit(web)
        candidatos = []
        try:
            if partes.hostname in ("github.com", "www.github.com"):
                candidatos = [f"https://github.com/{partes.path.strip('/').split('/')[0]}.png?size=128"]
            else:
                pagina, web = _leer(web)
                for x in re.findall(r"<link\b[^>]*>", pagina.decode("utf-8", "replace"), re.I):
                    dato = {k.lower(): v for k, _, v in re.findall(r"""([\w-]+)\s*=\s*(["'])(.*?)\2""", x)}
                    if "icon" in dato.get("rel", "").lower() and dato.get("href"):
                        lado = int((re.findall(r"\d+", dato.get("sizes", "")) or ["180" if "apple" in dato["rel"].lower() else "0"])[0])
                        candidatos.append((lado, urljoin(web, dato["href"])))
                candidatos = [x for _, x in sorted(candidatos, reverse=True)[:4]]
        except (OSError, ValueError):
            pass
        for url in [*candidatos, urljoin(web, "/favicon.ico")]:
            try:
                if ico := _como_ico(_leer(url)[0]):
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    destino.write_bytes(ico)
                    return True
            except (OSError, ValueError):
                pass
    return False
