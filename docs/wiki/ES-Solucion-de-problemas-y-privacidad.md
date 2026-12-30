# Solución de problemas y privacidad

[Inicio](Home) · [English](EN-Troubleshooting-and-privacy)

## Solución de problemas

**Ayuda** > **Documentación** (`F1`) abre esta wiki en el navegador, y **Ayuda** > **Informar de un problema** abre la página donde se informan los problemas. LUCK no envía nada con ellos.

| Problema | Qué revisar |
|---|---|
| **Seleccionar DSN** solo muestra `None` | En Linux, unixODBC no está instalado. Ver [Orígenes de datos ODBC](ES-Origenes-de-datos-ODBC). |
| Un DSN no aparece en **Seleccionar DSN** | En Windows, se creó con la herramienta ODBC de 32 bits. En Linux, está en un archivo que unixODBC no lee: `odbcinst -j` muestra qué archivos lee. |
| La conexión falla | El host, el puerto y la autenticación del DSN, o el servidor. Prueba primero el DSN con las herramientas del controlador y luego usa **SQL** > **Conectar/Reconectar DSN**. |
| Una consulta tarda demasiado | **SQL** > **Detener ejecución** pide a la base de datos que la cancele. Si la base de datos no responde, **SQL** > **Abandonar consulta** te deja seguir trabajando con una conexión nueva. |
| Los resultados no muestran todas las filas | La tabla de resultados muestra hasta el limitador de resultados (10.000 filas por defecto). Guarda el resultado con **SQL** > **Consultar y guardar** para obtener todas las filas. Ver [Resultados](ES-Resultados). |
| Una consulta no se ejecuta y lista parámetros | Esos [parámetros](ES-Parametros) no tienen valor. |
| Windows bloquea `Luck.exe` | La compilación todavía no está firmada digitalmente. Asegúrate de que viene de la [página de versiones](https://github.com/jlondohi/Luck/releases). |
| LUCK no inicia en Linux y menciona `GLIBC` | El sistema es anterior a lo que necesita el paquete. Ver los [requisitos](ES-Instalacion#requisitos). |
| LUCK no inicia en Linux y menciona el plugin de plataforma `xcb` | Qt necesita las bibliotecas X11 del escritorio. En Debian y Ubuntu, instala `libxcb-cursor0`. |
| LUCK dice que se restauró parte de la configuración | Un archivo de configuración no se pudo leer: LUCK restauró sus valores por defecto y guardó una copia del archivo dañado. |

### El log de depuración

LUCK escribe lo que pasa, incluidos los errores de conexión, en `Logs/Luck-Debug.log` dentro de tu carpeta de usuario (ver [Instalación](ES-Instalacion#dónde-guarda-luck-tus-datos)). Inicia LUCK con `--debug` para obtener más detalles. LUCK se conecta solo con el nombre del DSN, así que el log no tiene contraseñas de la conexión. Adjunta la parte relevante del log cuando [reportes un problema](https://github.com/jlondohi/Luck/issues), después de comprobar que no tiene datos tuyos que no quieras compartir, como el texto de tus consultas.

## Privacidad

- LUCK guarda tu configuración, tus sesiones, tu historial y tus logs solo en tu equipo. La única excepción es el [respaldo de la sesión](ES-Pestanas-sesiones-e-historial#respaldo-de-la-sesión), cuando eliges su carpeta. No recopila ni envía datos de uso, y no tiene telemetría.
- No guarda credenciales de bases de datos: pertenecen al DSN y al controlador.
- Se conecta a internet solo para buscar una versión nueva en GitHub, cuando eliges **Ayuda** > **Actualizar** o activas `update-check-days`.
- Las consultas se ejecutan con los permisos del usuario del DSN. LUCK ejecuta lo que escribes, incluidas las sentencias que modifican o borran datos: mantén copias de seguridad de tus bases de datos.

El texto completo está en la [Política de privacidad y términos de uso](https://github.com/jlondohi/Luck/blob/main/PRIVACY-POLICY.md) (en inglés).

---

[← Escribir un paquete para una organización](ES-Escribir-un-paquete) · [Inicio](Home) · [Arquitectura →](ES-Arquitectura)
