# Contribuir

[Inicio](Home) · [English](EN-Contributing)

LUCK cambia en pasos pequeños, cada uno probado. Las reglas de abajo aplican a quien contribuya.

## Idiomas

- El código, los comentarios, los docstrings, los mensajes de commit y la documentación del repositorio se escriben en inglés.
- La única excepción es esta wiki: cada página existe también en español (ver [Acerca de esta wiki](ES-Acerca-de-esta-wiki)).

## Convenciones del código

- Nombres en camelCase para variables, funciones y métodos, y PascalCase para clases, como en el código existente. No conviertas nombres a snake_case ni renombres los existentes.
- Todo archivo de Python empieza con la línea de su licencia: `# SPDX-License-Identifier: GPL-3.0-or-later`.
- Mantén los cambios acotados: no reescribas un módulo cuando basta un cambio pequeño, y no cambies archivos que no tienen relación.
- Cada cambio debe funcionar en Windows y en Linux: usa `pathlib` y las rutas de `AppPaths`, nunca escribas en la carpeta de instalación, y evita comandos de un solo sistema.
- No bloquees el hilo de la interfaz: el trabajo lento va a un worker (ver [Arquitectura](ES-Arquitectura)).
- Maneja los errores de forma explícita, sin fallos silenciosos, y nunca escribas credenciales en el código ni en los logs.
- No agregues ni actualices dependencias sin acordarlo antes.

## Proponer un cambio

1. Abre primero un [issue](https://github.com/jlondohi/Luck/issues), para acordar qué va a cambiar y por qué.
2. Cambia solo eso. Un problema nuevo que encuentres en el camino va en su propio issue.
3. Agrega o adapta sus pruebas y ejecútalas: siempre las del cambio, y también en Linux cuando depende del sistema operativo (rutas, ODBC, ventanas y pantalla, fuentes, empaquetado). El pull request ejecuta la suite completa en ambos sistemas.
4. Un pull request aceptado se cierra, no se fusiona: sus commits se suman a la próxima versión, cuyo commit y cuyas notas te nombran.

## Ramas y commits

- `main` tiene un commit y una etiqueta (`v1.2.0`) por versión. La próxima versión se prepara aparte y se publica cuando está terminada.
- Crea una rama para cada cambio desde `main`, como `feat/nombre-corto`, y abre un pull request.
- Escribe los mensajes de commit como [Conventional Commits](https://www.conventionalcommits.org/): `feat(results): ...`, `fix(editor): ...`, `docs(wiki): ...`, `test(...)`, `refactor(...)`.
- Nunca reescribas historia publicada y nunca descartes cambios que no son tuyos.

## Reportar un problema

Abre un [issue](https://github.com/jlondohi/Luck/issues) con los pasos para reproducirlo, tu sistema y la parte relevante del log de depuración. Nunca incluyas datos reales ni credenciales.

---

[← Entorno de desarrollo y pruebas](ES-Entorno-de-desarrollo-y-pruebas) · [Inicio](Home) · [Agregar un idioma o un perfil de estilo →](ES-Agregar-un-idioma-o-un-perfil-de-estilo)
