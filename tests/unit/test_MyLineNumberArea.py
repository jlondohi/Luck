# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for MyPackages.MyLineNumberArea.sizeHint.

A plain QPlainTextEdit stands in for MyPlainTextEdit: it only needs the
``lineNumberAreaWidth`` method the line number area asks for.
"""
from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QPlainTextEdit

from MyPackages.MyLineNumberArea import MyLineNumberArea


class FakeEditor(QPlainTextEdit):
    def lineNumberAreaWidth(self, *args):
        return 42


def testSizeHintUsesTheWidthOfTheEditor(qtbot):
    editor = FakeEditor()
    qtbot.addWidget(editor)
    lineNumberArea = MyLineNumberArea(editor)

    assert lineNumberArea.sizeHint() == QSize(42, 0)
