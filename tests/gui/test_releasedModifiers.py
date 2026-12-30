# SPDX-License-Identifier: GPL-3.0-or-later
"""A test that simulates a modifier key does not leave it pressed for the next one."""
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QWidget


@pytest.mark.parametrize('modifier', [Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.ControlModifier])
def testTheKeysAreReleasedBetweenTests(qtbot, modifier):
    assert QGuiApplication.keyboardModifiers() == Qt.KeyboardModifier.NoModifier
    widget = QWidget()
    qtbot.addWidget(widget)

    QTest.mouseClick(widget, Qt.MouseButton.LeftButton, modifier)

    assert QGuiApplication.keyboardModifiers() == modifier
