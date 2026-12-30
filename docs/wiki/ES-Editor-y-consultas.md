# Editor y consultas

[Inicio](Home) · [English](EN-Editor-and-queries)

Cada pestaña de LUCK contiene un script SQL: un editor a la izquierda, con sus parámetros debajo, y sus resultados a la derecha. Las consultas de un script se separan con `;`.

![El editor con un script, su parámetro y las filas de una consulta](images/es/main-window.png)

## Archivos

| Menú | Atajo | Qué hace |
|---|---|---|
| **Archivo** > **Nuevo** | `Ctrl+N` | Abre una pestaña vacía |
| **Archivo** > **Abrir** | `Ctrl+O` | Abre uno o más archivos `.sql`, cada uno en su pestaña |
| **Archivo** > **Abrir en bloque** | `Ctrl+Shift+O` | Une varios archivos `.sql` en un solo script, con una línea de título por archivo |
| **Archivo** > **Recargar** | `Ctrl+R` | Vuelve a leer el archivo de la pestaña. Si la pestaña tiene cambios sin guardar, LUCK pregunta primero |
| **Archivo** > **Guardar** | `Ctrl+S` | Guarda el script |
| **Archivo** > **Guardar como** | `Ctrl+Shift+S` | Guarda el script en otro archivo |

**Abrir en bloque** guarda el script unido como `combined_script.sql` en tu carpeta de Descargas y lo abre.

También puedes soltar archivos sobre la ventana de LUCK: uno se abre en su pestaña, y con varios LUCK pregunta si unirlos en un script. Los archivos nombrados al iniciar LUCK también se abren en su pestaña: `Luck.exe consulta.sql` en Windows, `./Luck consulta.sql` en Linux, o un archivo `.sql` abierto con LUCK desde el explorador de archivos. Cuando LUCK ya está abierto para tu usuario, el nuevo inicio le entrega sus archivos a esa ventana, que pasa al frente, y termina. El ajuste `single-instance` ([configuración](ES-Configuracion#otras-opciones)) lo desactiva, para que cada inicio abra su propia ventana.

## Ejecutar consultas

Primero LUCK debe estar conectado a un DSN (ver [Orígenes de datos ODBC](ES-Origenes-de-datos-ODBC)).

| Menú | Atajo | Qué ejecuta |
|---|---|---|
| **SQL** > **Ejecutar consulta** | `F9` | La consulta donde está el cursor |
| **SQL** > **Ejecutar selección** | | El texto seleccionado |
| **SQL** > **Ejecutar todo** | `F10` | Todas las consultas del script, en orden |
| **SQL** > **Ejecutar consultas anteriores** | | Las consultas antes del cursor |
| **SQL** > **Ejecutar consulta y siguientes** | | La consulta del cursor y las siguientes |

Los comentarios (`--` y `/* */`) se quitan antes de ejecutar una consulta, y un `;` dentro de comillas o comentarios no la divide. Las pistas del optimizador son la excepción: un comentario cuyo texto empieza por `+` (`/* +SHUFFLE */`, `/*+ BROADCAST(t) */`, `-- +NOSHUFFLE`) llega a la base de datos tal como está, para que motores como Impala, Hive o Spark puedan usarlo. **Ejecutar todo** pide confirmación antes. Una consulta sola muestra sus filas en los resultados. Varias consultas se ejecutan como un bloque: ver [Ejecución en bloque](ES-Ejecucion-en-bloque).

La forma en que LUCK encuentra los comentarios, las comillas y el final de cada consulta se diseñó para Impala, Hive y MySQL. En otras bases de datos, algunos scripts se dividen distinto de como los leería la base de datos:

- Dentro de comillas, una barra invertida siempre escapa el carácter siguiente. En SQL Server, Oracle o PostgreSQL, un texto que termina en barra invertida, como `'C:\'`, entonces no se cierra, y el resto del script se vuelve una sola consulta. Escribe ese texto de otra forma, por ejemplo con la función de tu base de datos que devuelve un carácter a partir de su código.
- El cuerpo de una función entre `$$` (PostgreSQL) se divide en cada `;` que contiene.
- Un comentario de bloque dentro de otro termina en el primer `*/`.
- Un comentario que empieza por `#` (MySQL) no se quita, y un `;` dentro de él divide la consulta.
- `GO` (SQL Server) no separa consultas: termina cada consulta con `;`.

Mientras una consulta se ejecuta:

- **SQL** > **Detener ejecución** pide a la base de datos que la cancele.
- **SQL** > **Abandonar consulta** deja de esperarla y abre una conexión nueva, para que sigas trabajando mientras la consulta anterior termina en el servidor.

Si cierras LUCK mientras una consulta se ejecuta, pregunta si quieres **Seguir trabajando**, **Cancelar la consulta y cerrar** o **Cerrar sin esperar**.

## Revisión antes de ejecutar

![La pregunta por un DELETE sin WHERE y un JOIN sin condición](images/es/review.png)

Antes de ejecutar una consulta, LUCK revisa su texto en busca de errores comunes. Cuando encuentra alguno, los lista y pregunta si ejecutar la consulta de todos modos; la respuesta por defecto es no. La revisión sigue reglas fijas, no usa IA y no envía nada:

| Regla | Qué encuentra |
|---|---|
| `dml-without-where` | Un `UPDATE` o `DELETE` sin `WHERE`, que cambia todas las filas de la tabla |
| `join-without-condition` | Un `JOIN` sin `ON` ni `USING`, que combina cada fila con todas las filas (`CROSS JOIN` y `NATURAL JOIN` no se reportan) |
| `drop-or-truncate` | Un `DROP` o `TRUNCATE`, que elimina una tabla o todas sus filas |
| `select-star` | Un `SELECT *`, que lee todas las columnas; desactivada salvo que la agregues |

Las comillas y los comentarios no se leen, así que `'where'` dentro de un texto no cuenta como `WHERE`. Las reglas y la pregunta se eligen en la [configuración](ES-Configuracion#otras-opciones) (`query-review-rules` y `query-review-confirm`), y un administrador puede fijarlas para todos los usuarios. El [modo silencioso](ES-Modo-silencioso) no revisa su archivo.

## Programar una ejecución

![El diálogo de una ejecución programada](images/es/schedule.png)

**SQL** > **Programar ejecución...** ejecuta más tarde la consulta del cursor, la selección o el script completo, en la fecha y hora que elijas; el diálogo dice cuánto falta, y si la hora ya pasó puedes corregirla. Todo se toma al programarla: las consultas, sus parámetros, sus condiciones `--#assert` y el origen de datos, y la revisión antes de ejecutar hace sus preguntas en ese momento. Los cambios posteriores de la pestaña no cambian la ejecución. LUCK debe estar conectado para programar una ejecución.

A su hora, la ejecución empieza en su pestaña y sus resultados llegan allí como en una ejecución normal. Si en ese momento se está ejecutando otra consulta, espera a que termine. No se ejecuta, y LUCK te dice por qué, cuando no hay conexión o el origen de datos conectado no es aquel en el que se programó. Si su hora pasó mientras el equipo estaba suspendido, LUCK pregunta si ejecutarla ahora.

El diálogo también pide el número de intentos y los minutos entre ellos. Cuando una consulta de la ejecución falla, LUCK espera esos minutos y vuelve a intentar desde la consulta que falló: las consultas que ya se ejecutaron no se repiten. Se detiene en el primer intento sin fallos, o después del último intento. Una ejecución que detienes o abandonas no se vuelve a intentar, y un reintento sin conexión, o con otro origen de datos conectado, cuenta como un intento fallido. Reintentar una sentencia que modifica datos (`INSERT`, `UPDATE`, `DELETE`...) puede repetir su efecto. El máximo de intentos lo fija `schedule-max-attempts` (3 por defecto; ver [Configuración](ES-Configuracion#otras-opciones)).

Cada ejecución programada guarda un log desde el momento en que la programas, para que puedas ver después qué pasó aunque nadie estuviera presente: un archivo llamado "Luck Schedule-" seguido de la fecha y hora en que se programó y el número de la ejecución, en la carpeta de descargas de LUCK. Si en esa carpeta no se puede escribir, el log va a la carpeta temporal del sistema. El log sigue el formato de [un log grabado](ES-Pestanas-sesiones-e-historial#grabar-un-log): empieza con el usuario, el origen de datos (por su nombre, nunca una contraseña), la pestaña, la hora programada y los reintentos, si los hay; sigue cada intento, con la hora en que empezó y la consulta, el estado, el error y el tiempo de cada una; después, cuántas consultas quedaron sin ejecutar (o su texto, si la ejecución nunca empezó); y al final, cómo terminó la ejecución: terminada, fallida, detenida, cancelada (por ti, o porque se cerró su pestaña), no ejecutada, perdida, o LUCK cerrado. Se escribe a medida que avanza la ejecución, así que conserva lo ocurrido aunque LUCK se cierre. Cuando la ejecución termina, la barra de estado dice dónde está su log, y en la lista de ejecuciones programadas cada fila lo muestra al dejar el ratón sobre ella. Si no se puede escribir en ninguna carpeta, la ejecución sigue sin log y la barra de estado lo indica.

**SQL** > **Ejecuciones programadas** lista las ejecuciones de la sesión con su hora, pestaña, consultas, intento y estado; **Cancelar ejecución** cancela la seleccionada. Las ejecuciones viven en LUCK: cerrar su pestaña, o LUCK, pregunta antes y las cancela. Un administrador puede desactivar la función (`schedule-enabled`, ver [Configuración](ES-Configuracion#otras-opciones)).

![La lista de las ejecuciones programadas](images/es/scheduled-runs.png)

## Plan de ejecución

![El plan de ejecución de una consulta en su propia ventana](images/es/execution-plan.png)

**SQL** > **Ver el plan de ejecución** muestra cómo ejecutaría la base de datos el texto seleccionado, o la consulta del cursor, sin ejecutarla: LUCK lo pide con el `EXPLAIN` de la base de datos (`EXPLAIN QUERY PLAN` en SQLite) por su propia conexión, así que también funciona mientras corre otra consulta. El asistente `Explain` hace lo mismo. El plan se abre en una ventana propia, una línea por fila, con letras de un mismo ancho para que su árbol conserve la forma; se puede copiar y filtrar como cualquier resultado.

Los [parámetros](ES-Parametros) de la consulta toman sus valores, como al ejecutarla. Se explica una sola consulta a la vez, y no una que ya empiece por `EXPLAIN`: `EXPLAIN ANALYZE` la ejecutaría. Funciona con Impala y Hive, PostgreSQL, MySQL y MariaDB, y SQLite; el plan de SQL Server y Oracle necesita más de una sentencia, y los drivers de archivos (Access, Excel) no tienen uno.

Con Impala, las primeras líneas advierten de las causas habituales de una consulta lenta: una tabla sin estadísticas (`COMPUTE STATS` las calcula), un escaneo que lee todas las particiones de una tabla particionada, y un join que envía un lado a todos los nodos (`BROADCAST`).

## Edición

| Menú | Atajo |
|---|---|
| **Editar** > **Buscar** | `Ctrl+F` |
| **Editar** > **Reemplazar** | `Ctrl+H` |
| **Editar** > **Comentar/Descomentar** | `Ctrl+}` |
| **Editar** > **Insertar super comentario** | `Ctrl+Shift+}` |
| **Editar** > **Convertir palabras clave a mayúsculas** | |
| **Seleccionar** > **Sel. hasta consulta anterior** | `Ctrl+Shift+Up` |
| **Seleccionar** > **Sel. hasta consulta siguiente** | `Ctrl+Shift+Down` |
| **Seleccionar** > **Sel. sig. ocurrencia** | `Ctrl+D` |
| **Seleccionar** > **Añadir cursor al final de las líneas** | `Ctrl+I` |
| **Seleccionar** > **Añadir cursor al inicio de las líneas** | `Ctrl+Shift+I` |
| **Seleccionar** > **Añadir cursor arriba** | `Ctrl+Alt+Up` |
| **Seleccionar** > **Añadir cursor abajo** | `Ctrl+Alt+Down` |
| **Vista** > **Ajuste de línea** | `Alt+Z` |

Las teclas habituales de edición también funcionan: `Ctrl+Z` deshace, `Ctrl+Y` rehace, `Ctrl+A` selecciona todo, y `Ctrl+C`, `Ctrl+X` y `Ctrl+V` copian, cortan y pegan.

Desde la tercera letra de una palabra, el editor ofrece una lista de palabras que empiezan por ella: `Tab` o `Enter` escribe la elegida, y `Esc` cierra la lista. La lista tiene las palabras de `config_autocomplete_list.yaml`, las bases de datos o esquemas y las tablas del árbol de bases de datos, y las columnas de las tablas que describiste en el árbol. Un momento después de que dejas de escribir, LUCK también lee en segundo plano las columnas de las tablas del árbol que nombra la consulta del cursor: después de `FROM` (también las tablas de su lista, separadas por comas), `JOIN`, `UPDATE`, `INSERT INTO`, `MERGE INTO` y `USING`, con una, dos o tres partes (`catálogo.esquema.tabla`), sin comillas, entre comillas o entre corchetes (`[dbo].[tabla]`). Lee unas pocas a la vez, y las demás cuando esas tienen respuesta, sin que escribas de nuevo, una vez por origen de datos, así que escribir nunca espera a la base de datos. Lo que pides tú, como las columnas de una tabla del árbol o un plan de ejecución, va antes que estas lecturas.

Después de un nombre y un punto, la lista muestra solo lo que ese nombre designa, en cuanto se escribe el punto y sin las tres letras: después del alias de una tabla de la consulta (`p.` en `SELECT p.total FROM ventas.pedidos p`, también cuando el alias está escrito después del cursor) o después del nombre de una de sus tablas, las columnas de esa tabla; después de una base de datos o esquema del árbol (`ventas.`), sus tablas. Las letras que escribes después del punto filtran la lista. Las columnas que LUCK todavía no conoce se leen al momento y aparecen cuando llegan. Un nombre que está en varias bases de datos muestra las columnas de todas; un nombre que LUCK no encuentra mantiene la lista habitual. No se revisan las subconsultas ni las consultas `WITH`.

![Las columnas de una tabla después de su alias y un punto](images/es/autocompletion.png)

El perfil de estilo puede mostrar algunas palabras clave en mayúsculas sin cambiar lo que escribiste. **Editar** > **Convertir palabras clave a mayúsculas** las escribe en mayúsculas en el texto, para que un script guardado o copiado las tenga como las ves: en la selección, o en todo el script si no hay una. Las cadenas, los comentarios y los parámetros no cambian, y `Ctrl+Z` deshace toda la conversión.

## Buscar

**Editar** > **Buscar** (`Ctrl+F`) abre una ventana pequeña sobre el editor, con el texto seleccionado ya escrito. Las flechas, o `Enter` en el primer campo, van al lugar siguiente o al anterior, y vuelven a empezar por el otro extremo. **Editar** > **Reemplazar** (`Ctrl+H`), o la flecha doble de la ventana, muestra el segundo campo: su primer botón reemplaza el lugar seleccionado y va al siguiente, y el segundo los reemplaza todos, lo que `Ctrl+Z` deshace de una vez.

![La ventana de búsqueda con su reemplazo, y los lugares encontrados](images/es/search.png)

La búsqueda no distingue mayúsculas de minúsculas, y también encuentra el texto dentro de una palabra más larga.

## Varios cursores

Con varios cursores escribes lo mismo en varios lugares a la vez. Mantén `Ctrl` y haz clic para agregar un cursor, o para quitar el que está ahí. El menú **Seleccionar** también los agrega: en los extremos de las líneas seleccionadas, arriba, abajo, o en el siguiente lugar con el mismo texto (`Ctrl+D`). `Esc`, o un clic, los termina.

## Comentarios y bloques

| Línea que empieza con | En el editor |
|---|---|
| `--` | Un comentario normal |
| `--#` | Un comentario que resalta |
| `--#1`, `--#2`... | Uno con un color para cada número |
| `--#-` | El título de un bloque: `Ctrl+Q` y `Ctrl+W` van de uno a otro |

**Editar** > **Comentar/Descomentar** (`Ctrl+}`) pone `--` en las líneas seleccionadas o lo quita, y **Editar** > **Insertar super comentario** (`Ctrl+Shift+}`) escribe `--#`. Para la base de datos todos son comentarios, salvo `--#assert`, que [comprueba las filas](ES-Ejecucion-en-bloque#aserciones-de-filas).

## Desplazarse

| Menú | Atajo | Lleva a |
|---|---|---|
| **Ir** > **Ir a línea, columna** | `Ctrl+G` | Una línea, como `12`, o una línea y una columna, como `12,4` para el cuarto carácter de la línea 12 |
| **Ir** > **Consulta anterior** | `Ctrl+Up` | El `;` anterior |
| **Ir** > **Consulta siguiente** | `Ctrl+Down` | El `;` siguiente |
| **Ir** > **Bloque anterior** | `Ctrl+Q` | El título de bloque anterior |
| **Ir** > **Bloque siguiente** | `Ctrl+W` | El título de bloque siguiente |
| **Ir** > **Tab anterior** | `Ctrl+PgUp` | La pestaña de la izquierda |
| **Ir** > **Tab siguiente** | `Ctrl+PgDown` | La pestaña de la derecha |

**Ir al inicio** e **Ir al final**, en el mismo menú, van a los extremos del script, como `Ctrl+Home` y `Ctrl+End`.

Un título de bloque es una línea que empieza con `--#-`. **Abrir en bloque** escribe uno antes de cada archivo.

## Asistentes

El botón derecho del ratón sobre el editor abre el menú de los asistentes, el mismo de **SQL** > **Asistente** (`F8`). Tiene las acciones que ejecutan consultas y, debajo, una para cada asistente. Un asistente actúa sobre la palabra donde está el cursor: ponlo en el nombre de una tabla, como `sales.orders`, y elige uno.

| Asistente | Qué hace |
|---|---|
| Count, Select limit, Select all | Ejecuta un `SELECT` sobre la tabla: cuántas filas, las primeras 50, o todas |
| Copy columns | Copia los nombres de las columnas, separados por comas |
| Describe | Muestra las columnas y sus tipos |
| Explain | Muestra el [plan de ejecución](#plan-de-ejecución) de la consulta del cursor |
| Count by ingestion | Cuenta las filas por las columnas de fecha de la tabla |
| Count by {input} | Cuenta las filas por una columna, cuyo nombre pregunta |
| Compute stats, Compute incremental stats, Describe extended, Describe formatted, Show create table, Show partitions, Show table stats, Show databases, Show tables of database | Ejecuta esa sentencia de Impala y Hive |

Los de la última fila, y algunos de tu organización, solo funcionan en las bases de datos que tienen esas sentencias. El árbol de la pestaña **Ecosistema** tiene los asistentes que solo leen en el menú de cada tabla, y muestra ahí su respuesta.

Los asistentes están en el archivo **Asistentes** de **Configuración** > **Editar configuración**: `{table}` es la palabra del cursor, y LUCK pregunta el valor de cualquier otro [parámetro](ES-Parametros), como `{input}`, salvo que la pestaña ya lo tenga. Cámbialos, quítalos o agrega los tuyos.

## Plantillas

**SQL** > **Plantillas** (`F7`) inserta un fragmento de SQL ya escrito en el cursor. Las palabras entre llaves de una plantilla, como `{TABLE_NAME}`, son [parámetros](ES-Parametros).

LUCK viene con plantillas y asistentes (**SQL** > **Asistente**). Los de un lago de datos cuyas tablas tienen las columnas `ingestion_year`, `ingestion_month` e `ingestion_day`, con sus palabras de autocompletado, están en su paquete por defecto. Si no los necesitas, desmarca **Configuración** > **Asistentes y plantillas por defecto**: se quitan cuando LUCK se reinicia, y los que agregaste o cambiaste se conservan. También puedes borrar solo algunos en **Configuración** > **Editar configuración**.

---

[← Primeros pasos](ES-Primeros-pasos) · [Inicio](Home) · [Parámetros →](ES-Parametros)
