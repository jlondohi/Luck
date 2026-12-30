# SPDX-License-Identifier: GPL-3.0-or-later
"""Screenshots of the user guide of the wiki.

Starts LUCK without showing it (Qt "offscreen" platform) with a new, temporary user
folder, connects to two data sources, runs read-only queries on them and saves the captures in
``docs/wiki/images/<language>/``, one set for each language of the wiki (``en`` with
the interface in English, ``es`` in Spanish). Each language runs in its own process,
because the window reads its language when it is built.

The captures are published, so the data is fictitious: the script writes two small SQLite
databases and their data sources in a temporary folder. It needs Linux with unixODBC and
the SQLite3 driver (``sudo apt install unixodbc libsqliteodbc``).

Usage, from the repository root (pytest does not run this file):

    python tests/manual/wikiScreenshots.py
    python tests/manual/wikiScreenshots.py --output FOLDER --size 1600 900    # Microsoft Store

The data sources and the LUCK folder of the user are never read or written, and the
temporary folder is deleted at the end.
"""
import argparse
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

repoDir = Path(__file__).resolve().parents[2]
srcDir = repoDir / 'src'
defaultOutput = repoDir / 'docs' / 'wiki' / 'images'
#Language of the wiki -> language of LUCK
languages = {'en': 'en-US', 'es': 'es-CO'}

#The script of the captures, with its heading in the language of LUCK. {min_weight} is
##a parameter, filled with parameterValue
headings = {'en-US': 'Dogs and their orders', 'es-CO': 'Perros y sus pedidos'}
script = """--#- {heading}
SELECT name, breed, weight_kg, birth_date
FROM dogs
WHERE weight_kg >= {{min_weight}}
ORDER BY weight_kg DESC;

SELECT d.name, o.amount, o.note
FROM orders o
JOIN dogs d ON d.id = o.dog_id
ORDER BY o.amount DESC;
"""
parameterName = '{min_weight}'
parameterValue = '20'
windowSize = (1280, 760)
#The data sources of the captures, and what the pack of the example organization says of them
warehouseDsn, salesDsn = 'dsn_warehouse', 'dsn_sales'
packFiles = {
    'pack.yaml': 'format: 1\nid: acme\nname: Acme\nversion: 1.0.0\n',
    'data-sources.yaml': (f'{warehouseDsn}:\n  name: Warehouse\n  color: "#EB5757"\n  confirm-changes: true\n'
                          f'{salesDsn}:\n  name: Sales\n  color: "#27AE60"\n'),
}
databaseScript = """
CREATE TABLE dogs (id INTEGER, name TEXT, breed TEXT, weight_kg REAL, birth_date DATE);
INSERT INTO dogs VALUES (1, 'Alpha', 'Siberian wolf-dog', 38.5, '2015-03-01'),
    (2, 'Bravo', 'Husky', 24.25, '2018-07-15'), (3, 'Charlie', 'Malamute', 41.0, '2020-11-30'),
    (4, 'Delta', 'Shiba Inu', 9.75, '2021-01-20');
CREATE TABLE orders (order_id INTEGER, dog_id INTEGER, amount REAL, note TEXT);
INSERT INTO orders VALUES (1, 1, 120.5, 'Food'), (2, 1, 35.0, 'Toys'), (3, 2, 80.25, 'Vaccines'),
    (4, 3, 60.0, 'Food'), (5, 4, 15.75, 'Collar');
"""
#Captures of each language, in the order in which they are taken
captureNames = ('main-window.png', 'parameters.png', 'execution-plan.png', 'profile.png', 'results-copy.png',
                'compare.png', 'local-sql.png', 'schedule.png', 'review.png', 'block-status.png',
                'data-sources.png', 'ecosystem.png', 'edit-settings.png', 'organization-pack.png',
                'high-contrast.png', 'autocompletion.png', 'search.png', 'scheduled-runs.png', 'filters.png')


class CaptureError(RuntimeError):
    """A step of the captures did not finish as expected."""


def waitUntil(app, condition, timeout: float, what: str) -> None:
    """Process the events of `app` until `condition()` is true, or fail after `timeout` seconds."""
    end = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > end:
            raise CaptureError(f'Timed out waiting for {what}')
        app.processEvents()
        time.sleep(0.02)
    #The widgets replaced while the window was built: without app.exec(), processEvents does
    ##not delete them, and they would cover the new ones in the captures
    from PyQt6.QtCore import QEvent
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    #Let the widgets paint what they received
    for _ in range(10):
        app.processEvents()
        time.sleep(0.02)


def answerYesToTheNextDialog(app) -> None:
    """Click "Yes" in the next modal dialog, such as the confirmation of "Run all"."""
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QMessageBox

    def answer():
        dialog = app.activeModalWidget()
        if isinstance(dialog, QMessageBox):
            dialog.button(QMessageBox.StandardButton.Yes).click()
        else:
            QTimer.singleShot(100, answer)
    QTimer.singleShot(100, answer)


def grabNextDialog(app, path: Path) -> None:
    """Save a capture of the next modal dialog, with its title, and cancel it."""
    from PyQt6.QtCore import QTimer

    def grab():
        dialog = app.activeModalWidget()
        if dialog is None:
            QTimer.singleShot(100, grab)
            return
        withTitle(dialog.grab(), dialog.windowTitle()).save(str(path), 'PNG')
        dialog.reject()
    QTimer.singleShot(200, grab)


def withTitle(picture, title: str):
    """`picture` below a bar with its title: the system draws the title bar of a dialog, not Qt."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QPainter, QPixmap

    height = 28
    framed = QPixmap(picture.width() + 2, picture.height() + height + 1)
    framed.fill(QColor('#202020'))
    painter = QPainter(framed)
    painter.setPen(QColor('#E0E0E0'))
    painter.drawText(framed.rect().adjusted(10, 0, 0, height - framed.height()), Qt.AlignmentFlag.AlignVCenter, title)
    painter.drawPixmap(1, height, picture)
    painter.end()
    return framed


def grabColumnMenu(app, window, path: Path) -> None:
    """Save the menu of the header of the first column, with its filters open, over the results."""
    from PyQt6.QtCore import QPoint, QTimer

    table = window.current_result
    left = table.mapTo(window, QPoint(0, 0)).x()
    #The menus stay inside the screen, which is smaller than the window
    position = window.pos()
    window.move(-left, 0)

    def grab():
        menu = app.activePopupWidget()
        if menu is None:
            QTimer.singleShot(100, grab)
            return
        action = next(action for action in menu.actions() if action.menu() is not None)
        action.menu().popup(menu.mapToGlobal(menu.actionGeometry(action).topRight()))
        QTimer.singleShot(200, lambda: finish(menu, action.menu()))

    def finish(menu, filters):
        grabWithMenus(window, [menu, filters], path, left)
        filters.close()
        menu.close()
    QTimer.singleShot(200, grab)
    header = table.horizontalHeader()
    table.headerMenuH(QPoint(header.sectionViewportPosition(0) + 20, header.height() // 2))
    window.move(position)


def grabWithMenus(window, menus: list, path: Path, left: int = 0, width: int = 0) -> None:
    """Save the upper part of `window`, from `left` and at least `width` wide, with the open `menus`
    over it: each one is a window."""
    from PyQt6.QtGui import QPainter

    picture = window.grab()
    painter = QPainter(picture)
    right, bottom = left + width, 0
    for menu in menus:
        corner = menu.pos() - window.mapToGlobal(window.rect().topLeft())
        painter.drawPixmap(corner, menu.grab())
        right, bottom = max(right, corner.x() + menu.width()), max(bottom, corner.y() + menu.height())
    painter.end()
    picture.copy(left, 0, min(right + 60, picture.width()) - left, min(bottom + 40, picture.height())).save(str(path), 'PNG')


def tableIndexes(tree) -> list:
    """The indexes of every item of the database `tree`."""
    model, found, waiting = tree.model(), [], [tree.rootIndex()]
    while waiting:
        parent = waiting.pop(0)
        children = [model.index(row, 0, parent) for row in range(model.rowCount(parent))]
        found += children
        waiting += children
    return found


def writeDataSources(folder: Path) -> None:
    """The two databases, and the ODBC files that name them, which replace the ones of the user."""
    sections = []
    for dsn in (warehouseDsn, salesDsn):
        path = folder / f'{dsn}.db'
        database = sqlite3.connect(path)
        database.executescript(databaseScript)
        database.close()
        sections.append(f'[{dsn}]\nDriver = SQLite3\nDatabase = {path}\n')
    (folder / 'odbc.ini').write_text('\n'.join(sections), encoding='utf-8')
    os.environ['ODBCINI'] = str(folder / 'odbc.ini')


def prepareUserFolder(userDir: Path, language: str, dsn: str) -> None:
    """A user folder of a first start, with the language, the DSN and the pack of the captures."""
    sys.path.insert(0, str(srcDir))
    from MyPackages.AppPaths import AppPaths
    from MyPackages.YamlHandler import YamlHandler
    from MyPackages.core.settingPacks import packSetting, syncSettings

    paths = AppPaths(srcDir)
    shutil.copytree(paths.settingsDir, userDir / 'Settings')
    for name in ('Sessions', 'Logs'):
        (userDir / name).mkdir()
    session = YamlHandler(str(userDir / 'Settings' / 'config_session.yaml'))
    session.index['language'] = language
    session.index['prede_dsn'] = dsn
    if not session.save():
        raise CaptureError('Unable to write the settings of the temporary user folder')
    packDir = userDir / 'Packs' / 'acme'
    packDir.mkdir(parents=True)
    for name, text in packFiles.items():
        (packDir / name).write_text(text, encoding='utf-8')
    app = YamlHandler(str(userDir / 'Settings' / 'config_app.yaml'))
    app.index[packSetting] = 'acme'
    app.save()
    version = YamlHandler(str(paths.settingsDir / 'version.yaml')).index['version']
    syncSettings(paths.settingsDir, userDir / 'Settings', [userDir / 'Packs', paths.settingPacksDir], 'acme', version,
                 bundledDir=paths.settingPacksDir)


def capture(language: str, outputDir: Path, size: tuple = windowSize) -> None:
    """Take the captures of one language of LUCK and save them in `outputDir`."""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    with tempfile.TemporaryDirectory(prefix='luck-wiki-') as tempDir:
        #Nothing reaches the user's real folders (LOCALAPPDATA on Windows, XDG on Linux)
        for name in ('LOCALAPPDATA', 'XDG_DATA_HOME'):
            os.environ[name] = tempDir
        dsn = warehouseDsn
        writeDataSources(Path(tempDir))
        userDir = Path(tempDir) / 'Luck'
        userDir.mkdir()
        prepareUserFolder(userDir, language, dsn)

        from PyQt6.QtCore import QPoint, QRect
        from PyQt6.QtWidgets import QApplication, QInputDialog, QLineEdit
        import polars as pl
        from unittest.mock import patch
        from MyPackages.core.localSql import localTables
        from MyPackages.utils.execute_methods import confirmQueryReview
        from MyPackages.MainWindow import MainWindow

        app = QApplication.instance() or QApplication(sys.argv)
        window = MainWindow(srcDir, userDir)
        window.resize(*size)
        window.show()
        try:
            waitUntil(app, lambda: window.conn is not None, 30, f'the connection to {dsn}')
            outputDir.mkdir(parents=True, exist_ok=True)

            #1. The editor with the script, its parameter and the rows of the first query
            editor = window.current_etlEditor
            text = script.format(heading=headings[language])
            editor.setPlainText(text)
            waitUntil(app, lambda: window.current_pManager.findChild(QLineEdit, f'qle_{parameterName}') is not None,
                      10, 'the parameter field')
            window.current_pManager.findChild(QLineEdit, f'qle_{parameterName}').setText(parameterValue)
            cursor = editor.textCursor()
            cursor.setPosition(text.index('SELECT name'))
            editor.setTextCursor(cursor)
            window.runShortTask()
            waitUntil(app, lambda: not window.cursorIsWorking, 60, 'the first query')
            window.grab().save(str(outputDir / 'main-window.png'), 'PNG')
            #The editor and its parameter panel: the left part of the window
            panel = window.current_pManager
            right = panel.mapTo(window, QPoint(panel.width(), 0)).x()
            window.grab(QRect(0, 0, right + 4, window.height())).save(str(outputDir / 'parameters.png'), 'PNG')

            def saveCopyWindow(name: str, size: tuple = (760, 300), wide: tuple | None = None) -> None:
                """Save the window of results that was just opened; `wide` is (column, width)."""
                waitUntil(app, lambda: bool(window.resultCopyWindows), 30, name)
                copyWindow = window.resultCopyWindows[-1]
                waitUntil(app, copyWindow.isVisible, 10, name)
                copyWindow.resize(*size)
                if wide is not None:
                    copyWindow.result.horizontalHeader().resizeSection(*wide)
                waitUntil(app, lambda: True, 1, name)
                copyWindow.grab().save(str(outputDir / name), 'PNG')

            def closeCopyWindow() -> None:
                """Close the last window of results, which is destroyed."""
                left = len(window.resultCopyWindows) - 1
                window.resultCopyWindows[-1].close()
                waitUntil(app, lambda: len(window.resultCopyWindows) == left, 10, 'the end of a window')

            #2. The plan and the profile of the query
            cursor.setPosition(text.index('SELECT d.name'))
            editor.setTextCursor(cursor)
            window.showQueryPlan()
            saveCopyWindow('execution-plan.png', (640, 260), (0, 560))
            closeCopyWindow()
            window.profileResults(window.current_result)
            saveCopyWindow('profile.png', (1180, 230))
            closeCopyWindow()

            #3. A copy of the results, compared with a later run, and queried with SQL
            window.copyResultsToWindow()
            saveCopyWindow('results-copy.png')
            changed = window.current_result.model.ResultDF.with_columns(
                pl.when(pl.col('name') == 'Bravo').then(26.5).otherwise(pl.col('weight_kg')).alias('weight_kg'))
            window.current_result.loadData(changed.filter(pl.col('name') != 'Alpha'), 'result')
            with (patch.object(QInputDialog, 'getItem', lambda *args, **kwargs: (args[3][0], True)),
                  patch.object(QInputDialog, 'getText', lambda *args, **kwargs: ('name', True))):
                window.compareResults(window.current_result)
            saveCopyWindow('compare.png', (760, 200), (3, 190))
            closeCopyWindow()
            tableName = next(iter(localTables([(name, table.model.ResultDF)
                                               for name, table, _ in window.comparableResults(None)])))
            editor.setPlainText(f'SELECT breed, AVG(weight_kg) AS average_kg\nFROM {tableName}\nGROUP BY breed\nORDER BY breed;')
            window.queryResultsLocally()
            saveCopyWindow('local-sql.png', (520, 230))
            closeCopyWindow()
            closeCopyWindow()
            editor.setPlainText(text)
            cursor = editor.textCursor()
            cursor.setPosition(text.index('SELECT name'))
            editor.setTextCursor(cursor)

            #4. The dialogs of a scheduled run and of the review
            grabNextDialog(app, outputDir / 'schedule.png')
            window.scheduleRun()
            grabNextDialog(app, outputDir / 'review.png')
            confirmQueryReview(window, ['DELETE FROM dogs', 'SELECT d.name FROM dogs d JOIN orders o'])

            #5. Every query of the script as a block: the status table
            waitUntil(app, lambda: window.current_pManager.findChild(QLineEdit, f'qle_{parameterName}') is not None,
                      10, 'the parameter field')
            window.current_pManager.findChild(QLineEdit, f'qle_{parameterName}').setText(parameterValue)
            answerYesToTheNextDialog(app)
            window.runLongTask()
            waitUntil(app, lambda: not window.cursorIsWorking, 60, 'the block')
            window.grab().save(str(outputDir / 'block-status.png'), 'PNG')

            #6. A second tab on another data source, with the menu that chooses it
            window.newScriptTab()
            window.current_etlEditor.setPlainText('SELECT note, SUM(amount) AS total\nFROM orders\nGROUP BY note;')
            next(action for action in window.menuSelectDSN.actions() if action.data() == salesDsn).trigger()
            waitUntil(app, lambda: window.dsn == salesDsn and window.conn is not None, 30, 'the second connection')
            window.menuSQL.popup(window.fm_title.menuPosition(window.fm_title.bt_sql))
            window.menuSQL.setActiveAction(window.menuSelectDSN.menuAction())
            window.menuSelectDSN.popup(window.menuSQL.mapToGlobal(window.menuSQL.actionGeometry(
                window.menuSelectDSN.menuAction()).topRight()))
            waitUntil(app, window.menuSelectDSN.isVisible, 10, 'the menu of the data sources')
            grabWithMenus(window, [window.menuSQL, window.menuSelectDSN], outputDir / 'data-sources.png')
            window.menuSelectDSN.close()
            window.menuSQL.close()

            #7. The Ecosystem tab, with the columns of a table and the history
            window.tabWidget.setCurrentIndex(0)
            tree = window.dataBaseTree
            window.downloadTree(True, warehouseDsn)
            window.downloadTree(True, salesDsn)
            waitUntil(app, lambda: not window.asyncTree.isRunning() and not window.treeQueue, 60, 'the trees')
            tree.expandAll()
            index = next((found for found in tableIndexes(tree) if found.data() == 'dogs'), None)
            if index is None:
                raise CaptureError('The tree has no table dogs')
            tree.onItemClicked(index)
            waitUntil(app, lambda: window.metadataInFlight is None and not window.metadataQueue, 30, 'the columns')
            window.grab().save(str(outputDir / 'ecosystem.png'), 'PNG')

            #8. A settings file in its tab
            window.openSettingsFile('config_templates.yaml')
            waitUntil(app, lambda: True, 1, 'the settings tab')
            window.grab().save(str(outputDir / 'edit-settings.png'), 'PNG')

            #9. The menu of the pack of the organization
            window.menuSettings.popup(window.fm_title.menuPosition(window.fm_title.bt_settings))
            window.menuOrganizationPack.popup(window.menuSettings.mapToGlobal(window.menuSettings.actionGeometry(
                window.menuOrganizationPack.menuAction()).topRight()))
            waitUntil(app, window.menuOrganizationPack.isVisible, 10, 'the menu of the packs')
            grabWithMenus(window, [window.menuSettings, window.menuOrganizationPack], outputDir / 'organization-pack.png')
            window.menuOrganizationPack.close()
            window.menuSettings.close()

            #10. The high contrast
            window.tabWidget.setCurrentIndex(1)
            window.changeHighContrast(True)
            waitUntil(app, lambda: True, 1, 'the high contrast')
            window.grab().save(str(outputDir / 'high-contrast.png'), 'PNG')
            window.changeHighContrast(False)

            #11. The columns of a table after its alias, from its data source
            editor = window.current_etlEditor
            line = 'SELECT d.'
            editor.setPlainText(f'{line}\nFROM dogs d\nWHERE d.weight_kg > 20;')
            cursor = editor.textCursor()
            cursor.setPosition(len(line))
            editor.setTextCursor(cursor)
            editor.setFocus()
            waitUntil(app, lambda: window.qualifiedNames(editor, ('d',)) != [], 30, 'the columns of the alias')
            editor.showQualifiedCompletion()
            popup = editor.completer.popup()
            waitUntil(app, popup.isVisible, 10, 'the autocompletion')
            grabWithMenus(window, [popup], outputDir / 'autocompletion.png', width=600)
            popup.hide()

            #12. The search window of the editor, with its replacement
            editor.setPlainText(text)
            window.replaceText()
            search = window.dict_MySearchWidget[editor.objectName()]
            search.qle_textSearch.setText('dogs')
            search.qle_textReplace.setText('wolves')
            waitUntil(app, search.isVisible, 10, 'the search')
            window.findSearched(editor, 'n')
            waitUntil(app, lambda: True, 1, 'the search')
            window.grab(QRect(0, 0, panel.mapTo(window, QPoint(panel.width(), 0)).x() + 4, 330)).save(
                str(outputDir / 'search.png'), 'PNG')
            search.close()

            #13. The filters of a column of texts
            cursor = editor.textCursor()
            cursor.setPosition(text.index('SELECT name'))
            editor.setTextCursor(cursor)
            waitUntil(app, lambda: window.current_pManager.findChild(QLineEdit, f'qle_{parameterName}') is not None,
                      10, 'the parameter field')
            window.current_pManager.findChild(QLineEdit, f'qle_{parameterName}').setText(parameterValue)
            window.runShortTask()
            waitUntil(app, lambda: not window.cursorIsWorking, 60, 'the query of the filters')
            grabColumnMenu(app, window, outputDir / 'filters.png')

            #14. The scheduled runs
            for minutes in (10, 45):
                moment = datetime.now().replace(second=0, microsecond=0) + timedelta(minutes=minutes)
                with patch.object(window, 'askScheduleRun', lambda selection: ('query', moment, 2, 5)):
                    window.scheduleRun()
            grabNextDialog(app, outputDir / 'scheduled-runs.png')
            window.showScheduledRuns()
            for run in window.scheduledRuns:
                window.cancelScheduledRun(run.runId)
        finally:
            window.close()
            app.processEvents()

    missing = [name for name in captureNames if not (outputDir / name).is_file()]
    if missing:
        raise CaptureError(f'Captures not saved: {missing}')


def main() -> int:
    parser = argparse.ArgumentParser(description='Screenshots of the user guide of the wiki.')
    parser.add_argument('--output', type=Path, default=defaultOutput, help='Folder of the images of the wiki.')
    parser.add_argument('--language', choices=sorted(languages), help='Only this language (used internally).')
    parser.add_argument('--size', nargs=2, type=int, default=windowSize, metavar=('WIDTH', 'HEIGHT'),
                        help='Size of the window: the Microsoft Store asks for 1366 x 768 or more.')
    args = parser.parse_args()

    if args.language:
        capture(languages[args.language], args.output / args.language, tuple(args.size))
        print(f'{args.language}: {", ".join(captureNames)}')
        return 0
    #Each language in its own process
    for language in languages:
        code = subprocess.call([sys.executable, __file__, '--output', str(args.output), '--language', language,
                                '--size', *map(str, args.size)])
        if code != 0:
            print(f'{language}: the captures failed (exit code {code})', file=sys.stderr)
            return code
    return 0


if __name__ == '__main__':
    sys.exit(main())
