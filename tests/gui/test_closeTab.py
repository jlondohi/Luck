"""Which tabs can be closed, and which are saved in the session.

Only script tabs (the tabs with data in ``tabInfo``) are closed and saved; the Ecosystem
tab is neither. The title of a tab plays no part, so a script such as 'Logistics.sql'
behaves as any other. The real MainWindow of test_MainWindow is used (temporary user
folder, mocked ODBC).
"""
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

from MyPackages.SessionHandler import SessionHandler


def tabIndex(window, name):
    return next(i for i in range(window.tabWidget.count())
                if window.tabWidget.widget(i).objectName() == name)


def testAScriptTitledLogisticsIsSavedRestoredAndClosed(mainWindow):
    mainWindow.newScriptTab()
    name = mainWindow.current_tabName
    mainWindow.current_etlEditor.setPlainText('')        #nothing to save: closed without asking
    mainWindow.tabWidget.setTabText(tabIndex(mainWindow, name), 'Logistics.sql')
    mainWindow.current_etlEditor.setPlainText('SELECT 1')

    mainWindow.actualSession.saveSession(mainWindow.tabInfo)
    saved = SessionHandler(mainWindow).session
    assert 'SELECT 1' in [tab['text_editor'] for key, tab in saved.items() if key != 'version']

    mainWindow.current_etlEditor.setPlainText('')
    count = mainWindow.tabWidget.count()
    mainWindow.closeTab(tabIndex(mainWindow, name))

    assert mainWindow.tabWidget.count() == count - 1
    assert name not in mainWindow.tabInfo


def testTheEcosystemTabIsNotClosedNorSaved(mainWindow):
    ecosystem = tabIndex(mainWindow, 'ecosystemTab')
    count = mainWindow.tabWidget.count()

    mainWindow.closeTab(ecosystem)

    assert mainWindow.tabWidget.count() == count
    mainWindow.actualSession.saveSession(mainWindow.tabInfo)
    saved = SessionHandler(mainWindow).session
    assert len([key for key in saved if key != 'version']) == len(mainWindow.tabInfo)
