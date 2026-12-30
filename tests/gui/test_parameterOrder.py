# SPDX-License-Identifier: GPL-3.0-or-later
"""The parameters panel lists the shortest names first, then alphabetically.

Before, the parameters were listed only in alphabetical order. A fake MainWindow
with the real functions of ``plain_text_edit_methods`` is used, as in
test_paramsManagerTabs.
"""
from types import MethodType

from PyQt6.QtCore import QCoreApplication, QEvent
from PyQt6.QtWidgets import QLabel, QWidget

from MyPackages.MyParamsManager import MyFlowLayout
from MyPackages.utils import plain_text_edit_methods as ptem
from helpers.fakes import FakeConfig, makeFakeQtParent


def makeWindow(qtbot):
    manager = QWidget()
    qtbot.addWidget(manager)
    manager.setLayout(MyFlowLayout())
    manager.parameterBag = {}
    fake = makeFakeQtParent(
        tabWidget=object(),
        cfg_session=FakeConfig({'prede_font': {'editor-font': 'Arial', 'editor-size': 10}}),
        current_pManager=manager,
        current_paramsEtl={},
    )
    for name in ('updatePManager', 'addParamToManager', 'paramDefiner'):
        setattr(fake, name, MethodType(getattr(ptem, name), fake))
    return fake, manager


def shownOrder(manager):
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    layout = manager.layout()
    return [layout.itemAt(index).widget().findChild(QLabel).text() for index in range(layout.count())]


def testTheShortestNamesGoFirstThenAlphabetically(qtbot):
    fake, manager = makeWindow(qtbot)
    params = {'{month}': '', '{id}': '', '{year}': '', '{day}': '', '{start_date}': '', '{a}': '', '{end}': ''}

    fake.updatePManager((manager, params))

    assert shownOrder(manager) == ['{a}', '{id}', '{day}', '{end}', '{year}', '{month}', '{start_date}']


def testTheOrderKey():
    assert sorted(['bb', 'a', 'ab', 'c', 'aaa'], key=ptem.parameterOrder) == ['a', 'c', 'ab', 'bb', 'aaa']
