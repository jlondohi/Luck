# Parámetros

[Inicio](Home) · [English](EN-Parameters)

Un parámetro es una palabra entre llaves en un script, como `{year}`. Antes de ejecutar una consulta, LUCK reemplaza cada parámetro por su valor. Así un script puede ejecutarse de nuevo con otros valores sin editarlo:

```sql
SELECT *
FROM sales
WHERE year = {year} AND region = '{region}';
```

## Dar valores

Cuando escribes un parámetro, LUCK agrega un campo para él en el panel de parámetros de la pestaña. Escribe ahí su valor: `2026` para `{year}` y `North` para `{region}`, y la consulta se ejecuta como `WHERE year = 2026 AND region = 'North'`. El valor se escribe tal como lo tecleas, así que las comillas van en el script, como en el ejemplo, o en el valor.

![El panel de parámetros debajo del editor, con el valor de {min_weight}](images/es/parameters.png)

Si un parámetro de la consulta no tiene valor, LUCK no ejecuta la consulta y lista los parámetros que faltan.

Cada pestaña recuerda los valores de sus parámetros: si borras un parámetro del script y lo vuelves a escribir, su campo empieza con su último valor.

## Los valores son texto

LUCK escribe cada valor en la consulta tal como está, sin agregar ni escapar comillas:

- Un valor con una comilla rompe el texto que lo contiene: para `'{name}'`, el valor `O'Brien` da `'O'Brien'`. Escribe la comilla dos veces (`O''Brien`).
- Un valor con `;` o `--` no divide la consulta, porque LUCK divide el script antes de escribir los valores, pero llega a la base de datos dentro de la consulta, que puede leerlo como el final de una sentencia o el inicio de un comentario.

Revisa los valores que vienen de un archivo de parámetros o del portapapeles antes de ejecutar la consulta, o usa parámetros con tipo.

## Parámetros con tipo

Un parámetro puede indicar su tipo después de dos puntos: `{region:str}`. LUCK revisa entonces su valor y lo escribe en la forma que el tipo necesita, así que las comillas no se escriben en el script:

```sql
SELECT *
FROM sales
WHERE region = {region:str}
  AND store_id IN ({stores:numlist})
  AND sale_date >= {since:date=today-7};
```

| Tipo | Valor en el campo | Se escribe en la consulta |
|---|---|---|
| `str` | `O'Brien` | `'O''Brien'`: entre comillas, con sus comillas escritas dos veces |
| `num` | `42` o `-3.5` | `42`, `-3.5`; un valor que no es un número es un error |
| `list` | `North, South` (comas o uno por línea) | `'North', 'South'` |
| `numlist` | `1, 2, 3` | `1, 2, 3`; cada elemento debe ser un número |
| `date` | `2026-12-31`, `today`, `today-7` o `today+1` | `'2026-12-31'`; `today` es el día en que se ejecuta la consulta |

Un valor por defecto va después de `=`: `{since:date=today-7}`. Mientras su campo está vacío, el campo muestra el valor por defecto y la consulta lo usa. Un parámetro con tipo sin valor y sin valor por defecto falta, como cualquier otro parámetro.

Si un valor no corresponde a su tipo, LUCK no ejecuta la consulta y nombra el parámetro y su valor.

Escribe las comillas y las barras invertidas de un valor `str` o `list` una sola vez, tal como son: LUCK las escribe como tu base de datos lo necesita. Impala, Hive, Spark y MySQL pueden leer la barra invertida como escape, según la conexión, así que LUCK les pregunta primero con una consulta pequeña (`SELECT length('a\\b')`). Si LUCK no sabe cómo lee la base de datos una barra invertida, no ejecuta una consulta cuyo valor tenga una, porque podría cambiar la consulta.

Solo se leen estos cinco tipos: un texto como `{12:30}` o `{name:other}` es un parámetro normal, y su valor se escribe tal como está. `{region}` y `{region:str}` son dos campos distintos.

## El panel de parámetros

Haz clic derecho en el panel para estas opciones:

| Opción | Qué hace |
|---|---|
| **Copiar parámetros** | Copia los parámetros y sus valores al portapapeles, como un objeto JSON |
| **Pegar parámetros** | Llena los campos desde un objeto JSON del portapapeles, como uno copiado de otra pestaña |
| **Borrar parámetros** | Borra los valores del panel y los valores recordados |
| **Borrar memoria** | Olvida los valores recordados y conserva los actuales |
| **Abrir parámetros** | Carga los valores desde un archivo de parámetros |
| **Guardar parámetros** | Guarda los valores en el archivo de parámetros de la pestaña |
| **Guardar parámetros como** | Guarda los valores en otro archivo de parámetros |

## Archivos de parámetros

Los valores de un script se pueden guardar en un archivo de parámetros (`.sqlp`), junto al script, y cargarse de nuevo más tarde.

| Menú | Qué hace |
|---|---|
| **Archivo** > **Abrir parámetros** | Carga un archivo de parámetros en la pestaña actual |
| **Archivo** > **Abrir parámetros en bloque** | Carga varios archivos de parámetros a la vez |
| **Archivo** > **Guardar parámetros** | Guarda los valores de la pestaña |
| **Archivo** > **Guardar parámetros como** | Guarda los valores de la pestaña en otro archivo |

También puedes soltar un archivo de parámetros sobre el panel; varios se unen.

## En modo silencioso

El [modo silencioso](ES-Modo-silencioso) recibe los valores como un objeto JSON: `--params "{\"year\": 2026}"` reemplaza `{year}`. Un parámetro con tipo toma el valor de su nombre: `{\"region\": \"North\"}` llena `{region:str}`, y sin él toma su valor por defecto. Un valor que no corresponde a su tipo no ejecuta nada y termina con el código 2.

---

[← Editor y consultas](ES-Editor-y-consultas) · [Inicio](Home) · [Resultados →](ES-Resultados)
