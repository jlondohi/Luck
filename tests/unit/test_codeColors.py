# SPDX-License-Identifier: GPL-3.0-or-later
"""No colors written in the code of src/MyPackages: they come from the style profiles or the theme.

Every ``.py`` file is read with ``ast``, so a color in a comment is not counted. A color is a
string that is a hexadecimal color, a ``color:`` declaration or an ``rgb(`` of a stylesheet,
a ``QColor`` built from constants, or a ``Qt.GlobalColor``. The few colors that cannot come
from a profile are listed below with their reason.
"""
import ast
import re
from pathlib import Path

srcDir = Path(__file__).resolve().parents[2] / 'src'

hexColor = re.compile(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})')
cssColor = re.compile(r'color\s*:\s*([^;{}\s][^;{}]*)')

#(file, kind, value): why the color is written in the code
justifiedColors = {
    ('MyTooltip.py', 'hex', '#FF8A80'):
        'default of the optional profile key result-error-pointer, for a profile without it',
    ('MyPlainTextEdit.py', 'hex', '#7FFFA500'):
        'default of the optional profile key editor-multicursor, for a profile without it',
    ('MainWindow.py', 'css', 'transparent'):
        'the fetch button without a color of its own while no query runs',
    ('MySplashScreen.py', 'css', 'transparent'):
        'the container of the splash screen lets its image show through',
    ('MoonChaseController.py', 'GlobalColor', 'transparent'):
        'the empty image on which the shadow of Moon Chase is painted',
    ('dsn_mark_methods.py', 'GlobalColor', 'transparent'):
        'the empty image on which the square of a data source is painted',
    ('MoonChaseController.py', 'QColor', '(0, 0, 0, 255)'):
        'the shadow of Moon Chase: black fading out, over any background',
    ('MoonChaseController.py', 'QColor', '(0, 0, 0, 0)'):
        'the shadow of Moon Chase: black fading out, over any background',
}


def colorsInCode(packageDir) -> set:
    """The colors written in the code of a package, as (file, kind, value)."""
    found = set()
    for file in sorted(Path(packageDir).rglob('*.py')):
        for node in ast.walk(ast.parse(file.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if hexColor.fullmatch(node.value):
                    found.add((file.name, 'hex', node.value))
                for match in cssColor.finditer(node.value):
                    found.add((file.name, 'css', match.group(1).strip()))
                if 'rgb(' in node.value or 'rgba(' in node.value:
                    found.add((file.name, 'rgb', node.value))
            elif isinstance(node, ast.Call) and getattr(node.func, 'id', getattr(node.func, 'attr', None)) == 'QColor' \
                    and node.args and all(isinstance(arg, ast.Constant) for arg in node.args):
                values = tuple(arg.value for arg in node.args)
                found.add((file.name, 'QColor', repr(values[0]) if len(values) == 1 else str(values)))
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Attribute) \
                    and node.value.attr == 'GlobalColor':
                found.add((file.name, 'GlobalColor', node.attr))
    return found


def testTheCheckFindsEachKindOfColor(tmp_path):
    (tmp_path / 'module.py').write_text(
        "a = '#12ab34'  # '#ffffff' in a comment\n"
        "b = f'QPushButton{{ background-color: {color}; }}'\n"
        "c = 'QLabel { color: red; }'\n"
        "d = QColor('yellow')\n"
        "e = QtGui.QColor(1, 2, 3)\n"
        "f = Qt.GlobalColor.white\n"
        "g = 'rgba(0, 0, 0, 0.5)'\n"
        "h = QColor(self.profile['x'])\n", encoding='utf-8')

    assert colorsInCode(tmp_path) == {
        ('module.py', 'hex', '#12ab34'), ('module.py', 'css', 'red'), ('module.py', 'QColor', "'yellow'"),
        ('module.py', 'QColor', '(1, 2, 3)'), ('module.py', 'GlobalColor', 'white'),
        ('module.py', 'rgb', 'rgba(0, 0, 0, 0.5)')}


def testNoColorIsWrittenInTheCode():
    found = colorsInCode(srcDir / 'MyPackages')

    assert found - set(justifiedColors) == set()


def testEveryJustifiedColorIsStillInTheCode():
    #A justification without its color is removed, so that the list stays short
    assert set(justifiedColors) - colorsInCode(srcDir / 'MyPackages') == set()
