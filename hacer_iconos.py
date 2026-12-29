"""Prepara todos los dibujos de la app a cada tamaño de pantalla (100, 125, 150 y 200 %)."""
import shutil
from pathlib import Path
from PIL import Image, ImageDraw

AZUL, CLARO, NOCHE = "#2a62d0", "#e8eef8", "#0a1426"
N = 512


def lienzo(fondo=None):
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if fondo:
        d.rounded_rectangle((16, 16, N - 16, N - 16), 104, fill=fondo)
    return im, d


def kit():
    im, d = lienzo(AZUL)
    d.rounded_rectangle((104, 262, 408, 412), 26, fill=CLARO)
    d.rectangle((104, 262, 408, 300), fill=CLARO)
    d.rounded_rectangle((192, 300, 320, 330), 15, fill=AZUL)
    d.rounded_rectangle((234, 88, 278, 190), 10, fill=CLARO)
    d.polygon([(182, 168), (330, 168), (256, 240)], fill=CLARO)
    return im


def kit_chico(n):
    """El mismo dibujo para tamaños pequeños: más grande, sin la ranura y con los bordes en píxeles enteros."""
    p = N / n
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    en = lambda x: round(x * n / 24) * p      # medidas pensadas para 24 píxeles
    d.rounded_rectangle((0, 0, N - 1, N - 1), N * .2, fill=AZUL)
    medio, palo = N / 2, max(2, 2 * round(n / 16)) * p / 2 + (n % 2) * p / 2
    d.rectangle((medio - palo, en(3), medio + palo - 1, en(9)), fill=CLARO)
    d.polygon([(medio - en(5.5), en(8)), (medio + en(5.5), en(8)), (medio, en(8) + en(5.5))], fill=CLARO)
    d.rectangle((en(4), en(15), N - en(4) - 1, en(20) - 1), fill=CLARO)
    return im


def visual():
    im, d = lienzo("#23457f")
    for x in (170, 342):
        d.rounded_rectangle((x - 16, 186, x + 16, 326), 8, fill=CLARO)
        d.rounded_rectangle((x - 70, 240, x + 70, 272), 8, fill=CLARO)
    return im


def programa():
    """Para los programas de los que no se puede sacar su icono: una ventana."""
    im, d = lienzo("#23457f")
    d.rounded_rectangle((112, 134, 400, 378), 26, fill=CLARO)
    d.rounded_rectangle((136, 194, 376, 354), 10, fill="#23457f")
    return im


def casilla(marcada):
    im, d = lienzo()
    d.rounded_rectangle((26, 26, 486, 486), 104, fill="#3b78ea" if marcada else "#7f97bd")
    if marcada:
        d.line([(136, 262), (226, 352), (384, 172)], fill="white", width=56, joint="curve")
        for x, y in ((136, 262), (384, 172)):
            d.ellipse((x - 28, y - 28, x + 28, y + 28), fill="white")
    else:
        d.rounded_rectangle((62, 62, 450, 450), 72, fill=NOCHE)
    return im


def opcion(marcada):
    im, d = lienzo()
    d.ellipse((26, 26, 486, 486), fill="#3b78ea" if marcada else "#7f97bd")
    d.ellipse((66, 66, 446, 446), fill=NOCHE)
    if marcada:
        d.ellipse((146, 146, 366, 366), fill="#8fb8ff")
    return im


def guardar(im, nombre, tam, escala, tenue=False):
    n = round(tam * escala / 100)
    im = im.convert("RGBA").resize((n, n), Image.LANCZOS)
    if tenue:
        im.putalpha(im.getchannel("A").point(lambda a: a * 35 // 100))
    im.save(Path("iconos") / str(escala) / f"{nombre}.png", optimize=True)


def boton(escala, fondo, borde, grueso=1):
    """Un botón plano y redondeado. Es ancho para que la ventana lo pinte de una vez, sin repetirlo a trocitos."""
    z = escala / 100 * 4
    ancho, alto = round(340 * escala / 100) * 4, round(36 * escala / 100) * 4
    im = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, ancho - 1, alto - 1), 9 * z, fill=borde)
    d.rounded_rectangle((grueso * z, grueso * z, ancho - 1 - grueso * z, alto - 1 - grueso * z), 8 * z, fill=fondo)
    return im.resize((ancho // 4, alto // 4), Image.LANCZOS)


BOTONES = {
    "boton": dict(fondo="#1f3763", borde="#3a5a99"),
    "boton_encima": dict(fondo="#2a4a82", borde="#5b82cb"),
    "boton_pulsado": dict(fondo="#182c52", borde="#3a5a99"),
    "boton_foco": dict(fondo="#1f3763", borde="#8fb8ff", grueso=1.6),
    "boton_apagado": dict(fondo="#14243f", borde="#223a63"),
    "acento": dict(fondo="#2a62d0", borde="#4f86ee"),
    "acento_encima": dict(fondo="#3470e4", borde="#86aff9"),
    "acento_pulsado": dict(fondo="#2153b4", borde="#4f86ee"),
    "acento_foco": dict(fondo="#2a62d0", borde="#c3d9ff", grueso=1.6),
}

propios = {"Visual C++": visual(), "programa": programa()}
for f in Path("iconos_origen").glob("*.png"):
    propios[f.stem] = Image.open(f)
shutil.rmtree("iconos", ignore_errors=True)
for e in (100, 125, 150, 200):
    (Path("iconos") / str(e)).mkdir(parents=True)
    for nombre, im in propios.items():
        guardar(im, nombre, 24, e)
        guardar(im, nombre + "_grande", 64, e)
    for nombre, f in (("casilla", casilla), ("opcion", opcion)):
        for m in (0, 1):
            guardar(f(m), f"{nombre}_{m}", 18, e)
            guardar(f(m), f"{nombre}_{m}_apagada", 18, e, tenue=True)
    for nombre, d in BOTONES.items():
        boton(e, **d).save(Path("iconos") / str(e) / f"{nombre}.png", optimize=True)
    guardar(kit(), "kit", 56, e)
lados = (256, 128, 64, 48, 40, 36, 32, 30, 24, 20, 16)
todos = [(kit() if n >= 48 else kit_chico(n)).resize((n, n), Image.LANCZOS) for n in lados]
todos[0].save("icono.ico", append_images=todos[1:], sizes=[(n, n) for n in lados])
print(len(propios), "iconos")
