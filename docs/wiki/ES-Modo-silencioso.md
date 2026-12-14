# Modo silencioso

[English](EN-Silent-mode)

El modo silencioso ejecuta un archivo `.sql` sin abrir la ventana: por ejemplo desde un script, el Programador de tareas de Windows o `cron`. Ejecuta las sentencias del archivo en orden, como **Ejecutar todo**, y se detiene en la primera que falla.

## Ejecutar un archivo

Windows:

```
Luck.exe --silent --path C:\scripts\load.sql --dsn MY_DSN --output C:\exports --log C:\exports\load.log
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
| `-l`, `--log` | Un archivo al que se agrega la entrada de log de cada consulta |
| `--summary` | Un archivo JSON con el resultado de cada consulta, para otros programas |
| `-d`, `--debug` | Escribe más detalles en el log de depuración |

## Parámetros

`--params` recibe un objeto JSON cuyas claves son los nombres de los parámetros:

```
Luck.exe --silent --path report.sql --dsn MY_DSN --params "{\"year\": 2026, \"region\": \"North\"}"
```

`--params-file` toma los valores de un archivo de parámetros guardado por LUCK (**Archivo** > **Guardar parámetros**). Con ambas opciones, los valores de `--params` reemplazan los del archivo.

Como en la ventana, cada parámetro del archivo necesita un valor: si alguno falta o está vacío, LUCK no ejecuta nada, nombra los parámetros sin valor y termina con el código 2.

## Resultados y log

Con `--output`, cada consulta que devuelve filas se guarda como `<nombre del archivo>-<número>.csv`, como `report-01.csv` y `report-02.csv`. La carpeta se crea si no existe. El separador es `;` donde el separador decimal del sistema es la coma, y `,` en otro caso. Con `--format parquet` o `--format ndjson`, los archivos son en cambio `report-01.parquet` (con los tipos de las columnas) o `report-01.ndjson` (un objeto JSON por línea). Sin `--output`, las filas no se guardan.

Con `--log`, la entrada de cada consulta se agrega al archivo, con el mismo formato e idioma que [un log grabado desde la ventana](ES-Pestanas-sesiones-e-historial#grabar-un-log).

## Resumen para otros programas

Con `--summary`, LUCK escribe un archivo JSON al final de la ejecución, también cuando falla o se detiene:

```json
{
  "schemaVersion": 1,
  "file": "C:\\scripts\\report.sql",
  "dsn": "MY_DSN",
  "started": "2026-12-14T06:00:00",
  "finished": "2026-12-14T06:00:04",
  "exitCode": 1,
  "statements": [
    {"number": 1, "line": 3, "status": "executed", "seconds": 2.41, "rows": 120, "error": null, "output": "C:\\exports\\report-01.csv"},
    {"number": 2, "line": 9, "status": "failed", "seconds": 0.05, "rows": null, "error": "Table not found: sales_old", "output": null},
    {"number": 3, "line": 12, "status": "not-run", "seconds": null, "rows": null, "error": null, "output": null}
  ]
}
```

`exitCode` es el [código de salida](#códigos-de-salida). Cada consulta tiene su número (`number`), la línea del archivo donde empieza (`line`), su estado (`status`: `executed`, `failed`, `assertion-failed`, `stopped` o `not-run`), sus segundos (`seconds`), sus filas (`rows`: las filas guardadas o contadas por una aserción; `null` cuando no se leyeron), su error (`error`) y el archivo guardado (`output`). `schemaVersion` cambia cuando un campo cambia de significado o se elimina; se pueden agregar campos nuevos sin cambiarlo.

## Orígenes de datos

Dos opciones revisan los orígenes de datos ODBC sin abrir la ventana:

| Opción | Qué hace |
|---|---|
| `--list-dsn` | Lista los orígenes de datos del sistema, cada uno con su controlador |
| `--check-dsn` | Se conecta a un origen de datos y se desconecta: `Luck --check-dsn MY_DSN` termina con el código 0 cuando se conectó y 3 cuando no |

Se usan solas, sin `--silent`.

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
| 130 | Se detuvo con `Ctrl+C` |

La compilación de Windows no muestra mensajes en la consola. Lee su código de salida con `start /wait Luck.exe --silent ...` seguido de `echo %ERRORLEVEL%` en `cmd`, o con `(Start-Process Luck.exe -ArgumentList ... -Wait -PassThru).ExitCode` en PowerShell, y lee los detalles en el archivo de `--log` o en el log de depuración.
