# SPDX-License-Identifier: GPL-3.0-or-later
"""The parameters declared inside a script (``-- PARAMS: {...}``), read when it is opened."""
import subprocess
import sys

import pytest

from MyPackages.utils.plain_text_edit_methods import scriptParameters
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def openedParameters(window, path, text):
    path.write_text(text, encoding='utf-8')
    window.newScriptTab(str(path))
    return window.tabInfo[window.tabWidget.currentWidget().objectName()]['dict_paramsEtl']


@pytest.mark.parametrize('text, expected', [
    ('-- PARAMS: {"{a}": "1"}\nselect 1', {'{a}': '1'}),
    ('--param:{"{a}":"1","{b}":"2"}\nselect 1', {'{a}': '1', '{b}': '2'}),
    ('--param:{\n  "{a}" : "1",\n  "{b}" : "2"\n}\nselect 1', {'{a}': '1', '{b}': '2'}),
    ('--param:{"{a}":"say \\"yes\\", now","{b}":"}"}\nselect 1', {'{a}': 'say "yes", now', '{b}': '}'}),
    #The last declaration is the one used
    ('--param:{"{a}":"1"}\nselect 1;\n--param:{"{a}":"2"}', {'{a}': '2'}),
    #One that JSON does not accept, or that is not complete, gives no values: only the names in the text
    ('--param:{"{a}":"1",}\nselect 1', {'{a}': ''}),
    ('--param:{"{a}":"1"\nselect 1', {'{a}': ''}),
    ('select 1', {}),
])
def testTheParametersOfAScriptAreRead(mainWindow, tmp_path, text, expected):
    assert openedParameters(mainWindow, tmp_path / 'script.sql', text) == expected


@pytest.mark.parametrize('text', [
    '--param:{' + ','.join(f'"{{p{number}}}":"v{number}"' for number in range(1000)) + '\nselect 1',
    '--param:{"' + '{|}":""' * 1000,
    '--param:{"' + '"{|}":"' * 1000,
], ids=['ordinary', 'emptyValues', 'openValues'])
def testADeclarationWithoutItsClosingBraceIsReadAtOnce(text):
    """In its own process: a search that does not end would stop the whole suite."""
    script = ('import re, sys; pattern, flags = sys.argv[1], int(sys.argv[2]); '
              'print(len(re.compile(pattern, flags).findall(sys.stdin.read())))')
    result = subprocess.run([sys.executable, '-c', script, scriptParameters.pattern, str(scriptParameters.flags)],
                            input=text, capture_output=True, text=True, timeout=20)

    assert result.stdout.strip() == '0', result.stderr
