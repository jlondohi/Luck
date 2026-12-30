# Arquitectura

[Inicio](Home) · [English](EN-Architecture)

LUCK es una aplicación PyQt6 escrita en Python. Esta página es un mapa del código para quien empieza a trabajar en él. La [referencia del código](ES-Entorno-de-desarrollo-y-pruebas#referencia-del-código), generada con Sphinx, tiene una página para cada módulo, agrupadas en las mismas áreas de esta página.

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `src/Luck.py` | Punto de entrada: opciones de línea de comandos, logging, la carpeta de usuario, la pantalla de inicio, la ventana principal y el modo silencioso |
| `src/MyPackages/` | La aplicación: ventanas, widgets y workers |
| `src/MyPackages/utils/` | Funciones que se convierten en métodos de la ventana principal (ver abajo) |
| `src/resources/` | Archivos que no son código: ventanas (`ui`), íconos, fuentes, estilos, idiomas (`i18n`), configuración por defecto, el paquete por defecto (`packs`) y las licencias de terceros |
| `tests/` | La suite de pruebas (ver [Entorno de desarrollo y pruebas](ES-Entorno-de-desarrollo-y-pruebas)) |
| `packaging/` | La compilación con PyInstaller |
| `docs/` | Guía de desarrollo, requisitos ODBC, notas de las versiones, fuentes de Sphinx y esta wiki (`docs/wiki`) |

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
| `schedule_methods.py` | Ejecuciones programadas: elegirlas, iniciarlas a su hora y su log |
| `settings_tab_methods.py` | Los archivos de configuración editados en una pestaña |
| `pack_methods.py`, `preferences_methods.py` | El menú del paquete de una organización, y la exportación e importación de las preferencias |
| `dsn_mark_methods.py` | El color del origen de datos en cada pestaña y en la barra de estado |
| `contrast_methods.py` | El alto contraste: su tema, sus iconos y los colores de los perfiles |
| `keep_awake_methods.py` | Mantener el equipo despierto, y la animación Moon Chase |
| `open_with_methods.py` | Ofrecer LUCK en "Abrir con" para los archivos `.sql` de Windows |

Los demás módulos de la carpeta son auxiliares que no se asignan a la ventana: `file_methods.py` (archivos del usuario), `font_methods.py` (las fuentes incluidas), `icon_methods.py` (los iconos en el aspecto elegido), `polars_methods.py` (DataFrames), `screen_placement.py` y `window_frames.py` (lugar y marcos de las ventanas).

Las funciones reciben la ventana como `self`, así que una prueba puede llamarlas con una ventana falsa (ver `tests/README.md`).

Un widget no necesita recibir la ventana entera. `AppContext` (`src/MyPackages/AppContext.py`) guarda los servicios que usan los widgets: los textos de la interfaz (`i18nNes`), las carpetas (`paths`), los atajos (`cfg_shortcut`), la versión, la configuración (`cfg_app`, `cfg_session`), los perfiles de estilo (`dict_profiles`), los asistentes del usuario (`list_assist`) y las hojas de estilo de los widgets (`dict_styledSheets`). La ventana principal lo construye una vez (`appContext`); un widget que lo recibe se puede construir y probar sin una `MainWindow`. La ventana Acerca de (`AboutWidget`), el coloreado de sintaxis del editor (`MySyntaxHighlighter`) y su buscador (`MySearchWidget`) lo reciben. También la barra de título (`MyTitleBar`), que solo mueve, maximiza y cierra su propia ventana: sus botones emiten señales (`downloadsRequested`, `exportRequested`, `unlinkRequested` y las demás), y cada ventana que la muestra las conecta con sus propias funciones. La barra de parámetros de una pestaña (`MyParamsManager`) funciona igual: emite `openRequested`, `saveRequested` y `paramsChanged` (los parámetros pegados o borrados), y la ventana los guarda en la pestaña de esa barra y los vuelve a dibujar. El árbol de bases de datos (`MyTreeView`) recibe además las dos funciones del trabajador de metadatos que usa (`requestMetadata` y `verifyConn`), y avisa a la ventana mediante señales: el título de una descripción, sus columnas para el autocompletado, los textos de la barra de estado, el árbol que se guarda tras actualizar una base de datos y la petición de volver a descargar todas las bases de datos. La tabla de resultados (`MyResultTable`), su modelo de datos (`PolarsModel`), su pintor de celdas (`CustomDelegate`) y la ventana de una celda (`MyTooltip`) también reciben el contexto. La ventana crea cada tabla de resultados con `createResultTable`, que conecta sus señales: las filas, columnas y celdas seleccionadas para la barra de estado (`selectionCounted`), el menú de una tabla de estado (`statusMenuRequested`) y las acciones Perfilar y Comparar (`profileRequested`, `compareRequested`). El editor de SQL (`MyPlainTextEdit`) también recibe el contexto; `newScriptTab` conecta sus señales: los textos de la barra de estado (`totalLinesText`, `lineBlockText`) y cada cambio de su texto (`textModified`), que marca como no guardada la pestaña dueña, y cada pausa al escribir (`textReady`), tras la cual el texto se compara con una huella del texto guardado (`checkEditorSaved`), de modo que una pestaña cuyo texto vuelve al guardado queda guardada otra vez. La segunda ventana de los resultados desvinculados y los trabajadores en segundo plano todavía reciben la ventana. Un widget nuevo recibe el contexto cuando no necesita la ventana en sí, y los campos del contexto crecen con los widgets que los necesitan.

Las ventanas de LUCK dibujan su propia barra de título (`MyTitleBar`) en lugar del marco del sistema. `WindowFrame` (`src/MyPackages/WindowFrame.py`) da a cada una de las que se redimensionan (la ventana principal, las copias de resultados y la ventana de los resultados desvinculados) sus indicadores, sus bordes y su barra de título. En Windows les da el marco nativo del sistema (`src/MyPackages/NativeFrame.py`): un filtro de eventos nativos de la aplicación le dice a Windows que toda la ventana es su área cliente, de modo que no se dibuja nada del marco, y qué hay bajo el puntero: los bordes y las esquinas, que Windows redimensiona; el área libre de la barra de título, que Windows trata como el título de la ventana (la mueve, la ajusta a los lados de la pantalla, la maximiza con doble clic y abre el menú del sistema); y el botón maximizar, sobre el que Windows 11 muestra sus diseños de ajuste, y que recibe del filtro su resaltado y su clic. Windows dibuja entonces la sombra y las esquinas redondeadas, y maximiza la ventana al área libre de su monitor. En Linux la barra de título mueve la ventana (a través del compositor en Wayland), y `WindowEdges` (`src/MyPackages/WindowEdges.py`) le da sus bordes: un filtro de eventos sobre su ventana nativa muestra el cursor de redimensionar en los bordes y las esquinas y pide al sistema que redimensione la ventana, con un redimensionado hecho por LUCK cuando el sistema lo rechaza.

## Hilos

La interfaz nunca espera a la base de datos ni a la red. Cada tarea lenta se ejecuta en un worker que informa con señales, y solo el hilo de la interfaz toca los widgets.

| Worker | Tipo | Tarea |
|---|---|---|
| `AsyncExecute` | `QThread` | Ejecuta las consultas de una pestaña, una tras otra, e informa el estado de cada una |
| `AsyncConnectionManager` | `QThread` | Abre la conexión a un DSN, uno tras otro (`connectionQueue`); la ventana guarda una conexión por cada DSN en uso en su registro (`core/connectionRegistry.py`), y la conexión compartida `self.conn` es la del DSN de la pestaña visible |
| `AsyncMetadata` | `QObject` en su propio `QThread` | Consultas rápidas de metadatos (las tablas de una base de datos, las columnas de una tabla) con conexiones propias: una conexión inactiva por cada DSN en uso, que se cierra cuando ninguna pestaña usa su DSN (`keepConnections`); la ventana le envía una petición a la vez, sea cual sea su DSN, las del usuario antes que las del autocompletado (`requestMetadata`) |
| `AsyncTree` | `QThread` | Lee las bases de datos y las tablas del árbol de un DSN: con sentencias `SHOW` en Impala y Hive, con el catálogo ODBC en las demás (`core/metadataCatalog.py`); los árboles de los demás DSN de las pestañas esperan en una cola (`treeQueue`) |
| `AsyncEditor` | `QObject` en su propio `QThread` | Empareja los paréntesis del editor |
| `AsyncExport` | `QThread` | Escribe un resultado en un archivo (`ResultExport`) mientras el usuario sigue trabajando |
| `Updater` | `QObject` | Pregunta a GitHub por la versión más reciente |
| `SessionBackupWriter` | Hilo de Python | Escribe la copia de respaldo de la sesión en la carpeta que eligió el usuario |

`AsyncExecute` ejecuta un bloque en la conexión del DSN de su pestaña, que la ventana le da al iniciar el bloque (`startAsyncExecute`). Guarda las tareas de un bloque en una cola protegida por un lock, así que el menú de la tabla de estatus puede agregar consultas mientras el bloque se ejecuta. Cancelar una consulta se hace en un hilo de Python de corta vida, porque la llamada ODBC se bloquea hasta que el servidor responde.

## El núcleo sin Qt

Las reglas de LUCK que no necesitan una ventana están en `src/MyPackages/core`, que nunca importa Qt, así que se prueban solas y se comparten con el modo silencioso:

| Módulos | Qué hacen |
|---|---|
| `sqlText.py`, `queryRunner.py`, `queryRows.py`, `stopRequest.py` | Dividir y limpiar el SQL, ejecutar una sentencia, sus filas como DataFrame, y la petición de detener una ejecución silenciosa |
| `typedParameters.py`, `rowAssertions.py`, `queryReview.py` | Los parámetros con tipo, los comentarios `--#assert` y la revisión antes de ejecutar una consulta |
| `queryPlan.py`, `metadataCatalog.py`, `completionNames.py` | El plan de ejecución, el árbol de bases de datos y los nombres del autocompletado |
| `connectionRegistry.py`, `dsnColors.py` | Una conexión por cada origen de datos, y su color |
| `localSql.py`, `resultProfile.py`, `resultCompare.py`, `numberText.py`, `selectionTotals.py` | SQL sobre los resultados, su perfil, su comparación, el acortamiento de los números y los totales de una selección |
| `scheduledRuns.py`, `scheduledRunLog.py` | Las ejecuciones programadas y su log |
| `settingPacks.py`, `packCheck.py`, `packImport.py` | Los paquetes: sus capas sobre la configuración del usuario, su comprobación y su importación |
| `preferences.py`, `settingsCheck.py`, `profileNames.py`, `contrast.py`, `systemLanguage.py` | El archivo de las preferencias, la comprobación de un archivo de configuración, los nombres de los perfiles de estilo, sus colores en alto contraste y el idioma del sistema |

## Configuración, idiomas y estilos

- `YamlHandler` lee y escribe la configuración YAML de la carpeta de usuario: `config_app.yaml`, `config_session.yaml`, `config_shortcut.yaml`, las plantillas y los asistentes. `AdminPolicy` aplica sobre ella el archivo de políticas de un administrador.
- Los textos de la interfaz vienen de `src/resources/i18n/<idioma>.yaml` y se leen con `self.i18nNes(section, key)`. Los atajos se leen con `self.shc(section, key)`.
- Los estilos combinan un tema (`src/resources/styles/themes`, variables CSS), las hojas de estilo de los widgets (`styles/widgets`), procesadas por `CssHandler`, y los colores de un perfil de estilo (`styles/profiles`).

- La configuración está en capas: LUCK, su paquete por defecto, el paquete de la organización, el del área y el usuario. Los archivos del usuario están completos, e `inherited.yaml` guarda lo que tenían las demás capas, de modo que una versión nueva de un paquete solo cambia lo que el usuario dejó como estaba (`syncSettings` de `core/settingPacks.py`). Ver [Escribir un paquete para una organización](ES-Escribir-un-paquete).

Ver [Agregar un idioma o un perfil de estilo](ES-Agregar-un-idioma-o-un-perfil-de-estilo).

## Sesiones e historial

`SessionHandler` guarda las pestañas, el árbol y el historial en la carpeta `Sessions`: JSON para los datos y Arrow IPC para las tablas polars de los resultados y del historial. Cada archivo se escribe en un archivo temporal y luego reemplaza al anterior, y nada de lo que se lee ejecuta código.

Cuando el usuario elige una carpeta de respaldo (`session-backup-folder` de `config_app.yaml`), cada guardado de la sesión copia también allí su archivo JSON, en un hilo propio para que una carpeta lenta de red o de la nube nunca bloquee la interfaz; los resultados, el árbol y el historial se quedan en la carpeta local. Una restauración desde esa copia se deja en la carpeta `Sessions` y se aplica en el siguiente inicio, conservando la sesión reemplazada como `session_previous.json`.

## Modo silencioso

`SilentRun` (`src/MyPackages/SilentRun.py`) ejecuta un archivo `.sql` sin Qt: no carga PyQt6 en absoluto, así que no necesita pantalla ni las bibliotecas de Qt. Comparte con la ventana la preparación de las consultas (`cleanSql`, que usa `cleanQ`, `splitSqlStatements`, `applyParams`), la ejecución de cada sentencia (`runStatement`, que la ejecuta, trae sus filas y da el texto de un error), la conversión de las filas (`rowsToFrameWithNotes`) y el formato del log (`formatLogEntry`), así que ambos escriben los mismos resultados y las mismas entradas de log. Estas funciones están en `src/MyPackages/core`, que nunca importa Qt. Por la misma razón, el paquete `src/MyPackages` no importa nada al cargarse (cada clase se importa desde su módulo), y `Luck.py` carga la interfaz solo cuando abre la ventana.

---

[← Solución de problemas y privacidad](ES-Solucion-de-problemas-y-privacidad) · [Inicio](Home) · [Entorno de desarrollo y pruebas →](ES-Entorno-de-desarrollo-y-pruebas)
