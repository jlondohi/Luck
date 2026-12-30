# SPDX-License-Identifier: GPL-3.0-or-later
"""The real MainWindow starts with a session tree file of an unexpected shape.

The user folder and ODBC are the ones of test_MainWindow: nothing is read from or written
to the user's real folders, and no database is contacted.
"""
import json

import pytest

from MyPackages.MainWindow import MainWindow
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)


@pytest.mark.parametrize('content', ['[]', 'null', '{}', '{"date": "2026-12-06", "tree": [1, 2]}',
                                     '{"date": "2026-12-06", "tree": {"db1": ["t1"]}}'])
def testTheMainWindowStartsWithATreeOfAnUnexpectedShape(qtbot, srcPath, userDataDir, connectCalls, content):
    """Before the shape of the tree was checked, every one of these files raised AttributeError while the window was built."""
    (userDataDir / 'Sessions' / 'session_tree.json').write_text(content, encoding='utf-8')

    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)

    assert window.isVisible()
    assert window.actualSession.sessionTreeExists is False
    assert window.dataBaseTree.treeModel.rowCount() == 0
    window.close()


def testTheMainWindowShowsAValidTree(qtbot, srcPath, userDataDir, connectCalls):
    tree = {'date': '2026-12-06', 'tree': {'db1': {'t1': [None, None], 't2': [None, None]}, 'db2': {}}}
    (userDataDir / 'Sessions' / 'session_tree.json').write_text(json.dumps(tree), encoding='utf-8')

    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)

    model = window.dataBaseTree.treeModel
    assert [model.item(row).text() for row in range(model.rowCount())] == ['db1', 'db2']
    assert model.item(0).rowCount() == 2
    window.close()
