# SPDX-License-Identifier: GPL-3.0-or-later
"""The texts that Qt writes, such as the buttons of the messages, are in the language of LUCK."""
import logging

import pytest
from PyQt6.QtCore import QCoreApplication
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QApplication, QDialogButtonBox, QMessageBox

from MyPackages.utils.window_methods import applyQtLanguage
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

Button = QMessageBox.StandardButton
texts = {'en-US': ['Yes', 'No', 'Cancel', 'Save', 'Discard', 'OK'],
         'es-CO': ['Sí', 'No', 'Cancelar', 'Guardar', 'Descartar', 'Aceptar']}


@pytest.fixture(autouse=True)
def englishAgain(mainWindow):
    """The language of Qt is of the application, so the next test needs it as it was."""
    yield
    QApplication.removeTranslator(mainWindow.qtTranslator)


def buttonTexts() -> list[str]:
    box = QMessageBox()
    return [box.addButton(button).text().replace('&', '')
            for button in (Button.Yes, Button.No, Button.Cancel, Button.Save, Button.Discard, Button.Ok)]


def testTheButtonsFollowTheLanguageOfLuck(mainWindow):
    assert buttonTexts() == texts['en-US']

    for language in ('es-CO', 'en-US', 'es-CO'):
        mainWindow.changeLanguage(language)
        assert buttonTexts() == texts[language]


def testAnOpenDialogChangesToo(mainWindow, qtbot):
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    qtbot.addWidget(box)
    box.show()

    mainWindow.changeLanguage('es-CO')
    QApplication.processEvents()

    assert box.buttons()[0].text() == 'Cancelar'


def testTheKeysKeepTheNamesOfTheSettings(mainWindow):
    mainWindow.changeLanguage('es-CO')

    for keys in ('Ctrl+Shift+F', 'Shift+F5', 'Ctrl+PgDown', 'Del'):
        assert QKeySequence(keys).toString(QKeySequence.SequenceFormat.NativeText) == keys
        assert QKeySequence(keys).toString(QKeySequence.SequenceFormat.PortableText) == keys


def testATextWithoutTranslationIsNotLost(mainWindow):
    mainWindow.changeLanguage('es-CO')

    for text in ('Some text', 'Conexión'):
        assert QCoreApplication.translate('Unknown', text) == text


def testALanguageWithoutTextsOfQtStaysInEnglish(mainWindow, caplog):
    mainWindow.changeLanguage('es-CO')
    mainWindow.lgg = 'eo-XX'

    with caplog.at_level(logging.WARNING):
        applyQtLanguage(mainWindow)

    assert buttonTexts() == texts['en-US']
    assert 'eo-XX' in caplog.text
