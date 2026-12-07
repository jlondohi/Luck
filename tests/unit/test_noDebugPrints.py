"""No debug ``print`` calls in the application package (LUCK-006).

The source of src/MyPackages is read with ``ast``, so a ``print(`` inside a string or
a comment is not counted. Messages for the user go through Qt dialogs and diagnostic
messages through ``logging``. The two ``print`` calls of ``src/Luck.py`` are the
console output of the ``--silent`` mode (LUCK-004) and are not checked here.
"""
import ast


def printCalls(srcPath) -> list[str]:
    calls = []
    for file in sorted((srcPath / 'MyPackages').rglob('*.py')):
        tree = ast.parse(file.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'print':
                calls.append(f'{file.relative_to(srcPath)}:{node.lineno}')
    return calls


def testTheCheckFindsAPrintCall(tmp_path):
    package = tmp_path / 'MyPackages'
    package.mkdir()
    (package / 'module.py').write_text("text = 'print(1)'  # print(2)\nprint(3)\n", encoding='utf-8')

    assert [call.replace('\\', '/') for call in printCalls(tmp_path)] == ['MyPackages/module.py:2']


def testThePackageHasNoPrintCalls(srcPath):
    assert printCalls(srcPath) == []
