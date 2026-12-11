# Instalación

[English](EN-Installation)

LUCK funciona en Windows y Linux de 64 bits. Se conecta a las bases de datos mediante orígenes de datos ODBC: después de instalarlo, configura uno como se explica en [Orígenes de datos ODBC](ES-Origenes-de-datos-ODBC).

Instala LUCK solo desde sus fuentes oficiales: la [página de versiones](https://github.com/jlondohi/Luck/releases) del repositorio y Microsoft Store.

## Windows

1. Abre la [página de versiones](https://github.com/jlondohi/Luck/releases) y descarga el archivo para Windows de la versión más reciente.
2. Extráelo en una carpeta tuya, por ejemplo dentro de tu carpeta de usuario. Crea una carpeta `Luck` que contiene `Luck.exe` y una carpeta `_internal`: mantenlas juntas.
3. Inicia `Luck.exe`.

La compilación todavía no está firmada digitalmente. Windows SmartScreen puede advertir sobre ella la primera vez que se inicia, y donde Control inteligente de aplicaciones está activo Windows puede bloquearla. Ejecútala solo si la descargaste de la página de versiones.

La versión de Microsoft Store se instala y se actualiza desde la Store.

## Linux

Cuando la versión más reciente incluye un paquete para Linux (`.tar.gz`):

1. Descárgalo de la [página de versiones](https://github.com/jlondohi/Luck/releases).
2. Extráelo, por ejemplo con `tar -xzf` seguido del nombre del archivo. Se crea una carpeta `Luck`.
3. Inicia `Luck/Luck`.

En Linux, LUCK necesita unixODBC (ver [Orígenes de datos ODBC](ES-Origenes-de-datos-ODBC)). LUCK también se puede ejecutar desde el código fuente, como explica la [guía de desarrollo](https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT.md) (en inglés).

## Dónde guarda LUCK tus datos

LUCK nunca escribe en su carpeta de instalación. Tu configuración, tus sesiones y tus logs se guardan en tu carpeta de usuario:

| Windows | Linux |
|---|---|
| `%LOCALAPPDATA%\Luck` | `~/.local/share/Luck` (o `$XDG_DATA_HOME/Luck`) |

Dentro de ella, `Settings` guarda tu configuración, `Sessions` tus pestañas abiertas y el historial, y `Logs` el log de depuración (`Luck-Debug.log`). Los archivos exportados van a tu carpeta de Descargas, salvo que elijas otra.

## Actualizaciones

**Ayuda** > **Actualizar** (`Ctrl+U`) comprueba si existe una versión más reciente en GitHub y ofrece abrir su página de descarga. LUCK nunca descarga ni instala nada por sí mismo. La versión de Microsoft Store se actualiza desde la Store.

## Desinstalación

Borra la carpeta donde extrajiste LUCK, o desinstala la versión de Microsoft Store desde el menú Inicio. Tu carpeta de usuario (ver arriba) se conserva: bórrala también para eliminar tu configuración y tus sesiones.
