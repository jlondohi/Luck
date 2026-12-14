# Configuración

[English](EN-Settings)

## Idioma

**Vista** > **Lenguaje** ofrece inglés (`en-US`) y español (`es-CO`). LUCK se reinicia para aplicarlo, y tus pestañas se restauran.

## Apariencia

| Menú | Atajo | Qué cambia |
|---|---|---|
| **Vista** > **Perfil de estilo** | | Los colores de LUCK: Clásico, Clásico duende verde, Gris duende verde, Gris oscuro o Monokai. Un perfil propio se muestra con el nombre de su archivo |
| **Vista** > **Fuente** > **Editor** | | La fuente del editor |
| **Vista** > **Fuente** > **Resultados** | | La fuente de los resultados |
| **Vista** > **Subir tamaño font editor** | `Ctrl++` | |
| **Vista** > **Bajar tamaño font editor** | `Ctrl+-` | |
| **Vista** > **Subir tamaño font resultados** | `Ctrl+Shift++` | |
| **Vista** > **Bajar tamaño font resultados** | `Ctrl+Shift+-` | |
| **Vista** > **Ajuste de línea** | `Alt+Z` | Ajusta las líneas largas del editor |
| **Vista** > **Definir espacios por tab** | | El ancho de una tabulación en el editor (4 por defecto) |
| **Vista** > **Definir limitador de resultados** | | Las filas que se muestran en los resultados (10.000 por defecto) |

La barra de estado de abajo muestra la conexión, el estado de la última ejecución, la posición del cursor y el tamaño de los resultados. Haz clic en sus elementos para reconectar, detener una ejecución, grabar un log, ir a una línea, o cambiar los espacios por tab o el limitador de resultados.

## Atajos

Los atajos están en `Settings/config_shortcut.yaml`, en tu carpeta de usuario (ver [Instalación](ES-Instalacion#dónde-guarda-luck-tus-datos)). Para cambiar uno, cierra LUCK, edita el archivo e inicia LUCK de nuevo. Cada línea une una acción con sus teclas, escritas en inglés y sin espacios, como `run-query: F9` o `save-as: Ctrl+Shift+S`. Deja un valor vacío para no tener atajo.

Los menús se abren con `Alt` y una letra de su nombre. No le asignes a una acción una tecla que el editor ya usa, como `Ctrl+C`, `Ctrl+Z` o `Tab`: el archivo las lista al comienzo.

## Otras opciones

`Settings/config_app.yaml` tiene algunas opciones más:

| Opción | Por defecto | Qué hace |
|---|---|---|
| `update-check-days` | 0 | Busca una versión nueva al iniciar, como máximo una vez cada tantos días (hasta 365); 0 lo desactiva |
| `log-max-mb` | 5 | Tamaño al que el log de depuración empieza un archivo nuevo (de 1 a 100 MB) |
| `log-backup-count` | 3 | Archivos anteriores del log de depuración que se conservan (de 1 a 20) |
| `login-timeout` | 0 | Segundos que un intento de conexión espera al origen de datos antes de fallar (hasta 3600); 0 deja la espera al controlador ODBC |
| `history-rows` | 100 | Filas que guarda el historial de consultas de la pestaña **Ecosistema** (de 1 a 10000) |
| `query-review-rules` | `[dml-without-where, join-without-condition, drop-or-truncate]` | Reglas de la [revisión antes de ejecutar una consulta](ES-Editor-y-consultas#revisión-antes-de-ejecutar); agrega `select-star` para revisar `SELECT *`, o escribe `[]` para ninguna |
| `query-review-confirm` | `true` | Pregunta antes de ejecutar una consulta con un hallazgo de la revisión; `false` solo escribe los hallazgos en el log de depuración |
| `single-instance` | `true` | Un segundo inicio de LUCK [abre sus archivos en la ventana abierta](ES-Editor-y-consultas#archivos) y termina; `false` abre una ventana por cada inicio |

Un administrador puede fijar estas opciones para todos los usuarios de un equipo en `%ProgramData%\Luck\policy.yaml` en Windows o `/etc/luck/policy.yaml` en Linux: los valores bajo `locked` siempre se aplican, y los valores bajo `defaults` se aplican cuando el usuario no ha puesto uno.

`session-backup-folder` (vacía por defecto) es la carpeta del [respaldo de la sesión](ES-Pestanas-sesiones-e-historial#respaldo-de-la-sesión). Se elige con **Archivo** > **Respaldo de la sesión** > **Elegir carpeta de respaldo...**, que comprueba que LUCK pueda escribir en ella.

Si un archivo de configuración no se puede leer, LUCK restaura sus valores por defecto al iniciar, guarda una copia del archivo dañado y te avisa.
