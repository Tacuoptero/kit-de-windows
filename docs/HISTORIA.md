# De la 1.0 a hoy: qué cambió y por qué

El kit se hizo casi entero en un solo día, el 29 de diciembre de 2026, a base de vueltas: yo lo usaba, decía qué no me convencía y se cambiaba. Aquí está ese recorrido, con lo que salió mal incluido. Las versiones anteriores a la 3.1 no se publicaron; las capturas son de aquel código, con datos inventados.

## El punto de partida

Quería una carpeta con los programas que pongo en cualquier Windows nuevo, y no tener que buscarlos otra vez. Lo primero fue solo eso: una carpeta. Enseguida hizo falta una ventana para elegir.

## 1.0 — Funciona, pero no apetece usarla

![La versión 1.0, en marrón y amarillo](historia/1.0.png)

**Lo que iba bien:** marcaba lo que faltaba, avisaba de lo anticuado e instalaba uno tras otro.

**Lo que vi:** los colores. El amarillo sobre un gris anaranjado no me gustaba, y el conjunto parecía improvisado. Además, cada programa tenía una línea de explicación: poco para decidir si lo quieres.

## 2.0 — Azul, y con explicaciones

![La versión 2.0, en azul, con la ficha del programa a la derecha](historia/2.0.png)

- **Rediseño en azul marino**, más sobrio.
- **Una ficha por programa:** qué es, para qué sirve y un consejo.
- **Instalado o portable**, a elegir. La idea salió de OOSU10, que no necesita instalarse: ¿por qué no poder elegirlo en los demás?

**Lo que vi:** los botones eran muy cuadrados y la cabecera, sosa. Y un fallo: la fila se iluminaba al pasar el ratón, pero se apagaba justo al pisar el texto.

## 2.1 — Más bonita, y dos problemas nuevos

![La «Lista para formatear» de la versión 2.1](historia/2.1_lista.png)

Llegaron los botones redondeados con sombra, guardar la configuración de los programas y una «Lista para formatear».

**Primer problema: no la entendí.** ¿Era una lista de tareas? ¿Iba a formatear algo? «Recuperar ajustes» o «Actualizar el kit» tampoco decían qué iban a hacer, y eso da miedo de pulsar.

**Segundo problema: iba a tirones** al cambiar el tamaño de la ventana.

## 2.2 — Que se entienda y que vaya ligera

De aquí salió la regla que manda en todo lo demás: **ningún botón hace nada sin explicarlo antes, con palabras que entienda alguien que no conoce la aplicación.**

| Antes | Después |
|---|---|
| «Lista para formatear» | «Guía para reinstalar Windows» |
| «Guardar ajustes» y «Recuperar ajustes» | «Mi configuración», con los dos pasos explicados |
| «Actualizar el kit» descargaba directamente | Primero mira, enseña qué hay y tú eliges |
| Sin pistas | Un mensaje al dejar el ratón sobre cada botón |

**Los tirones** venían de tener más de cien piezas sueltas, con sombras y transparencias. Se quitaron las sombras y la lista pasó a ser un único dibujo: de 199 a 39 milisegundos por cada cambio de tamaño.

## 2.3 — No perder el sitio

Desde la guía abrías «Ver versiones», lo cerrabas y acababas en la ventana principal, sin saber por dónde ibas. Ahora **siempre se vuelve al mismo paso**, y si ha ido bien queda marcado. También se explica dónde se guarda la configuración y cómo vuelve a su sitio.

## 3.0 — Que sirva para otras personas

Hasta aquí la lista era la mía, y cambiarla exigía editar un archivo. Si quería compartirlo, tenía que ser de cada uno.

- **Añadir y quitar programas** desde la ventana, buscándolos por nombre.
- **«¿Qué es esto?»**, que sale la primera vez. Nació de una duda mía: ¿por qué pesa tanto la carpeta? Si yo me lo preguntaba, otros también.
- **Resumen**, con el tamaño y las rutas de todo.
- **Menos peso:** se guardaban el instalador y la portable de cada programa, aunque solo usaras uno. Ahora, solo el que eliges. En mi kit sobraban 838 MB.

## 3.1 — ¿Y si no es el bueno?

Añadí Brave y salió con el dibujo de una caja y un CD. Era el auténtico, pero **me dio mala espina**, y esa sensación era información: la aplicación no me daba motivos para fiarme.

- **Antes de descargar** se ve quién lo publica, su web y de dónde se baja.
- **Al llegar** se comprueba su firma digital, y avisa si no cuadra.
- **El icono** se coge del programa o de la web de su autor, no del instalador.

## 3.2 — Más compacta

- **Se abre a pantalla completa.**
- **El estado queda junto al nombre.** Antes había tanta distancia que costaba seguir la fila con la vista. Ahora las columnas miden lo justo y hay más o menos según el ancho.
- **Logo nítido** en la barra de tareas, donde salía borroso.
- **Brave viene en la lista**, sin tener que buscarlo.

## 3.3 — Más donde elegir

![La ventana principal en la versión 3.3](historia/3.3.png)

Elegí ocho programas de una lista de doce. Al meterlos salieron dos trampas:

- **El instalador de Bitwarden no lleva a Bitwarden dentro:** lo descarga al abrirlo. En un Windows sin internet no sirve, así que el kit lleva su versión portable, que va completa.
- **HandBrake no arranca sin .NET 10,** una pieza de Microsoft. Por eso son nueve y no ocho.

Tres de los instaladores traían otra vez el dibujo genérico de la caja y el CD. Se usó el icono de su web.

## 3.4 — Más programas sin más lío

![La ventana principal en la versión 3.4](capturas/01_principal.png)

Pregunté si había algo mejor que Core Temp y de código abierto. Lo hay: **Libre Hardware Monitor**. Core Temp se queda a su lado hasta probarlo bien, porque el nuevo usa un controlador que algún antitrampas podría rechazar.

Entraron otros cinco, casi todos cosas que ya usaba y no estaban en el kit. La duda era si la lista se haría difícil de leer:

- **Grupo «Programar»:** Python deja «Lo básico», donde poca gente lo echaría en falta.
- **Filas más estrechas:** «Libre Hardware Monitor» es un nombre tan largo que quitaba una columna entera. Ahora caben las mismas columnas que antes.

## La 4.0 que no salió

El 30 de diciembre se descartó una función que ya estaba programada: **guardar los drivers del PC antes de reinstalar y ponerlos después, sin internet.** La idea venía de algo que me pasó: instalar Windows y quedarme sin wifi.

Funcionaba en las pruebas, aunque nunca se llegó a poner un driver de verdad con ella. Antes de dar ese paso me pregunté si merecía la pena:

- **Sirve en pocos casos.** En mi propio PC, Windows ya trae un driver para el wifi y otro para la red por cable. De las piezas que se miraron, solo el Bluetooth se quedaría sin ninguno.
- **Toca una parte delicada de Windows,** y eso pide más pruebas de las que justifica un caso tan concreto.

No me convenció y se quedó fuera. La versión publicada siguió siendo la 3.4.

## 3.5 — Probada en un Windows vacío

![El kit en un Windows 11 recién instalado y sin internet](historia/3.5_windows_vacio.png)

Hasta aquí todo se había probado en mi PC, que ya tenía casi todo instalado. No iba a reinstalar mi Windows para salir de dudas, así que se hizo en un PC simulado: Windows 11 vacío, sin internet y con una pantalla pequeña.

**Lo que fue bien:** el kit se abrió, instaló los programas que lleva dentro y puso la configuración de VLC y Everything. Los archivos quedaron iguales que los de la copia, y las rutas pasaron a la carpeta del usuario nuevo.

**Lo que salió mal,** y en mi PC no se veía:

| Fallo | Arreglo |
|---|---|
| Elegí cinco programas y, al acabar, el kit marcó solo los otros 37 | Las marcas se quedan como las dejas |
| VLC se abrió al instalarse, y por eso no se pudo poner su configuración | La casilla de abrirlo sale sin marcar |
| «¿Qué es esto?» y la opción «Portable» salían cortados | La ventana se adapta a pantallas pequeñas |
| Decía que había guardado la configuración anterior aunque no hubiera ninguna | Solo lo dice si es verdad |

El más importante es el primero: un clic de más habría instalado 37 programas que no había pedido.

## Lo que se quedó fuera, y por qué

- **Drivers.** Se programó y se descartó, como se cuenta arriba.
- **Docker y servidores.** Se planteó dos veces. Quien reinstala su PC no busca contenedores: sería otra aplicación.
- **Perfiles** («PC de casa», «PC del trabajo»). No resolvían un problema que tuviera.
- **Limpiadores y «optimizadores».** Pesan y se alejan de para qué sirve esto.

## Lo que falta por comprobar

**Comprobado el 30 de diciembre,** en un Windows 11 simulado, vacío y sin internet: instalar seis programas (cinco con su instalador y uno portable) y poner la configuración de dos.

**Sin comprobar todavía:**

- Los demás programas de la lista, uno a uno, en un Windows vacío.
- Una reinstalación de verdad, en un PC real y siguiendo la guía entera.
