"""Los pasos de la guía para reinstalar Windows: (clave, texto, nota, botón, qué abre el botón)."""
ANTES = [
    ("kit", "Pon al día los instaladores", "Así el Windows nuevo estrena las últimas versiones.", "Ver versiones", "novedades"),
    ("config", "Guarda la configuración de tus programas", "Temas, atajos, carpetas… para no empezar de cero.", "Abrir", "configuracion"),
    ("llevar", "Copia la carpeta del kit a un USB", "O a otro disco: el C: se borra entero.", "Ver carpeta", "kit"),
    ("copiar", "Haz copia de seguridad de tus archivos", "Lo que tengas en el disco C: Escritorio, Documentos, Descargas…", "Ver carpeta", "casa"),
    ("claves", "Comprueba que tienes tus contraseñas", "Y los códigos de verificación, desde el móvil.", "", ""),
    ("bitlocker", "Mira si el disco está cifrado", "Si usas BitLocker, apunta fuera del PC su clave.", "", ""),
    ("red", "Descarga el controlador de red", "Un Windows nuevo puede arrancar sin internet.", "", ""),
    ("discos", "Desenchufa los otros discos", "Así no puedes borrar el que no era.", "", ""),
]
DESPUES = [
    ("update", "Actualiza Windows", "Repite y reinicia hasta que no quede nada.", "Abrir", "ms-settings:windowsupdate"),
    ("grafica", "Instala el controlador de la gráfica", "Desde la web de su fabricante.", "", ""),
    ("programas", "Instala tus programas", "En la ventana principal, «Los que me faltan».", "", ""),
    ("ajustes", "Pon tu configuración guardada", "Con los programas ya instalados y cerrados.", "Abrir", "configuracion"),
    ("oosu", "Quita el rastreo con OOSU10", "Crea antes el punto de restauración que ofrece.", "", ""),
    ("servidor", "Conecta tus carpetas de red", "Si tienes un servidor o un NAS en casa.", "", ""),
    ("entrar", "Entra en tus cuentas", "El kit no guarda contraseñas.", "", ""),
    ("activar", "Comprueba que Windows está activado", "Lo pone en la pantalla que se abre.", "Abrir", "ms-settings:activation"),
]
