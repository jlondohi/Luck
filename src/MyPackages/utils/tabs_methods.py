# SPDX-License-Identifier: GPL-3.0-or-later
"""
Closing and switching the tabs of the main window, and saving their changes before
closing. Its functions are bound to ``MainWindow`` as methods, so they take the window
as ``self``.
"""
import logging, os
#Importing PyQt6 packages
from PyQt6.QtWidgets import QMessageBox
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils.file_methods import readScript, writeAtomically
from MyPackages.utils.schedule_methods import cancelTabRuns
from MyPackages.utils.execute_methods import releaseUnusedConnections, showTabDsns
from MyPackages.core.sqlText import textFingerprint
#=============================================
#Creating functions related to tabs in general
#=============================================
def closeTab(self, tab_index, *args):
    """
    Closes the tab at `tab_index`, asking first whether to save its changes.

    The Ecosystem tab is not closed; a settings tab is closed by ``closeSettingsTab``. A tab
    with scheduled runs asks first whether to cancel them (``confirmScheduledRunsTab``). When the
    script has unsaved changes, the user
    chooses: Save (the tab is closed only if the save succeeds), Discard, or Cancel (nothing
    changes). Except on Cancel, the session is saved afterwards.

    Args:
        tab_index (int): Index of the tab in ``tabWidget``.
    """
    #Getting the name of the tab
    tab_name = self.tabWidget.widget(tab_index).objectName() 
    #A settings tab asks for its own changes and is not in the session
    if self.isSettingsTab(tab_name):
        self.closeSettingsTab(tab_name, tab_index)
        return None
    #Only script tabs are closed: the Ecosystem tab has no data in tabInfo. Its title is
    ##not used, so a script such as 'Logistics.sql' can be closed
    if tab_name not in self.tabInfo:
        return None
    #Its scheduled runs are cancelled with it, if the user agrees
    if not self.confirmScheduledRunsTab(tab_name):
        return None

    #Check for unsaved changes
    if self.unsavedChanges(tab_name):
        answer = self.showDialogSavingChanges()
        #Answer 'Save'
        if answer == QMessageBox.StandardButton.Save:
            #Saving changes and closing the tab
            save = self.savingChanges(tab_name)
            if save:
                removeScriptTab(self, tab_name, tab_index)
                #Saving session
                self.actualSession.saveSession(self.tabInfo)
                return None
            else:
                #Saving session
                self.actualSession.saveSession(self.tabInfo)
                return None
        #Answer 'Discard'
        elif answer == QMessageBox.StandardButton.Discard:
            #Discarding the changes and closing the tab
            removeScriptTab(self, tab_name, tab_index)
            #Save session
            self.actualSession.saveSession(self.tabInfo)
            return None
    else:
        #Close the tab without asking
        removeScriptTab(self, tab_name, tab_index)
        #Save session
        self.actualSession.saveSession(self.tabInfo)
        return None

#Closing the tab shown, from the menu or its shortcut
def closeCurrentTab(self, *args):
    """
    Closes the tab shown as its close button does (``closeTab``), also for the window of the
    unlinked results. The Ecosystem tab is not closed.
    """
    index = self.tabWidget.currentIndex()
    if index >= 0:
        self.tabWidget.tabCloseRequested.emit(index)

#Removing a script tab and freeing its widgets
def removeScriptTab(self, tab_name, tab_index, *args):
    """
    Removes the script tab `tab_name` (at `tab_index`) and frees its page: the editor, the
    highlighter, the results table with its data and the parameters manager. ``removeTab`` does
    not delete the page, which stayed in memory until LUCK closed.

    Before the page is deleted, nothing of the window may keep it: the slots that move its
    splits are disconnected; its editor leaves the queue of parentheses and the search windows; with the results unlinked, its table goes back to
    the page; its scheduled runs are cancelled; and when it was the tab bound to the
    ``current_*`` attributes (closed while the Ecosystem tab is shown), another script tab is bound, or a new empty one is opened when no
    script tab is left, as LUCK does when it starts without tabs. The connection of its DSN is
    closed when no other tab uses it, and its tree and its marks leave the Ecosystem tab and the
    tabs.

    Args:
        tab_name (str): Key of the tab in ``tabInfo``.
        tab_index (int): Index of the tab in ``tabWidget``.
    """
    page = self.tabWidget.widget(tab_index)
    tab_data = self.tabInfo.pop(tab_name, None)
    self.tabWidget.removeTab(tab_index)
    #Its scheduled runs end with it
    cancelTabRuns(self, tab_name)
    #The window signals that move the splits of every tab no longer reach this one
    for signal, slot in getattr(page, 'splitSlots', ()):
        try:
            signal.disconnect(slot)
        except TypeError:
            logging.debug('A split slot of a closed tab was already disconnected')
    if tab_data is not None:
        editor = tab_data.get('text_editor')
        if editor is not None:
            self.pendingParentheses.pop(editor, None)
            self.closeMySearchWidget(editor)
    #With the results unlinked, the table of the tab goes back to its page first
    if getattr(self, 'unlinkedWindow', None) is not None:
        self.syncUnlinkedWindow()
    #The current_* attributes must not keep the widgets of the closed tab
    if self.current_tabName == tab_name:
        remaining = [self.tabWidget.widget(index).objectName() for index in range(self.tabWidget.count())]
        remaining = [name for name in remaining if name in self.tabInfo]
        if remaining:
            current = self.tabWidget.currentWidget().objectName()
            self.bindCurrentTab(current if current in remaining else remaining[0])
        else:
            self.newScriptTab()
    #The connection of its DSN is closed when no other tab uses it, and its tree and its
    ##marks leave the Ecosystem tab and the tabs
    releaseUnusedConnections(self)
    showTabDsns(self)
    if page is not None:
        page.deleteLater()

#Function to determine unsaved changes        
def unsavedChanges(self, tab_name, *args):
    """
    Return True when the script of the tab `tab_name` has changes that its file does not have.

    An empty script has none. A script without a file has changes, as one whose file no longer
    exists (its file is then forgotten). Otherwise the text is compared with the file; a file
    that cannot be read counts as different.

    Args:
        tab_name (str): Key of the tab in ``tabInfo``.

    Returns:
        bool: Whether the changes must be saved.
    """
    tab_data = self.tabInfo.get(tab_name)
    #If the Script is completely blank, it is allowed to continue
    if tab_data['text_editor'].toPlainText().strip() in ['', ' ']:
        return False
    #There are three conditions for which you must ask if you want to save
    ##1. Blank source or script changes
    if tab_data['origin'] == '':
        return True
    #2. Source not blank but local file nonexistent
    elif tab_data['origin'] != '' and not os.path.exists(tab_data['origin']):
        tab_data['origin'] = ''
        return True
    #3. Source not blank but existing local file
    elif tab_data['origin'] != '' and os.path.exists(tab_data['origin']):
        script_edit = tab_data['text_editor'].toPlainText()
        try:
            script_org = readScript(tab_data['origin'])
        except Exception as exc:
            #The tab is then treated as changed; the reason is logged
            logging.warning(f"Unable to read {tab_data['origin']} to compare it with the tab: {type(exc).__name__}: {exc}")
            script_org = ''
        if script_org != script_edit:
            return True
        else:
            return False

#Function to display dialog box, save changes?
def showDialogSavingChanges(self, *args): 
    """
    Asks whether to save the changes of a tab before closing it.

    Returns:
        The button chosen: Save (the default), Discard or Cancel.
    """
    dialogo = QMessageBox()
    dialogo.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    dialogo.setWindowIcon(self.icon)
    dialogo.setIcon(QMessageBox.Icon.Question)
    dialogo.setWindowTitle(self.i18nNes('save-files', 'saveE1'))
    dialogo.setText(self.i18nNes('save-files', 'saveE2'))
    dialogo.setStandardButtons(QMessageBox.StandardButton.Save 
                               | QMessageBox.StandardButton.Discard 
                               | QMessageBox.StandardButton.Cancel)
    dialogo.setDefaultButton(QMessageBox.StandardButton.Save)
    answer = dialogo.exec()
    return answer

#Showing why a script could not be saved
def showSaveError(self, exc, path, *args):
    """Log and show the reason a script could not be written to `path`."""
    logging.warning(f'Unable to save the script {path}: {type(exc).__name__}: {exc}')
    msg = QMessageBox()
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Critical)
    msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msgE'))
    msg.setText(str(exc))
    msg.exec()

#Saving script changes
def savingChanges(self, tab_name = '', cls = 'save', *args):
    """
    Saves the script of the tab `tab_name` (the current tab when it is empty).

    With `cls` 'save' and a file, the text is written to the file. With 'saveAs', or when the
    tab has no file, the user chooses one, which becomes the file of the tab and gives it its
    name. The icons and tooltips of the tabs are updated, and a failure is shown to the user.
    A settings tab is saved by ``saveSettingsTab``.

    Args:
        tab_name (str): Key of the tab in ``tabInfo``.
        cls (str): 'save' or 'saveAs'.

    Returns:
        bool | None: True when saved; False when it failed or the user cancelled; None when
        there are no tabs.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None

    #Asking where to get the tab_data
    if tab_name == '':
        tab_name = self.tabWidget.currentWidget().objectName()
    #A settings tab is checked and written to its settings file
    if self.isSettingsTab(tab_name):
        return self.saveSettingsTab(tab_name)

    tab_data = self.tabInfo.get(tab_name)
    #Asking the save type
    if cls == 'save' and tab_data['origin'] != '':
        try:
            writeScript(tab_data['origin'], tab_data['text_editor'].toPlainText())
        except Exception as exc:
            tab_data['saved'] = False
            #Updating tab icons
            self.updateTabIcons()
            #Displaying the error message
            showSaveError(self, exc, tab_data['origin'])
            return False
        else:
            #Changing saved status; the written text is the new saved text
            tab_data['saved'] = True
            tab_data['savedFingerprint'] = textFingerprint(tab_data['text_editor'].toPlainText())
            #Updating tab toolTips
            self.updateTabTooltips()
            #Updating tab icons
            self.updateTabIcons()
            #Saving the session with the saved state of the tab
            self.autosaveSession()
            return True
    if (cls == 'saveAs') or (tab_data['origin'] == ''):
        origin = self.saveFileAs()
        if origin == '':
            return False
        else: 
            try:
                writeScript(origin, tab_data['text_editor'].toPlainText())
            except Exception as exc:
                #The failure is reported to the user instead of leaving the tab silently unsaved
                showSaveError(self, exc, origin)
                return False
            else:
                tab_data['origin'] = origin
                #Changing the tab name
                name = origin.rsplit('/', 1)[-1]
                #The saved tab may not be the one shown: its close button also saves it
                index = next((index for index in range(self.tabWidget.count())
                              if self.tabWidget.widget(index).objectName() == tab_name), -1)
                self.tabWidget.setTabText(index, name)
                #Changing saved status; the written text is the new saved text
                tab_data['saved'] = True
                tab_data['savedFingerprint'] = textFingerprint(tab_data['text_editor'].toPlainText())
                #Updating tab toolTips
                self.updateTabTooltips()
                #Updating tab icons
                self.updateTabIcons()
                #Saving the session with the file of the tab
                self.autosaveSession()
                return True

#Writing the text of a script to its file
def writeScript(path, text: str, *args):
    """
    Writes `text` to the script file `path`, in UTF-8, with the line endings of a text file of
    the system (as a file opened in text mode). The file is written through a temporary file
    that then replaces it, so a failed or interrupted save keeps the previous script.

    Args:
        path (str): The script file. Its folder must exist.
        text (str): The text of the editor.

    Raises:
        OSError: When the file cannot be written; the previous file is kept.
    """
    content = text.replace('\n', os.linesep).encode('utf-8')
    writeAtomically(path, lambda file: file.write(content))

#Saving parameter changes
def savingChangesP(self, tab_name = '', cls = 'save', *args):
    """
    Saves the parameters of the tab `tab_name` (the current tab when it is empty) to its YAML
    parameter file.

    With 'saveAs', or when the tab has no parameter file, the user chooses one, which becomes
    the parameter file of the tab.

    Args:
        tab_name (str): Key of the tab in ``tabInfo``.
        cls (str): 'save' or 'saveAs'.

    Returns:
        bool | None: Whether the file was saved (False when the user cancelled); None when there
        are no tabs.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    
    #Asking where to get the tab_data
    if tab_name == '':
        tab_name = self.tabWidget.currentWidget().objectName()

    tab_data = self.tabInfo.get(tab_name)
    #Asking the save type
    if cls == 'save' and tab_data['origin_param'] != '':
        origin = tab_data['origin_param']
        params = YamlHandler(origin)
        params.index = tab_data['dict_paramsEtl']
        return params.save()
    if (cls == 'saveAs') or (tab_data['origin_param']==''):
        origin = self.saveFilePAs()
        if origin == '':
            return False
        else:
            params = YamlHandler(origin)
            params.index = tab_data['dict_paramsEtl']
            tab_data['origin_param'] = origin
            return params.save()

#Function to move to previous tab
def goPreviousTab(self, *args):
    """Shows the tab on the left; from the first tab, the last one."""
    current_index = self.tabWidget.currentIndex()
    previous_index = (current_index - 1) % self.tabWidget.count()
    self.tabWidget.setCurrentIndex(previous_index)

#Function to move to next tab
def goNextTab(self, *args):
    """Shows the tab on the right; from the last tab, the first one."""
    current_index = self.tabWidget.currentIndex()
    next_index = (current_index + 1) % self.tabWidget.count()
    self.tabWidget.setCurrentIndex(next_index)