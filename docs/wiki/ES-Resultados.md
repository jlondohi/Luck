# Resultados

[English](EN-Results)

Las filas de una consulta aparecen en la tabla de resultados de su pestaña, debajo del editor.

## Cuántas filas se muestran

Para que LUCK sea rápido, la tabla de resultados muestra como máximo 10.000 filas. El tooltip de la pestaña dice si la tabla tiene un **Resul. parcial** o el **Resul. completo**. Cambia el límite en **Vista** > **Definir limitador de resultados**; se aplica desde la siguiente consulta. Para obtener todas las filas, guarda el resultado en un archivo (ver [Guardar resultados](#guardar-resultados)).

## Copiar

Selecciona celdas y pulsa `Ctrl+C` para copiarlas como texto separado por tabulaciones, listo para pegar en una hoja de cálculo. Cuando hay filas o columnas completas seleccionadas, también se copian los nombres de las columnas.

Haz clic derecho en una celda:

| Opción | Qué copia |
|---|---|
| **Copiar valor** | Las celdas seleccionadas |
| **Copiar valor con encabezado** | Las celdas seleccionadas y los nombres de sus columnas |
| **Copiar como filtro** | Una condición SQL para los valores seleccionados, como `region = 'North'` o `year IN (2025, 2026)`, lista para un `WHERE` |
| **Copiar tabla completa** | Todas las filas, con los nombres de las columnas |

Haz clic derecho en un número de fila para **Copiar fila** y **Copiar fila con encabezado**.

**Perfilar los resultados**, al final del mismo menú, abre una ventana con una fila por cada columna de los resultados tal como se muestran (con sus filtros): su **Tipo**, **Filas**, **Nulos** y **% nulos**, los valores **Distintos**, el **Mínimo** y el **Máximo**, los cinco **Valores más frecuentes** con sus conteos, y un **Histograma** de los números en ocho rangos de igual ancho. Cuando el resultado es parcial (más filas que el límite de descarga), el perfil describe solo las filas descargadas, y su título dice cuántas.

**Comparar con otro resultado**, en el mismo menú, compara los resultados con los de otra pestaña o de una ventana de copia, por ejemplo una copia hecha antes de cambiar una consulta. Elige el otro resultado y luego escribe las columnas clave que identifican una fila, separadas por comas (se propone la primera columna común). Una ventana lista las diferencias: las filas marcadas **eliminada** (solo en el otro resultado), las marcadas **agregada** (solo en este) y, por cada fila **cambiada**, una línea por cada columna cambiada con su valor en cada resultado. Dos valores vacíos son iguales. Su título resume las filas agregadas, eliminadas, cambiadas y sin cambios, y nombra las columnas que solo están en uno de los resultados, que no se comparan. Se avisa cuando una clave falta en un resultado o se repite en él. Ambos resultados se comparan tal como se muestran (con sus filtros); cuando uno es parcial, solo se comparan sus filas descargadas, y el título lo dice.

## SQL sobre los resultados

**SQL** > **Consultar los resultados** ejecuta el texto seleccionado, o la consulta del cursor, sobre los resultados ya descargados, en tu computador: no se envía nada al origen de datos. Cada resultado de una pestaña o de una ventana de copia es una tabla con el nombre de su título, en minúsculas, con `_` en lugar de espacios y símbolos y sin tildes (`Script1` es `script1`, `Ñandú (copia)` es `nandu_copia`; un título que empieza por un dígito o es una palabra de SQL recibe `t_` delante, y uno repetido un número: `script1_2`). Los nombres aparecen en el título de la ventana, y en el mensaje cuando la consulta no se puede ejecutar.

```sql
SELECT d.name, a.age
FROM script1 d
JOIN copy_of_script1 a ON a.id = d.id
```

Las filas se abren en una ventana independiente, como una copia de resultados. El SQL es el de polars, no el de tu base de datos, así que algunas funciones cambian; se ejecuta una sola consulta que lee (`SELECT` o `WITH`) a la vez, y los parámetros no se reemplazan. `read_csv('C:/datos/archivo.csv')` y `read_parquet(...)` leen archivos locales en la misma consulta. Un resultado parcial se consulta sobre sus filas descargadas, y el título lo dice.

## Ordenar y filtrar

Haz clic derecho en el nombre de una columna:

| Opción | Qué hace |
|---|---|
| **Copiar columna** | Copia el nombre de la columna y sus valores |
| **Ordenar ascendentemente** / **Ordenar descendentemente** | Ordena las filas por la columna |
| **Filtros de número** | Conserva las filas cuyo número es igual o distinto a un valor, mayor o menor que él, está entre dos valores, entre los diez mayores, o por encima o por debajo del promedio |
| **Filtros de texto** | Conserva las filas cuyo texto es igual o distinto a un valor, empieza o termina con él, o lo contiene o no |
| **Restaurar tabla original** | Quita el orden y los filtros |

Ordenar y filtrar solo cambian lo que ves: la consulta no se vuelve a ejecutar. La tabla de estatus de una [ejecución en bloque](ES-Ejecucion-en-bloque) no se puede ordenar ni filtrar.

## Guardar resultados

| Menú | Atajo | Qué hace |
|---|---|---|
| **SQL** > **Consultar y guardar** | `F5` | Ejecuta la consulta del cursor, guarda todas sus filas como archivo CSV en tu carpeta de Descargas y lo abre |
| **SQL** > **Consultar y guardar como** | `Shift+F5` | Ejecuta la consulta del cursor y pregunta dónde guardar todas sus filas: CSV separado por comas, por punto y coma o por pipes, Excel, Parquet o NDJSON |

Estos comandos siempre guardan todas las filas, sin importar el límite de la tabla de resultados. El CSV de **Consultar y guardar** se separa con `;` donde el separador decimal del sistema es la coma, y con `,` en otro caso; como se abre enseguida, normalmente en Excel, un texto que empieza por `=`, `+`, `-`, `@` o una tabulación recibe una `'` delante, para que Excel lo muestre en lugar de ejecutarlo como fórmula (un texto que es un número, como `-5`, no cambia). **Consultar y guardar como** y el [modo silencioso](ES-Modo-silencioso) conservan los textos tal como son. En Excel, los números, las fechas y las horas conservan su tipo, y un texto sigue siendo texto aunque empiece por `=`. Parquet conserva el tipo de cada columna, para herramientas como Polars, pandas, Spark o DuckDB. NDJSON escribe un objeto JSON por fila; las fechas se escriben como texto, y los decimales también, para que no se pierda ningún dígito. Una extensión escrita (`.csv`, `.xlsx`, `.parquet` o `.ndjson`) decide el tipo del archivo; si no, lo decide el tipo elegido en el diálogo. Excel admite cerca de un millón de filas: un resultado mayor se guarda como CSV, junto al nombre que elegiste. Si cancelas el diálogo, el archivo se guarda en tu carpeta de Descargas.

El archivo se escribe en segundo plano: el puntero indica que LUCK está ocupado, pero puedes seguir trabajando, y un mensaje te avisa cuando el archivo está guardado (**Consultar y guardar** lo abre en su lugar). Si cierras LUCK antes, espera a que el archivo esté completo.

El botón **Abrir carpeta de descargas** de la barra de título abre esa carpeta.

## Botones de la barra de título

![Una copia de los resultados en su propia ventana, con su nota](images/es/results-copy.png)

| Botón | Qué hace |
|---|---|
| **Copiar los resultados a una ventana aparte** | Abre una copia de los resultados actuales en su propia ventana, con una nota para recordar qué son. **Mantener esta ventana encima de LUCK** la fija sobre la ventana principal. La copia se conserva mientras ejecutas otras consultas. |
| **Mostrar los resultados en una ventana aparte** | Lleva los resultados de todas las pestañas a una segunda ventana, por ejemplo en otra pantalla. Siempre muestra los resultados de la pestaña actual. **Contraer** o **Expandir** los devuelve. |
| **Expandir** / **Contraer** (`F12`) | Da toda la ventana a los resultados, o devuelve el editor |
| **Iluminar** / **Normalizar** (`F11`) | Muestra los resultados con colores claros por un momento, o vuelve a tu perfil de estilo |
| **Modo básico** / **Modo estilizado** | Muestra las celdas sin formato o con los colores de su tipo |
