# SPDX-License-Identifier: GPL-3.0-or-later
"""
The keyboard shortcuts of the main window (``setShortcuts``), read from the shortcut
settings of the user. Its functions are bound to ``MainWindow`` as methods, so they take
the window as ``self``.

The actions of the context menus of a widget (the result table, the tree, the parameter
panel) get their keys through ``addKeyedActions``: their shortcuts work while the widget or
one of its children has the focus, and ``setShortcuts`` gives them their new keys when the
shortcut file changes.
"""
#Importing PyQt6 packages
from PyQt6.QtCore import Qt
from PyQt6.QtGui import (QKeySequence, QShortcut, QCursor)
from PyQt6.QtWidgets import QApplication

#===========================================================
#Shortcuts of the context menus of a widget
#===========================================================
def keyedShortcut(context, section, name) -> str:
    """
    The key of an action in the shortcut settings of `context` (``cfg_shortcut``); empty
    when it has none or the context has no shortcut settings.

    Args:
        context (AppContext): The services of the application.
        section (str): The section of the shortcut file, such as 'result-table'.
        name (str): The name of the action in that section.
    """
    settings = getattr(context, 'cfg_shortcut', None)
    if settings is None:
        return ''
    return settings.getNested(section, name) or ''

def applyKeyedShortcuts(widget):
    """
    Gives each action of ``widget.keyedActions`` the key written for it in the shortcut
    settings of ``widget.context``.

    Args:
        widget (QWidget): A widget whose actions were added with ``addKeyedActions``.
    """
    for (section, name), action in widget.keyedActions.items():
        action.setShortcut(QKeySequence(keyedShortcut(widget.context, section, name)))

def addKeyedActions(widget, section, actions):
    """
    Adds the actions to `widget` with their keys of `section`: each shortcut works while
    the widget or one of its children has the focus, so it acts on the current item of that
    widget only. The actions are kept in ``widget.keyedActions`` for ``setShortcuts``.

    Args:
        widget (QWidget): The widget, with its ``context``.
        section (str): The section of the shortcut file.
        actions (dict): The actions by their name in that section.
    """
    if not hasattr(widget, 'keyedActions'):
        widget.keyedActions = {}
    for name, action in actions.items():
        action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        widget.addAction(action)
        widget.keyedActions[(section, name)] = action
    applyKeyedShortcuts(widget)

def applyWidgetShortcuts(*args):
    """Gives the actions of the context menus of every widget their keys again."""
    for widget in QApplication.allWidgets():
        if isinstance(getattr(widget, 'keyedActions', None), dict):
            applyKeyedShortcuts(widget)

#===========================================================
#Setting all Shortcuts
#===========================================================
def setPointerShortcut(self, name, key, menu, *args):
    """
    Gives the shortcut that opens a menu at the pointer its key, creating it the first time
    (``pointerShortcuts``), so running ``setShortcuts`` again only changes the key.

    Args:
        name (str): The name of the shortcut in ``pointerShortcuts``.
        key (str): The key, as written in the shortcut file; empty for none.
        menu (callable): Returns the menu to open (the data source menu is rebuilt).
    """
    if not hasattr(self, 'pointerShortcuts'):
        self.pointerShortcuts = {}
    shortcuts = self.pointerShortcuts
    if name not in shortcuts:
        shortcuts[name] = QShortcut(self, activated=lambda: menu().popup(QCursor.pos()))
    shortcuts[name].setKey(QKeySequence(key))

def setShortcuts(self, *args):
    """
    Gives the actions of the menus and the buttons of the title bar their keyboard shortcuts,
    read from the shortcut settings of the user (``shc``), and adds the actions to the central
    widget so the shortcuts work everywhere in the window. It also creates the shortcuts that
    open the profile, font and data source menus at the pointer, and gives the actions of the
    context menus of the widgets already shown their keys (``applyWidgetShortcuts``). It can
    run again after the shortcut file changed: the keys are replaced, nothing is created twice.
    """
    #-------------------------------------
    #1. Creating their respective shortCut
    #-------------------------------------
    
    #MENUS
    #----------------------------------------------
    #menu New
    self.actionNew.setShortcut(self.shc('file', 'new'))
    self.actionOpen.setShortcut(self.shc('file', 'open'))
    self.actionOpenBlock.setShortcut(self.shc('file', 'open-block'))
    self.actionReload.setShortcut(self.shc('file', 'reload'))
    self.actionSave.setShortcut(self.shc('file', 'save'))
    self.actionSaveAs.setShortcut(self.shc('file', 'save-as'))
    self.actionOpenP.setShortcut(self.shc('file', 'open-param'))
    self.actionOpenBlockP.setShortcut(self.shc('file', 'open-param-block'))
    self.actionSaveP.setShortcut(self.shc('file', 'save-param'))
    self.actionSaveAsP.setShortcut(self.shc('file', 'save-param-as'))
    self.actionCloseTab.setShortcut(self.shc('file', 'close-tab'))
    self.actionClose.setShortcut(self.shc('file', 'close'))
    setPointerShortcut(self, 'session-backup', self.shc('file', 'session-backup'), lambda: self.menuSessionBackup)
    self.actionBackupChoose.setShortcut(self.shc('file', 'backup-choose'))
    self.actionBackupStop.setShortcut(self.shc('file', 'backup-stop'))
    self.actionBackupRestore.setShortcut(self.shc('file', 'backup-restore'))
    #Menu Edit
    self.actionSearch.setShortcut(self.shc('edit', 'search'))
    self.actionReplace.setShortcut(self.shc('edit', 'replace'))
    self.actionComment.setShortcut(self.shc('edit', 'comment'))
    self.actionSuperComment.setShortcut(self.shc('edit', 'super-com'))
    self.actionUppercase.setShortcut(self.shc('edit', 'uppercase'))
    #Menu Select
    self.actionSelectToPrevQuery.setShortcut(self.shc('select', 'stpq'))
    self.actionSelectToNextQuery.setShortcut(self.shc('select', 'stnq'))
    self.actionSelNextOcurrence.setShortcut(self.shc('select', 'snexo'))
    self.actionAddCursorToLinesEnd.setShortcut(self.shc('select', 'acel'))
    self.actionAddCursorToLinesStart.setShortcut(self.shc('select', 'acsl'))
    self.actionAddCursorAbove.setShortcut(self.shc('select', 'ac-above'))
    self.actionAddCursorBelow.setShortcut(self.shc('select', 'ac-below'))
    #Menu View
    setPointerShortcut(self, 'language', self.shc('view', 'language'), lambda: self.menuLanguage)
    setPointerShortcut(self, 'profile', self.shc('view', 'profile'), lambda: self.menuProfile)
    setPointerShortcut(self, 'font', self.shc('view', 'font'), lambda: self.menuFont)
    self.actionSizeEditor_up.setShortcut(self.shc('view', 'ifse'))
    self.actionSizeEditor_down.setShortcut(self.shc('view', 'lfse'))
    self.actionSizeResult_up.setShortcut(self.shc('view', 'ifsr'))
    self.actionSizeResult_down.setShortcut(self.shc('view', 'lfsr'))
    self.actionTabSpace.setShortcut(self.shc('view', 'tab-space'))
    self.actionResultFetch.setShortcut(self.shc('view', 'result-fetch'))
    self.actionWordWrap.setShortcut(self.shc('view', 'ww'))
    #Menu Go
    self.actionGoStartDocument.setShortcut('Ctrl+Home')
    self.actionGoEndDocument.setShortcut('Ctrl+End')
    self.actionGoToLineBlock.setShortcut(self.shc('go', 'goto'))
    self.actionPrevQuery.setShortcut(self.shc('go', 'prev-q'))
    self.actionNextQuery.setShortcut(self.shc('go', 'next-q'))
    self.actionPrevBlock.setShortcut(self.shc('go', 'prev-block'))
    self.actionNextBlock.setShortcut(self.shc('go', 'next-block'))
    self.actionNextTab.setShortcut(self.shc('go', 'pt'))
    self.actionPreviousTab.setShortcut(self.shc('go', 'nt'))
    #Menu SQL
    setPointerShortcut(self, 'sel-dsn', self.shc('sql', 'sel-dsn'), lambda: self.menuSelectDSN)
    self.actionConnectDSN.setShortcut(self.shc('sql', 'con-dsn'))
    self.actionStopRun.setShortcut(self.shc('sql', 'stop-run'))
    self.actionAbandonRun.setShortcut(self.shc('sql', 'abandon-run'))
    self.actionRun.setShortcut(self.shc('sql', 'run-query'))
    self.actionRunSelected.setShortcut(self.shc('sql', 'run-selected'))
    self.actionRunAll.setShortcut(self.shc('sql', 'run-all'))
    self.actionRunAbove.setShortcut(self.shc('sql', 'run-above'))
    self.actionRunBelow.setShortcut(self.shc('sql', 'run-below'))
    self.actionScheduleRun.setShortcut(self.shc('sql', 'schedule-run'))
    self.actionScheduledRuns.setShortcut(self.shc('sql', 'scheduled-runs'))
    self.actionSaveResult.setShortcut(self.shc('sql', 'save-result'))
    self.actionSaveResultAs.setShortcut(self.shc('sql', 'save-result-as'))
    self.actionQueryResults.setShortcut(self.shc('sql', 'query-results'))
    self.actionQueryPlan.setShortcut(self.shc('sql', 'query-plan'))
    self.actionShowTemplates.setShortcut(self.shc('sql', 'tmplts'))
    self.actionShowAssistant.setShortcut(self.shc('sql', 'assistant'))
    self.actionRecLog.setShortcut(self.shc('sql', 'start/end-log'))
    self.actionDefaultPack.setShortcut(self.shc('sql', 'packs'))
    #Menu AI (hidden until its features exist)
    self.actionAnalyze.setShortcut(self.shc('ai', 'analyze-query1'))
    self.actionLintAnalyze.setShortcut(self.shc('ai', 'analyze-query2'))
    #Menu Settings
    self.actionKeepAwake.setShortcut(self.shc('settings', 'keep-awake'))
    self.actionHighContrast.setShortcut(self.shc('settings', 'high-contrast'))
    self.actionMoonChase.setShortcut(self.shc('settings', 'moon-chase'))
    self.actionOpenWith.setShortcut(self.shc('settings', 'open-with'))
    setPointerShortcut(self, 'organization-pack', self.shc('settings', 'organization-pack'), lambda: self.menuOrganizationPack)
    setPointerShortcut(self, 'edit-settings', self.shc('settings', 'edit'), lambda: self.menuEditSettings)
    self.actionExportPreferences.setShortcut(self.shc('settings', 'export-preferences'))
    self.actionImportPreferences.setShortcut(self.shc('settings', 'import-preferences'))
    self.actionRestoreDefaults.setShortcut(self.shc('settings', 'restore-defaults'))
    #Menu Help
    self.actionDocumentation.setShortcut(self.shc('help', 'documentation'))
    self.actionReportProblem.setShortcut(self.shc('help', 'report'))
    self.actionAbout.setShortcut(self.shc('help', 'about'))
    self.actionUpdate.setShortcut(self.shc('help', 'update'))

    #BUTTONS
    #----------------------------------------------
    #Note: These shurtcut do not need to be added to the centralwidget
    self.fm_title.bt_downloads.setShortcut(self.shc('buttons', 'downloads'))
    self.fm_title.bt_baseSetter.setShortcut(self.shc('buttons', 'styler'))
    self.fm_title.bt_light.setShortcut(self.shc('buttons', 'lighter'))
    self.fm_title.bt_dark.setShortcut(self.shc('buttons', 'darker'))
    self.fm_title.bt_export.setShortcut(self.shc('buttons', 'export'))
    self.fm_title.bt_panelize.setShortcut(self.shc('buttons', 'panelize'))
    self.fm_title.bt_expand.setShortcut(self.shc('buttons', 'expand'))
    self.fm_title.bt_unlink.setShortcut(self.shc('buttons', 'unlink'))

    #--------------------------
    #2. Adding to centralwidget
    #--------------------------
    #Actions File
    self.centralwidget.addAction(self.actionNew)
    self.centralwidget.addAction(self.actionOpen)
    self.centralwidget.addAction(self.actionOpenBlock)
    self.centralwidget.addAction(self.actionReload)
    self.centralwidget.addAction(self.actionSave)
    self.centralwidget.addAction(self.actionSaveAs)
    self.centralwidget.addAction(self.actionOpenP)
    self.centralwidget.addAction(self.actionOpenBlockP)
    self.centralwidget.addAction(self.actionSaveP)
    self.centralwidget.addAction(self.actionSaveAsP)
    self.centralwidget.addAction(self.actionCloseTab)
    self.centralwidget.addAction(self.actionClose)
    self.centralwidget.addAction(self.actionBackupChoose)
    self.centralwidget.addAction(self.actionBackupStop)
    self.centralwidget.addAction(self.actionBackupRestore)
    #Actions Edit
    self.centralwidget.addAction(self.actionSearch)
    self.centralwidget.addAction(self.actionReplace)
    self.centralwidget.addAction(self.actionComment)
    self.centralwidget.addAction(self.actionSuperComment)
    self.centralwidget.addAction(self.actionUppercase)
    #Actions Select
    self.centralwidget.addAction(self.actionSelectToPrevQuery)
    self.centralwidget.addAction(self.actionSelectToNextQuery)
    self.centralwidget.addAction(self.actionPrevBlock)
    self.centralwidget.addAction(self.actionNextBlock)
    self.centralwidget.addAction(self.actionSelNextOcurrence)
    self.centralwidget.addAction(self.actionAddCursorToLinesEnd)
    self.centralwidget.addAction(self.actionAddCursorToLinesStart)
    self.centralwidget.addAction(self.actionAddCursorAbove)
    self.centralwidget.addAction(self.actionAddCursorBelow)
    #Actions Go
    self.centralwidget.addAction(self.actionGoToLineBlock)
    self.centralwidget.addAction(self.actionPrevQuery)
    self.centralwidget.addAction(self.actionNextQuery)
    self.centralwidget.addAction(self.actionNextTab)
    #Actions View
    self.centralwidget.addAction(self.actionSizeEditor_up)
    self.centralwidget.addAction(self.actionSizeEditor_down)
    self.centralwidget.addAction(self.actionSizeResult_up)
    self.centralwidget.addAction(self.actionSizeResult_down)
    self.centralwidget.addAction(self.actionPreviousTab)
    self.centralwidget.addAction(self.actionTabSpace)
    self.centralwidget.addAction(self.actionResultFetch)
    self.centralwidget.addAction(self.actionWordWrap)
    #Actions SQL
    self.centralwidget.addAction(self.actionConnectDSN)
    self.centralwidget.addAction(self.actionStopRun)
    self.centralwidget.addAction(self.actionAbandonRun)
    self.centralwidget.addAction(self.actionRun)
    self.centralwidget.addAction(self.actionRunSelected)
    self.centralwidget.addAction(self.actionRunAll)
    self.centralwidget.addAction(self.actionRunAbove)
    self.centralwidget.addAction(self.actionRunBelow)
    self.centralwidget.addAction(self.actionScheduleRun)
    self.centralwidget.addAction(self.actionScheduledRuns)
    self.centralwidget.addAction(self.actionSaveResult)
    self.centralwidget.addAction(self.actionSaveResultAs)
    self.centralwidget.addAction(self.actionQueryResults)
    self.centralwidget.addAction(self.actionQueryPlan)
    self.centralwidget.addAction(self.actionShowTemplates)
    self.centralwidget.addAction(self.actionShowAssistant)
    self.centralwidget.addAction(self.actionRecLog)
    #Actions AI
    self.centralwidget.addAction(self.actionAnalyze)
    self.centralwidget.addAction(self.actionLintAnalyze)
    #Actions Settings
    self.centralwidget.addAction(self.actionKeepAwake)
    self.centralwidget.addAction(self.actionOpenWith)
    self.centralwidget.addAction(self.actionHighContrast)
    self.centralwidget.addAction(self.actionMoonChase)
    self.centralwidget.addAction(self.actionDefaultPack)
    self.centralwidget.addAction(self.actionExportPreferences)
    self.centralwidget.addAction(self.actionImportPreferences)
    self.centralwidget.addAction(self.actionRestoreDefaults)
    #Actions Help
    self.centralwidget.addAction(self.actionDocumentation)
    self.centralwidget.addAction(self.actionReportProblem)
    self.centralwidget.addAction(self.actionAbout)
    self.centralwidget.addAction(self.actionUpdate)
    #The actions of the context menus of the widgets already shown
    applyWidgetShortcuts()
    