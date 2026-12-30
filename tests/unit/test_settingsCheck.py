# SPDX-License-Identifier: GPL-3.0-or-later
"""The check of the settings files before a settings tab writes them, without Qt."""
from pathlib import Path

import pytest
import yaml

from MyPackages.core.settingsCheck import SettingsProblem, checkSettingsText, settingsFiles

settingsDir = Path(__file__).resolve().parents[2] / 'src' / 'resources' / 'settings'


def problems(fileName, text, requiredKeys=(), checkShortcut=None):
    return [(problem.line, problem.problem, problem.detail)
            for problem in checkSettingsText(fileName, text, requiredKeys, checkShortcut)]


@pytest.mark.parametrize('fileName', list(settingsFiles))
def testTheDistributedFilesHaveNoProblems(fileName):
    text = (settingsDir / fileName).read_text(encoding='utf-8')
    keys = tuple(yaml.safe_load(text))

    assert checkSettingsText(fileName, text, keys) == []


def testATextThatIsNotYamlGivesItsLine():
    found = problems('config_templates.yaml', 'One: SELECT 1\nTwo: [unclosed\nThree: x\n')

    assert len(found) == 1
    assert found[0][1] == 'yaml'
    assert found[0][0] >= 2


@pytest.mark.parametrize('text, expected', [
    ('', [(1, 'empty', '')]),
    ('# only a comment\n', [(1, 'empty', '')]),
    ('- a\n- b\n', [(1, 'not-mapping', '')]),
])
def testTheFileMustBeAMapping(text, expected):
    assert problems('config_assistant.yaml', text) == expected


def testARepeatedKeyIsAProblem():
    assert problems('config_templates.yaml', 'One: a\nTwo: b\nOne: c\n') == [(3, 'repeated-key', 'One')]


def testAMissingKeyIsAProblem():
    assert problems('config_syntax_list.yaml', 'Others:\n  - a\n', ('Others', 'Bloques')) == [
        (1, 'missing-key', 'Bloques')]


def testTheTextsMustBeTexts():
    assert problems('config_assistant.yaml', 'One: SELECT 1\nTwo:\n  - a\n') == [(3, 'not-text', 'Two')]


def testTheWordListsMustBeListsOfWords():
    text = 'Words:\n  - a\n  - [b]\nOther: text\n'

    assert problems('config_autocomplete_list.yaml', text) == [(3, 'not-word', 'Words'), (4, 'not-list', 'Other')]


def testTheShortcutSectionsHoldShortcuts():
    text = 'file:\n  new: Ctrl+N\n  open: [Ctrl+O]\nedit: Ctrl+E\n'

    assert problems('config_shortcut.yaml', text) == [(3, 'not-text', 'file.open'), (4, 'not-section', 'edit')]


def testAShortcutGivenTwiceIsAProblem():
    text = 'file:\n  new: Ctrl+N\nedit:\n  next: ctrl + n\n'

    assert problems('config_shortcut.yaml', text) == [(4, 'repeated-shortcut', 'ctrl + n (file.new)')]


def testTwoPartsOfTheWindowMayShareAShortcutOfTheirContextMenus():
    #Each key works only while its part has the focus
    text = 'tree:\n  copy: Ctrl+K\nresult-table:\n  copy-value: Ctrl+K\nparams:\n  copy: Ctrl+K\n'

    assert problems('config_shortcut.yaml', text) == []


def testAShortcutGivenTwiceInOnePartOfTheWindowIsAProblem():
    #The result table and the status table are the same part
    text = 'result-table:\n  copy-value: Ctrl+K\nstatus-table:\n  stop: Ctrl+K\ntree:\n  copy: Ctrl+M\n  update: Ctrl+M\n'

    assert problems('config_shortcut.yaml', text) == [(4, 'repeated-shortcut', 'Ctrl+K (result-table.copy-value)'),
                                                      (7, 'repeated-shortcut', 'Ctrl+M (tree.copy)')]


def testAShortcutOfTheWindowCannotBeGivenToAContextMenu():
    text = 'file:\n  new: Ctrl+N\ntree:\n  copy: Ctrl+N\nparams:\n  open: Ctrl+P\nedit:\n  next: Ctrl+P\n'

    assert problems('config_shortcut.yaml', text) == [(4, 'repeated-shortcut', 'Ctrl+N (file.new)'),
                                                      (8, 'repeated-shortcut', 'Ctrl+P (params.open)')]


def testTheButtonsShownOneAtATimeShareTheirShortcut():
    text = 'buttons:\n  lighter: F11\n  darker: F11\n  panelize: F12\n  expand: F12\n'

    assert problems('config_shortcut.yaml', text) == []


def testThePatternsOfTheHeaderAreNotShortcuts():
    text = 'header:\n  file: Alt+{}\n  edit: Alt+{}\n'

    assert problems('config_shortcut.yaml', text, checkShortcut=lambda value: 'invalid-shortcut') == []


def testTheQtCheckOfEachShortcutIsUsed():
    text = 'file:\n  new: Ctrl+N\n  open: Ctrl+Nothing\n'

    found = problems('config_shortcut.yaml', text,
                     checkShortcut=lambda value: 'invalid-shortcut' if 'Nothing' in value else '')

    assert found == [(3, 'invalid-shortcut', 'Ctrl+Nothing')]


def testAnEmptyShortcutLeavesTheActionWithoutOne():
    assert problems('config_shortcut.yaml', 'file:\n  new:\n  open: ""\n') == []


def testTheProblemsAreInTheOrderOfTheLines():
    found = checkSettingsText('config_templates.yaml', 'A:\n  - x\nB: b\nA: c\n')

    assert found == sorted(found, key=lambda problem: problem.line)
    assert all(isinstance(problem, SettingsProblem) for problem in found)
