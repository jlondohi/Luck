# Pestañas, sesiones e historial

[English](EN-Tabs-sessions-and-history)

## Pestañas

Cada pestaña de script tiene su propio editor, sus parámetros y sus resultados. Abre una con **Archivo** > **Nuevo** (`Ctrl+N`) o **Archivo** > **Abrir** (`Ctrl+O`), y muévete entre pestañas con `Ctrl+PgUp` y `Ctrl+PgDown`. El tooltip de una pestaña muestra su nombre, la ruta de su archivo, si está guardada y si sus resultados son parciales o completos. Cerrar una pestaña libera la memoria de su texto y de sus resultados; al cerrar la última pestaña de script, LUCK abre una nueva vacía.

## Sesiones

LUCK guarda tu sesión mientras trabajas: cuando ejecutas una consulta, cuando cambias o cierras una pestaña y cuando cierras LUCK. La próxima vez que inicia, abre las mismas pestañas con su texto, sus parámetros y sus resultados.

Las sesiones se guardan en la carpeta `Sessions` de tu carpeta de usuario (ver [Instalación](ES-Instalacion#dónde-guarda-luck-tus-datos)). Se quedan en tu equipo, salvo que elijas una carpeta de respaldo.

### Respaldo de la sesión

LUCK también puede guardar una copia de respaldo de tu sesión en una carpeta que elijas, como una unidad de red o de la nube, para que recuperes tus pestañas si tu equipo falla.

- **Archivo** > **Respaldo de la sesión** > **Elegir carpeta de respaldo...** selecciona la carpeta. LUCK rechaza una carpeta en la que no puede escribir, y copia la sesión de inmediato. Si la carpeta ya tiene una copia (para recuperarla en otro equipo, por ejemplo), LUCK pregunta primero si restaurarla o reemplazarla. Desde entonces, actualiza la copia cada vez que guarda la sesión.
- **Archivo** > **Respaldo de la sesión** > **Detener respaldo** detiene las copias. La última copia se queda en su carpeta.
- **Archivo** > **Respaldo de la sesión** > **Restaurar sesión desde el respaldo...** muestra la hora de la copia y, si confirmas, reinicia LUCK con ella. La sesión que reemplaza se conserva como `session_previous.json` en la carpeta `Sessions`.

La copia es el archivo `luck_session_backup.json`, con el texto, los parámetros y el estado de tus pestañas. Los resultados no se copian: una pestaña restaurada cuyo resultado no está en tu equipo se abre sin él. Si la carpeta no está disponible (una unidad desconectada, por ejemplo), tu sesión se guarda igual en tu equipo, LUCK te avisa una vez en la barra de estado y lo intenta de nuevo en el siguiente guardado. Mantener la carpeta segura es tu responsabilidad: quien pueda leerla puede leer tus consultas.

## La pestaña Ecosistema

La pestaña **Ecosistema** siempre está abierta. Tiene:

- **Bases de datos**: las bases de datos y las tablas del DSN conectado. Haz clic en una base de datos para abrirla, y en una tabla para ver sus columnas en **Estructura de la tabla**. **Buscar tabla** encuentra una tabla por su nombre.
- **Historial**: las últimas 100 sentencias ejecutadas (el ajuste `history-rows`), de la más reciente a la más antigua, con su **Tipo** (**Unitario** o **Bloque**), **Hora**, **Consulta**, **Parámetros**, **DSN**, **Segundos**, **Estado** y **Filas** (las filas del resultado, vacío cuando la sentencia no devuelve ninguna o sus filas no se descargan, como en un bloque). Las filas guardadas por versiones anteriores a la 1.3.0 tienen vacías las últimas cuatro columnas. **Filtrar el historial** muestra solo las filas que contienen su texto en cualquier columna, sin distinguir mayúsculas. Copia una consulta con el menú de sus celdas.

Haz clic derecho en el árbol para **Copiar tabla**, **Actualizar DB** (vuelve a leer las tablas de una base de datos), **Actualizar todo**, **Expandir**, **Expandir todo**, **Contraer** y **Contraer todo**. Con Impala y Hive, el árbol muestra las bases de datos y las lee con `SHOW DATABASES`, `SHOW TABLES` y `DESCRIBE`. Con cualquier otra base de datos muestra los esquemas, leídos del catálogo del controlador ODBC: tablas y vistas, sin las tablas del sistema. Una base de datos sin esquemas, como SQLite, muestra sus tablas bajo `main`. Un archivo leído como base de datos (Access, Excel) muestra el nombre del archivo, y las hojas de un libro de Excel aparecen como tablas (`dogs$`). **Copiar tabla** copia el nombre que usa una consulta: `base.tabla`, o para un archivo solo la tabla, entre corchetes cuando tiene espacios o símbolos (`[dogs$]`, `[my owners]`).

## Grabar un log

**SQL** > **Iniciar grabación** (`Ctrl+L`) pide un archivo `.log` y escribe en él cada consulta que se ejecuta, hasta **SQL** > **Detener grabación**. Cada entrada tiene la hora, la consulta con sus parámetros aplicados, su estado, su duración y su error, si lo tiene. El archivo empieza con tu nombre de usuario y el DSN, y las entradas se escriben en el idioma de LUCK.

El [modo silencioso](ES-Modo-silencioso) escribe las mismas entradas con `--log`.
