# Primeros pasos

[Inicio](Home) · [English](EN-First-steps)

De un LUCK recién instalado a un resultado guardado, en pocos minutos. Necesitas LUCK ([Instalación](ES-Instalacion)) y un DSN de tu base de datos ([Orígenes de datos ODBC](ES-Origenes-de-datos-ODBC)); si tu organización te dio un archivo con su paquete, mira también [su configuración](ES-Configuracion#configuración-de-una-organización).

## 1. Conéctate

Abre **SQL** > **Seleccionar DSN** y elige tu origen de datos. La barra de estado, abajo, muestra su nombre cuando la conexión está lista. LUCK lo recuerda para la próxima vez.

## 2. Escribe una consulta y ejecútala

LUCK abre con una pestaña vacía: el editor a la izquierda y los resultados a la derecha. Escribe una consulta y pulsa `F9`:

```sql
SELECT name, breed, weight_kg
FROM dogs;
```

![El editor con un script, su parámetro y las filas de una consulta](images/es/main-window.png)

Termina cada consulta con `;` para tener varias en la misma pestaña: `F9` ejecuta la consulta donde está el cursor, y `F10` las ejecuta todas, una tras otra ([Ejecución en bloque](ES-Ejecucion-en-bloque)). Si una consulta fuera a cambiar o quitar una tabla entera, LUCK pregunta antes de ejecutarla.

## 3. Encuentra tus tablas

La pestaña **Ecosistema** tiene las bases de datos y sus tablas. Haz clic en una tabla para ver sus columnas. Cuando LUCK ya las leyó, el editor ofrece los nombres de tablas y columnas mientras escribes.

## 4. Usa un parámetro

Escribe una palabra entre llaves y LUCK agrega un campo para ella debajo del editor, para que puedas ejecutar la consulta de nuevo con otro valor:

```sql
SELECT name, breed, weight_kg
FROM dogs
WHERE weight_kg >= {min_weight};
```

El valor se escribe tal como lo tecleas: pon las comillas de un texto en el script, como en `'{breed}'`. Más en [Parámetros](ES-Parametros).

## 5. Guarda el resultado

- Para llevarte unas celdas, selecciónalas y pulsa `Ctrl+C`.
- Para guardar todas las filas en un archivo CSV y abrirlo, pulsa `F5` sobre la consulta. `Shift+F5` pregunta el lugar y el formato: CSV, Excel, Parquet o NDJSON.

La tabla muestra como máximo 10.000 filas, pero un archivo guardado las tiene todas. Más en [Resultados](ES-Resultados).

## 6. Ordena tu script

Un comentario que empieza con `--#` resalta en el editor, y un número después le da un color. Una línea que empieza con `--#-` abre un bloque, y `Ctrl+Q` y `Ctrl+W` van de un bloque a otro:

```sql
--#- Orders of each dog
--#1 Only the paid ones
SELECT dog_id, SUM(amount) AS total
FROM orders
GROUP BY dog_id;
```

`Ctrl+S` guarda el script. Si cierras LUCK sin guardarlo, conserva tus pestañas y sus resultados para la próxima vez ([Pestañas, sesiones e historial](ES-Pestanas-sesiones-e-historial)).

## Qué sigue

- [Editor y consultas](ES-Editor-y-consultas): autocompletado, varios cursores, plantillas, ejecuciones programadas y planes de ejecución.
- [Resultados](ES-Resultados): filtros, comparación de dos resultados y SQL sobre los resultados.
- [Configuración](ES-Configuracion): idioma, colores, fuentes y atajos.
- [Modo silencioso](ES-Modo-silencioso): ejecutar un script sin la ventana.

---

[← Orígenes de datos ODBC](ES-Origenes-de-datos-ODBC) · [Inicio](Home) · [Editor y consultas →](ES-Editor-y-consultas)
