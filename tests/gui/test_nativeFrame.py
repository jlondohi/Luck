# SPDX-License-Identifier: GPL-3.0-or-later
"""The native frame of Windows for the resizable frameless windows of LUCK.

On Windows the frame of a window (``WindowFrame``) gives it the styles of a resizable window
with a caption and answers the frame messages through the native event filter of the
application (``NativeFrameFilter``): the whole window is the client area (inset by the frame
while maximized), the edges and corners are given to the system, the free area of the title
bar is the caption of the window and its maximize button the maximize button of the system
(whose hover, press and click come from the mouse messages of the frame), and the end of a
move or a resize by the system is told to the window. The tests run on ``offscreen``, without native
windows: the functions of Windows used by the filter are replaced by a fake, and the
messages are built in memory.
"""
import ctypes
import sys

import pytest
from PyQt6.QtCore import QEvent, QPoint, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMainWindow, QPushButton

from MyPackages import NativeFrame
from MyPackages.NativeFrame import (NativeFrameFilter, NcCalcSizeParams, Rect, WindowMessage, edgeHitTest, htBottomRight, htCaption,
                                    htClient, htLeft, htMaxButton, htRight, htTop, htTopLeft, insetRect,
                                    usesNativeFrame, wmExitSizeMove, wmNcCalcSize, wmNcHitTest,
                                    wmNcLButtonDblClk, wmNcLButtonDown, wmNcLButtonUp, wmNcMouseLeave,
                                    wmNcMouseMove, wmNcRButtonDown, wmNcRButtonUp)
from MyPackages.WindowFrame import WindowFrame
from test_titleBarState import shownButton, windowOf
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


class FakeApi:
    """The functions of Windows used by the filter, recorded."""

    def __init__(self, zoomed=False, inset=9, client=(0, 0)):
        self.zoomed = zoomed
        self.inset = inset
        self.client = client
        self.framed = []
        self.points = []
        self.tracked = []
        self.menus = []

    def isZoomed(self, hwnd):
        return self.zoomed

    def frameInset(self, hwnd):
        return self.inset

    def clientPoint(self, hwnd, x, y):
        self.points.append((x, y))
        return self.client

    def applyFrame(self, hwnd):
        self.framed.append(hwnd)

    def trackFrameLeave(self, hwnd):
        self.tracked.append(hwnd)

    def openSystemMenu(self, hwnd, point):
        self.menus.append((hwnd, point))


class FakeFrame:
    """A frame that records what the filter tells it."""

    def __init__(self, window, code=htClient):
        self.window = window
        self.code = code
        self.hits = []
        self.finished = 0

    def hitTest(self, pos, maximized):
        self.hits.append((pos, maximized))
        return self.code

    def moveOrResizeFinished(self):
        self.finished += 1


def message(hwnd, kind, wParam=0, lParam=0):
    """A native message in memory, and its address as the filter receives it."""
    msg = WindowMessage()
    msg.hwnd = hwnd
    msg.message = kind
    msg.wParam = wParam
    msg.lParam = lParam
    return msg, ctypes.addressof(msg)


@pytest.fixture
def fakeFilter(qapp):
    """A native frame filter with fake functions of Windows, kept by the application."""
    previous = getattr(qapp, 'nativeFrameFilter', None)
    nativeFilter = NativeFrameFilter(api=FakeApi())
    qapp.nativeFrameFilter = nativeFilter
    yield nativeFilter
    if previous is None:
        del qapp.nativeFrameFilter
    else:
        qapp.nativeFrameFilter = previous


def testTheNativeFrameIsOnlyForTheNativePlatformOfWindows(qapp):
    expected = sys.platform == 'win32' and QGuiApplication.platformName() == 'windows'
    assert usesNativeFrame() == expected
    assert not usesNativeFrame()        #the tests run on offscreen


def testTheEdgesAndCornersAreGivenToTheSystem():
    assert edgeHitTest(800, 600, QPoint(1, 1)) == htTopLeft
    assert edgeHitTest(800, 600, QPoint(400, 2)) == htTop
    assert edgeHitTest(800, 600, QPoint(0, 300)) == htLeft
    assert edgeHitTest(800, 600, QPoint(798, 300)) == htRight
    assert edgeHitTest(800, 600, QPoint(799, 599)) == htBottomRight
    assert edgeHitTest(800, 600, QPoint(400, 300)) is None
    assert edgeHitTest(800, 600, QPoint(900, 300)) is None


def testTheMaximizedClientAreaIsInsetByTheFrame():
    rect = Rect(-9, -9, 2569, 1389)
    insetRect(rect, 9)
    assert (rect.left, rect.top, rect.right, rect.bottom) == (0, 0, 2560, 1380)


def testTheFrameOfAWindowDecidesItsAreas(qapp):
    window = QMainWindow()
    window.resize(800, 600)
    frame = WindowFrame(window)
    assert frame.hitTest(QPoint(1, 1), False) == htTopLeft
    assert frame.hitTest(QPoint(400, 300), False) == htClient
    #A maximized window has no edges
    assert frame.hitTest(QPoint(1, 1), True) == htClient
    #A window that cannot be resized has no edges either
    window.setFixedSize(800, 600)
    assert frame.hitTest(QPoint(1, 1), False) == htClient
    window.deleteLater()


def testOffscreenWindowsGetNoNativeFrame(qapp):
    window = QMainWindow()
    frame = WindowFrame(window)
    window.show()
    assert not frame.native
    assert frame.nativeHandle is None
    window.close()
    window.deleteLater()


def testANativeFrameHasNoEdgesOfLuck(qapp, monkeypatch):
    import MyPackages.WindowFrame as windowFrameModule
    monkeypatch.setattr(windowFrameModule, 'usesNativeFrame', lambda: True)
    window = QMainWindow()
    frame = WindowFrame(window)
    #Windows resizes the window from the edges answered by the hit test
    assert frame.native and frame.edges is None
    window.removeEventFilter(frame)
    window.deleteLater()


def testTheWholeWindowIsTheClientArea(fakeFilter):
    window = QMainWindow()
    fakeFilter.register(101, FakeFrame(window))
    params = NcCalcSizeParams()
    params.rgrc[0] = Rect(100, 50, 900, 650)
    msg, address = message(101, wmNcCalcSize, wParam=1, lParam=ctypes.addressof(params))
    assert fakeFilter.nativeEventFilter(b'windows_generic_MSG', address) == (True, 0)
    first = params.rgrc[0]
    assert (first.left, first.top, first.right, first.bottom) == (100, 50, 900, 650)
    #Maximized: inset by the frame that Windows puts outside the monitor
    fakeFilter.api.zoomed = True
    assert fakeFilter.nativeEventFilter(b'windows_generic_MSG', address) == (True, 0)
    assert (first.left, first.top, first.right, first.bottom) == (109, 59, 891, 641)
    #Without the rectangles of the client area, Windows and Qt answer
    msg2, address2 = message(101, wmNcCalcSize, wParam=0, lParam=ctypes.addressof(params))
    assert fakeFilter.nativeEventFilter(b'windows_generic_MSG', address2) == (False, 0)
    window.deleteLater()


def testTheHitTestComesFromTheFrameInLogicalPixels(fakeFilter, monkeypatch):
    window = QMainWindow()
    monkeypatch.setattr(window, 'devicePixelRatioF', lambda: 1.25)
    frame = FakeFrame(window, code=htTop)
    fakeFilter.register(102, frame)
    fakeFilter.api.client = (500, 25)
    #The point of the screen: x and y in the low and high words, with their sign
    x, y = -1000, 300
    lParam = ((y & 0xFFFF) << 16) | (x & 0xFFFF)
    msg, address = message(102, wmNcHitTest, lParam=lParam)
    assert fakeFilter.nativeEventFilter(b'windows_generic_MSG', address) == (True, htTop)
    assert fakeFilter.api.points == [(-1000, 300)]
    assert frame.hits == [(QPoint(400, 20), False)]
    window.deleteLater()


def testTheEndOfAMoveOrResizeIsToldToTheWindow(fakeFilter):
    window = QMainWindow()
    frame = FakeFrame(window)
    fakeFilter.register(103, frame)
    msg, address = message(103, wmExitSizeMove)
    assert fakeFilter.nativeEventFilter(b'windows_generic_MSG', address) == (False, 0)
    assert frame.finished == 1
    window.deleteLater()


def testOtherWindowsAndEventsAreLeftAlone(fakeFilter):
    window = QMainWindow()
    frame = FakeFrame(window)
    fakeFilter.register(104, frame)
    msg, address = message(999, wmNcHitTest)
    assert fakeFilter.nativeEventFilter(b'windows_generic_MSG', address) == (False, 0)
    msg2, address2 = message(104, wmNcHitTest)
    assert fakeFilter.nativeEventFilter(b'xcb_generic_event_t', address2) == (False, 0)
    assert frame.hits == []
    window.deleteLater()


def testADestroyedWindowIsForgotten(fakeFilter, qapp):
    window = QMainWindow()
    frame = WindowFrame(window)
    fakeFilter.register(105, frame)
    window.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    msg, address = message(105, wmNcHitTest)
    assert fakeFilter.nativeEventFilter(b'windows_generic_MSG', address) == (False, 0)
    assert 105 not in fakeFilter.frames


def testTheFrameRegistersItsNativeWindowAndAgainWhenItIsCreatedAgain(fakeFilter, qapp, monkeypatch):
    window = QMainWindow()
    frame = WindowFrame(window)
    #As on Windows: the frame watches the window and registers its native window when shown
    frame.native = True
    window.installEventFilter(frame)
    handles = iter([201, 202])
    current = {'hwnd': next(handles)}
    monkeypatch.setattr(window, 'winId', lambda: current['hwnd'])
    window.show()
    assert frame.nativeHandle == 201
    assert fakeFilter.frames[201] is frame
    assert fakeFilter.api.framed == [201]
    #A new native window (another parent): the old handle is forgotten, the new one framed
    current['hwnd'] = next(handles)
    qapp.sendEvent(window, QEvent(QEvent.Type.WinIdChange))
    assert frame.nativeHandle == 202
    assert 201 not in fakeFilter.frames and fakeFilter.frames[202] is frame
    assert fakeFilter.api.framed == [201, 202]
    #The same native window is framed once
    qapp.sendEvent(window, QEvent(QEvent.Type.Show))
    assert fakeFilter.api.framed == [201, 202]
    window.close()
    window.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    assert 202 not in fakeFilter.frames


@pytest.mark.skipif(sys.platform != 'win32', reason='The functions of Windows exist on Windows')
def testTheFunctionsOfWindowsAreBound():
    api = NativeFrame.WindowsApi()
    assert api.frameInset(None) > 0
    assert api.isZoomed(None) is False


def pointOf(widget, window):
    """The center of `widget`, in the coordinates of its window."""
    return widget.mapTo(window, widget.rect().center())


def freePointOf(titleBar, window):
    """A point of the title bar with no widget under it, in the coordinates of its window."""
    y = titleBar.height() // 2
    for x in range(10, titleBar.width() - 10):
        if titleBar.childAt(QPoint(x, y)) is None:
            return titleBar.mapTo(window, QPoint(x, y))
    raise AssertionError('The title bar has no free area')


@pytest.mark.parametrize('kind', ['main', 'unlinked', 'copy'])
def testTheTitleBarIsTheCaptionAndItsMaximizeButtonThatOfTheSystem(mainWindow, kind):
    window = windowOf(kind, mainWindow)
    frame = window.windowFrame
    titleBar = window.fm_title
    buttons = [button for button in titleBar.findChildren(QPushButton) if button.isVisible()]
    assert titleBar.bt_maximize in buttons and titleBar.bt_close in buttons
    for button in buttons:
        expected = htMaxButton if button is titleBar.bt_maximize else htClient
        assert frame.hitTest(pointOf(button, window), False) == expected, button.objectName()
    assert frame.hitTest(freePointOf(titleBar, window), False) == htCaption
    if titleBar.lbl_title.isVisible():
        assert frame.hitTest(pointOf(titleBar.lbl_title, window), False) == htCaption
    #Below the title bar, the window
    assert frame.hitTest(QPoint(window.width() // 2, window.height() // 2), False) == htClient
    #The edges come first, also over the title bar; a maximized window has none
    top = QPoint(freePointOf(titleBar, window).x(), 1)
    assert frame.hitTest(top, False) == htTop
    assert frame.hitTest(top, True) == htCaption
    assert frame.hitTest(QPoint(0, top.y()), True) == htCaption
    window.close()


def testTheRestoreButtonIsTheMaximizeButtonOfTheSystem(mainWindow):
    window = windowOf('unlinked', mainWindow)
    titleBar = window.fm_title
    window.showMaximized()
    QApplication.processEvents()
    assert shownButton(titleBar) == 'restore'
    assert window.windowFrame.maximizeButton() is titleBar.bt_normalize
    assert window.windowFrame.hitTest(pointOf(titleBar.bt_normalize, window), True) == htMaxButton
    window.close()


def testADisabledMaximizeButtonIsNotThatOfTheSystem(mainWindow):
    window = windowOf('unlinked', mainWindow)
    titleBar = window.fm_title
    titleBar.bt_maximize.setEnabled(False)
    assert window.windowFrame.hitTest(pointOf(titleBar.bt_maximize, window), False) == htClient
    window.windowFrame.pressMaximize()
    assert not titleBar.bt_maximize.isDown()
    window.close()


def testTheHoverOfTheMaximizeButtonIsDrawn(mainWindow):
    window = windowOf('main', mainWindow)
    button = window.fm_title.bt_maximize
    plain = button.grab().toImage()
    window.windowFrame.setMaximizeHover(True)
    assert button.grab().toImage() != plain
    window.windowFrame.setMaximizeHover(False)
    assert button.grab().toImage() == plain
    window.close()


def testTheMaximizeButtonGetsItsHoverPressAndClickFromTheFrame(fakeFilter, mainWindow):
    window = windowOf('unlinked', mainWindow)
    titleBar = window.fm_title
    fakeFilter.register(301, window.windowFrame)

    def send(kind, code):
        msg, address = message(301, kind, wParam=code)
        return fakeFilter.nativeEventFilter(b'windows_generic_MSG', address)

    underMouse = lambda button: bool(button.property('frameHover'))
    #The hover follows the pointer over the button; the leave of the frame area is asked for
    assert send(wmNcMouseMove, htMaxButton) == (False, 0)
    assert underMouse(titleBar.bt_maximize)
    assert fakeFilter.api.tracked == [301]
    assert send(wmNcMouseMove, htCaption) == (False, 0)
    assert not underMouse(titleBar.bt_maximize)
    send(wmNcMouseMove, htMaxButton)
    assert send(wmNcMouseLeave, 0) == (False, 0)
    assert not underMouse(titleBar.bt_maximize)
    #A press and a release over the button click it; the system does not see them
    assert send(wmNcLButtonDown, htMaxButton) == (True, 0)
    assert titleBar.bt_maximize.isDown()
    assert send(wmNcLButtonUp, htMaxButton) == (True, 0)
    QApplication.processEvents()
    assert window.isMaximized() and shownButton(titleBar) == 'restore'
    #The restore button, now shown, is the maximize button of the system
    send(wmNcMouseMove, htMaxButton)
    assert underMouse(titleBar.bt_normalize) and not underMouse(titleBar.bt_maximize)
    assert send(wmNcLButtonDblClk, htMaxButton) == (True, 0)
    send(wmNcLButtonUp, htMaxButton)
    QApplication.processEvents()
    assert not window.isMaximized() and shownButton(titleBar) == 'maximize'
    #Leaving the button cancels its press; a release without a press does not click
    send(wmNcLButtonDown, htMaxButton)
    send(wmNcMouseMove, htCaption)
    assert not titleBar.bt_maximize.isDown()
    assert send(wmNcLButtonUp, htMaxButton) == (True, 0)
    QApplication.processEvents()
    assert not window.isMaximized()
    #The buttons of the caption itself go to the system
    assert send(wmNcLButtonDown, htCaption) == (False, 0)
    assert send(wmNcLButtonUp, htCaption) == (False, 0)
    fakeFilter.unregister(301)
    window.close()


def testARightClickOnTheCaptionOpensTheSystemMenu(fakeFilter, mainWindow):
    fakeFilter.register(302, mainWindow.windowFrame)
    point = (40 << 16) | 300

    def send(kind, code):
        msg, address = message(302, kind, wParam=code, lParam=point)
        return fakeFilter.nativeEventFilter(b'windows_generic_MSG', address)

    assert send(wmNcRButtonDown, htCaption) == (True, 0)
    assert fakeFilter.api.menus == []
    assert send(wmNcRButtonUp, htCaption) == (True, 0)
    assert fakeFilter.api.menus == [(302, point)]
    #Elsewhere the click is not of the caption
    assert send(wmNcRButtonDown, htMaxButton) == (False, 0)
    assert send(wmNcRButtonUp, htMaxButton) == (False, 0)
    assert len(fakeFilter.api.menus) == 1


def testWithAltTheIconReceivesItsClicks(mainWindow, monkeypatch):
    """The system took them: the icon is part of the caption of the window."""
    mainWindow.resize(1400, 700)
    QApplication.processEvents()
    frame, titleBar = mainWindow.windowFrame, mainWindow.fm_title
    assert titleBar.lbl_title.isVisible()
    icon, free = pointOf(titleBar.lbl_title, mainWindow), freePointOf(titleBar, mainWindow)
    assert frame.hitTest(icon, False) == htCaption

    monkeypatch.setattr(type(frame), 'altPressed', staticmethod(lambda: True))

    assert frame.hitTest(icon, False) == htClient
    assert frame.hitTest(free, False) == htCaption


def clickTheIcon(window, button=Qt.MouseButton.RightButton, modifiers=Qt.KeyboardModifier.AltModifier):
    QTest.mouseClick(window.fm_title.lbl_title, button, modifiers)


def testThreeRightClicksWithAltOpenTheHiddenMessage(mainWindow, monkeypatch):
    opened = []
    monkeypatch.setattr(mainWindow, 'disguiseFrame', lambda: opened.append(True))

    for expected in ([], [], [True], [True], [True], [True, True]):
        clickTheIcon(mainWindow)
        assert opened == expected


def testClicksFarApartDoNotOpenTheHiddenMessage(mainWindow, monkeypatch):
    opened = []
    monkeypatch.setattr(mainWindow, 'disguiseFrame', lambda: opened.append(True))

    clickTheIcon(mainWindow)
    clickTheIcon(mainWindow)
    assert mainWindow.timerDsgs.isActive()
    mainWindow.timerDsgs.timeout.emit()
    clickTheIcon(mainWindow)

    assert opened == []
