# Entorno de desarrollo y pruebas

[Inicio](Home) · [English](EN-Development-setup-and-tests)

La [guía de desarrollo](https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT.md) del repositorio (en inglés) tiene todos los comandos; esta página la resume.

## Entorno

LUCK usa Python 3.13.12 y PyQt6 6.7.1, en Windows y Linux. No cambies estas versiones ni agregues dependencias sin acordarlo antes.

1. Clona el repositorio y crea un entorno virtual en `.venv` con Python 3.13.12.
2. Instala las dependencias: `requirements-dev.txt` para desarrollo y pruebas (incluye `requirements.txt`), con las versiones fijadas en `constraints.txt`.
3. En Linux, instala unixODBC (`unixodbc` en Debian y Ubuntu), sin el cual no se puede importar `pyodbc`, y las bibliotecas de Qt `libxcb-cursor0`, `libxkbcommon-x11-0` y `libegl1`.
4. Ejecuta LUCK con `python src/Luck.py`.

Para probar un cambio sin tocar tu propia configuración, apunta `LOCALAPPDATA` (Windows) o `XDG_DATA_HOME` (Linux) a una carpeta vacía antes de iniciar LUCK.

Para conectarse, LUCK necesita un origen de datos ODBC (ver [ODBC requirements](https://github.com/jlondohi/Luck/blob/main/docs/ODBC_REQUIREMENTS.md)). Usa solo bases de datos de prueba con datos ficticios.

## Pruebas

```
python -m pytest
```

La suite usa pytest y pytest-qt. Qt se ejecuta en la plataforma `offscreen`, cada prueba recibe una carpeta de usuario temporal vacía, y `pyodbc` y la red fallan salvo que una prueba los reemplace: las pruebas no necesitan base de datos, red ni pantalla.

La suite completa corre en varios núcleos en cerca de un minuto (cada proceso usa cerca de 1 GB de memoria), y para un cambio puedes correr solo las pruebas que puede afectar:

```
python -m pytest -n auto --maxprocesses 8 --test-map
python tests/selectTests.py --run
```

El primer comando registra además qué código y qué archivos usa cada prueba; el segundo compara tus cambios con ese registro. Consulta «Choosing the tests to run» en [tests/README.md](https://github.com/jlondohi/Luck/blob/main/tests/README.md).

| Carpeta | Qué prueba |
|---|---|
| `tests/unit/` | Lógica sin widgets: configuración, preparación de SQL, sesiones, la wiki |
| `tests/sql/` | Ejecución de consultas y conexiones, con un `pyodbc` falso |
| `tests/export/` | Archivos CSV y Excel |
| `tests/gui/` | Widgets y modelos, manejados con pytest-qt |
| `tests/integration/` | Varios componentes reales juntos |

Las reglas para escribir pruebas (nombres, ventanas y conexiones falsas, defectos conocidos marcados como `xfail`) están en [tests/README.md](https://github.com/jlondohi/Luck/blob/main/tests/README.md). Ejecuta la suite en Windows y en Linux antes de cada commit; en Windows, WSL es una forma práctica de tener un Linux para probar.

## Referencia del código

```
python -m pip install -r requirements-docs.txt
python -m sphinx -W -b html docs/source docs/build/html
```

Abre el `index.html` que genera. Su página de inicio enlaza al resto de la documentación, y `docs/source/reference` tiene una página para cada módulo de `src`, listadas por área en `reference/index.rst`.

Los archivos `.rst` de `docs/source` se editan a mano: no ejecutes `sphinx-apidoc`, que los sobrescribe. Un módulo nuevo necesita su página en `docs/source/reference` y una línea en `reference/index.rst`: si no, `tests/unit/test_sphinxDocs.py` falla.

`.github/workflows/docs.yml` construye la referencia de la misma forma y la publica en GitHub Pages, en https://jlondohi.github.io/Luck/, cuando cambia en `main`. GitHub Pages debe estar activado en la configuración del repositorio, con "GitHub Actions" como origen.

## Paquetes

```
python -m pip install -r requirements-build.txt
python packaging/build.py
```

La compilación escribe `dist/Luck`, con `Luck.exe` y `Luck-cli.exe` (el mismo programa con consola, revisado con `--help`) en Windows o `Luck` en Linux. `--smoke-test` inicia la compilación con una carpeta de usuario temporal y revisa su log. Compila en cada sistema para ese sistema.

## La wiki

Las páginas de esta wiki están en `docs/wiki` y las publica el workflow `.github/workflows/wiki.yml` cuando llegan a `main`. Edítalas ahí, nunca en la wiki: ver [Acerca de esta wiki](ES-Acerca-de-esta-wiki).

---

[← Arquitectura](ES-Arquitectura) · [Inicio](Home) · [Contribuir →](ES-Contribuir)
