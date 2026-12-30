# SPDX-License-Identifier: GPL-3.0-or-later
"""No invalid escape sequences in the code.

A backslash that starts no escape sequence in a normal string or docstring (such as
``"\\d"``) gives ``SyntaxWarning: invalid escape sequence`` when Python compiles the
module, and a later version of Python will refuse it. The warning only appears when the
module is compiled, not when a cached ``.pyc`` exists, so a test run may not show it:
every ``.py`` of ``src`` and ``tests`` is compiled here from its text, with the warning
turned into an error.
"""
import warnings
from pathlib import Path

repoDir = Path(__file__).resolve().parents[2]


def invalidEscapes(folders) -> list[str]:
    """Compile every .py of the folders; return 'file:line: message' for each failure."""
    found = []
    for folder in folders:
        for file in sorted(Path(folder).rglob('*.py')):
            with warnings.catch_warnings():
                warnings.simplefilter('error', SyntaxWarning)
                try:
                    compile(file.read_text(encoding='utf-8'), str(file), 'exec')
                except SyntaxError as exc:
                    found.append(f'{file.relative_to(folder)}:{exc.lineno}: {exc.msg}')
    return found


def testTheCheckFindsAnInvalidEscapeSequence(tmp_path):
    (tmp_path / 'module.py').write_text('def f():\n    """Match --#(\\d+)."""\n', encoding='utf-8')
    (tmp_path / 'valid.py').write_text("pattern = r'\\d+'\ntext = '\\\\d'\n", encoding='utf-8')

    found = invalidEscapes([tmp_path])

    assert len(found) == 1
    assert found[0].startswith('module.py:2:')
    assert 'invalid escape sequence' in found[0]


def testTheCodeHasNoInvalidEscapeSequences():
    assert invalidEscapes([repoDir / 'src', repoDir / 'tests']) == []
