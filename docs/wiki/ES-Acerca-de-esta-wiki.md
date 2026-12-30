# Acerca de esta wiki

[Inicio](Home) · [English](EN-About-this-wiki)

Esta wiki documenta LUCK para sus usuarios y para los desarrolladores que trabajan en él, en inglés y en español.

## Dónde están las páginas

Las páginas se escriben en el repositorio, en [`docs/wiki`](https://github.com/jlondohi/Luck/tree/main/docs/wiki), y se revisan y prueban como el código. Cuando un cambio de `docs/wiki` llega a la rama principal, el workflow [`wiki.yml`](https://github.com/jlondohi/Luck/blob/main/.github/workflows/wiki.yml) copia la carpeta a esta wiki. **No edites las páginas en GitHub:** la siguiente copia las reemplaza.

## Nombres de las páginas

La wiki no tiene carpetas, así que el nombre de cada página empieza con su idioma: `EN-` para inglés y `ES-` para español. Cada página existe en los dos idiomas, y la línea debajo de su título enlaza la página de inicio y la otra. Su última línea enlaza la página anterior y la siguiente. El archivo [`pages.yaml`](https://github.com/jlondohi/Luck/blob/main/docs/wiki/pages.yaml) lista cada página con sus dos nombres y su público (usuarios o desarrolladores); no se publica.

- `Home.md` es la página de inicio, en los dos idiomas.
- `_Sidebar.md` y `_Footer.md` son la barra lateral y el pie de cada página.
- `images/en/` e `images/es/` contienen las capturas de pantalla de la guía de usuario, con la interfaz en cada idioma y los mismos nombres de archivo. `tests/manual/wikiScreenshots.py` las genera de nuevo.

## Agregar o cambiar una página

1. Escribe la página en los dos idiomas, como `EN-<Name>.md` y `ES-<Nombre>.md`, empezando por su título.
2. Agrégala a `pages.yaml`, a `_Sidebar.md` y a `Home.md`, en su grupo.
3. Enlaza otras páginas por su nombre sin `.md`, como `[Acerca de esta wiki](ES-Acerca-de-esta-wiki)`. Enlaza archivos del repositorio con su dirección completa en GitHub, como `https://github.com/jlondohi/Luck/blob/main/README.md`: los enlaces relativos al repositorio no funcionan en una wiki.
4. Ejecuta `python tests/manual/wikiNavigation.py`, que escribe los enlaces de debajo del título y del final de cada página.
5. Ejecuta las pruebas: `python -m pytest tests/unit/test_wiki.py`. Comprueban que cada página existe en los dos idiomas, que está en la barra lateral y en la página de inicio, y que sus enlaces llevan a páginas, imágenes y archivos que existen.

## Idiomas

El repositorio se escribe en inglés, como exige su política de idiomas. Las páginas en español de `docs/wiki` son la única excepción, pedida por el dueño del proyecto, para que los usuarios y desarrolladores que leen español tengan toda la wiki en su idioma. Mantén las dos versiones con el mismo contenido.

---

[← Agregar un idioma o un perfil de estilo](ES-Agregar-un-idioma-o-un-perfil-de-estilo) · [Inicio](Home)
