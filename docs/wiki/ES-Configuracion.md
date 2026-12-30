# Configuración

[Inicio](Home) · [English](EN-Settings)

## Idioma

LUCK empieza en el idioma de tu sistema, o en inglés cuando no lo tiene. **Configuración** > **Idioma** ofrece inglés (`en-US`) y español (`es-CO`); cuando eliges uno, LUCK lo conserva, e **Idioma del sistema** vuelve a seguir al sistema. LUCK lo muestra de inmediato, sin reiniciar: tu conexión, tus pestañas y tus resultados quedan como estaban, y las tablas de estado y el historial se muestran en el nuevo idioma.

## Apariencia

| Menú | Atajo | Qué cambia |
|---|---|---|
| **Configuración** > **Perfil de estilo** | | Los colores de LUCK: Clásico, Clásico duende verde, Gris duende verde, Gris oscuro o Monokai. Un perfil propio se muestra con el nombre de su archivo |
| **Configuración** > **Fuente** > **Editor** | | La fuente del editor |
| **Configuración** > **Fuente** > **Resultados** | | La fuente de los resultados |
| **Vista** > **Subir tamaño font editor** | `Ctrl++` | |
| **Vista** > **Bajar tamaño font editor** | `Ctrl+-` | |
| **Vista** > **Subir tamaño font resultados** | `Ctrl+Shift++` | |
| **Vista** > **Bajar tamaño font resultados** | `Ctrl+Shift+-` | |
| **Vista** > **Ajuste de línea** | `Alt+Z` | Ajusta las líneas largas del editor |
| **Configuración** > **Definir espacios por tab** | | El ancho de una tabulación en el editor (4 por defecto) |
| **Configuración** > **Definir limitador de resultados** | | Las filas que se muestran en los resultados (10.000 por defecto) |

Los menús de fuentes ofrecen las ocho fuentes que se distribuyen con LUCK, las mismas en Windows y en Linux. Cinco son monoespaciadas, para el editor: Cascadia Mono, DejaVu Sans Mono, IBM Plex Mono, JetBrains Mono NL y Roboto Mono; tres son para texto: Inter, IBM Plex Sans y Noto Sans. Cualquiera de ellas puede elegirse para el editor o para los resultados. El editor empieza con Cascadia Mono y los resultados con Noto Sans; una fuente elegida con una versión anterior de LUCK que ya no se ofrece vuelve a estas.

La barra de estado de abajo muestra la conexión, el origen de datos de la pestaña visible, el estado de la última ejecución, la posición del cursor y el tamaño de los resultados. Haz clic en sus elementos para reconectar, elegir el origen de datos de la pestaña, detener una ejecución, grabar un log, mantener el equipo despierto, ir a una línea, o cambiar los espacios por tab o el limitador de resultados.

Sus mensajes ocupan el ancho libre de la barra. Un mensaje más largo que ese ancho se desplaza despacio para mostrar el resto, y vuelve a empezar; se detiene mientras el ratón está sobre él, y su tooltip muestra entonces el mensaje completo.

### Alto contraste

**Configuración** > **Alto contraste** hace la ventana más fácil de leer en una pantalla con poco contraste o brillo: iconos claros sobre las zonas oscuras, textos oscuros sobre el celeste, bordes y separadores que se distinguen, y colores más claros en el editor y los resultados. Cambia de inmediato y LUCK lo recuerda; elígelo otra vez para volver al aspecto original, el de una instalación nueva. Funciona con todos los perfiles de estilo, también con uno tuyo, cuyo archivo no cambia.

![LUCK con el alto contraste](images/es/high-contrast.png)

## Mantener el equipo despierto

**Configuración** > **Mantener el equipo despierto** evita que el equipo se suspenda y que la pantalla se apague mientras LUCK está abierto, para que la suspensión no detenga una consulta o una exportación larga. Está apagada al iniciar LUCK; elígela de nuevo para apagarla. Dura hasta que LUCK se cierra: LUCK no la recuerda para el siguiente inicio, tampoco tras un reinicio hecho por LUCK, y cuando LUCK se cierra el equipo vuelve a suspenderse según su propia configuración.

El botón con la luna de LUCK en la barra de estado, junto al botón de grabar, también enciende y apaga la opción: la luna está a color mientras el equipo se mantiene despierto y gris en otro caso, y su tooltip dice cuál.

- En Windows, LUCK le pide a Windows que no se suspenda, como lo hace un reproductor de video.
- En Linux, LUCK se lo pide al escritorio por D-Bus: a GNOME y a los escritorios que ofrecen los servicios freedesktop de protector de pantalla o de gestión de energía, como KDE o Xfce. Si el escritorio no ofrece ninguno, LUCK te avisa y la opción sigue apagada.

No evita un bloqueo que tú inicies, el bloqueo de un protector de pantalla con contraseña o de una política de la empresa, ni un apagado o una suspensión forzados. Un administrador puede ocultar la opción con `keep-awake-enabled` (ver [Otras opciones](#otras-opciones)).

### Luck persigue la luna

Mientras el equipo se mantiene despierto, Luck lo muestra: la luna azul sale del logo de LUCK de la barra de título y cae hacia el lado más cercano de la pantalla (hacia la derecha desde el centro), convertida en una pelota. Rebota allí y hasta el borde inferior de la pantalla, y sigue rebotando; Luck, sentado en ese borde debajo de la ventana, la ve y la persigue de pantalla en pantalla. La atrapa con la boca, saltando cuando baja a su alcance, se sienta con ella, la deja frente a sus patas y le da un golpe para perseguirla otra vez. Después de unos minutos se acuesta con la pelota a su lado. Poco antes de que despierte, la pelota se desvanece a su lado, la luna sale otra vez del logo y cae, y Luck se levanta cuando la pelota llega cerca de él. Quedan por encima de las demás ventanas, pero no reciben clics ni teclas: sigues trabajando a través de ellos.

**Configuración** > **Mostrar a Luck** apaga la animación o la vuelve a encender; viene encendida y LUCK recuerda la elección. Apagarla no cambia **Mantener el equipo despierto**: el equipo sigue despierto. Un administrador puede ocultar la opción con `moon-chase-enabled`.

En Linux con Wayland, el escritorio no deja que LUCK ponga ventanas en él: Luck persigue la luna dentro de la ventana de LUCK.

## Abrir archivos .sql con LUCK

En Windows, **Configuración** > **Ofrecer LUCK en "Abrir con"** agrega LUCK a los programas de "Abrir con", en el menú del clic derecho sobre un archivo `.sql`. Viene apagada, no necesita un administrador y no cambia el programa que abre esos archivos con un doble clic: Windows pregunta cuál usar cuando no hay ninguno. El archivo se abre en la ventana de LUCK que ya está abierta.

- Apaga la opción antes de borrar la carpeta de LUCK; si no, su entrada queda en la lista.
- Si mueves la carpeta, el siguiente inicio de LUCK desde la nueva corrige la entrada.
- La opción no aparece en la versión de Microsoft Store, ni cuando LUCK se ejecuta desde su código fuente.

En Linux lo hace la entrada de menú de LUCK: ejecuta `./install-desktop-entry.sh` en la carpeta del paquete (otra vez, si la instalaste con una versión anterior).

## Atajos

Los atajos están en `Settings/config_shortcut.yaml`, en tu carpeta de usuario (ver [Instalación](ES-Instalacion#dónde-guarda-luck-tus-datos)). Para cambiar uno, abre el archivo con **Configuración** > **Editar configuración** > **Atajos** (ver [Editar los archivos de configuración](#editar-los-archivos-de-configuración)) y guárdalo: el atajo nuevo funciona de inmediato. Cada línea une una acción con sus teclas, escritas en inglés y sin espacios, como `run-query: F9` o `save-as: Ctrl+Shift+S`. Deja un valor vacío para no tener atajo.

Cada acción de los menús tiene su línea, así que cualquiera puede tener un atajo; la mayoría no tiene ninguno por defecto, como `uppercase`, `abandon-run`, `query-results`, `query-plan`, `run-selected`, `backup-choose`, `backup-stop`, `backup-restore`, y en la sección `settings` `keep-awake`, `moon-chase` y `restore-defaults`. La línea de un submenú lo abre en el puntero: `language`, `profile` y `font` en `view`, `session-backup` en `file`, `sel-dsn` y `packs` en `sql`, y `edit` en `settings`.

Los menús contextuales también tienen sus secciones, con todas las teclas vacías por defecto: `result-table` (los menús de celda, columna y fila de un resultado), `status-table` (el menú de la tabla de estado de la ejecución de un bloque), `tree` (el árbol de la pestaña **Ecosistema**) y `params` (la barra de parámetros). Una de estas teclas funciona mientras esa parte de la ventana tiene el foco, y actúa sobre su celda, fila, columna o elemento actual, como el menú actúa sobre el que pulsas; el menú muestra la tecla junto a su acción. Dos de estas partes pueden compartir una tecla, como `copy` en `tree` y `copy-value` en `result-table`, pero ninguna puede tomar una tecla de las otras secciones, que funcionan en toda la ventana.

Cada menú de la barra de título se abre con `Alt` y la letra subrayada en su nombre, que depende del idioma de LUCK. En español: Archivo (C), Editar (E), Seleccionar (S), Vista (V), Ir (R), SQL (Q), Configuración (G) y Ayuda (Y); en inglés son otras letras. La sección `header` del archivo las guarda como `file: Alt+{}`, donde `{}` es esa letra: escribe otras teclas, o deja el valor vacío para no tener atajo. No le asignes a una acción una tecla que el editor ya usa, como `Ctrl+C`, `Ctrl+Z` o `Tab`: el archivo las lista al comienzo.

Cuando la ventana es demasiado estrecha para todos los menús, los que no caben salen de la barra de título, desde la derecha, y el botón **Más menús** (`…`), después del último menú visible, los guarda. Sus atajos `Alt` los siguen abriendo, debajo de ese botón.

## Otras opciones

`Settings/config_app.yaml` tiene algunas opciones más:

| Opción | Por defecto | Qué hace |
|---|---|---|
| `update-check-days` | 0 | Busca una versión nueva al iniciar, como máximo una vez cada tantos días (hasta 365); 0 lo desactiva |
| `log-max-mb` | 5 | Tamaño al que el log de depuración empieza un archivo nuevo (de 1 a 100 MB) |
| `log-backup-count` | 3 | Archivos anteriores del log de depuración que se conservan (de 1 a 20) |
| `login-timeout` | 0 | Segundos que un intento de conexión espera al origen de datos antes de fallar (hasta 3600); 0 deja la espera al controlador ODBC |
| `default-pack` | `true` | Usa los [asistentes y plantillas por defecto](ES-Editor-y-consultas); `false` inicia LUCK sin ellos |
| `history-rows` | 100 | Filas que guarda el historial de consultas de la pestaña **Ecosistema** (de 1 a 10000) |
| `query-review-rules` | `[dml-without-where, join-without-condition, drop-or-truncate]` | Reglas de la [revisión antes de ejecutar una consulta](ES-Editor-y-consultas#revisión-antes-de-ejecutar); agrega `select-star` para revisar `SELECT *`, o escribe `[]` para ninguna |
| `query-review-confirm` | `true` | Pregunta antes de ejecutar una consulta con un hallazgo de la revisión; `false` solo escribe los hallazgos en el log de depuración |
| `schedule-enabled` | `true` | Permite [programar una ejecución](ES-Editor-y-consultas#programar-una-ejecución); `false` oculta **Programar ejecución...** y **Ejecuciones programadas** |
| `keep-awake-enabled` | `true` | Ofrece [mantener el equipo despierto](#mantener-el-equipo-despierto); `false` oculta **Mantener el equipo despierto** y LUCK deja de mantener el equipo despierto |
| `moon-chase-enabled` | `true` | Ofrece **Mostrar a Luck**, [Luck persiguiendo la luna](#luck-persigue-la-luna) mientras el equipo se mantiene despierto; `false` la oculta junto con la animación |
| `schedule-max-attempts` | `3` | Máximo de intentos de una ejecución programada cuya consulta falla, de `1` (sin reintentos) a `10` |
| `single-instance` | `true` | Un segundo inicio de LUCK [abre sus archivos en la ventana abierta](ES-Editor-y-consultas#archivos) y termina; `false` abre una ventana por cada inicio |

Un administrador puede fijar la mayoría de estas opciones para todos los usuarios de un equipo: ver la [guía para administradores](ES-Guia-para-administradores).

`session-backup-folder` (vacía por defecto) es la carpeta del [respaldo de la sesión](ES-Pestanas-sesiones-e-historial#respaldo-de-la-sesión). Se elige con **Configuración** > **Respaldo de la sesión** > **Elegir carpeta de respaldo...**, que comprueba que LUCK pueda escribir en ella.

Las demás opciones del archivo son tamaños y límites de la interfaz, como el ancho de las pestañas y de las columnas de los resultados, las fuentes de los menús y cuántos parámetros recuerda LUCK. Cada una tiene un comentario que la explica.

Si un archivo de configuración no se puede leer, LUCK restaura sus valores por defecto al iniciar, guarda una copia del archivo dañado y te avisa.

## Editar los archivos de configuración

![El archivo de las plantillas en una pestaña de LUCK](images/es/edit-settings.png)

**Configuración** > **Editar configuración** abre un archivo de configuración de tu carpeta `Settings` en una pestaña de LUCK, con el YAML en los colores de tu perfil de estilo: **Asistentes** (`config_assistant.yaml`), **Plantillas** (`config_templates.yaml`), **Atajos** (`config_shortcut.yaml`), **Palabras de autocompletado** (`config_autocomplete_list.yaml`) y **Palabras de sintaxis** (`config_syntax_list.yaml`). La pestaña muestra la ruta del archivo. Un archivo que ya está abierto muestra su pestaña.

Guarda con `Ctrl+S`, como un script. Antes de escribir el archivo, LUCK lo revisa, y no se escribe nada mientras haya un problema. Un problema puede ser un texto que no es YAML válido, una clave repetida, una clave que LUCK necesita y falta, un valor que no es un texto o una lista, un atajo que no existe, uno que el editor usa para sí mismo o uno que ya está asignado a otra acción. LUCK lista cada problema con su línea y lleva el cursor al primero.

Un archivo guardado se aplica de inmediato, sin reiniciar: cambian los menús de asistentes y plantillas, los atajos y los tooltips de la barra de título, el autocompletado y los colores de sintaxis de todas las pestañas abiertas. Una ventana de resultados que ya está abierta toma los atajos nuevos cuando se vuelve a abrir. Si LUCK no puede volver a leer el archivo guardado, conserva los valores que tenía y te avisa.

**Restaurar este archivo**, arriba en la pestaña, devuelve el archivo de la versión instalada, en el disco y en la pestaña, después de preguntar, y lo aplica de inmediato. Solo cambia ese archivo.

Una pestaña de configuración no es un script: no se puede ejecutar, las acciones de los scripts se desactivan mientras se muestra y no se guarda en la sesión. Cuando la cierras, o cierras LUCK, con cambios sin guardar, LUCK pregunta si guardarlos.

## Configuración de una organización

![El menú del paquete de la organización](images/es/organization-pack.png)

Una organización puede dar a sus usuarios asistentes, plantillas, palabras de autocompletado, nombres para sus orígenes de datos y opciones con un [paquete](ES-Escribir-un-paquete). Importa el archivo que te dé tu organización en **Configuración** > **Paquete de la organización** > **Importar un paquete...**, salvo que un administrador ya lo haya instalado. Elige **Ninguno** en el mismo menú para dejar de usarlo. Cuando el menú dice **Fijado por el administrador**, solo el administrador puede cambiarlo. **Ayuda** > **Acerca de** dice para quién está configurado LUCK, y el menú **Ayuda** también puede tener el contacto y los enlaces de tu organización. Lo que agregas, cambias o borras siempre se conserva, y lo que dejas como estaba sigue las actualizaciones del paquete.

LUCK guarda en `inherited.yaml`, en tu carpeta `Settings`, lo que vino de LUCK y de los paquetes: no lo edites.

## Exportar e importar tus preferencias

**Configuración** > **Exportar preferencias...** guarda en un archivo lo que cambiaste en LUCK: asistentes, plantillas, palabras de autocompletado, atajos y opciones, como el idioma, el perfil de estilo y las fuentes. Sirve para tener una copia o para llevarlas a otro equipo, con Windows o con Linux. No tiene contraseñas, orígenes de datos, pestañas, historial ni carpetas del equipo; tus asistentes y plantillas van como los escribiste, así que revísalos antes de compartir el archivo.

**Configuración** > **Importar preferencias...** muestra lo que tiene un archivo y ofrece dos formas de usarlo:

- **Completar** agrega lo que no tienes y conserva todo lo que cambiaste.
- **Reemplazar** pone las del archivo en lugar de las tuyas.

LUCK guarda antes una copia en la carpeta `before-import` de tu carpeta `Settings`, y se reinicia. Un archivo dañado, o de una versión más nueva de LUCK, no cambia nada, y lo que fijó el administrador se mantiene. Un atajo que ya tiene otra acción no se importa, y LUCK te lo dice.

## Restaurar la configuración por defecto

**Configuración** > **Restaurar la configuración por defecto** devuelve la configuración de la versión instalada: se reemplaza cada archivo de tu carpeta `Settings` que LUCK instala, así que tu idioma, perfil de estilo, fuentes, atajos, asistentes, plantillas, autocompletado, origen de datos seleccionado y demás opciones vuelven a sus valores por defecto. LUCK pregunta antes y luego se reinicia. No se mezcla nada ni se guarda una copia. Se conservan tu sesión (pestañas e historial), la política del administrador y tus propios archivos de la carpeta.

---

[← Pestañas, sesiones e historial](ES-Pestanas-sesiones-e-historial) · [Inicio](Home) · [Modo silencioso →](ES-Modo-silencioso)
