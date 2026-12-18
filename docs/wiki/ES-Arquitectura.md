# Arquitectura

[English](EN-Architecture)

LUCK es una aplicación PyQt6 escrita en Python. Esta página es un mapa del código para quien empieza a trabajar en él. La [referencia del código](ES-Entorno-de-desarrollo-y-pruebas#referencia-del-código), generada con Sphinx, tiene una página para cada módulo, agrupadas en las mismas áreas de esta página.

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `src/Luck.py` | Punto de entrada: opciones de línea de comandos, logging, la carpeta de usuario, la pantalla de inicio, la ventana principal y el modo silencioso |
| `src/MyPackages/` | La aplicación: ventanas, widgets y workers |
| `src/MyPackages/utils/` | Funciones que se convierten en métodos de la ventana principal (ver abajo) |
| `src/resources/` | Archivos que no son código: ventanas (`ui`), íconos, fuentes, estilos, idiomas (`i18n`), configuración por defecto y ejemplos |
| `tests/` | La suite de pruebas (ver [Entorno de desarrollo y pruebas](ES-Entorno-de-desarrollo-y-pruebas)) |
| `packaging/` | La compilación con PyInstaller |
| `docs/` | Guía de desarrollo, requisitos ODBC, roadmap, log, auditorías, fuentes de Sphinx y esta wiki (`docs/wiki`) |

## Inicio

`src/Luck.py` lee las opciones, configura el log de depuración y prepara la carpeta de usuario: copia ahí la configuración por defecto de `src/resources/settings` en el primer inicio, le agrega las claves nuevas cuando cambia la versión y restaura un archivo de configuración que no se puede leer. Luego muestra la pantalla de inicio y abre `MainWindow`. Con `--silent` ejecuta un archivo mediante `SilentRun`, sin crear ninguna ventana.

La carpeta de usuario es `%LOCALAPPDATA%\Luck` en Windows y `$XDG_DATA_HOME/Luck` (por defecto `~/.local/share/Luck`) en Linux, con las carpetas `Settings`, `Sessions` y `Logs`. LUCK nunca escribe en su carpeta de instalación. Cada archivo distribuido con LUCK se encuentra mediante `AppPaths`, que funciona igual desde el código fuente y desde la compilación de PyInstaller.

## La ventana principal

`MainWindow` (`src/MyPackages/MainWindow.py`) construye la interfaz a partir de los archivos de Qt Designer de `src/resources/ui` y guarda el estado de la sesión: las pestañas (`tabInfo`), la conexión, la configuración y los workers.

La mayoría de sus métodos se escriben como funciones en `src/MyPackages/utils/*_methods.py` y se asignan a la clase al final de `MainWindow.py` (por ejemplo `MainWindow.runQueries = execute_methods.runQueries`). Cada módulo agrupa un área:

| Módulo | Área |
|---|---|
| `execute_methods.py` | Conexión, ejecución de consultas, ejecución en bloque, historial, exportaciones, grabación del log |
| `plain_text_edit_methods.py` | El editor: parámetros, búsqueda, navegación, fuentes |
| `results_table_methods.py` | Fuente y limitador de las tablas de resultados (la tabla en sí es `MyResultTable`) |
| `tabs_methods.py` | Pestañas y guardado de archivos |
| `window_methods.py` | La ventana, estilos y perfiles, idiomas, archivos, actualizaciones |
| `ecosystem_methods.py` | La pestaña Ecosistema y el árbol de bases de datos |
| `create_menus.py`, `set_shortcuts.py` | Menús y sus atajos |

Las funciones reciben la ventana como `self`, así que una prueba puede llamarlas con una ventana falsa (ver `tests/README.md`).

Un widget no necesita recibir la ventana entera. `AppContext` (`src/MyPackages/AppContext.py`) guarda los servicios que usan los widgets: los textos de la interfaz (`i18nNes`), las carpetas (`paths`), los atajos (`cfg_shortcut`), la versión, la configuración (`cfg_app`, `cfg_session`), los perfiles de estilo (`dict_profiles`), los asistentes del usuario (`list_assist`) y las hojas de estilo de los widgets (`dict_styledSheets`). La ventana principal lo construye una vez (`appContext`); un widget que lo recibe se puede construir y probar sin una `MainWindow`. La ventana Acerca de (`AboutWidget`), el coloreado de sintaxis del editor (`MySyntaxHighlighter`) y su buscador (`MySearchWidget`) lo reciben. También la barra de título (`MyTitleBar`), que solo mueve, maximiza y cierra su propia ventana: sus botones emiten señales (`downloadsRequested`, `exportRequested`, `unlinkRequested` y las demás), y cada ventana que la muestra las conecta con sus propias funciones. La barra de parámetros de una pestaña (`MyParamsManager`) funciona igual: emite `openRequested`, `saveRequested` y `paramsChanged` (los parámetros pegados o borrados), y la ventana los guarda en la pestaña de esa barra y los vuelve a dibujar. El árbol de bases de datos (`MyTreeView`) recibe además las dos funciones del trabajador de metadatos que usa (`requestMetadata` y `verifyConn`), y avisa a la ventana mediante señales: el título de una descripción, sus columnas para el autocompletado, los textos de la barra de estado, el árbol que se guarda tras actualizar una base de datos y la petición de volver a descargar todas las bases de datos. La tabla de resultados (`MyResultTable`), su modelo de datos (`PolarsModel`), su pintor de celdas (`CustomDelegate`) y la ventana de una celda (`MyTooltip`) también reciben el contexto. La ventana crea cada tabla de resultados con `createResultTable`, que conecta sus señales: las filas, columnas y celdas seleccionadas para la barra de estado (`selectionCounted`), el menú de una tabla de estado (`statusMenuRequested`) y las acciones Perfilar y Comparar (`profileRequested`, `compareRequested`). El editor de SQL (`MyPlainTextEdit`) también recibe el contexto; `newScriptTab` conecta sus señales: los textos de la barra de estado (`totalLinesText`, `lineBlockText`) y cada cambio de su texto (`textModified`), que marca como no guardada la pestaña dueña. La segunda ventana de los resultados desvinculados y los trabajadores en segundo plano todavía reciben la ventana. Un widget nuevo recibe el contexto cuando no necesita la ventana en sí, y los campos del contexto crecen con los widgets que los necesitan.

Las ventanas de LUCK no tienen el marco del sistema. `MyTitleBar` les da su barra de título, que mueve la ventana, y `WindowEdges` (`src/MyPackages/WindowEdges.py`) sus bordes: un filtro de eventos sobre la ventana nativa de cada una (la ventana principal, las copias de resultados y la ventana de los resultados desvinculados) muestra el cursor de redimensionar en los bordes y las esquinas y pide al sistema que redimensione la ventana, con un redimensionado hecho por LUCK cuando el sistema lo rechaza.

## Hilos

La interfaz nunca espera a la base de datos ni a la red. Cada tarea lenta se ejecuta en un worker que informa con señales, y solo el hilo de la interfaz toca los widgets.

| Worker | Tipo | Tarea |
|---|---|---|
| `AsyncExecute` | `QThread` | Ejecuta las consultas de una pestaña, una tras otra, e informa el estado de cada una |
| `AsyncConnectionManager` | `QThread` | Abre la conexión al DSN |
| `AsyncMetadata` | `QObject` en su propio `QThread` | Consultas rápidas de metadatos (las tablas de una base de datos, las columnas de una tabla) con su propia conexión |
| `AsyncTree` | `QThread` | Lee las bases de datos y las tablas del árbol: con sentencias `SHOW` en Impala y Hive, con el catálogo ODBC en las demás (`core/metadataCatalog.py`) |
| `AsyncEditor` | `QObject` en su propio `QThread` | Empareja los paréntesis del editor |
| `Updater` | `QObject` | Pregunta a GitHub por la versión más reciente |
| `SessionBackupWriter` | Hilo de Python | Escribe la copia de respaldo de la sesión en la carpeta que eligió el usuario |

`AsyncExecute` guarda las tareas de un bloque en una cola protegida por un lock, así que el menú de la tabla de estatus puede agregar consultas mientras el bloque se ejecuta. Cancelar una consulta se hace en un hilo de Python de corta vida, porque la llamada ODBC se bloquea hasta que el servidor responde.

## Configuración, idiomas y estilos

- `YamlHandler` lee y escribe la configuración YAML de la carpeta de usuario: `config_app.yaml`, `config_session.yaml`, `config_shortcut.yaml`, las plantillas y los asistentes. `AdminPolicy` aplica sobre ella el archivo de políticas de un administrador.
- Los textos de la interfaz vienen de `src/resources/i18n/<idioma>.yaml` y se leen con `self.i18nNes(section, key)`. Los atajos se leen con `self.shc(section, key)`.
- Los estilos combinan un tema (`src/resources/styles/themes`, variables CSS), las hojas de estilo de los widgets (`styles/widgets`), procesadas por `CssHandler`, y los colores de un perfil de estilo (`styles/profiles`).

Ver [Agregar un idioma o un perfil de estilo](ES-Agregar-un-idioma-o-un-perfil-de-estilo).

## Sesiones e historial

`SessionHandler` guarda las pestañas, el árbol y el historial en la carpeta `Sessions`: JSON para los datos y Arrow IPC para las tablas polars de los resultados y del historial. Cada archivo se escribe en un archivo temporal y luego reemplaza al anterior, y nada de lo que se lee ejecuta código.

Cuando el usuario elige una carpeta de respaldo (`session-backup-folder` de `config_app.yaml`), cada guardado de la sesión copia también allí su archivo JSON, en un hilo propio para que una carpeta lenta de red o de la nube nunca bloquee la interfaz; los resultados, el árbol y el historial se quedan en la carpeta local. Una restauración desde esa copia se deja en la carpeta `Sessions` y se aplica en el siguiente inicio, conservando la sesión reemplazada como `session_previous.json`.

## Modo silencioso

`SilentRun` (`src/MyPackages/SilentRun.py`) ejecuta un archivo `.sql` sin Qt: no carga PyQt6 en absoluto, así que no necesita pantalla ni las bibliotecas de Qt. Comparte con la ventana la preparación de las consultas (`cleanSql`, que usa `cleanQ`, `splitSqlStatements`, `applyParams`), la ejecución de cada sentencia (`runStatement`, que la ejecuta, trae sus filas y da el texto de un error), la conversión de las filas (`rowsToFrame`) y el formato del log (`formatLogEntry`), así que ambos escriben los mismos resultados y las mismas entradas de log. Estas funciones están en `src/MyPackages/core`, que nunca importa Qt. Por la misma razón, el paquete `src/MyPackages` no importa nada al cargarse (cada clase se importa desde su módulo), y `Luck.py` carga la interfaz solo cuando abre la ventana.
