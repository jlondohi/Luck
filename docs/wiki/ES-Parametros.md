# Parámetros

[English](EN-Parameters)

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

Revisa los valores que vienen de un archivo de parámetros o del portapapeles antes de ejecutar la consulta.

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

## En modo silencioso

El [modo silencioso](ES-Modo-silencioso) recibe los valores como un objeto JSON: `--params "{\"year\": 2026}"` reemplaza `{year}`.
