# Ejecución en bloque

[Inicio](Home) · [English](EN-Block-execution)

**Ejecutar todo**, **Ejecutar selección**, **Ejecutar consultas anteriores** y **Ejecutar consulta y siguientes** pueden enviar varias consultas a la vez. Se ejecutan una tras otra, como un bloque, y los resultados de la pestaña muestran una tabla de estatus en lugar de filas: una línea por consulta, con su estado, su texto, sus parámetros, su tiempo y su error, si lo tiene.

![La tabla de estatus de un bloque de dos consultas](images/es/block-status.png)

El bloque se detiene en la primera consulta que falla; las siguientes no se ejecutan. Para ver las filas de una consulta, ejecútala sola con **Ejecutar consulta** (`F9`).

## Aserciones de filas

Un comentario `--#assert` comprueba el número de filas de la consulta que le sigue, para que un bloque se detenga cuando los datos no son los esperados:

```sql
--#assert empty
SELECT * FROM load_errors WHERE load_date = '{date}';

--#assert rows >= 1000
SELECT * FROM sales WHERE load_date = '{date}';
```

Las condiciones son `empty` (vacía), `not empty` (no vacía) y `rows` seguido de `=`, `!=`, `<`, `<=`, `>` o `>=` y un número. Una consulta puede tener varias aserciones, una por línea, y todas deben cumplirse. Cuando una no se cumple, la consulta queda como fallida, su error nombra la condición y las filas que tuvo, y el bloque se detiene como tras un error. Una consulta con una aserción debe devolver filas; una que no devuelve ninguna, como un `INSERT`, falla.

Las filas se cuentan sin guardarlas: los resultados siguen mostrando solo las primeras filas (el límite de descarga), y **Consultar y guardar** no guarda las filas de una consulta cuya aserción falla. Una aserción que no está escrita en una de estas formas detiene la ejecución antes de que empiece cualquier consulta. Las mismas aserciones funcionan en el [modo silencioso](ES-Modo-silencioso).

## El menú de la tabla de estatus

Haz clic derecho en una línea de la tabla de estatus:

| Opción | Qué hace |
|---|---|
| **Ir a consulta** | Muestra la pestaña de la consulta y pone el cursor en su inicio, aunque el script se haya editado después |
| **Detener la ejecución** | Pide a la base de datos que cancele la consulta en ejecución |
| **Abandonar la ejecución** | Deja de esperar el bloque y abre una conexión nueva |
| **Re-ejecutar anteriores** | Ejecuta de nuevo las consultas que están sobre esta línea |
| **Re-ejecutar actual** | Ejecuta de nuevo la consulta de esta línea |
| **Ejecutar actual y siguientes** | Ejecuta de nuevo esta consulta y todas las que están debajo |

Las consultas se ejecutan de nuevo con el texto y los parámetros que guarda la tabla de estatus, así que editar el script no las cambia. Sus líneas vuelven a quedar en espera en la misma tabla, y las demás líneas conservan su resultado. Mientras el bloque se ejecuta, las consultas que elijas se agregan al final.

Si la tabla de estatus tiene una sola línea, ejecutarla de nuevo muestra sus filas en lugar de la tabla.

La tabla de estatus solo tiene el menú anterior: no se puede copiar, ordenar ni filtrar como una tabla de filas, salvo **Copiar columna** en el nombre de una columna, y **Copiar fila** y **Copiar fila con encabezado** en el número de una fila.

## Registrar un bloque

**SQL** > **Iniciar grabación** (`Ctrl+L`) escribe cada consulta que ejecutas, con sus parámetros aplicados, su estado, su tiempo y su error, en un archivo de log que eliges, hasta **SQL** > **Detener grabación**. Ver [Pestañas, sesiones e historial](ES-Pestanas-sesiones-e-historial).

---

[← Resultados](ES-Resultados) · [Inicio](Home) · [Pestañas, sesiones e historial →](ES-Pestanas-sesiones-e-historial)
