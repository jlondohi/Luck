# SPDX-License-Identifier: GPL-3.0-or-later
"""Parameter panel tests for MyPackages.utils.plain_text_edit_methods.

When a session is restored, every tab is created first and the last one stays
active (``current_pManager`` / ``current_paramsEtl``). These tests reproduce
that situation with three tabs and check that each tab keeps its own
parameter fields and values.
"""
from types import MethodType

import pytest
from PyQt6.QtCore import QCoreApplication, QEvent
from PyQt6.QtWidgets import QLineEdit, QPlainTextEdit, QWidget

from MyPackages.MyParamsManager import MyFlowLayout
from MyPackages.utils import plain_text_edit_methods as ptem
from helpers.fakes import FakeConfig, makeFakeQtParent
from MyPackages.MainWindow import MainWindow

reParameters = MainWindow.re_parameters
boundFunctions = ('updatePManager', 'addParamToManager', 'paramDefiner', 'paramSearcher',
                  'findSpecialEntries')


def makeManager(qtbot) -> QWidget:
    """Minimal stand-in for MyParamsManager: a widget with a flow layout and a bag."""
    manager = QWidget()
    qtbot.addWidget(manager)
    manager.setLayout(MyFlowLayout())
    manager.parameterBag = {}
    return manager


def fieldValues(manager: QWidget) -> dict:
    """Return {parameter: value} for the fields currently shown in a manager."""
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    return {field.objectName()[4:]: field.text() for field in manager.findChildren(QLineEdit)}


@pytest.fixture
def session(qtbot):
    """Fake MainWindow with three tabs; the last one is the active tab."""
    tabInfo = {}
    for number, params in enumerate([{'{year}': '2024'}, {'{month}': '05'}, {'{day}': '31'}], 1):
        editor = QPlainTextEdit()
        qtbot.addWidget(editor)
        tabInfo[f'tab{number}'] = {'text_editor': editor, 'params_manager': makeManager(qtbot),
                                   'dict_paramsEtl': params}
    lastTab = tabInfo['tab3']
    fake = makeFakeQtParent(
        tabWidget=object(),
        tabInfo=tabInfo,
        re_parameters=reParameters,
        cfg_session=FakeConfig({'prede_font': {'editor-font': 'Arial', 'editor-size': 10}}),
        current_pManager=lastTab['params_manager'],
        current_paramsEtl=lastTab['dict_paramsEtl'],
        #A text is being processed, so the parenthesis texts wait and nothing is sent
        parenthesisInFlight=(None, ''),
    )
    for name in boundFunctions:
        setattr(fake, name, MethodType(getattr(ptem, name), fake))
    return fake


def restoreAllTabs(fake):
    """Same call MainWindow.__init__ makes for each restored tab."""
    for tabData in fake.tabInfo.values():
        fake.updatePManager((tabData['params_manager'], tabData['dict_paramsEtl']))


def testATypedParameterShowsItsDefaultWhileItsFieldIsEmpty(session):
    manager = session.current_pManager
    session.updatePManager((manager, {'{d:date=today-1}': '', '{r:str}': ''}))
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)

    placeholders = {field.objectName()[4:]: field.placeholderText() for field in manager.findChildren(QLineEdit)}
    assert placeholders == {'{d:date=today-1}': 'today-1', '{r:str}': 'None'}


def testRestoredTabsShowTheirOwnParameters(session):
    restoreAllTabs(session)

    shown = {name: fieldValues(tab['params_manager']) for name, tab in session.tabInfo.items()}
    assert shown == {'tab1': {'{year}': '2024'}, 'tab2': {'{month}': '05'}, 'tab3': {'{day}': '31'}}


def testRestoringDoesNotWriteIntoTheActiveTab(session):
    restoreAllTabs(session)

    assert session.tabInfo['tab3']['dict_paramsEtl'] == {'{day}': '31'}


def testEditingAFieldUpdatesItsOwnTab(session):
    restoreAllTabs(session)
    [yearField] = session.tabInfo['tab1']['params_manager'].findChildren(QLineEdit)

    yearField.setText('2026')

    assert session.tabInfo['tab1']['dict_paramsEtl'] == {'{year}': '2026'}
    assert session.tabInfo['tab3']['dict_paramsEtl'] == {'{day}': '31'}


def testTextOfABackgroundEditorUpdatesItsOwnTab(session):
    """After a restore, each editor reports its text (textReady) while tab3 is active."""
    restoreAllTabs(session)
    tab1 = session.tabInfo['tab1']

    session.findSpecialEntries(tab1['text_editor'], 'SELECT * FROM t WHERE y = {year} AND c = {city}')

    assert tab1['dict_paramsEtl'] == {'{year}': '2024', '{city}': ''}
    assert fieldValues(tab1['params_manager']) == {'{city}': '', '{year}': '2024'}
    assert session.tabInfo['tab3']['dict_paramsEtl'] == {'{day}': '31'}
    assert fieldValues(session.tabInfo['tab3']['params_manager']) == {'{day}': '31'}


def testDefaultCallsStillUseTheActiveTab(session):
    """Calls without explicit targets (typing in the active tab) keep their behavior."""
    tab3 = session.tabInfo['tab3']

    session.paramSearcher('SELECT {day}, {hour}')

    assert tab3['dict_paramsEtl'] == {'{day}': '31', '{hour}': ''}
    assert fieldValues(tab3['params_manager']) == {'{day}': '31', '{hour}': ''}
