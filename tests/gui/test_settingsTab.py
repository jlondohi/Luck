# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings files of the user open, are checked and saved in a tab of the real window.

The window starts with a temporary user folder (``userDataDir``) that holds a copy of the
distributed settings; the message boxes are answered by the tests, so nothing waits for a
click and nothing outside the temporary folder is written.
"""
import pytest
from PyQt6.QtWidgets import QLabel, QMessageBox

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.core.settingsCheck import settingsFiles
from MyPackages.MySyntaxHighlighter import SettingsHighlighter


@pytest.fixture
def answers(monkeypatch):
    """Answers every message box with the next answer given and keeps what each one said."""
    state = {'answers': [], 'shown': []}

    def exec_(box):
        state['shown'].append((box.text(), box.informativeText()))
        return state['answers'].pop(0) if state['answers'] else QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, 'exec', exec_)
    return state


def openFile(window, fileName):
    """Opens `fileName` from the Settings menu and returns its tab data."""
    window.settingsFileActions[fileName].trigger()
    return window.settingsTabs['settingsTab_' + fileName.removesuffix('.yaml')]


def testTheSettingsMenuOffersEverySettingsFile(mainWindow):
    actions = mainWindow.menuEditSettings.actions()

    assert mainWindow.menuEditSettings.menuAction() in mainWindow.menuSettings.actions()
    assert actions == list(mainWindow.settingsFileActions.values())
    assert list(mainWindow.settingsFileActions) == list(settingsFiles)
    assert [action.text() for action in actions] == ['Assistants', 'Templates', 'Shortcuts',
                                                     'Autocompletion words', 'Syntax words']


@pytest.mark.parametrize('fileName', list(settingsFiles))
def testASettingsFileOpensInATabThatIsNotAScript(mainWindow, userDataDir, fileName):
    scripts = dict(mainWindow.tabInfo)
    tabData = openFile(mainWindow, fileName)
    path = userDataDir / 'Settings' / fileName
    index = mainWindow.tabWidget.currentIndex()

    assert mainWindow.tabWidget.tabText(index) == fileName
    assert mainWindow.tabWidget.tabBar().tabToolTip(index) == str(path)
    assert tabData['text_editor'].toPlainText() == path.read_text(encoding='utf-8')
    assert tabData['saved'] is True
    assert isinstance(tabData['text_editor'].highlighter, SettingsHighlighter)
    #Not a script: not in tabInfo, so not in the session, and it cannot run
    assert mainWindow.tabInfo == scripts
    assert mainWindow.current_etlEditor is tabData['text_editor']
    assert not mainWindow.actionRun.isEnabled()
    assert not mainWindow.actionQueryPlan.isEnabled()
    assert not mainWindow.actionComment.isEnabled()


def testTheScriptActionsComeBackOnAScriptTab(mainWindow):
    openFile(mainWindow, 'config_templates.yaml')
    scriptName = mainWindow.current_tabName
    scriptIndex = next(index for index in range(mainWindow.tabWidget.count())
                       if mainWindow.tabWidget.widget(index).objectName() == scriptName)

    mainWindow.tabWidget.setCurrentIndex(scriptIndex)

    assert mainWindow.actionRun.isEnabled()
    assert mainWindow.actionComment.isEnabled()
    assert mainWindow.current_etlEditor is mainWindow.tabInfo[scriptName]['text_editor']


def testOpeningAnOpenFileShowsItsTab(mainWindow):
    openFile(mainWindow, 'config_assistant.yaml')
    count = mainWindow.tabWidget.count()
    mainWindow.tabWidget.setCurrentIndex(0)

    openFile(mainWindow, 'config_assistant.yaml')

    assert mainWindow.tabWidget.count() == count
    assert mainWindow.tabWidget.currentWidget().objectName() == 'settingsTab_config_assistant'


def testATextWithProblemsIsNotSaved(mainWindow, userDataDir, answers):
    tabData = openFile(mainWindow, 'config_shortcut.yaml')
    path = userDataDir / 'Settings' / 'config_shortcut.yaml'
    before = path.read_bytes()
    lines = tabData['text_editor'].toPlainText().split('\n')
    lineNumber = next(number for number, line in enumerate(lines, 1) if line.strip().startswith('new:'))
    lines[lineNumber - 1] = lines[lineNumber - 1].split(':')[0] + ': Ctrl+Nothing'
    tabData['text_editor'].setPlainText('\n'.join(lines))

    assert mainWindow.savingChanges('') is False

    assert path.read_bytes() == before
    assert tabData['saved'] is False
    text, details = answers['shown'][-1]
    assert 'config_shortcut.yaml' in text
    assert f'Line {lineNumber}: Ctrl+Nothing is not a valid shortcut' in details
    assert tabData['text_editor'].textCursor().blockNumber() == lineNumber - 1


def testAMissingKeyIsNotSaved(mainWindow, userDataDir, answers):
    tabData = openFile(mainWindow, 'config_syntax_list.yaml')
    path = userDataDir / 'Settings' / 'config_syntax_list.yaml'
    before = path.read_bytes()
    tabData['text_editor'].setPlainText('Other:\n  - word\n')

    assert mainWindow.saveSettingsTab('settingsTab_config_syntax_list') is False

    assert path.read_bytes() == before
    assert 'is missing' in answers['shown'][-1][1]


def testAValidTextIsSavedToTheSettingsFile(mainWindow, userDataDir, answers):
    tabData = openFile(mainWindow, 'config_templates.yaml')
    path = userDataDir / 'Settings' / 'config_templates.yaml'
    text = tabData['text_editor'].toPlainText() + '\nCount rows: SELECT COUNT(*) FROM {table}\n'
    tabData['text_editor'].setPlainText(text)
    assert tabData['saved'] is False

    assert mainWindow.savingChanges('') is True

    assert path.read_text(encoding='utf-8') == text
    assert tabData['saved'] is True
    assert answers['shown'] == []
    assert mainWindow.lbl_status.text() == 'config_templates.yaml saved and applied.'
    assert not list(path.parent.glob('*.tmp'))


def testRestoreThisFileGivesBackTheDistributedFile(mainWindow, srcPath, userDataDir, answers):
    from MyPackages.AppPaths import AppPaths
    path = userDataDir / 'Settings' / 'config_assistant.yaml'
    path.write_text('Mine: SELECT 1\n', encoding='utf-8')
    tabData = openFile(mainWindow, 'config_assistant.yaml')
    distributed = AppPaths(srcPath).settingsDir / 'config_assistant.yaml'
    answers['answers'] = [QMessageBox.StandardButton.Yes]

    assert mainWindow.restoreSettingsFile('settingsTab_config_assistant') is True

    assert path.read_bytes() == distributed.read_bytes()
    assert tabData['text_editor'].toPlainText() == path.read_text(encoding='utf-8')
    assert tabData['saved'] is True


def testRestoreThisFileAsksFirst(mainWindow, userDataDir, answers):
    path = userDataDir / 'Settings' / 'config_assistant.yaml'
    path.write_text('Mine: SELECT 1\n', encoding='utf-8')
    openFile(mainWindow, 'config_assistant.yaml')
    answers['answers'] = [QMessageBox.StandardButton.No]

    assert mainWindow.restoreSettingsFile('settingsTab_config_assistant') is False

    assert path.read_text(encoding='utf-8') == 'Mine: SELECT 1\n'


def tabIndex(window, tabName):
    """Returns the index of the tab whose page is `tabName`."""
    return next(index for index in range(window.tabWidget.count())
                if window.tabWidget.widget(index).objectName() == tabName)


def testClosingAnUnsavedSettingsTabAsks(mainWindow, userDataDir, answers):
    tabData = openFile(mainWindow, 'config_templates.yaml')
    tabData['text_editor'].insertPlainText('# note\n')
    before = (userDataDir / 'Settings' / 'config_templates.yaml').read_bytes()

    answers['answers'] = [QMessageBox.StandardButton.Cancel]
    mainWindow.closeTab(tabIndex(mainWindow, 'settingsTab_config_templates'))
    assert 'settingsTab_config_templates' in mainWindow.settingsTabs

    answers['answers'] = [QMessageBox.StandardButton.Discard]
    mainWindow.closeTab(tabIndex(mainWindow, 'settingsTab_config_templates'))
    assert 'settingsTab_config_templates' not in mainWindow.settingsTabs
    assert (userDataDir / 'Settings' / 'config_templates.yaml').read_bytes() == before
    assert all(mainWindow.tabWidget.widget(index).objectName() != 'settingsTab_config_templates'
               for index in range(mainWindow.tabWidget.count()))


def testClosingASavedSettingsTabDoesNotAsk(mainWindow, answers):
    openFile(mainWindow, 'config_templates.yaml')

    mainWindow.closeTab(tabIndex(mainWindow, 'settingsTab_config_templates'))

    assert mainWindow.settingsTabs == {}
    assert answers['shown'] == []


def testClosingLuckAsksForAnUnsavedSettingsTab(mainWindow, answers):
    tabData = openFile(mainWindow, 'config_templates.yaml')
    tabData['text_editor'].insertPlainText('# note\n')

    answers['answers'] = [QMessageBox.StandardButton.Cancel]
    mainWindow.close()
    assert mainWindow.isVisible()

    answers['answers'] = [QMessageBox.StandardButton.Discard]
    mainWindow.close()
    assert not mainWindow.isVisible()


@pytest.mark.parametrize('fileName', list(settingsFiles))
def testEveryDistributedFileCanBeSavedAsItIs(mainWindow, answers, fileName):
    openFile(mainWindow, fileName)

    assert mainWindow.saveSettingsTab('settingsTab_' + fileName.removesuffix('.yaml')) is True
    assert answers['shown'] == []


def testAShortcutKeptByTheEditorIsNotSaved(mainWindow, userDataDir, answers):
    tabData = openFile(mainWindow, 'config_shortcut.yaml')
    path = userDataDir / 'Settings' / 'config_shortcut.yaml'
    before = path.read_bytes()
    lines = tabData['text_editor'].toPlainText().split('\n')
    lineNumber = next(number for number, line in enumerate(lines, 1) if line.strip().startswith('new:'))
    lines[lineNumber - 1] = lines[lineNumber - 1].split(':')[0] + ': Ctrl+C'
    tabData['text_editor'].setPlainText('\n'.join(lines))

    assert mainWindow.saveSettingsTab('settingsTab_config_shortcut') is False

    assert path.read_bytes() == before
    assert f'Line {lineNumber}: Ctrl+C is kept by the editor' in answers['shown'][-1][1]


# --- Applying a saved file without a restart ----------------------------------------------

def replaceLine(tabData, start, newLine):
    """Replaces the first line of the tab that starts with `start` (after its indentation)."""
    lines = tabData['text_editor'].toPlainText().split('\n')
    index = next(number for number, line in enumerate(lines) if line.strip().startswith(start))
    indent = lines[index][:len(lines[index]) - len(lines[index].lstrip())]
    lines[index] = indent + newLine
    tabData['text_editor'].setPlainText('\n'.join(lines))


def appendText(tabData, text):
    tabData['text_editor'].setPlainText(tabData['text_editor'].toPlainText().rstrip('\n') + '\n' + text)


def testANewShortcutWorksAtOnce(mainWindow, answers):
    from PyQt6.QtGui import QKeySequence, QShortcut
    tabData = openFile(mainWindow, 'config_shortcut.yaml')
    pointerShortcuts = len(mainWindow.findChildren(QShortcut))
    replaceLine(tabData, 'new:', 'new: Ctrl+Alt+7')
    replaceLine(tabData, 'profile:', 'profile: Ctrl+Alt+6')
    replaceLine(tabData, 'downloads:', 'downloads: Ctrl+Alt+8')

    assert mainWindow.saveSettingsTab('settingsTab_config_shortcut') is True

    assert mainWindow.actionNew.shortcut() == QKeySequence('Ctrl+Alt+7')
    assert mainWindow.pointerShortcuts['profile'].key() == QKeySequence('Ctrl+Alt+6')
    assert len(mainWindow.findChildren(QShortcut)) == pointerShortcuts
    assert mainWindow.fm_title.bt_downloads.shortcut() == QKeySequence('Ctrl+Alt+8')
    assert mainWindow.fm_title.bt_downloads.toolTip().endswith('(Ctrl+Alt+8)')
    assert 'shortcuts when it opens again' in mainWindow.lbl_status.text()
    assert answers['shown'] == []


def testANewAssistantAndTemplateAreInTheirMenusAtOnce(mainWindow):
    assistants = openFile(mainWindow, 'config_assistant.yaml')
    appendText(assistants, 'Luck rows: SELECT * FROM {table} LIMIT 7\n')
    assert mainWindow.saveSettingsTab('settingsTab_config_assistant') is True
    templates = openFile(mainWindow, 'config_templates.yaml')
    appendText(templates, 'Luck template: SELECT 1 ;\n')
    assert mainWindow.saveSettingsTab('settingsTab_config_templates') is True

    assistantTexts = [action.text() for action in mainWindow.menuAssistant.actions() if not action.isSeparator()]
    templateTexts = [action.text() for action in mainWindow.menuTemplates.actions() if not action.isSeparator()]
    assert assistantTexts[:5] == [action.text() for action in (
        mainWindow.actionRun, mainWindow.actionRunSelected, mainWindow.actionRunAll,
        mainWindow.actionRunAbove, mainWindow.actionRunBelow)]
    assert assistantTexts[5:] == list(mainWindow.list_assist.index)
    assert 'Luck rows' in assistantTexts
    assert templateTexts == list(mainWindow.list_tmplts.index)
    assert 'Luck template' in templateTexts
    assert mainWindow.list_assist.index['Luck rows'] == 'SELECT * FROM {table} LIMIT 7'


def testANewAutocompletionWordIsSuggestedInEveryTab(mainWindow):
    mainWindow.newScriptTab()
    tabData = openFile(mainWindow, 'config_autocomplete_list.yaml')
    replaceLine(tabData, 'levelOne:', 'levelOne:\n- luckwolfdog')

    assert mainWindow.saveSettingsTab('settingsTab_config_autocomplete_list') is True

    assert 'luckwolfdog' in mainWindow.completionModel.stringList()
    editors = [data['text_editor'] for data in mainWindow.tabInfo.values()]
    assert len(editors) == 2
    assert all('luckwolfdog' in editor.levelOne for editor in editors)
    assert all(editor.completer.model() is mainWindow.completionModel for editor in editors)


def testANewSyntaxWordIsColoredInEveryTab(mainWindow):
    mainWindow.newScriptTab()
    editors = [data['text_editor'] for data in mainWindow.tabInfo.values()]
    for editor in editors:
        editor.setPlainText('SELECT luckwolfdog FROM t')
        editor.highlighter.rehighlight()

    def colorOfWord(editor):
        block = editor.document().firstBlock()
        for formatRange in block.layout().formats():
            if formatRange.start <= 7 < formatRange.start + formatRange.length:
                return formatRange.format.foreground().color().name()
        return None

    assert all(colorOfWord(editor) is None for editor in editors)
    tabData = openFile(mainWindow, 'config_syntax_list.yaml')
    replaceLine(tabData, 'command_format:', 'command_format:\n- LUCKWOLFDOG')

    assert mainWindow.saveSettingsTab('settingsTab_config_syntax_list') is True

    expected = editors[0].highlighter.myFormat('command_format', True).foreground().color().name()
    assert [colorOfWord(editor) for editor in editors] == [expected, expected]


def testAFileThatCannotBeReadAgainKeepsThePreviousValues(mainWindow, answers, monkeypatch):
    previous = mainWindow.list_assist.index
    tabData = openFile(mainWindow, 'config_assistant.yaml')
    appendText(tabData, 'Luck rows: SELECT 7\n')
    monkeypatch.setattr(mainWindow.list_assist, 'load', lambda *args: False)

    assert mainWindow.saveSettingsTab('settingsTab_config_assistant') is True

    assert mainWindow.list_assist.index is previous
    assert 'Luck rows' not in [action.text() for action in mainWindow.menuAssistant.actions()]
    assert 'could not read it again' in answers['shown'][-1][0]


def testRestoreThisFileIsAppliedAtOnce(mainWindow, userDataDir, answers):
    path = userDataDir / 'Settings' / 'config_templates.yaml'
    path.write_text('Mine: SELECT 1\n', encoding='utf-8')
    mainWindow.list_tmplts.load()
    from MyPackages.utils.create_menus import fillAssistantMenus
    fillAssistantMenus(mainWindow)
    openFile(mainWindow, 'config_templates.yaml')
    answers['answers'] = [QMessageBox.StandardButton.Yes]

    assert mainWindow.restoreSettingsFile('settingsTab_config_templates') is True

    templateTexts = [action.text() for action in mainWindow.menuTemplates.actions() if not action.isSeparator()]
    assert 'Mine' not in templateTexts
    assert templateTexts == list(mainWindow.list_tmplts.index)


def testThePathIsReadInTheColorsOfTheTheme(mainWindow):
    """Its text took the color of the system: black on the dark theme with a light system."""
    openFile(mainWindow, 'config_templates.yaml')
    label = mainWindow.findChild(QLabel, 'settingsPath')
    label.ensurePolished()
    described = mainWindow.findChild(QLabel, 'lbl_tableDescribe')
    described.ensurePolished()

    assert label.palette().windowText().color() == described.palette().windowText().color()
    assert label.palette().windowText().color().lightness() > 150
