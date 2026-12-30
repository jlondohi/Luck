# SPDX-License-Identifier: GPL-3.0-or-later
"""Performance baseline of LUCK: timings and memory of the paths that later optimizations change.

Measures, with ``time.perf_counter``, ``tracemalloc`` and the memory of the process (no new
dependency):

- ``rowsToFrame``: the conversion of fetched rows to a DataFrame (10k, 100k and 1M rows of
  20 mixed columns).
- ``PolarsModel.data()``: the cost of one call for each role Qt asks for when it paints a cell.
- The results table: loading 10k rows of 200 columns, one repaint, and
  ``resizeColumnsToContents``.
- The editor: ``rehighlight()`` of a 20k-line script, and the work done after a pause while
  typing in it (parameters and parentheses).
- A block of 200 small queries run by ``AsyncExecute`` with an in-memory cursor.
- CSV and Excel exports of 1M rows of 20 columns, written as LUCK writes them.
- The memory of the process after closing 20 tabs with results.

Usage, from the repository root (pytest does not run this file):

    python tests/manual/performanceBaseline.py [--quick] [--only NAME ...] [--json FILE]

``--quick`` divides the sizes by ten, for a fast check of the script itself. The window
runs on the Qt "offscreen" platform with a new, temporary user folder, which is deleted at
the end; no database is contacted. The results are printed as a table and, with ``--json``,
saved for comparison with a later run.
"""
import argparse
import datetime as dt
import gc
import json
import os
import platform
import shutil
import sys
import tempfile
import time
import tracemalloc
from decimal import Decimal
from pathlib import Path

repoDir = Path(__file__).resolve().parents[2]
srcDir = repoDir / 'src'
sys.path.insert(0, str(srcDir))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import polars as pl  # noqa: E402

results = []


def processMemoryMb() -> float:
    """Resident memory of this process in MB (working set on Windows, RSS on Linux)."""
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                        ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                        ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                        ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
        counters = Counters()
        counters.cb = ctypes.sizeof(Counters)
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        kernel32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        kernel32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
        if not kernel32.K32GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            raise OSError(ctypes.get_last_error(), 'GetProcessMemoryInfo failed')
        return counters.WorkingSetSize / 2**20
    with open('/proc/self/statm') as file:
        return int(file.read().split()[1]) * os.sysconf('SC_PAGE_SIZE') / 2**20


def record(group: str, name: str, seconds: float | None = None, **values):
    """Keep one measurement and print it."""
    entry = {'group': group, 'name': name}
    if seconds is not None:
        entry['seconds'] = round(seconds, 4)
    entry.update({key: round(value, 2) if isinstance(value, float) else value for key, value in values.items()})
    results.append(entry)
    extra = ', '.join(f'{key}={value}' for key, value in entry.items() if key not in ('group', 'name', 'seconds'))
    timing = f"{entry['seconds']:.4f} s" if 'seconds' in entry else ''
    print(f'{group:<12} {name:<52} {timing:>12}  {extra}', flush=True)


def timed(function, *args, repeat: int = 1, **kwargs):
    """Return (best time of `repeat` runs, last result)."""
    best, result = None, None
    for _ in range(repeat):
        start = time.perf_counter()
        result = function(*args, **kwargs)
        elapsed = time.perf_counter() - start
        best = elapsed if best is None else min(best, elapsed)
    return best, result


# --- Data -------------------------------------------------------------------------------

def mixedRows(count: int) -> tuple[list, list]:
    """Rows of 20 mixed columns as a pyodbc cursor gives them, and their description."""
    names = [f'c{i:02d}' for i in range(20)]
    kinds = ['int', 'float', 'str', 'decimal', 'date', 'datetime', 'nullable', 'bool', 'str', 'int'] * 2
    day = dt.date(2026, 1, 1)
    moment = dt.datetime(2026, 1, 1, 8, 30)
    texts = [f'text {i}' for i in range(1000)]
    decimals = [Decimal(f'{i}.25') for i in range(1000)]
    rows = []
    for n in range(count):
        row = []
        for kind in kinds:
            if kind == 'int':
                row.append(n)
            elif kind == 'float':
                row.append(n * 0.5)
            elif kind == 'str':
                row.append(texts[n % 1000])
            elif kind == 'decimal':
                row.append(decimals[n % 1000])
            elif kind == 'date':
                row.append(day + dt.timedelta(days=n % 3650))
            elif kind == 'datetime':
                row.append(moment + dt.timedelta(minutes=n % 100000))
            elif kind == 'nullable':
                row.append(None if n % 3 == 0 else n)
            else:
                row.append(n % 2 == 0)
        rows.append(tuple(row))
    description = [(name, None, None, None, None, None, True) for name in names]
    return rows, description


def mixedFrame(rows: int, columns: int = 20) -> pl.DataFrame:
    """A DataFrame of `rows` × `columns` with integers, floats, texts and dates."""
    data = {}
    for i in range(columns):
        kind = i % 4
        if kind == 0:
            data[f'c{i:03d}'] = pl.int_range(0, rows, eager=True)
        elif kind == 1:
            data[f'c{i:03d}'] = pl.int_range(0, rows, eager=True) * 0.5
        elif kind == 2:
            data[f'c{i:03d}'] = pl.int_range(0, rows, eager=True).cast(pl.String).map_elements(
                lambda v: f'value {v}', return_dtype=pl.String) if rows <= 200_000 else \
                pl.Series([f'value {v % 1000}' for v in range(rows)])
        else:
            data[f'c{i:03d}'] = pl.date_range(dt.date(2000, 1, 1), dt.date(2000, 1, 1) + dt.timedelta(days=rows - 1),
                                              eager=True) if rows <= 3650 else \
                pl.Series([dt.date(2000, 1, 1) + dt.timedelta(days=v % 3650) for v in range(rows)])
    return pl.DataFrame(data)


def sqlScript(lines: int) -> str:
    """A script of `lines` lines with keywords, quotes, comments, parameters and parentheses."""
    block = ['--#- Block {n}',
             'SELECT a.id, (b.amount * (1 + c.rate)) AS total, \'text ; quoted\' AS label -- comment',
             'FROM schema_one.table_a a',
             'JOIN schema_two.table_b b ON (a.id = b.id AND b.kind IN (1, 2, 3))',
             'WHERE a.year = {year} AND /* block comment */ a.region = \'{region}\'',
             ';']
    out = []
    n = 0
    while len(out) < lines:
        n += 1
        out.extend(line.replace('{n}', str(n)) for line in block)
    return '\n'.join(out[:lines])


# --- Window -----------------------------------------------------------------------------

def makeWindow():
    """The real MainWindow with a temporary user folder and no DSN."""
    from PyQt6.QtWidgets import QApplication
    from MyPackages.AppPaths import AppPaths
    from MyPackages.YamlHandler import YamlHandler
    app = QApplication.instance() or QApplication(sys.argv)
    userDir = Path(tempfile.mkdtemp(prefix='luckperf_')) / 'LuckUserData'
    shutil.copytree(AppPaths(srcDir).settingsDir, userDir / 'Settings')
    for name in ('Sessions', 'Logs'):
        (userDir / name).mkdir()
    session = YamlHandler(str(userDir / 'Settings' / 'config_session.yaml'))
    session.index['prede_dsn'] = 'LUCK_PERFORMANCE_NO_DSN'
    session.save()
    from MyPackages.MainWindow import MainWindow
    window = MainWindow(srcDir, userDir)
    deadline = time.monotonic() + 30
    while window.asyncConnMan.isRunning() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    return app, window, userDir.parent


def deleteLater(app):
    """Run the deferred deletions and the garbage collector."""
    from PyQt6.QtCore import QEvent
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()
    gc.collect()


# --- Measurements -----------------------------------------------------------------------

def measureRowsToFrame(scale: float):
    """rowsToFrame with 10k, 100k and 1M rows of 20 mixed columns."""
    from MyPackages.core.queryRows import rowsToFrameWithNotes
    for count in (10_000, 100_000, 1_000_000):
        count = int(count * scale)
        rows, description = mixedRows(count)
        gc.collect()
        #Timed without tracemalloc, which slows the conversion several times; the peak of
        ##memory is measured in a second run
        seconds, frame = timed(rowsToFrameWithNotes, description, rows)
        del frame
        gc.collect()
        tracemalloc.start()
        frame, _ = rowsToFrameWithNotes(description, rows)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        record('rowsToFrame', f'{count:,} rows x 20 columns', seconds, pythonPeakMb=peak / 2**20,
               nullColumns=sum(dtype == pl.Null for dtype in frame.dtypes))
        del rows, frame
        gc.collect()


def measureModelRoles(window, scale: float):
    """PolarsModel.data() for each role a painted cell asks for."""
    from PyQt6.QtCore import Qt
    from MyPackages.MyResultTable import PolarsModel
    frame = mixedFrame(10_000, 20)
    model = PolarsModel(frame, window.appContext)
    calls = int(20_000 * max(scale, 0.1))
    indexes = [model.index(i % frame.height, i % frame.width) for i in range(calls)]
    roles = [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.FontRole,
             Qt.ItemDataRole.TextAlignmentRole, Qt.ItemDataRole.BackgroundRole,
             Qt.ItemDataRole.ForegroundRole, Qt.ItemDataRole.CheckStateRole,
             Qt.ItemDataRole.DecorationRole, Qt.ItemDataRole.SizeHintRole]
    for role in roles:
        seconds, _ = timed(lambda: [model.data(index, role) for index in indexes], repeat=3)
        record('model.data', f'{role.name} ({calls:,} calls)', seconds, microsecondsPerCall=seconds / calls * 1e6)


def measureResultsTable(app, window, scale: float):
    """Loading, repainting and sizing the columns of a 10k x 200 result."""
    frame = mixedFrame(int(10_000 * max(scale, 0.1)), 200)
    result = window.current_result
    result.resize(1600, 900)
    result.show()
    app.processEvents()
    seconds, _ = timed(result.loadData, frame, 'result')
    app.processEvents()
    record('results', f'loadData {frame.height:,} x {frame.width}', seconds)
    seconds, _ = timed(result.viewport().repaint, repeat=5)
    record('results', 'repaint of the visible cells', seconds)
    seconds, _ = timed(result.resizeColumnsToContents)
    record('results', 'resizeColumnsToContents', seconds)
    narrow = mixedFrame(int(10_000 * max(scale, 0.1)), 8)
    seconds, _ = timed(result.loadData, narrow, 'result')
    record('results', f'loadData {narrow.height:,} x {narrow.width}', seconds)


def measureEditor(app, window, scale: float):
    """rehighlight of a 20k-line script, and the work after a pause while typing in it."""
    lines = int(20_000 * max(scale, 0.1))
    text = sqlScript(lines)
    editor = window.current_etlEditor
    seconds, _ = timed(editor.setPlainText, text)
    record('editor', f'setPlainText {lines:,} lines', seconds)
    app.processEvents()
    seconds, _ = timed(editor.highlighter.rehighlight)
    record('editor', f'rehighlight {lines:,} lines', seconds)
    seconds, _ = timed(editor.toPlainText, repeat=5)
    record('editor', f'toPlainText {lines:,} lines', seconds)
    #The work done on the interface thread after a pause while typing
    from MyPackages.utils import plain_text_edit_methods as editorMethods
    if hasattr(editorMethods, 'findSpecialEntries'):
        seconds, _ = timed(lambda: editorMethods.findSpecialEntries(window, editor, text), repeat=3)
        record('editor', 'findSpecialEntries (pause while typing)', seconds)
    from MyPackages.AsyncEditor import AsyncEditor
    worker = AsyncEditor(window)
    holder = {}
    worker.finished.connect(lambda *args: holder.setdefault('args', args))
    seconds, _ = timed(worker.processTextEditor, editor, text)
    record('editor', 'AsyncEditor.processTextEditor (parentheses)', seconds)
    if 'args' in holder:
        seconds, _ = timed(lambda: window.paintParentheses(*holder['args']))
        record('editor', 'paintParentheses (interface thread)', seconds)


def measureBlockOfQueries(window, scale: float):
    """A block of 200 small queries run by AsyncExecute with an in-memory cursor."""
    from MyPackages.AsyncExecute import AsyncExecute

    class Cursor:
        """Cursor that answers every query with one small row."""
        description = [('n', None, None, None, None, None, True)]

        def execute(self, query, *params):
            return self

        def fetchmany(self, size=1):
            return [(1,)]

        def cancel(self):
            pass

        def close(self):
            pass

    class Connection:
        """Connection that gives the in-memory cursor."""
        def cursor(self):
            return Cursor()

    count = max(int(200 * scale), 20)
    window.conn = Connection()
    executor = AsyncExecute(window.current_tabName, window)
    tasks = pl.DataFrame([{'status': '', 'query': f'SELECT {i}', 'params': '{}', 'shape': '', 'time': '',
                           'resources': '', 'error': '', 'cls': 'console', 'saveAs': False}
                          for i in range(count)])
    executor.prepareTask(tasks)
    seconds, _ = timed(executor.run)
    record('block', f'{count} small queries', seconds, millisecondsPerQuery=seconds / count * 1000)
    seconds, _ = timed(gc.collect, repeat=3)
    record('block', 'one gc.collect() with the window loaded', seconds)
    window.conn = None


def measureExports(scale: float):
    """CSV and Excel exports of 1M rows of 20 columns, as execute_methods.toFile_save writes them."""
    frame = mixedFrame(int(1_000_000 * scale), 20)
    folder = Path(tempfile.mkdtemp(prefix='luckperf_export_'))
    try:
        before = processMemoryMb()
        seconds, _ = timed(frame.write_csv, file=str(folder / 'out.csv'), separator=';', include_header=True)
        record('export', f'CSV {frame.height:,} x 20', seconds, sizeMb=(folder / 'out.csv').stat().st_size / 2**20)

        def excel():
            from MyPackages.ResultExport import writeResult
            writeResult(frame, str(folder / 'out.xlsx'), 'excel')
            return processMemoryMb()
        seconds, after = timed(excel)
        record('export', f'Excel {frame.height:,} x 20', seconds,
               sizeMb=(folder / 'out.xlsx').stat().st_size / 2**20, memoryGrowthMb=after - before)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def measureClosedTabs(app, window, scale: float):
    """Memory of the process after opening and closing 20 tabs with results."""
    rows = int(100_000 * max(scale, 0.1))
    deleteLater(app)
    start = processMemoryMb()
    for number in range(20):
        window.newScriptTab()
        #A frame of its own in each tab: a clone would share the memory of the first one
        frame = pl.DataFrame({f'c{i:02d}': pl.int_range(number, rows + number, eager=True) * (i + 1)
                              for i in range(20)})
        window.current_result.loadData(frame, 'result')
        del frame
    app.processEvents()
    opened = processMemoryMb()
    for _ in range(20):
        window.current_etlEditor.setPlainText('')
        window.closeTab(window.tabWidget.currentIndex())
    deleteLater(app)
    closed = processMemoryMb()
    from MyPackages.MyResultTable import MyResultTable
    record('tabs', '20 tabs with results opened, then closed', None, startMb=start, openedMb=opened,
           closedMb=closed, retainedMb=closed - start, resultTablesLeft=len(window.findChildren(MyResultTable)))


groups = {
    'rowsToFrame': lambda ctx: measureRowsToFrame(ctx['scale']),
    'model': lambda ctx: measureModelRoles(ctx['window'], ctx['scale']),
    'results': lambda ctx: measureResultsTable(ctx['app'], ctx['window'], ctx['scale']),
    'editor': lambda ctx: measureEditor(ctx['app'], ctx['window'], ctx['scale']),
    'block': lambda ctx: measureBlockOfQueries(ctx['window'], ctx['scale']),
    'tabs': lambda ctx: measureClosedTabs(ctx['app'], ctx['window'], ctx['scale']),
    'export': lambda ctx: measureExports(ctx['scale']),
}


def main(argv=None) -> int:
    """Run the measurements and print them; save them as JSON when asked."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--quick', action='store_true', help='sizes divided by ten')
    parser.add_argument('--only', nargs='+', choices=sorted(groups), help='groups to run')
    parser.add_argument('--json', type=Path, help='file where the results are saved')
    args = parser.parse_args(argv)
    scale = 0.1 if args.quick else 1.0

    print(f'LUCK performance baseline - {platform.system()} {platform.release()}, '
          f'Python {platform.python_version()}, polars {pl.__version__}, scale {scale}')
    app, window, userRoot = makeWindow()
    context = {'app': app, 'window': window, 'scale': scale}
    try:
        for name in args.only or list(groups):
            groups[name](context)
    finally:
        window.close()
        app.processEvents()
        shutil.rmtree(userRoot, ignore_errors=True)
    if args.json:
        args.json.write_text(json.dumps({'system': platform.platform(), 'python': platform.python_version(),
                                         'polars': pl.__version__, 'scale': scale, 'results': results},
                                        indent=2), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
