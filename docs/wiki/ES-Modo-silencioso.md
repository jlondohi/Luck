# Modo silencioso

[Inicio](Home) · [English](EN-Silent-mode)

El modo silencioso ejecuta un archivo `.sql` sin abrir la ventana: por ejemplo desde un script, el Programador de tareas de Windows o `cron`. Ejecuta las sentencias del archivo en orden, como **Ejecutar todo**, y se detiene en la primera que falla.

## Ejecutar un archivo

Windows:

```
Luck-cli.exe --silent --path C:\scripts\load.sql --dsn MY_DSN --output C:\exports --log C:\exports\load.log
```

Linux:

```
./Luck --silent --path ~/scripts/load.sql --dsn MY_DSN --output ~/exports --log ~/exports/load.log
```

| Opción | Qué hace |
|---|---|
| `-s`, `--silent` | Ejecuta sin la ventana |
| `-p`, `--path` | El archivo `.sql` que se ejecuta (obligatorio) |
| `--dsn` | El origen de datos ODBC en el que se ejecuta (obligatorio) |
| `-j`, `--params` | Los [parámetros](ES-Parametros), como un objeto JSON |
| `--params-file` | Un [archivo de parámetros](ES-Parametros#archivos-de-parámetros) (`.sqlp`) con los valores de los parámetros |
| `-o`, `--output` | Una carpeta donde cada consulta que devuelve filas se guarda como archivo CSV |
| `--format` | El formato de los archivos guardados en `--output`: `csv` (el predeterminado), `parquet` o `ndjson` |
| `--limit` | El máximo de filas de cada consulta que se guardan en `--output`, un número entero desde 1. Sin ella, se guardan todas las filas |
| `-l`, `--log` | Un archivo al que se agrega la entrada de log de cada consulta |
| `--summary` | Un archivo JSON con el resultado de cada consulta, para otros programas |
| `--stop-on-stdin` | Permite que el programa que inició LUCK [detenga la ejecución](#detener-una-ejecución-desde-otro-programa) |
| `--statements` | Ejecuta solo algunas consultas del archivo, por sus números: `2,5`. Ver [Consultas de un archivo](#consultas-de-un-archivo) |
| `--expect-sha256` | No ejecuta nada, con el código 2, cuando el archivo no es el de ese SHA-256 |
| `-d`, `--debug` | Escribe más detalles en el log de depuración |

Si falta `--path` o `--dsn`, o una opción no tiene valor, LUCK no ejecuta nada: escribe lo que falta, las opciones del modo silencioso con lo que hace cada una y un ejemplo, y termina con el código 2. `--check-dsn` sin el nombre de un origen de datos hace lo mismo.

## Parámetros

`--params` recibe un objeto JSON cuyas claves son los nombres de los parámetros:

```
Luck-cli.exe --silent --path report.sql --dsn MY_DSN --params "{\"year\": 2026, \"region\": \"North\"}"
```

`--params-file` toma los valores de un archivo de parámetros guardado por LUCK (**Archivo** > **Guardar parámetros**). Con ambas opciones, los valores de `--params` reemplazan los del archivo.

Como en la ventana, cada parámetro del archivo necesita un valor: si alguno falta o está vacío, LUCK no ejecuta nada, nombra los parámetros sin valor y termina con el código 2.

Cuando ejecutas LUCK en una consola, primero te pide cada valor que falta, con el nombre de su parámetro, y ejecuta el archivo con tus respuestas:

```
Parameters without a value: 2. Type each one and press Enter (Ctrl+C to cancel).
  {region:str} (text): North
  {since:date} (YYYY-MM-DD, today, today-N or today+N): today-7
```

Una respuesta vacía, o que no encaja con el tipo, se vuelve a pedir. LUCK nunca pregunta cuando lo ejecuta otro programa o una tarea programada, cuando su entrada o sus mensajes van a un archivo, ni con `--stop-on-stdin`: termina con el código 2.

## Resultados y log

Con `--output`, cada consulta que devuelve filas se guarda como `<nombre del archivo>-<número>.csv`, como `report-01.csv` y `report-02.csv`. La carpeta se crea si no existe. El separador es `;` donde el separador decimal del sistema es la coma, y `,` en otro caso. Con `--format parquet` o `--format ndjson`, los archivos son en cambio `report-01.parquet` (con los tipos de las columnas) o `report-01.ndjson` (un objeto JSON por línea). Sin `--output`, las filas no se guardan.

Con `--limit 10000`, se guardan como máximo las primeras 10000 filas de cada consulta, así que un resultado muy grande no llena la memoria ni el disco. LUCK avisa cuando un resultado tiene más filas. La consulta es la misma: el límite no la hace más ligera para la base de datos ni decide qué filas van primero (usa `ORDER BY` para eso). Las [aserciones de filas](#aserciones-de-filas) comprueban todas las filas, también las que no se guardan.

Con `--log`, la entrada de cada consulta se agrega al archivo, con el mismo formato e idioma que [un log grabado desde la ventana](ES-Pestanas-sesiones-e-historial#grabar-un-log). Si el archivo no se puede escribir a mitad de una ejecución (un disco lleno, por ejemplo), LUCK lo dice y la ejecución sigue sin el log.

## Resumen para otros programas

Con `--summary`, LUCK escribe un archivo JSON al final de la ejecución, también cuando falla o se detiene con `Ctrl+C`:

```json
{
  "schemaVersion": 1,
  "file": "C:\\scripts\\report.sql",
  "dsn": "MY_DSN",
  "started": "2026-12-14T06:00:00",
  "finished": "2026-12-14T06:00:04",
  "exitCode": 1,
  "statements": [
    {"number": 1, "line": 3, "status": "executed", "seconds": 2.41, "rows": 120, "truncated": false, "separator": ",", "columns": [{"name": "region", "numeric": false}, {"name": "sales", "numeric": true}], "error": null, "output": "C:\\exports\\report-01.csv", "warnings": []},
    {"number": 2, "line": 9, "status": "failed", "seconds": 0.05, "rows": null, "truncated": false, "separator": null, "columns": null, "error": "Table not found: sales_old", "output": null, "warnings": []},
    {"number": 3, "line": 12, "status": "not-run", "seconds": null, "rows": null, "truncated": false, "separator": null, "columns": null, "error": null, "output": null, "warnings": []}
  ]
}
```

`exitCode` es el [código de salida](#códigos-de-salida). Cada consulta tiene su número (`number`), la línea del archivo donde empieza (`line`), su estado (`status`: `executed`, `failed`, `assertion-failed`, `stopped` o `not-run`), sus segundos (`seconds`), sus filas (`rows`: las filas guardadas o contadas por una aserción; `null` cuando no se leyeron), `truncated` (`true` cuando `--limit` dejó filas fuera del archivo guardado), el separador del archivo CSV guardado (`separator`), las columnas del archivo guardado en orden (`columns`: el nombre escrito en el archivo, `name`, y si es numérica, `numeric`), su error (`error`), el archivo guardado (`output`) y sus advertencias (`warnings`): un objeto por cada columna de números guardada como texto exacto, con la columna (`column`) y el motivo (`textNumber`: `too-many-digits`, `not-finite` o `not-convertible`; ver [Números guardados como texto](ES-Resultados#números-guardados-como-texto)). La consola también lo dice, debajo de la línea de la consulta. `schemaVersion` cambia cuando un campo cambia de significado o se elimina; se pueden agregar campos nuevos sin cambiarlo.

Un programa que lee el resumen debe saber que:

- Las rutas del resumen se escriben como se dieron: usa rutas absolutas para obtener rutas absolutas.
- Cuando las propias opciones no son válidas (por ejemplo, el archivo `.sql` no existe), LUCK termina con el código 2 sin escribir el resumen, y un archivo anterior queda como estaba. Usa un archivo nuevo en cada ejecución.
- Cuando la ejecución no empieza por otro motivo (un parámetro sin valor, un origen de datos que no se puede conectar), `statements` está vacío.
- Un proceso terminado a la fuerza no escribe el resumen, y la base de datos puede seguir con la consulta.
- Un error inesperado de LUCK termina con el código 1: `exitCode` es 1 y ninguna consulta tiene el estado `failed`. El código 130 solo significa que la ejecución se detuvo, por el usuario o por el programa que la inició.

Cuando otro programa o un archivo recibe los mensajes de la consola, se escriben en UTF-8, también en Windows. La variable de entorno `PYTHONIOENCODING` puede elegir otra codificación cuando LUCK se ejecuta desde su código fuente; un carácter que la codificación no tiene se escribe escapado, como `\u540d`, y nunca detiene la ejecución.

## Detener una ejecución desde otro programa

Con `--stop-on-stdin`, un programa que inicia LUCK puede detener la ejecución en Windows y Linux: escribe la línea `stop` en la entrada estándar de LUCK. La ejecución termina entonces como con `Ctrl+C`, con el código 130 y su resumen:

- La consulta en curso se cancela en la base de datos y queda como `stopped`, con el mensaje del driver en `error`. La base de datos decide cuánto tarda en terminar; algunas solo responden cuando la consulta acaba. Una consulta que cambia datos pudo cambiarlos antes de detenerse: compruébalo en la base de datos.
- Una consulta que terminó antes de la cancelación queda como `executed`, y no empieza ninguna otra. Si era la última, la ejecución termina como si no se hubiera pedido nada.
- Cualquier otra cosa que se escriba, y el fin de la entrada, no cambian nada. Sin la opción, LUCK no lee la entrada estándar.

## Parámetros de un archivo

Otra opción describe los parámetros de un archivo:

| Opción | Qué hace |
|---|---|
| `--list-params` | Escribe los parámetros de un archivo `.sql` como JSON; solo la pueden acompañar `--params-file`, `--statements` y `--expect-sha256` |

`Luck --list-params report.sql` escribe en la consola los parámetros de un archivo `.sql` como JSON, sin conectarse ni ejecutar nada. Con `--params-file values.sqlp`, dice qué valores usaría una ejecución con ese archivo:

```json
{
  "schemaVersion": 1,
  "file": "report.sql",
  "paramsFile": "values.sqlp",
  "parameters": [
    {"key": "{region:str}", "name": "region", "type": "str", "default": null, "value": "North", "origin": "file", "missing": false, "problem": null},
    {"key": "{since:date=today-7}", "name": "since", "type": "date", "default": "today-7", "value": "today-7", "origin": "default", "missing": false, "problem": null},
    {"key": "{year}", "name": "year", "type": null, "default": null, "value": null, "origin": null, "missing": true, "problem": null}
  ]
}
```

Están en el orden del archivo, una vez cada uno. La clave (`key`) es el parámetro tal como está escrito, y su clave en un archivo de parámetros; `type` es `null` en un [parámetro normal](ES-Parametros). `problem` dice por qué un valor no encaja con su tipo. Un valor que falta o no es válido no es un error de esta opción: termina con el código 0, y con 2 cuando un archivo no se puede leer. Los valores se escriben en la consola, pero no en el log de depuración.

Un archivo de parámetros también puede ser un objeto JSON, como `{"{year}": "2026"}`, que otro programa puede escribir fácilmente.

## Consultas de un archivo

Otra opción dice a un editor, o a cualquier otro programa, qué consultas tiene un archivo y qué preguntaría la ventana antes de ejecutarlas:

| Opción | Qué hace |
|---|---|
| `--list-statements` | Escribe las consultas de un archivo `.sql` como JSON; solo la puede acompañar `--dsn` |

`Luck --list-statements report.sql --dsn SALES` no se conecta a nada ni ejecuta nada: el origen de datos es solo un nombre, para saber qué dice de él el [paquete](ES-Escribir-un-paquete) de la organización.

```json
{
  "schemaVersion": 1,
  "file": "report.sql",
  "sha256": "9f2c...e1",
  "dsn": "SALES",
  "review": {"askFindings": true, "confirmChanges": true, "dataSourceName": "Sales - live"},
  "statements": [
    {"number": 1, "rangeStart": {"line": 1, "column": 1}, "rangeEnd": {"line": 2, "column": 20}, "textStart": {"line": 2, "column": 1}, "findings": [], "changesData": false},
    {"number": 2, "rangeStart": {"line": 2, "column": 21}, "rangeEnd": {"line": 3, "column": 18}, "textStart": {"line": 3, "column": 1}, "findings": [{"rule": "dml-without-where", "risky": true}], "changesData": true}
  ]
}
```

- `number` es el del resumen y el de `--statements`. Las consultas están en el orden del archivo; una con solo comentarios no cuenta.
- Con el cursor entre `rangeStart` y `rangeEnd`, ambos incluidos, `F9` ejecuta esa consulta en la ventana. El rango empieza después del `;` anterior y termina en su propio `;`. Entre dos rangos, o después del último, `F9` no ejecuta nada.
- `textStart` es donde empieza la consulta, después de sus comentarios; su línea es la `line` del resumen.
- Las líneas y las columnas empiezan en 1. Las columnas son unidades UTF-16, como las cuenta la mayoría de los editores: un emoji tiene dos. Un salto de línea de Windows es uno solo, y la marca de orden de bytes del comienzo del archivo no cuenta.
- `findings` son los avisos de la [revisión antes de ejecutar](ES-Editor-y-consultas#revisión-antes-de-ejecutar), con las reglas del usuario, y si cada uno es de riesgo (`risky`). `changesData` es `true` en toda consulta de la que no se sabe que solo lee.
- En `review`, `askFindings` dice si el usuario quiere que le pregunten por los avisos, y `confirmChanges` si la organización quiere una confirmación antes de cambiar los datos de ese origen; `dataSourceName` es su nombre para las personas, o `null`.
- `sha256` es el de los bytes del archivo.

Para ejecutar una de ellas, da su número y el `sha256` de la lista. Si el archivo cambió desde entonces, LUCK no ejecuta nada y termina con el código 2, para que un número nunca ejecute otra consulta:

```
Luck-cli.exe --silent --path report.sql --dsn SALES --statements 2 --expect-sha256 9f2c...e1
```

Solo necesitan un valor los parámetros de las consultas elegidas. Se ejecutan en el orden del archivo, y el resumen solo las tiene a ellas, con su número y su línea en el archivo completo. Un número que el archivo no tiene, o repetido, es el código 2.

Esta revisión es una ayuda para la persona, no un control: el modo silencioso ejecuta lo que se le pide, sin preguntar. Los permisos de la base de datos deciden qué puede hacer cada usuario.

## Orígenes de datos

Dos opciones revisan los orígenes de datos ODBC sin abrir la ventana:

| Opción | Qué hace |
|---|---|
| `--list-dsn` | Lista los orígenes de datos del sistema, uno por línea: el nombre, un tabulador y el controlador |
| `--check-dsn` | Se conecta a un origen de datos y se desconecta: `Luck --check-dsn MY_DSN` termina con el código 0 cuando se conectó y 3 cuando no |

Se usan solas, sin `--silent`.

## Revisar un paquete

`--check-pack` revisa el [paquete de una organización](ES-Escribir-un-paquete) sin abrir la ventana: escribe lo que tiene el paquete, sus problemas y lo que probablemente sea un error, y termina con el código 0 cuando LUCK puede usarlo y 2 cuando no: `Luck-cli --check-pack packs/acme`. Se usa sola.

## Revisar la política de un administrador

`--check-policy` revisa un [archivo de política](ES-Guia-para-administradores) sin abrir la ventana: escribe lo que el usuario no puede cambiar, lo que se propone y los problemas, y termina con el código 0 cuando está bien y 2 cuando no. Sin un archivo, revisa el del equipo. Se usa sola: `Luck-cli --check-policy policy.yaml`.

## Aserciones de filas

Las [aserciones de filas](ES-Ejecucion-en-bloque#aserciones-de-filas) del archivo (`--#assert`) se comprueban como en la ventana: cuando las filas de una consulta no las cumplen, la ejecución se detiene, sus filas no se guardan y LUCK termina con el código 4. Una aserción que no está escrita en una forma conocida no ejecuta nada y termina con el código 2.

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Todas las sentencias se ejecutaron |
| 1 | Una sentencia falló, o sus filas no se pudieron guardar; las siguientes no se ejecutaron |
| 2 | Una opción, el archivo, los parámetros, la carpeta de salida o el archivo de log no son válidos |
| 3 | No se pudo conectar el DSN |
| 4 | Las filas de una sentencia no cumplieron sus [aserciones](#aserciones-de-filas); las siguientes no se ejecutaron |
| 130 | Se detuvo con `Ctrl+C`, o la detuvo el programa que la inició con `--stop-on-stdin` |

En Windows usa `Luck-cli.exe`, junto a `Luck.exe` en la carpeta de LUCK: es el mismo programa con consola, así que muestra el progreso, el resumen y los errores, y `echo %ERRORLEVEL%` en `cmd` o `$LASTEXITCODE` en PowerShell da su código de salida. `Luck.exe` también ejecuta el modo silencioso, pero no tiene consola y no muestra mensajes: lee su código de salida con `start /wait Luck.exe --silent ...` seguido de `echo %ERRORLEVEL%` en `cmd`, o con `(Start-Process Luck.exe -ArgumentList ... -Wait -PassThru).ExitCode` en PowerShell, y los detalles en el archivo de `--log` o en el log de depuración.

---

[← Configuración](ES-Configuracion) · [Inicio](Home) · [Referencia de menús →](ES-Referencia-de-menus)
