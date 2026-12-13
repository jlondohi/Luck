# Contribuir

[English](EN-Contributing)

LUCK cambia en pasos pequeños, cada uno registrado y probado. Las reglas de abajo vienen de [CLAUDE.md](https://github.com/jlondohi/Luck/blob/main/CLAUDE.md), las instrucciones del proyecto, que aplican a quien contribuya.

## Idiomas

- El código, los comentarios, los docstrings, los mensajes de commit y la documentación del repositorio se escriben en inglés.
- La única excepción es esta wiki: cada página existe también en español (ver [Acerca de esta wiki](ES-Acerca-de-esta-wiki)).

## Convenciones del código

- Nombres en camelCase para variables, funciones y métodos, y PascalCase para clases, como en el código existente. No conviertas nombres a snake_case ni renombres los existentes.
- Mantén los cambios acotados: no reescribas un módulo cuando basta un cambio pequeño, y no cambies archivos que no tienen relación.
- Cada cambio debe funcionar en Windows y en Linux: usa `pathlib` y las rutas de `AppPaths`, nunca escribas en la carpeta de instalación, y evita comandos de un solo sistema.
- No bloquees el hilo de la interfaz: el trabajo lento va a un worker (ver [Arquitectura](ES-Arquitectura)).
- Maneja los errores de forma explícita, sin fallos silenciosos, y nunca escribas credenciales en el código ni en los logs.
- No agregues ni actualices dependencias sin acordarlo antes.

## Tareas: el roadmap y el log

- [docs/DEVELOPMENT_ROADMAP.md](https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT_ROADMAP.md) lista cada tarea como `LUCK-XXX`, con su tipo, su prioridad (P0 a P3), sus dependencias, sus criterios de completitud y su estado: PENDING, IMPLEMENTED, VERIFIED o DISCARDED.
- El mantenedor registra cada cambio, una entrada por tarea, en un log de desarrollo interno que no se publica en `main`.
- `docs/audits/` guarda los informes de auditoría originales: no los edites; una auditoría nueva es un archivo nuevo.

Para trabajar en una tarea:

1. Lee su entrada en el roadmap y comprueba que sus dependencias estén resueltas.
2. Implementa solo esa tarea. Un problema nuevo que encuentres en el camino se vuelve una tarea nueva en el roadmap.
3. Ejecuta sus pruebas: siempre las pruebas del cambio; la suite completa en Windows cuando cambian el código o las pruebas; y también en Linux cuando el cambio depende del sistema operativo (rutas, ODBC, ventanas y pantalla, fuentes, empaquetado). El pull request hacia `main` ejecuta la suite completa en ambos sistemas.
4. Actualiza su estado en el roadmap; el mantenedor agrega su entrada al log de desarrollo. Una tarea es VERIFIED solo cuando sus criterios de completitud se ejecutaron de verdad; hasta entonces es como máximo IMPLEMENTED.

## Ramas y commits

- `main` es la rama por defecto, con un commit y una etiqueta (`v1.2.0`) por versión. El trabajo se integra en la rama de la próxima versión (como `release/1.3.0`), y las correcciones de una versión publicada en una rama de parche (como `hotfix/1.2.1`).
- Crea una rama por tarea desde la rama de la versión, como `feat/<tarea>-nombre-corto`, o `feat/batch-<primera tarea>-<última tarea>` para un grupo de tareas con un commit por tarea.
- Escribe los mensajes de commit como [Conventional Commits](https://www.conventionalcommits.org/): `feat(results): ...`, `fix(editor): ...`, `docs(wiki): ...`, `test(...)`, `refactor(...)`.
- Nunca reescribas historia publicada y nunca descartes cambios que no son tuyos.

## Reportar un problema

Abre un [issue](https://github.com/jlondohi/Luck/issues) con los pasos para reproducirlo, tu sistema y la parte relevante del log de depuración. Nunca incluyas datos reales ni credenciales.
