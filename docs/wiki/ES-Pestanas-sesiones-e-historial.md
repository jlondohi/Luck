# Pestañas, sesiones e historial

[English](EN-Tabs-sessions-and-history)

## Pestañas

Cada pestaña de script tiene su propio editor, sus parámetros y sus resultados. Abre una con **Archivo** > **Nuevo** (`Ctrl+N`) o **Archivo** > **Abrir** (`Ctrl+O`), y muévete entre pestañas con `Ctrl+PgUp` y `Ctrl+PgDown`. El tooltip de una pestaña muestra su nombre, la ruta de su archivo, si está guardada y si sus resultados son parciales o completos.

## Sesiones

LUCK guarda tu sesión mientras trabajas: cuando ejecutas una consulta, cuando cambias o cierras una pestaña y cuando cierras LUCK. La próxima vez que inicia, abre las mismas pestañas con su texto, sus parámetros y sus resultados.

Las sesiones se guardan en la carpeta `Sessions` de tu carpeta de usuario (ver [Instalación](ES-Instalacion#dónde-guarda-luck-tus-datos)). Nunca salen de tu equipo.

## La pestaña Ecosistema

La pestaña **Ecosistema** siempre está abierta. Tiene:

- **Bases de datos**: las bases de datos y las tablas del DSN conectado. Haz clic en una base de datos para abrirla, y en una tabla para ver sus columnas en **Estructura de la tabla**. **Buscar tabla** encuentra una tabla por su nombre.
- **Historial**: las últimas 100 ejecuciones, de la más reciente a la más antigua, con su **Tipo** (**Unitario** o **Bloque**), **Hora**, **Consulta** y **Parámetros**. Copia una consulta con el menú de sus celdas.

Haz clic derecho en el árbol para **Copiar tabla**, **Actualizar DB** (vuelve a leer las tablas de una base de datos), **Actualizar todo**, **Expandir**, **Expandir todo**, **Contraer** y **Contraer todo**. El árbol está hecho para Impala: con otras bases de datos puede quedar vacío.

## Grabar un log

**SQL** > **Iniciar grabación** (`Ctrl+L`) pide un archivo `.log` y escribe en él cada consulta que se ejecuta, hasta **SQL** > **Detener grabación**. Cada entrada tiene la hora, la consulta con sus parámetros aplicados, su estado, su duración y su error, si lo tiene. El archivo empieza con tu nombre de usuario y el DSN, y las entradas se escriben en el idioma de LUCK.

El [modo silencioso](ES-Modo-silencioso) escribe las mismas entradas con `--log`.
