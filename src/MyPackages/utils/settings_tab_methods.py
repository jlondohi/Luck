# SPDX-License-Identifier: GPL-3.0-or-later
"""
Editing the settings files of the user in a tab of the main window (Settings > Edit settings):
the assistants, the templates, the shortcuts and the word lists of the autocompletion and of
the syntax. The text is checked before it is written (``MyPackages.core.settingsCheck``), so a
file that LUCK cannot read is never saved; a saved or restored file is read again and applied at
once, without a restart (``applySettingsFile``).
A settings tab is not a script: it is not in ``tabInfo`` or in the session, and the actions
that run, plan or transform SQL are disabled while it is shown. Its functions are bound to
``MainWindow`` as methods, so they take the window as ``self``.
"""
import logging
from functools import partial
from pathlib import Path
import yaml
#Importing PyQt6 packages
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QFontMetrics, QKeySequence, QTextCursor
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget
from MyPackages.MyPlainTextEdit import MyPlainTextEdit
from MyPackages.MySyntaxHighlighter import MySyntaxHighlighter, SettingsHighlighter
from MyPackages.core.settingPacks import restoreInherited
from MyPackages.core.settingsCheck import checkSettingsText, settingsFiles
from MyPackages.utils.file_methods import copyDistributedFile, readScript
from MyPackages.utils.create_menus import fillAssistantMenus
from MyPackages.utils.tabs_methods import showSaveError, writeScript

#Prefix of the object name of the page of a settings tab, followed by the name of the file
##without its extension
settingsTabPrefix = 'settingsTab_'


#Function to know the actions that work on SQL scripts only
def scriptOnlyActions(self, *args) -> tuple:
    """
    Returns the actions of the window that run, plan, transform or save SQL scripts and
    their parameters: they are disabled while a settings tab is shown.

    Returns:
        tuple[QAction]: The actions.
    """
    return (self.actionRun, self.actionRunSelected, self.actionRunAll, self.actionRunAbove,
            self.actionRunBelow, self.actionScheduleRun, self.actionQueryPlan, self.actionQueryResults, self.actionComment,
            self.actionSuperComment, self.actionUppercase, self.actionSaveAs, self.actionReload,
            self.actionShowAssistant, self.actionShowTemplates, self.actionOpenP, self.actionOpenBlockP,
            self.actionSaveP, self.actionSaveAsP, self.actionPrevQuery, self.actionNextQuery,
            self.actionPrevBlock, self.actionNextBlock)


#Function to know if a tab is a settings tab
def isSettingsTab(self, tab_name, *args) -> bool:
    """
    Returns True when `tab_name` is the object name of the page of an open settings tab.

    Args:
        tab_name (str): The object name of the page of a tab.
    """
    return tab_name in self.settingsTabs


#Function to know if the tab shown is a settings tab
def isSettingsTabShown(self, *args) -> bool:
    """Returns True when the tab shown is a settings tab."""
    page = self.tabWidget.currentWidget() if self.tabWidget else None
    return page is not None and self.isSettingsTab(page.objectName())


#Function to enable the actions of the scripts according to the tab shown
def updateSettingsTabActions(self, *args):
    """
    Disables the actions of the SQL scripts (``scriptOnlyActions``) while a settings tab is
    shown, and enables them again for the other tabs.
    """
    enabled = not self.isSettingsTabShown()
    for action in scriptOnlyActions(self):
        action.setEnabled(enabled)


#Function to know the distributed file of a settings file
def distributedSettingsFile(self, fileName, *args) -> Path:
    """
    Returns the settings file `fileName` distributed with LUCK.

    Args:
        fileName (str): The name of the file, one of ``settingsFiles``.
    """
    return Path(self.paths.settingsDir) / fileName


#Function to know the settings file of the user
def userSettingsFile(self, fileName, *args) -> Path:
    """
    Returns the settings file `fileName` of the user, the one that LUCK reads when it starts.

    Args:
        fileName (str): The name of the file, one of ``settingsFiles``.
    """
    return Path(self.UserDataDir) / 'Settings' / fileName


#Function to open a settings file in a tab
def openSettingsFile(self, fileName, *args):
    """
    Opens the settings file `fileName` of the user in a settings tab, or shows its tab when it
    is already open. The tab has the editor of LUCK, with the YAML highlighting, the path of
    the file and the button that restores the distributed file.

    Args:
        fileName (str): The name of the file, one of ``settingsFiles``.
    """
    tab_name = settingsTabPrefix + Path(fileName).stem
    if tab_name in self.settingsTabs:
        for index in range(self.tabWidget.count()):
            if self.tabWidget.widget(index).objectName() == tab_name:
                self.tabWidget.setCurrentIndex(index)
                return
    path = self.userSettingsFile(fileName)
    try:
        text = readScript(str(path))
    except OSError as exc:
        logging.warning(f'The settings file {path} could not be opened: {exc}')
        showSaveError(self, exc, str(path))
        return

    page = QWidget()
    page.setObjectName(tab_name)
    layoutPage = QVBoxLayout()
    layoutPage.setContentsMargins(0, 0, 0, 0)
    page.setLayout(layoutPage)
    #The path of the file, when the changes apply and the restore of the distributed file
    bar = QWidget()
    layoutBar = QHBoxLayout()
    layoutBar.setContentsMargins(6, 2, 6, 2)
    bar.setLayout(layoutBar)
    pathLabel = QLabel(f"{path}  ·  {self.i18nNes('settings', 'tab', 'applies-now')}")
    pathLabel.setObjectName('settingsPath')
    pathLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    restoreButton = QPushButton(self.i18nNes('settings', 'tab', 'restore-file'))
    restoreButton.setObjectName('settingsRestore')
    restoreButton.setToolTip(self.i18nNes('settings', 'tab', 'restore-file-tip'))
    restoreButton.clicked.connect(partial(self.restoreSettingsFile, tab_name))
    layoutBar.addWidget(pathLabel, 1)
    layoutBar.addWidget(restoreButton)
    layoutPage.addWidget(bar)

    #The editor of LUCK, with the YAML highlighting instead of the SQL one
    editor = MyPlainTextEdit(self.syntaxList, self.autoCompleteList, self.appContext)
    editor.highlighter.setDocument(None)
    editor.highlighter = SettingsHighlighter(editor.document(), self.appContext)
    editor.setObjectName(f'settingsEditor_{Path(fileName).stem}')
    editor.totalLinesText.connect(self.bt_totalLines.setText)
    editor.lineBlockText.connect(self.bt_lineBlock.setText)
    editor.changeWrapMode(self.cfg_session.index.get('worldWrap'))
    editor.setStyleSheet(self.dict_styledSheets['MyPlainTextEdit'])
    font = self.cfg_session.index.get('prede_font')
    qfont = QFont(font['editor-font'], font['editor-size'])
    editor.setFont(qfont)
    editor.setTabStopDistance(QFontMetrics(qfont).horizontalAdvance(' ' * self.cfg_session.index.get('tab-spaces')))
    editor.setPlainText(text)
    editor.document().setModified(False)
    editor.textModified.connect(partial(self.markSettingsUnsaved, tab_name))
    layoutPage.addWidget(editor)

    self.settingsTabs[tab_name] = {'text_editor': editor, 'file': fileName, 'path': path, 'saved': True}
    index = self.tabWidget.addTab(page, fileName)
    self.createCustomCloseButton(index)
    self.tabWidget.setCurrentIndex(index)
    self.updateTabTooltips()
    self.updateTabIcons()
    editor.setFocus()


#Function linked to a change of text in a settings tab
def markSettingsUnsaved(self, tab_name, *args):
    """
    Marks the settings tab `tab_name` as not saved and updates the icons of the tabs.

    Args:
        tab_name (str): The object name of the page of the settings tab.
    """
    tab_data = self.settingsTabs.get(tab_name)
    if tab_data is not None and tab_data['saved']:
        tab_data['saved'] = False
        self.updateTabIcons()


#Function to check a shortcut with Qt
def shortcutProblem(shortcut, reserved=(), *args) -> str:
    """
    Returns the problem of a shortcut: 'invalid-shortcut' when Qt does not read it as a key
    sequence (a name of a key or of a modifier that does not exist), 'reserved-shortcut' when
    it is a key of one stroke that the editor keeps for itself (the action would never get it
    in the editor), or '' when it is valid.

    Args:
        shortcut (str): The shortcut, as written in ``config_shortcut.yaml``.
        reserved (iterable): The keys the editor keeps, as pairs of modifiers and key
            (``MyPlainTextEdit.reservedShortcuts``).
    """
    sequence = QKeySequence.fromString(shortcut, QKeySequence.SequenceFormat.PortableText)
    written = sequence.toString(QKeySequence.SequenceFormat.PortableText)
    if sequence.isEmpty() or written.replace(' ', '').lower() != shortcut.replace(' ', '').lower():
        return 'invalid-shortcut'
    if sequence.count() == 1:
        combination = sequence[0]
        modifiers, key = combination.keyboardModifiers(), combination.key()
        if any(modifiers == keptModifiers and key == keptKey for keptModifiers, keptKey in reserved):
            return 'reserved-shortcut'
    return ''


#Function to know the keys that a settings file must keep
def requiredSettingsKeys(self, fileName, *args) -> tuple:
    """
    Returns the keys of the top level of the distributed file `fileName` that the file of the
    user must keep: those of the shortcuts and of the word lists, which LUCK reads by name. The
    assistants and the templates are free. A distributed file that cannot be read gives none.

    Args:
        fileName (str): The name of the file, one of ``settingsFiles``.
    """
    if settingsFiles.get(fileName) == 'texts':
        return ()
    try:
        content = yaml.safe_load(readScript(str(self.distributedSettingsFile(fileName))))
    except (OSError, yaml.YAMLError) as exc:
        logging.warning(f'The distributed settings file {fileName} could not be read: {exc}')
        return ()
    return tuple(content) if isinstance(content, dict) else ()


#Function to show the problems of a settings file
def showSettingsProblems(self, tab_name, problems, *args):
    """
    Tells the user why the settings tab `tab_name` was not saved, one line per problem, and
    puts the cursor on the line of the first one.

    Args:
        tab_name (str): The object name of the page of the settings tab.
        problems (list[SettingsProblem]): The problems found.
    """
    tab_data = self.settingsTabs[tab_name]
    lines = [self.i18nNes('settings', 'tab', 'line').format(
                problem.line, self.i18nNes('settings', 'tab', 'problems', problem.problem).format(problem.detail))
             for problem in problems]
    editor = tab_data['text_editor']
    block = editor.document().findBlockByLineNumber(max(problems[0].line - 1, 0))
    if block.isValid():
        cursor = editor.textCursor()
        cursor.setPosition(block.position())
        editor.setTextCursor(cursor)
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('settings', 'tab', 'check-title'))
    msg.setText(self.i18nNes('settings', 'tab', 'check-intro').format(tab_data['file']))
    msg.setInformativeText('\n'.join(lines))
    msg.exec()


#Function to save a settings tab
def saveSettingsTab(self, tab_name, *args) -> bool:
    """
    Writes the text of the settings tab `tab_name` to the settings file of the user, after
    checking it: with problems, nothing is written and they are shown. A written file is applied
    at once (``applySettingsFile``). The file is written as
    a script (``writeScript``): in UTF-8, through a temporary file, so a failed save keeps the
    previous one.

    Args:
        tab_name (str): The object name of the page of the settings tab.

    Returns:
        bool: True when the file was written.
    """
    tab_data = self.settingsTabs[tab_name]
    text = tab_data['text_editor'].toPlainText()
    reserved = tab_data['text_editor'].reservedShortcuts
    problems = checkSettingsText(tab_data['file'], text, self.requiredSettingsKeys(tab_data['file']),
                                 partial(shortcutProblem, reserved=reserved))
    if problems:
        self.showSettingsProblems(tab_name, problems)
        return False
    try:
        tab_data['path'].parent.mkdir(parents=True, exist_ok=True)
        writeScript(str(tab_data['path']), text)
    except OSError as exc:
        showSaveError(self, exc, str(tab_data['path']))
        return False
    tab_data['saved'] = True
    self.updateTabIcons()
    logging.info(f"Settings file saved: {tab_data['path']}")
    self.applySettingsFile(tab_data['file'])
    return True


#Function to restore one settings file
def restoreSettingsFile(self, tab_name, *args) -> bool:
    """
    Replaces the settings file of the tab `tab_name` by the distributed one, on disk and in the
    tab, after the user confirms it, and applies it at once (``applySettingsFile``).

    Args:
        tab_name (str): The object name of the page of the settings tab.

    Returns:
        bool: True when the file was restored.
    """
    tab_data = self.settingsTabs[tab_name]
    fileName = tab_data['file']
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('settings', 'tab', 'restore-file'))
    msg.setText(self.i18nNes('settings', 'tab', 'restore-file-confirm').format(fileName))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    if msg.exec() != QMessageBox.StandardButton.Yes:
        return False
    try:
        copyDistributedFile(self.paths.settingsDir, tab_data['path'].parent, fileName)
        restoreInherited(tab_data['path'].parent, fileName)
        text = readScript(str(tab_data['path']))
    except OSError as exc:
        logging.error(f"The settings file {tab_data['path']} could not be restored: {exc}")
        error = QMessageBox(self)
        error.setStyleSheet(self.dict_styledSheets['QMessageBox'])
        error.setWindowIcon(self.icon)
        error.setIcon(QMessageBox.Icon.Critical)
        error.setWindowTitle(self.i18nNes('settings', 'tab', 'restore-file'))
        error.setText(self.i18nNes('settings', 'tab', 'restore-file-failed').format(fileName))
        error.setInformativeText(str(exc))
        error.exec()
        return False
    editor = tab_data['text_editor']
    editor.setPlainText(text)
    editor.moveCursor(QTextCursor.MoveOperation.Start)
    tab_data['saved'] = True
    self.updateTabIcons()
    logging.info(f"Settings file restored: {tab_data['path']}")
    self.applySettingsFile(fileName)
    return True


#The settings handler of the window for each settings file
settingsHandlers = {
    'config_assistant.yaml': 'list_assist',
    'config_templates.yaml': 'list_tmplts',
    'config_shortcut.yaml': 'cfg_shortcut',
    'config_autocomplete_list.yaml': 'autoCompleteList',
    'config_syntax_list.yaml': 'syntaxList',
}


#Function to apply a settings file to the running LUCK
def applySettingsFile(self, fileName, *args) -> bool:
    """
    Reads the settings file `fileName` again and applies it to the running LUCK, without a
    restart. The file is read into the handler the window already uses (``settingsHandlers``),
    so every part that keeps that handler sees the new values; then what was built from it at
    start is built again:

    - assistants and templates: their menus, with their shortcuts (``fillAssistantMenus``);
    - shortcuts: the shortcuts of the main window (``setShortcuts``) and the tooltips of its
      title bar; a window of results already open takes them when it opens again;
    - autocompletion words: the words of every editor and the completion of the window
      (``refreshCompletionWords``);
    - syntax words: the SQL highlighting rules of every editor, which are colored again.

    When the file cannot be read, the previous values stay and the user is told.

    Args:
        fileName (str): The name of the file, one of ``settingsFiles``.

    Returns:
        bool: True when the file was applied.
    """
    handler = getattr(self, settingsHandlers[fileName])
    previous = handler.index
    if not handler.load() or not isinstance(handler.index, dict):
        handler.index = previous
        logging.error(f'The settings file {fileName} was saved but could not be applied')
        msg = QMessageBox(self)
        msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle(self.i18nNes('settings', 'tab', 'check-title'))
        msg.setText(self.i18nNes('settings', 'tab', 'apply-failed').format(fileName))
        msg.exec()
        return False
    kind = settingsFiles[fileName]
    if kind == 'texts':
        fillAssistantMenus(self)
    elif kind == 'shortcuts':
        self.setShortcuts()
        self.fm_title.updateShortcutTooltips()
    elif fileName == 'config_autocomplete_list.yaml':
        for editor in self.centralWidget().findChildren(MyPlainTextEdit):
            editor.levelOne = handler.index.get('levelOne')
        self.refreshCompletionWords()
    else:
        profileName = self.cfg_session.index.get('internal_profile')
        for editor in self.centralWidget().findChildren(MyPlainTextEdit):
            if isinstance(editor.highlighter, MySyntaxHighlighter):
                editor.highlighter.updateSettings(profileName)
                editor.highlighter.rehighlight()
    logging.info(f'Settings file applied: {fileName}')
    message = 'saved-shortcuts' if kind == 'shortcuts' else 'saved'
    self.lbl_status.setText(self.i18nNes('settings', 'tab', message).format(fileName))
    return True


#Function to close a settings tab
def closeSettingsTab(self, tab_name, tab_index, *args) -> bool:
    """
    Closes the settings tab `tab_name` (at `tab_index`). With unsaved changes, the user
    chooses: Save (the tab is closed only if the file is saved), Discard, or Cancel.

    Args:
        tab_name (str): The object name of the page of the settings tab.
        tab_index (int): Index of the tab in ``tabWidget``.

    Returns:
        bool: True when the tab was closed.
    """
    tab_data = self.settingsTabs[tab_name]
    if not tab_data['saved']:
        answer = self.showDialogSavingChanges()
        if answer == QMessageBox.StandardButton.Cancel:
            return False
        if answer == QMessageBox.StandardButton.Save and not self.saveSettingsTab(tab_name):
            return False
    page = self.tabWidget.widget(tab_index)
    self.settingsTabs.pop(tab_name)
    self.tabWidget.removeTab(tab_index)
    self.closeMySearchWidget(tab_data['text_editor'])
    page.deleteLater()
    self.updateTabIcons()
    return True


#Function to ask for the unsaved settings tabs before LUCK closes
def confirmSettingsTabsClose(self, *args) -> bool:
    """
    Asks, for each settings tab with unsaved changes, whether to save them before LUCK
    closes; settings tabs are not kept in the session. Save keeps LUCK open when the file is
    not saved (its problems are shown).

    Returns:
        bool: False when LUCK must stay open (Cancel, or a save that failed).
    """
    if not self.settingsTabs:
        return True
    for index in range(self.tabWidget.count()):
        tab_name = self.tabWidget.widget(index).objectName()
        tab_data = self.settingsTabs.get(tab_name)
        if tab_data is None or tab_data['saved']:
            continue
        self.tabWidget.setCurrentIndex(index)
        answer = self.showDialogSavingChanges()
        if answer == QMessageBox.StandardButton.Cancel:
            return False
        if answer == QMessageBox.StandardButton.Save and not self.saveSettingsTab(tab_name):
            return False
    return True
