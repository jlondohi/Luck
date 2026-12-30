# Guía para administradores

[Inicio](Home) · [English](EN-Administrator-guide)

Cómo instalar LUCK para los usuarios de una organización, elegir su configuración y darles los asistentes y los nombres de los orígenes de datos de la organización. Quien usa LUCK en su propio equipo no necesita nada de esto.

## En resumen

1. Instala LUCK y el controlador ODBC en cada equipo.
2. Toma `admin/policy.yaml` de la carpeta de LUCK y cambia lo que necesites.
3. Revísalo: `Luck-cli.exe --check-policy policy.yaml`.
4. Cópialo a cada equipo, con el paquete de tu organización si lo tiene, en la carpeta de LUCK para administradores.

| | Windows | Linux |
|---|---|---|
| Política | `C:\ProgramData\Luck\policy.yaml` | `/etc/luck/policy.yaml` |
| Paquetes | `C:\ProgramData\Luck\packs` | `/etc/luck/packs` |

`C:\ProgramData` es una carpeta oculta: escribe su ruta en la barra de direcciones del explorador de archivos. LUCK nunca crea ni escribe estos archivos.

## Instalar LUCK

LUCK no necesita un instalador: extráelo en una carpeta donde los usuarios puedan leer y no escribir, como `C:\Program Files\Luck` u `/opt/luck`. La configuración, las sesiones y los logs de cada usuario van a su propia carpeta (ver [Instalación](ES-Instalacion#dónde-guarda-luck-tus-datos)). La versión de Windows todavía no está firmada: donde solo se permiten programas firmados, tienes que autorizarla.

LUCK se conecta solo a los [orígenes de datos ODBC](ES-Origenes-de-datos-ODBC) que existen en el equipo. Créalos como DSN de sistema para darlos a todos los usuarios.

Para actualizar LUCK, reemplaza su carpeta. La configuración de los usuarios se conserva, y tu archivo de política sigue siendo válido: una opción que no tenga toma el valor de LUCK.

## El archivo de política

`admin/policy.yaml` tiene todas las opciones que puedes elegir, con una explicación (en inglés), los valores que acepta y el valor de LUCK. Tal como viene, no cambia nada. Cada opción tiene dos líneas:

```yaml
login-timeout:
  value: 0
  user-can-change: yes
```

| Quieres | Cambia |
|---|---|
| Dejar la opción como está | Nada |
| Proponer otro valor, que cada usuario puede cambiar | `value` |
| Fijar un valor que nadie puede cambiar | `value`, y `user-can-change: no` |
| Mantener el valor de LUCK sin que nadie lo pueda cambiar | Solo `user-can-change: no` |

Un valor propuesto llega también a los usuarios que ya tienen LUCK, salvo que hayan elegido otro. Si más adelante lo cambias o lo quitas, también lo siguen. Una opción que dejas como estaba sigue el valor de cada versión de LUCK.

Puedes borrar las opciones que no cambias, o conservar el archivo completo.

### Las opciones

| Opción | Valor de LUCK | Qué hace |
|---|---|---|
| `settings-pack` | ninguno | El [paquete](#el-paquete-de-la-organización) de la organización o del área |
| `default-pack` | `true` | Usa los asistentes y plantillas de LUCK para tablas con fechas de ingestión |
| `query-review-rules` | tres reglas | Las reglas de la [revisión antes de ejecutar](ES-Editor-y-consultas#revisión-antes-de-ejecutar) |
| `query-review-confirm` | `true` | Pregunta antes de ejecutar una consulta con un hallazgo de la revisión |
| `login-timeout` | 0 | Segundos que espera una conexión, hasta 3600; 0 se lo deja al controlador |
| `history-rows` | 100 | Filas del historial de consultas, de 1 a 10000 |
| `schedule-enabled` | `true` | Permite [programar una ejecución](ES-Editor-y-consultas#programar-una-ejecución) |
| `schedule-max-attempts` | 3 | Máximo de intentos de una ejecución programada, de 1 a 10 |
| `update-check-days` | 0 | Días entre dos búsquedas de una versión nueva, hasta 365; 0 las desactiva |
| `single-instance` | `true` | Una sola ventana de LUCK por usuario |
| `keep-awake-enabled` | `true` | Ofrece [mantener el equipo despierto](ES-Configuracion#mantener-el-equipo-despierto) |
| `moon-chase-enabled` | `true` | Ofrece la animación de Luck |
| `log-max-mb` | 5 | Tamaño del log de depuración, de 1 a 100 MB |
| `log-backup-count` | 3 | Archivos anteriores del log de depuración, de 1 a 20 |

### Un ejemplo

Una organización fija su paquete y la revisión de las consultas, y propone un límite para las conexiones:

```yaml
settings-pack:
  value: acme
  user-can-change: no

query-review-confirm:
  value: true
  user-can-change: no

login-timeout:
  value: 30
  user-can-change: yes
```

## Revisarlo

`Luck-cli.exe --check-policy policy.yaml` (en Linux, `./Luck --check-policy policy.yaml`) dice lo que el archivo fija, lo que propone y lo que está mal, como un nombre con un error o un valor fuera de sus límites. Su salida está en inglés:

```
The user cannot change:
  settings-pack: acme
  query-review-confirm: true
Proposed, the user can change:
  login-timeout: 30
LUCK can use the policy.
```

Termina con el código 0 cuando el archivo está bien y 2 cuando tiene problemas. Sin un archivo, revisa el del equipo, para saber si llegó. LUCK ignora una opción con un problema y usa las demás; siempre arranca.

## Entregarlo a los usuarios

Copia la carpeta con `policy.yaml` y `packs` a todos los equipos con la herramienta que ya usas, como Intune, Configuration Manager, una directiva de grupo o Ansible. Por ejemplo, en Windows, como administrador:

```
robocopy "\\server\software\Luck-policy" "C:\ProgramData\Luck" /E
icacls "C:\ProgramData\Luck" /inheritance:r /grant "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-545:(OI)(CI)RX"
```

La segunda línea deja que solo los administradores y el sistema escriban allí. Es importante: un usuario que puede escribir en esa carpeta puede cambiar la política. En Linux, los archivos son de `root` y los demás solo los leen.

LUCK lee los archivos cuando inicia: un cambio llega la próxima vez que cada usuario lo abre.

## El paquete de la organización

Un paquete da a los usuarios los asistentes, las plantillas, las palabras del autocompletado, los nombres y colores de los orígenes de datos, y la ayuda de tu organización o de un área. [Escribir un paquete para una organización](ES-Escribir-un-paquete) explica cómo hacer uno.

1. Revísalo: `Luck-cli.exe --check-pack packs/acme`.
2. Copia su carpeta a `packs`, junto a `policy.yaml`. Para un área, copia también la de su organización.
3. Escribe su `id` en `settings-pack`.

Cuando el usuario no puede cambiarlo, **Configuración** > **Paquete de la organización** lo muestra con la línea **Fijado por el administrador**.

## Lo que la política no hace

No es una barrera de seguridad de la base de datos: los permisos son los del origen de datos y su usuario. La revisión de una consulta avisa de un error, y el usuario puede continuar.

LUCK nunca envía la política, los paquetes ni datos de los usuarios. El log de depuración de cada usuario (`Logs/Luck-Debug.log`) dice de dónde viene el valor de algunas opciones y nombra los problemas de la política.

## Las secciones anteriores

Los archivos con las secciones `locked` y `defaults` siguen funcionando: lo que está en `locked` no se puede cambiar, y lo que está en `defaults` se propone. Usa la forma nueva para un archivo nuevo.

---

[← Referencia de menús](ES-Referencia-de-menus) · [Inicio](Home) · [Escribir un paquete para una organización →](ES-Escribir-un-paquete)
