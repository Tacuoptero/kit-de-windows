# Cómo funciona por dentro

## La idea

Un kit es **una carpeta**. El `.exe` solo sabe trabajar con la carpeta en la que está:

```
KitWindows\
  KitWindows.exe
  programas\            los instaladores
  datos\
    programas.json      tu lista de programas
    versiones.json      qué hay descargado: versión, archivo y huella SHA-256
    elecciones.json     cuáles prefieres en portable
    ajustes\            la copia de tu configuración, una carpeta por programa
    iconos\             los iconos de los programas que añades
```

Como todo va dentro, llevárselo es copiar la carpeta y quitarlo es borrarla.

## De qué se ocupa cada pieza

`kit.py` hace el trabajo y no sabe que existe una ventana: por eso se puede probar sin abrirla. La ventana (`KitWindows.pyw`) le pide las cosas en un hilo aparte y recibe avisos por una cola, así no se queda parada mientras descarga.

### Añadir un programa

1. `buscar()` pregunta a winget y lee su tabla. winget la escribe en el idioma de Windows, así que se guía por la **posición de las columnas** y no por sus títulos.
2. `ficha()` lee quién lo publica, su web y de dónde se descarga. La ventana lo enseña y espera tu visto bueno.
3. `anadir()` lo apunta en `programas.json` y guarda el icono de la web del autor. El del instalador es el último recurso: muchos traen una caja genérica.
4. Se descarga con las mismas funciones que una actualización. Si no se puede, se quita de la lista: no queda nada a medias.

### Saber si es el bueno

- `es_del_autor()` compara el **dominio** de la descarga con el de la web del autor, o su cuenta de GitHub. `brave.com.malo.net` no cuela.
- `firmas()` pregunta a Windows quién firma el archivo. Si la firma dice que está alterado, se tira.
- Muchos autores descargan desde otro servidor (Discord, Steam). Ahí decide `firma_su_autor()`: si tampoco coincide, se avisa.

### Actualizar

Son dos pasos separados a propósito: `mirar()` solo pregunta y `bajar()` descarga lo que elijas. La versión vieja se borra **después** de tener la nueva. winget comprueba la huella de lo que descarga; con GitHub, la comprueba el kit.

### Instalar

Antes de abrir nada se vuelve a comprobar la huella guardada, por si el USB se ha estropeado. Luego se abre el instalador y se espera a que se cierre para pasar al siguiente. Los portables se copian a `Programas`, en tu carpeta de usuario, con un acceso directo.

### Guardar la configuración

`ajustes.py` copia los archivos donde cada programa apunta sus opciones. Al copiarlos quita todo lo que parezca contraseña, clave o historial. Si no entiende un archivo, no lo copia y avisa. Al ponerla en otro PC cambia la carpeta de usuario antigua por la nueva y aparta lo que hubiera.

## Los campos de `programas.json`

| Campo | Qué es |
|---|---|
| `nombre`, `grupo` | Cómo se llama y bajo qué título sale. **Obligatorios** |
| `tipo` | `instalador` (winget), `github`, `portable` (un `.exe` suelto de winget), `herramienta` (programas de consola en un `.zip`) o `propio` (un archivo tuyo). **Obligatorio** |
| `origen` | El identificador de winget (con `\|portable` detrás, su archivo portable), `usuario/repositorio\|patrón-del-archivo` en GitHub, o la ruta de tu archivo. **Obligatorio** |
| `uso`, `explica`, `consejo`, `web` | Los textos de su ficha |
| `detectar` | Expresión regular con el nombre que tiene en «Aplicaciones instaladas», para saber si ya lo tienes |
| `portable`, `exe` | De dónde sale su versión portable (`winget:…` o `github:…`) y cómo se llama su `.exe` |
| `argumentos` | Lo que se le pasa al instalador |
| `config` | Qué configuración copiar (abajo) |

### `config`

```json
"config": {"que": "Tema y atajos", "exe": "mieditor.exe", "base": "{APPDATA}/MiEditor", "archivos": ["ajustes.json"]}
```

- `que`: lo que se le cuenta al usuario.
- `exe`: si está abierto, no se toca nada.
- `base`: su carpeta. Se puede usar `{APPDATA}` y `{DOCUMENTOS}`.
- `archivos`: cuáles copiar. Si pones una carpeta, se copia entera y **sin quitar contraseñas**.
- `quitar`: palabras de más que hay que dejar fuera.

Comprueba siempre qué se ha guardado en `datos\ajustes` antes de fiarte: cada programa llama a sus contraseñas de una manera. Y usa solo listas de gente de confianza, porque dicen qué se descarga y qué se copia.

## Por qué la lista es un solo dibujo

La primera versión tenía una pieza de ventana por cada texto, icono y casilla: más de cien. Al cambiar el tamaño, cada paso tardaba unos 200 ms. Ahora la lista es un único lienzo y los botones son imágenes ya mezcladas con su fondo: menos de 40 ms.

## Pruebas

`pruebas\probar.py` y `pruebas\probar_ajustes.py` trabajan en carpetas temporales, con instaladores falsos y contraseñas inventadas, y comprueban entre otras cosas que ninguna llega al kit. `construir_exe.bat` no fabrica el `.exe` si fallan.

`recorridos.py`, `fotos.py` y `fotos_nuevas.py` abren la ventana de verdad y la recorren. Necesitan un kit con los programas del catálogo ya descargados y trabajan sobre una copia.
