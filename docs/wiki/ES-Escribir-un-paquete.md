# Escribir un paquete para una organización

[Inicio](Home) · [English](EN-Writing-a-pack)

Un paquete le da a LUCK los asistentes, las plantillas, las palabras de autocompletado, los nombres de los orígenes de datos y las opciones de una organización, o de una de sus áreas. Es una carpeta con archivos de texto: no puede tener programas, nunca debe tener contraseñas y nada de él se ejecuta hasta que el usuario lo elige.

## Los archivos

```
packs
├── acme
│   ├── pack.yaml
│   ├── config_assistant.yaml
│   ├── config_templates.yaml
│   ├── config_autocomplete_list.yaml
│   └── data-sources.yaml
└── acme-finance
    ├── pack.yaml
    └── config_assistant.yaml
```

Solo hace falta `pack.yaml`; un paquete tiene los demás archivos que use. Este es el de una organización:

```yaml
# packs/acme/pack.yaml
id: acme
name: Acme
version: 1.0.0
format: 1
tree-assistants:
- Sales by month
date-columns: [load_year, load_month, load_day]
options:
  history-rows: 500
  query-review-rules: [dml-without-where, drop-or-truncate, select-star]
  style-profile: monokai
help:
  contact: Data team, extension 12
  links:
  - name: Guide of the warehouse
    url: https://intranet.acme.example/warehouse
```

```yaml
# packs/acme/config_assistant.yaml
Sales by month: SELECT load_year, load_month, COUNT(1) FROM {table} GROUP BY 1, 2 ORDER BY 1 DESC, 2 DESC
```

```yaml
# packs/acme/config_templates.yaml
Sales of a month: |-
  SELECT *
  FROM sales
  WHERE load_year = {load_year} AND load_month = {load_month}
```

```yaml
# packs/acme/config_autocomplete_list.yaml
levelOne:
- sales
- customers
```

```yaml
# packs/acme/data-sources.yaml
dsn_warehouse:
  name: Warehouse
  color: "#EB5757"
  confirm-changes: true
```

Y el de un área, que se suma a él:

```yaml
# packs/acme-finance/pack.yaml
id: acme-finance
name: Finance
version: 1.0.0
format: 1
extends: acme
```

```yaml
# packs/acme-finance/config_assistant.yaml
Unpaid invoices: SELECT * FROM {table} WHERE paid_date IS NULL
```

- `id` es el nombre de la carpeta, en letras minúsculas, números y guiones. `format` es `1`.
- `extends` es solo para un área, y nombra el paquete de su organización.
- `luck-min` puede decir la versión más antigua de LUCK que puede usar el paquete.
- `version` es para las personas: súbela con cada cambio. **Ayuda** > **Acerca de** la muestra.

## Asistentes, plantillas y palabras

Se escriben como los archivos de la carpeta `Settings` de un usuario. Un asistente usa `{table}` para la tabla del cursor, y un nombre entre llaves, como `{load_year}`, es un [parámetro](ES-Parametros).

`tree-assistants` agrega asistentes al menú de una tabla del árbol, que los ejecuta de inmediato, así que allí solo se ofrece una consulta que lee. `date-columns` va del periodo más largo al más corto: el asistente `Count by ingestion` cuenta las filas por las que tenga la tabla.

## Orígenes de datos

`data-sources.yaml` describe los orígenes de datos por el nombre de su DSN. No los crea.

- `name` se muestra solo en la barra de estado, cuyo tooltip dice también el DSN, y junto al DSN en **Seleccionar DSN** y en el tooltip de las pestañas. Da un nombre distinto a cada origen: si dos tienen el mismo, la barra de estado agrega el DSN. Uno muy largo se recorta allí. `color` es el de su cuadrado. Elige las palabras y los colores que tus usuarios conocen, como `Ventas - real` en rojo. Las pestañas muestran su cuadrado solo cuando usan más de un origen de datos.
- Con `confirm-changes: true`, LUCK pregunta antes de ejecutar una consulta que pueda cambiar datos allí, también cuando el usuario apagó la revisión de las consultas. Sirve en un origen de datos donde un error cuesta caro. LUCK lo decide por el texto de la consulta, así que no reemplaza los permisos de la base de datos; el [modo silencioso](ES-Modo-silencioso) no pregunta. El usuario no puede apagarlo, y un área conserva el valor de su organización salvo que escriba otro.

## Opciones

Las `options` que puede dar un paquete son `query-review-rules`, `query-review-confirm`, `login-timeout`, `query-queue-limit`, `history-rows`, `schedule-enabled`, `schedule-max-attempts`, `keep-awake-enabled`, `moon-chase-enabled` y `tree-update-in`, como en [Otras opciones](ES-Configuracion#otras-opciones), y también `fetch-limit` (las filas que trae una consulta) y `style-profile` (el nombre de archivo del perfil: `classic`, `classic-green-goblin`, `gray-green-goblin`, `dark-gray` o `monokai`). Son el primer valor: los usuarios pueden cambiarlas. Para fijar una, el administrador la escribe bajo `locked` en `policy.yaml`, cuando es una de las opciones que acepta la política.

## Ayuda

`help` agrega al menú **Ayuda** a quién preguntar en la organización (`contact`, texto sin formato) y hasta diez enlaces (`links`), cada uno con su nombre (`name`) y su dirección (`url`), que debe empezar por `https://`. El puntero sobre un enlace muestra su dirección, y LUCK lo abre en el navegador solo cuando el usuario lo elige. Un área suma sus enlaces a los de su organización, y su contacto reemplaza el de ella.

## Revisar el paquete

```
Luck-cli --check-pack packs/acme
```

Dice lo que tiene el paquete, cada problema por el que LUCK no lo usaría y lo que probablemente sea un error, como algo que parece una contraseña. En Linux y desde el código fuente, usa `Luck --check-pack` o `python src/Luck.py --check-pack`. Para revisar un área, ten al lado la carpeta de su organización.

## Instalarlo

Un usuario puede importarlo, sin un administrador: comprime la carpeta del paquete, o la de la organización junto con las de sus áreas, en un archivo `.zip`, y elígelo en **Configuración** > **Paquete de la organización** > **Importar un paquete...**. LUCK muestra su contenido, lo revisa, pregunta cuál usar cuando hay varios y se reinicia. El mismo menú cambia el paquete o lo quita.

Para todos los usuarios de un equipo, un administrador:

1. Copia las carpetas a `%ProgramData%\Luck\packs` en Windows o `/etc/luck/packs` en Linux, donde solo los administradores deberían poder escribir.
2. Escribe el que se usa en `policy.yaml`, en la carpeta de arriba: el del área, cuando la hay.

```yaml
settings-pack:
  value: acme-finance
  user-can-change: no
```

Con `user-can-change: yes`, los usuarios pueden elegir otro. La [guía para administradores](ES-Guia-para-administradores) explica el archivo completo. Un paquete del administrador siempre se usa en lugar de uno importado con el mismo `id`.

LUCK lee el paquete en cada inicio, así que para actualizarlo basta con reemplazar la carpeta; uno importado se actualiza importando el archivo nuevo. Una organización también puede compilar LUCK con su paquete dentro: `python packaging/build.py --pack packs/acme --pack packs/acme-finance` incluye los dos y usa el último, salvo que `policy.yaml` nombre otro. Guarda los paquetes en un repositorio privado de la organización, nunca en uno público: tienen los nombres de sus bases de datos.

## Lo que ve el usuario

Cada nivel completa o reemplaza al anterior: LUCK, su paquete por defecto, la organización, el área y el usuario. Lo que un usuario agrega, cambia o borra siempre se conserva. Lo que deja como estaba sigue las actualizaciones del paquete; sin el paquete, sus elementos desaparecen. Un asistente o una plantilla con valor vacío quita el de los niveles anteriores.

Si el paquete no se puede usar, LUCK conserva la configuración que tenía y le avisa al usuario una vez.

---

[← Guía para administradores](ES-Guia-para-administradores) · [Inicio](Home) · [Solución de problemas y privacidad →](ES-Solucion-de-problemas-y-privacidad)
