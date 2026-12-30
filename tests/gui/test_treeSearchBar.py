# SPDX-License-Identifier: GPL-3.0-or-later
"""The search bar of the Ecosystem tab filters the tree of databases after a pause."""
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def testTheSearchBarFiltersAfterAPause(mainWindow, qtbot, monkeypatch):
    tree = mainWindow.dataBaseTree
    filtered = []
    monkeypatch.setattr(tree, 'filterTree', lambda text: filtered.append(text))

    for text in ('s', 'sa', 'sal'):
        mainWindow.treeSearchBar.setText(text)
    assert filtered == []

    qtbot.waitUntil(lambda: filtered == ['sal'], timeout=10000)
