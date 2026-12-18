# Editor y consultas

[English](EN-Editor-and-queries)

Cada pestaña de LUCK contiene un script SQL: un editor arriba y sus resultados abajo. Las consultas de un script se separan con `;`.

![El editor con un script, su parámetro y las filas de una consulta](images/es/main-window.png)

## Archivos

| Menú | Atajo | Qué hace |
|---|---|---|
| **Archivo** > **Nuevo** | `Ctrl+N` | Abre una pestaña vacía |
| **Archivo** > **Abrir** | `Ctrl+O` | Abre uno o más archivos `.sql`, cada uno en su pestaña |
| **Archivo** > **Abrir en bloque** | `Ctrl+Shift+O` | Une varios archivos `.sql` en un solo script, con una línea de título por archivo |
| **Archivo** > **Recargar** | `Ctrl+R` | Vuelve a leer el archivo de la pestaña |
| **Archivo** > **Guardar** | `Ctrl+S` | Guarda el script |
| **Archivo** > **Guardar como** | `Ctrl+Shift+S` | Guarda el script en otro archivo |

**Abrir en bloque** guarda el script unido como `combined_script.sql` en tu carpeta de Descargas y lo abre.

Los archivos nombrados al iniciar LUCK también se abren en su pestaña: `Luck.exe consulta.sql` en Windows, `./Luck consulta.sql` en Linux, o un archivo `.sql` abierto con LUCK desde el explorador de archivos. Cuando LUCK ya está abierto para tu usuario, el nuevo inicio le entrega sus archivos a esa ventana, que pasa al frente, y termina. El ajuste `single-instance` ([configuración](ES-Configuracion#otras-opciones)) lo desactiva, para que cada inicio abra su propia ventana.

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

Antes de ejecutar una consulta, LUCK revisa su texto en busca de errores comunes. Cuando encuentra alguno, los lista y pregunta si ejecutar la consulta de todos modos; la respuesta por defecto es no. La revisión sigue reglas fijas, no usa IA y no envía nada:

| Regla | Qué encuentra |
|---|---|
| `dml-without-where` | Un `UPDATE` o `DELETE` sin `WHERE`, que cambia todas las filas de la tabla |
| `join-without-condition` | Un `JOIN` sin `ON` ni `USING`, que combina cada fila con todas las filas (`CROSS JOIN` y `NATURAL JOIN` no se reportan) |
| `drop-or-truncate` | Un `DROP` o `TRUNCATE`, que elimina una tabla o todas sus filas |
| `select-star` | Un `SELECT *`, que lee todas las columnas; desactivada salvo que la agregues |

Las comillas y los comentarios no se leen, así que `'where'` dentro de un texto no cuenta como `WHERE`. Las reglas y la pregunta se eligen en la [configuración](ES-Configuracion#otras-opciones) (`query-review-rules` y `query-review-confirm`), y un administrador puede fijarlas para todos los usuarios. El [modo silencioso](ES-Modo-silencioso) no revisa su archivo.

## Plan de ejecución

**SQL** > **Ver el plan de ejecución** muestra cómo ejecutaría la base de datos el texto seleccionado, o la consulta del cursor, sin ejecutarla: LUCK lo pide con el `EXPLAIN` de la base de datos (`EXPLAIN QUERY PLAN` en SQLite) por su propia conexión, así que también funciona mientras corre otra consulta. El asistente `Explain` hace lo mismo. El plan se abre en una ventana propia, una línea por fila, con letras de un mismo ancho para que su árbol conserve la forma; se puede copiar, filtrar y guardar como cualquier resultado.

Se explica una sola consulta a la vez, y no una que ya empiece por `EXPLAIN`: `EXPLAIN ANALYZE` la ejecutaría. Funciona con Impala y Hive, PostgreSQL, MySQL y MariaDB, y SQLite; el plan de SQL Server y Oracle necesita más de una sentencia, y los drivers de archivos (Access, Excel) no tienen uno.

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

Con varios cursores, lo que escribes se escribe en cada cursor. Las teclas habituales de edición también funcionan: `Ctrl+Z` deshace, `Ctrl+Y` rehace, `Ctrl+A` selecciona todo, y `Ctrl+C`, `Ctrl+X` y `Ctrl+V` copian, cortan y pegan.

Desde la tercera letra de una palabra, el editor ofrece una lista de palabras que empiezan por ella: `Tab` o `Enter` escribe la elegida, y `Esc` cierra la lista. La lista tiene las palabras de `config_autocomplete_list.yaml`, las bases de datos o esquemas y las tablas del árbol de bases de datos, y las columnas de las tablas que describiste en el árbol. Un momento después de que dejas de escribir, LUCK también lee en segundo plano las columnas de las tablas del árbol que la consulta del cursor lee después de `FROM` o `JOIN`, unas pocas a la vez y una vez por origen de datos, así que escribir nunca espera a la base de datos.

El perfil de estilo puede mostrar algunas palabras clave en mayúsculas sin cambiar lo que escribiste. **Editar** > **Convertir palabras clave a mayúsculas** las escribe en mayúsculas en el texto, para que un script guardado o copiado las tenga como las ves: en la selección, o en todo el script si no hay una. Las cadenas, los comentarios y los parámetros no cambian, y `Ctrl+Z` deshace toda la conversión.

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

Un título de bloque es una línea que empieza con `--#-`. **Abrir en bloque** escribe uno antes de cada archivo.

## Plantillas

**SQL** > **Plantillas** (`F7`) inserta un fragmento de SQL ya escrito en el cursor. Las palabras entre llaves de una plantilla, como `{TABLE_NAME}`, son [parámetros](ES-Parametros).

Una instalación nueva tiene plantillas y asistentes generales (**SQL** > **Asistente**). **SQL** > **Agregar asistentes y plantillas** > **Impala — zonas de ingesta** agrega los de un lago de datos organizado en zonas de ingesta: tablas copiadas entre las zonas `{STARTING_ZONE}` y `{END_ZONE}`, y las columnas `ingestion_year`, `ingestion_month` e `ingestion_day`. Solo se agregan los elementos que no tienes, así que los tuyos se conservan, y LUCK los muestra después de reiniciar.
