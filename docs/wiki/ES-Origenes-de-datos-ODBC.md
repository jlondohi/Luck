# Orígenes de datos ODBC

[Inicio](Home) · [English](EN-ODBC-data-sources)

LUCK se conecta solo mediante orígenes de datos ODBC (DSN) que ya existen en el equipo. No instala controladores ni crea, modifica o guarda DSN ni sus credenciales: el servidor, el puerto, la base de datos y la autenticación vienen del DSN.

LUCK está hecho ante todo para Impala y Hive: su resaltado de sintaxis, sus plantillas y las advertencias del plan de ejecución. El controlador recomendado es el Cloudera ODBC Driver for Impala, de 64 bits, versión 2.6 o posterior. También funciona con otras bases de datos que tengan un controlador ODBC: el árbol de bases de datos las lee a través del catálogo del controlador.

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

![El menú de los orígenes de datos; cada pestaña tiene el color del suyo](images/es/data-sources.png)

Cada pestaña de script tiene su propio DSN, y ejecuta sus consultas allí: el DSN que eliges es el de la pestaña visible, y una pestaña nueva empieza en el DSN de la pestaña visible. Al cambiar de pestaña, la barra de estado, el elemento marcado de **Seleccionar DSN**, el árbol de la pestaña **Ecosistema** y el autocompletado siguen al DSN de esa pestaña; el tooltip de una pestaña muestra su DSN. La barra de estado siempre muestra el DSN de la pestaña visible, con un cuadro de su color; haz clic en él para abrir **Seleccionar DSN**. Cada DSN conserva el mismo color, elegido entre los colores del tema según su nombre; cuando las pestañas usan más de un DSN, cada pestaña muestra el cuadro de su DSN, y el árbol de la pestaña **Ecosistema** lo muestra junto a cada DSN. Dos DSN pueden recibir el mismo color: el nombre en la barra de estado y en el tooltip los distingue. Las pestañas del mismo DSN comparten su conexión, y LUCK cierra la conexión de un DSN que ya ninguna pestaña usa. Una consulta conserva el DSN de su pestaña mientras se ejecuta, aunque muestres otra pestaña; mientras se ejecuta, las consultas de una pestaña de otro DSN deben esperar a que termine.

Tu organización puede dar a un origen de datos otro nombre y un color, y pedir una confirmación donde sus datos no deben cambiar por error. Entonces LUCK pregunta antes de ejecutar una consulta que pueda cambiarlos, sea cual sea tu configuración.

LUCK no tiene un DSN predeterminado: en el primer inicio, elige uno. Recuerda el DSN de cada pestaña con la sesión, y se conecta a ellos la próxima vez que inicia.

---

[← Instalación](ES-Instalacion) · [Inicio](Home) · [Primeros pasos →](ES-Primeros-pasos)
