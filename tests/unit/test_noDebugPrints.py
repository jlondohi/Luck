"""No debug ``print`` calls in the application package (LUCK-006).

The source of src/MyPackages is read with ``ast``, so a ``print(`` inside a string or
a comment is not counted. Messages for the user go through Qt dialogs and diagnostic
messages through ``logging``. The console output of the ``--silent`` mode (LUCK-004)
is the only ``print``: the function ``say`` of ``MyPackages/SilentRun.py``.
"""
import ast

#(file, function) whose print calls are the console output of the silent mode
consoleOutput = {('SilentRun.py', 'say')}


def printCalls(srcPath) -> list[str]:
    calls = []
    for file in sorted((srcPath / 'MyPackages').rglob('*.py')):
        tree = ast.parse(file.read_text(encoding='utf-8'))
        allowed = {id(node) for function in ast.walk(tree)
                   if isinstance(function, ast.FunctionDef) and (file.name, function.name) in consoleOutput
                   for node in ast.walk(function)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'print' \
                    and id(node) not in allowed:
                calls.append(f'{file.relative_to(srcPath)}:{node.lineno}')
    return calls


def testTheCheckFindsAPrintCall(tmp_path):
    package = tmp_path / 'MyPackages'
    package.mkdir()
    (package / 'module.py').write_text("text = 'print(1)'  # print(2)\nprint(3)\n", encoding='utf-8')

    assert [call.replace('\\', '/') for call in printCalls(tmp_path)] == ['MyPackages/module.py:2']


def testThePackageHasNoPrintCalls(srcPath):
    assert printCalls(srcPath) == []


def testTheConsoleOutputOfTheSilentModeIsAllowedOnlyInItsFunction(tmp_path):
    package = tmp_path / 'MyPackages'
    package.mkdir()
    (package / 'SilentRun.py').write_text("def say(text):\n    print(text)\n\ndef other():\n    print(1)\n",
                                          encoding='utf-8')

    assert [call.replace('\\', '/') for call in printCalls(tmp_path)] == ['MyPackages/SilentRun.py:5']
