# Orígenes de datos ODBC

[English](EN-ODBC-data-sources)

LUCK se conecta solo mediante orígenes de datos ODBC (DSN) que ya existen en el equipo. No instala controladores ni crea, modifica o guarda DSN ni sus credenciales: el servidor, el puerto, la base de datos y la autenticación vienen del DSN.

LUCK está hecho para Impala/Hive (resaltado de sintaxis y plantillas). El árbol de bases de datos también lee otras bases de datos, a través del catálogo de su controlador ODBC. El controlador recomendado es el Cloudera ODBC Driver for Impala, de 64 bits, versión 2.6 o posterior. Otros controladores ODBC pueden conectarse, pero las funciones de bases de datos suponen Impala.

Los pasos completos están en [ODBC requirements](https://github.com/jlondohi/Luck/blob/main/docs/ODBC_REQUIREMENTS.md) (en inglés).

## Windows

1. Instala el Cloudera ODBC Driver for Impala de 64 bits.
2. Abre "Orígenes de datos ODBC (64 bits)". LUCK no ve un DSN creado con la herramienta de 32 bits.
3. Agrega un DSN de usuario (solo para ti) o de sistema (para todos los usuarios del equipo) con ese controlador, completa el host, el puerto y la autenticación de tu servidor, pruébalo y guárdalo.

## Linux

1. Instala unixODBC: `sudo apt install unixodbc` en Debian y Ubuntu, `sudo dnf install unixODBC` en Fedora y RHEL.
2. Instala el Cloudera ODBC Driver for Impala para Linux y regístralo en `/etc/odbcinst.ini`.
3. Agrega el DSN a `~/.odbc.ini` (solo para ti) o a `/etc/odbc.ini` (para todos los usuarios). Si guarda un nombre de usuario o una contraseña, protege el archivo con `chmod 600 ~/.odbc.ini`.

`odbcinst -q -s` lista los DSN que LUCK puede ver.

## Conectarse desde LUCK

1. Elige el DSN en **SQL** > **Seleccionar DSN**. LUCK se conecta a él, y la barra de estado muestra la conexión.
2. Si la conexión se cae, usa **SQL** > **Conectar/Reconectar DSN**.

LUCK no tiene un DSN predeterminado: en el primer inicio, elige uno. Recuerda el último DSN que elegiste y se conecta a él la próxima vez que inicia.
