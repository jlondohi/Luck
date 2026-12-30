# Agregar un idioma o un perfil de estilo

[Inicio](Home) · [English](EN-Adding-a-language-or-a-style-profile)

Los idiomas y los perfiles de estilo son archivos de datos: agregar uno no necesita código.

## Un idioma

Cada idioma es un archivo de `src/resources/i18n`, con el nombre de su código: `en-US.yaml`, `es-CO.yaml`. LUCK ofrece cada archivo de esa carpeta en **Configuración** > **Idioma**, por su nombre de archivo.

1. Copia `src/resources/i18n/en-US.yaml` a un archivo con el código del idioma nuevo, como `pt-BR.yaml`.
2. Traduce los valores y conserva las claves. Deja los marcadores como están: `{}` se reemplaza por un valor, como el número de columnas en `Finished: {} column(s) as exact text`.
3. Agrega el código a `languages` en `tests/unit/test_i18nKeys.py`, para que las pruebas comprueben que el archivo nuevo tiene cada clave que usa el código. `testBothLanguagesHaveTheSameKeys` compara exactamente dos idiomas: extiéndelo para comparar el nuevo con el inglés.
4. Ejecuta las pruebas, luego inicia LUCK, elige el idioma y revisa los menús, los diálogos y la barra de estado.

Los menús se abren con `Alt` y una letra de su nombre, así que una traducción puede cambiar esas letras. Cuando el código necesita un texto nuevo, agrega su clave a cada archivo de idioma en el mismo cambio.

## Un perfil de estilo

Un perfil de estilo define los colores del editor y de los resultados. Cada uno es un archivo de `src/resources/styles/profiles`, y su nombre de archivo es el valor que LUCK guarda en la sesión. **Configuración** > **Perfil de estilo** muestra el nombre que el perfil tiene para el idioma de LUCK, en su `names`; si no lo tiene, el nombre en inglés, y si no tiene ninguno, el de su archivo.

1. Copia uno de los perfiles, como `monokai.yaml`, a un archivo nuevo con el nombre del perfil nuevo, en inglés, en minúsculas y con guiones.
2. Cambia los colores. Conserva todas las claves: un perfil al que le falta una se omite con una advertencia en el log de depuración. Las claves están en `requiredProfileKeys` y `requiredOtherColors` en `src/MyPackages/utils/window_methods.py`.
3. Escribe su nombre en `names`, al inicio del archivo, para el código de cada idioma (`en-US`, `es-CO`).
4. Ejecuta las pruebas: `tests/unit/test_styleProfiles.py` comprueba que cada perfil distribuido tenga exactamente las claves requeridas, y `tests/gui/test_profileNames.py` que cada uno tenga un nombre en cada idioma.
5. Inicia LUCK, elige el perfil y pruébalo con un script y un resultado.

El resto de la ventana toma sus colores del tema (`src/resources/styles/themes/dark.css`, un conjunto de variables CSS) y de las hojas de estilo de los widgets (`src/resources/styles/widgets`), que usan esas variables.

## Atajos y plantillas

Los atajos por defecto están en `src/resources/settings/config_shortcut.yaml` y las plantillas de **SQL** > **Plantillas** en `src/resources/settings/config_templates.yaml`. LUCK copia estos archivos a la carpeta de usuario en el primer inicio. Cuando cambia la versión de `src/resources/settings/version.yaml`, LUCK respalda la configuración del usuario y fusiona cada archivo: agrega las claves nuevas y conserva los valores del usuario. Así, un atajo nuevo llega a los usuarios existentes con la versión siguiente, pero un valor por defecto cambiado no reemplaza el suyo. Las plantillas, los asistentes (`config_assistant.yaml`) y las palabras de autocompletado siguen a cada versión: lo que el usuario dejó como estaba se actualiza, y lo que agregó, cambió o quitó se conserva.

Los elementos para tablas con fechas de ingesta están en `src/resources/packs/default`, el paquete por defecto, que el usuario o el administrador pueden desactivar y que `python packaging/build.py --without-default-pack` deja fuera de una compilación. Tiene el formato de los paquetes de una organización (ver [Escribir un paquete](ES-Escribir-un-paquete)), así que también sirve de ejemplo.

---

[← Contribuir](ES-Contribuir) · [Inicio](Home) · [Acerca de esta wiki →](ES-Acerca-de-esta-wiki)
