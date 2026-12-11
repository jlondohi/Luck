"""Screenshots of the user guide of the wiki (LUCK-126).

Starts LUCK without showing it (Qt "offscreen" platform) with a new, temporary user
folder, connects to a test DSN, runs read-only queries on it and saves the captures in
``docs/wiki/images/<language>/``, one set for each language of the wiki (``en`` with
the interface in English, ``es`` in Spanish). Each language runs in its own process,
because the window reads its language when it is built.

The DSN must hold fictitious data only: the captures are published. The queries only
read the tables ``dogs`` (id, name, breed, weight_kg, birth_date) and ``orders``
(order_id, dog_id, amount, note) of the Linux test DSN ``LUCK_TEST`` (see
docs/DEVELOPMENT.md); nothing is written to the database.

Usage, from the repository root (pytest does not run this file):

    python tests/manual/wikiScreenshots.py --dsn LUCK_TEST

The user's own LUCK folder is never read or written, and the temporary folder is
deleted at the end.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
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
#Captures of each language: file name -> what it shows
captureNames = ('main-window.png', 'parameters.png', 'results-copy.png', 'block-status.png')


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


def prepareUserFolder(userDir: Path, language: str, dsn: str) -> None:
    """A user folder of a first start, with the language and the DSN of the captures."""
    sys.path.insert(0, str(srcDir))
    from MyPackages.AppPaths import AppPaths
    from MyPackages.YamlHandler import YamlHandler

    shutil.copytree(AppPaths(srcDir).settingsDir, userDir / 'Settings')
    for name in ('Sessions', 'Logs'):
        (userDir / name).mkdir()
    session = YamlHandler(str(userDir / 'Settings' / 'config_session.yaml'))
    session.index['language'] = language
    session.index['prede_dsn'] = dsn
    if not session.save():
        raise CaptureError('Unable to write the settings of the temporary user folder')


def capture(language: str, dsn: str, outputDir: Path) -> None:
    """Take the captures of one language of LUCK and save them in `outputDir`."""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    with tempfile.TemporaryDirectory(prefix='luck-wiki-') as tempDir:
        #Nothing reaches the user's real folders (LOCALAPPDATA on Windows, XDG on Linux)
        for name in ('LOCALAPPDATA', 'XDG_DATA_HOME'):
            os.environ[name] = tempDir
        userDir = Path(tempDir) / 'Luck'
        userDir.mkdir()
        prepareUserFolder(userDir, language, dsn)

        from PyQt6.QtCore import QPoint, QRect
        from PyQt6.QtWidgets import QApplication, QLineEdit
        from MyPackages.MainWindow import MainWindow

        app = QApplication.instance() or QApplication(sys.argv)
        window = MainWindow(srcDir, userDir)
        window.resize(*windowSize)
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

            #2. A copy of the results in its own window
            window.copyResultsToWindow()
            waitUntil(app, lambda: bool(window.resultCopyWindows), 10, 'the copy of the results')
            copyWindow = window.resultCopyWindows[-1]
            copyWindow.resize(760, 300)
            waitUntil(app, lambda: copyWindow.isVisible(), 10, 'the copy window')
            copyWindow.grab().save(str(outputDir / 'results-copy.png'), 'PNG')
            copyWindow.close()

            #3. Every query of the script as a block: the status table
            answerYesToTheNextDialog(app)
            window.runLongTask()
            waitUntil(app, lambda: not window.cursorIsWorking, 60, 'the block')
            window.grab().save(str(outputDir / 'block-status.png'), 'PNG')
        finally:
            window.close()
            app.processEvents()

    missing = [name for name in captureNames if not (outputDir / name).is_file()]
    if missing:
        raise CaptureError(f'Captures not saved: {missing}')


def main() -> int:
    parser = argparse.ArgumentParser(description='Screenshots of the user guide of the wiki.')
    parser.add_argument('--dsn', required=True, help='Test DSN with fictitious data (LUCK_TEST).')
    parser.add_argument('--output', type=Path, default=defaultOutput, help='Folder of the images of the wiki.')
    parser.add_argument('--language', choices=sorted(languages), help='Only this language (used internally).')
    args = parser.parse_args()

    if args.language:
        capture(languages[args.language], args.dsn, args.output / args.language)
        print(f'{args.language}: {", ".join(captureNames)}')
        return 0
    #Each language in its own process
    for language in languages:
        code = subprocess.call([sys.executable, __file__, '--dsn', args.dsn,
                                '--output', str(args.output), '--language', language])
        if code != 0:
            print(f'{language}: the captures failed (exit code {code})', file=sys.stderr)
            return code
    return 0


if __name__ == '__main__':
    sys.exit(main())
