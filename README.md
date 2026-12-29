# Kit de Windows

**Los instaladores de tus programas en una carpeta, listos para un Windows recién instalado. Añades los tuyos buscándolos por su nombre.**

App de escritorio para Windows 10/11. Un solo `.exe` portable: no se instala.

*[English version](README.en.md)*

![La ventana principal, con los programas del kit y la ficha de VLC](docs/capturas/01_principal.png)

## Por qué existe

Después de reinstalar Windows toca lo mismo de siempre: recordar qué programas tenías, buscarlos uno a uno, esquivar las webs de descargas falsas y volver a configurarlos. Y a veces, el Windows nuevo ni siquiera tiene internet.

El kit guarda todo eso antes:

- **Lleva los instaladores dentro**, así que funciona sin internet.
- **Es tuyo.** Añades y quitas programas desde la ventana: buscándolos por nombre, eligiendo entre los que ya tienes en el PC o cogiendo un archivo tuyo.
- **Te ayuda a no equivocarte.** Antes de descargar enseña quién publica cada programa, su web y de dónde se baja; después, quién lo firma.
- **Se pone al día.** Mira si hay versiones nuevas, te las enseña y descarga las que elijas.
- **Se lleva tu configuración** de los programas que conoce, sin contraseñas ni historiales.
- **Explica cada cosa antes de hacerla.** Está pensado para quien no lo ha visto nunca.

## Descarga

En **[Releases](../../releases)** está `KitWindows.exe`. Ponlo en una carpeta para él solo (`KitWindows`, por ejemplo) y ábrelo: ahí guardará lo suyo.

> Windows puede avisar de que es de un editor desconocido, porque no está firmado. Pulsa «Más información» → «Ejecutar de todas formas». Todo el código está aquí.

El kit empieza con una lista de sugerencias **sin descargar**. Este repositorio no contiene instaladores de nadie: se bajan de sus sitios oficiales cuando tú los eliges.

## Cómo se usa

1. **Añade tus programas** con «Añadir programas». Escribe «Discord», márcalo, mira que el autor sea el que esperas y queda en tu kit.
2. **Descarga las sugerencias que te gusten** con «Buscar versiones», o quítalas.
3. **Guarda tu configuración** en «Mi configuración».
4. **Copia la carpeta entera** a un USB o a otro disco antes de reinstalar.
5. **En el Windows nuevo**, abre el kit, pulsa «Los que me faltan» e «Instalar».

«Guía para reinstalar» es la lista completa de tareas, para no olvidarte de nada.

<table><tr>
<td><img src="docs/capturas/02_anadir.png" alt="Ventana de añadir programas con una búsqueda"></td>
<td><img src="docs/capturas/03_resumen.png" alt="Resumen con el tamaño y las rutas de cada programa"></td>
</tr><tr>
<td><sub>Se busca en winget, el catálogo de Microsoft.</sub></td>
<td><sub>El resumen dice cuánto ocupa cada programa, dónde está y de dónde sale su configuración.</sub></td>
</tr></table>

## Cómo evita que te lleves uno falso

1. Busca en **winget**, el catálogo de Microsoft, que revisa los programas antes de admitirlos.
2. El que se llama justo como has escrito sale **el primero**; las versiones de prueba, al final.
3. **Antes de descargar** enseña el autor, su web y el servidor, y dice si es del propio autor.
4. Comprueba la **huella** del archivo y su **firma digital**. Si está alterado, no lo guarda.
5. Si no viene de la web de su autor ni lleva su firma, **lo avisa**.

![Quién publica cada programa, antes de descargarlo](docs/capturas/07_comprobar.png)

Ningún sistema es infalible: la última mirada es la tuya. Si dudas, abre su web desde esa ventana. Algunos programas buenos no llevan firma, porque firmar cuesta dinero; la ficha lo dice.

## Lo que hay que saber

- **La carpeta pesa lo que pesen tus programas.** La app son unos 12 MB; el resto son los instaladores.
- **Instalar abre el instalador normal de cada programa**, uno tras otro. Tú sigues decidiendo en cada uno.
- **La configuración solo se copia en los programas que el kit conoce**, porque en cada uno hay que saber qué archivos llevan contraseñas para dejarlas fuera. En los que añades tú, viaja el instalador.
- **`datos\ajustes` lleva rutas y conexiones tuyas.** Bórrala antes de dejarle el kit a otra persona.
- **Las apps de Microsoft Store no se pueden llevar.** El kit lo avisa y no las añade.
- **Buscar y descargar necesita winget**, que viene con Windows 11 y con Windows 10 actualizado. Instalar lo ya descargado, no.
- La descripción de los programas que añades es la que publica su autor, normalmente en inglés.

## Ampliarlo

Desde la ventana se puede casi todo. Si quieres más, la lista de tu kit es un archivo de texto, `datos\programas.json`, con una entrada por programa:

```json
{
 "nombre": "Mi editor",
 "grupo": "Trabajo",
 "tipo": "instalador",
 "origen": "Autor.MiEditor",
 "uso": "Escribir código",
 "explica": "Qué es y para qué sirve.",
 "detectar": "^Mi editor",
 "config": {"que": "Tema y atajos", "exe": "mieditor.exe", "base": "{APPDATA}/MiEditor", "archivos": ["ajustes.json"]}
}
```

Solo son obligatorios `nombre`, `grupo`, `tipo` y `origen`. Con `config`, el kit también copia la configuración de ese programa. Todos los campos están en **[Cómo funciona por dentro](docs/COMO_FUNCIONA.md)**.

¿Quieres que el kit empiece con otras sugerencias? Cambia `catalogo.py` y fabrica tu `.exe`.

## Para quien quiera mirar el código

| Archivo | Qué hace |
|---|---|
| `KitWindows.pyw` | La ventana (tkinter) |
| `kit.py` | Buscar, añadir, descargar e instalar, sin ventana |
| `ajustes.py` | Guardar y poner la configuración, quitando contraseñas |
| `catalogo.py` | La lista de sugerencias de un kit nuevo |
| `formatear.py` | Los pasos de la guía |
| `iconos.py` | Saca el icono de un `.exe` o de la web del autor |
| `pruebas/` | Pruebas en carpetas temporales |

**Desde el código:** Python 3.11 o posterior, sin instalar nada más: `python KitWindows.pyw`. Crea su kit en la carpeta `mi kit`. **Para fabricar el `.exe`:** `pip install pyinstaller` y `construir_exe.bat`, que antes pasa las pruebas.

Cada versión la prueba, la fabrica y la publica **GitHub Actions** a partir de este código ([publicar.yml](.github/workflows/publicar.yml)). Lo que cambia en cada una está en [docs/versiones](docs/versiones).

Y si te interesa el porqué, **[De la 1.0 a hoy](docs/HISTORIA.md)** cuenta qué no funcionaba en cada versión y cómo se resolvió, con capturas.

## Cómo se hizo

Idea, diseño de la experiencia, pruebas y decisiones: **Juan Carballo Díaz**.
El código lo escribió **Claude** (Anthropic), un asistente de IA, siguiendo mis indicaciones.

## Licencia

[MIT](LICENSE) para el código. Los nombres y logotipos de los programas son de sus dueños y solo sirven para reconocerlos. Este proyecto no tiene relación con Microsoft ni con sus autores.
