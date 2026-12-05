"""Import order of the application entry point src/Luck.py (LUCK-067).

On Windows, pyarrow crashed with an access violation when it was first loaded
inside the running application (saving results to Excel). Loading pyarrow and
pandas before PyQt6 avoids it. Luck.py runs the application when executed, so
it is read with ``ast`` instead of being imported.
"""
import ast


def topLevelImports(source: str) -> list[str]:
    """Names of the modules imported at module level, in order."""
    names = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def testPyarrowAndPandasLoadBeforePyQt6(srcPath):
    imports = topLevelImports((srcPath / 'Luck.py').read_text(encoding='utf-8'))
    firstQt = next(index for index, name in enumerate(imports) if name.startswith('PyQt6'))

    assert 'pyarrow' in imports[:firstQt]
    assert 'pandas' in imports[:firstQt]
