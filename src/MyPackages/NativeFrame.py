# SPDX-License-Identifier: GPL-3.0-or-later
"""
The native frame of Windows for the resizable frameless windows of LUCK.

A frameless Qt window has, on Windows, no frame of the system: Windows sees a window that
cannot be resized and has no caption, so it offers none of what a normal window gets (Snap
with Windows + arrows and by dragging, the snap layouts of Windows 11, the resize from the
edges with the cursor of the system, the shadow and the rounded corners). The native frame
gives the window the styles of a resizable window with a caption (``WS_THICKFRAME`` and
``WS_CAPTION``) and hides the frame they bring:

- ``WM_NCCALCSIZE`` gives the whole window to the client area, so nothing of the frame is
  drawn; a maximized window, which Windows places with its frame outside the monitor, has
  its client area inset by that frame, so that it is exactly the free area of the monitor.
- ``WM_NCHITTEST`` tells Windows what is under the pointer: the edges and corners, which the
  system then resizes with its own cursor; the caption (the free area of the title bar of
  LUCK), which the system moves, snaps, maximizes with a double click and opens its system
  menu on; the maximize button, over which Windows 11 shows its snap layouts; or the client
  area, handled by Qt. The window (``WindowFrame``) decides the area.
- Over the maximize button the mouse messages are those of the frame (``WM_NCMOUSEMOVE``,
  ``WM_NCLBUTTONDOWN``, ``WM_NCLBUTTONUP``, ``WM_NCMOUSELEAVE``), not those of Qt: the
  filter gives the button its hover, its press and its click from them, and keeps them
  from the system, which would draw a button of its own.
- ``WM_EXITSIZEMOVE`` tells the window that the system finished moving or resizing it.
- ``DwmExtendFrameIntoClientArea`` lets Windows 11 draw its rounded corners, its thin border
  and its shadow.

The native frame is used only on Windows with the native platform of Qt, not on
``offscreen``. The functions that decide the areas take no native window, and the native
functions used by the filter can be replaced, so all of it is tested on every system.
"""
import ctypes
import sys

from PyQt6 import sip
from PyQt6.QtCore import QAbstractNativeEventFilter, QPoint, QRect, Qt
from PyQt6.QtGui import QGuiApplication

from MyPackages.WindowEdges import edgesAt

#Window styles of Windows
gwlStyle = -16
wsCaption = 0x00C00000
wsThickFrame = 0x00040000
#SetWindowPos: only tell the window that its frame changed
frameChangedFlags = 0x0020 | 0x0002 | 0x0001 | 0x0004 | 0x0010
#Messages
wmNcCalcSize = 0x0083
wmNcHitTest = 0x0084
wmExitSizeMove = 0x0232
wmNcMouseMove = 0x00A0
wmNcLButtonDown = 0x00A1
wmNcLButtonUp = 0x00A2
wmNcLButtonDblClk = 0x00A3
wmNcMouseLeave = 0x02A2
wmNcRButtonDown = 0x00A4
wmNcRButtonUp = 0x00A5
#Asks a window to open its system menu at a point of the screen
wmPopupSystemMenu = 0x0313
#TrackMouseEvent: the leave of the frame area
tmeLeave = 0x0002
tmeNonClient = 0x0010
#Hit test codes
htClient = 1
htCaption = 2
htMaxButton = 9
htLeft, htRight, htTop, htTopLeft, htTopRight, htBottom, htBottomLeft, htBottomRight = 10, 11, 12, 13, 14, 15, 16, 17
#System metrics of the frame: its width and the padding of the border
smCxSizeFrame = 32
smCxPaddedBorder = 92

#The hit test code of each edge or corner
edgeCodes = {
    Qt.Edge.LeftEdge: htLeft,
    Qt.Edge.RightEdge: htRight,
    Qt.Edge.TopEdge: htTop,
    Qt.Edge.BottomEdge: htBottom,
    Qt.Edge.TopEdge | Qt.Edge.LeftEdge: htTopLeft,
    Qt.Edge.TopEdge | Qt.Edge.RightEdge: htTopRight,
    Qt.Edge.BottomEdge | Qt.Edge.LeftEdge: htBottomLeft,
    Qt.Edge.BottomEdge | Qt.Edge.RightEdge: htBottomRight,
}


class Point(ctypes.Structure):
    """A point of Windows (POINT)."""
    _fields_ = [('x', ctypes.c_long), ('y', ctypes.c_long)]


class Rect(ctypes.Structure):
    """A rectangle of Windows (RECT), with its right and bottom sides."""
    _fields_ = [('left', ctypes.c_long), ('top', ctypes.c_long), ('right', ctypes.c_long), ('bottom', ctypes.c_long)]


class WindowMessage(ctypes.Structure):
    """A message of Windows (MSG), as the native event filter receives it."""
    _fields_ = [('hwnd', ctypes.c_void_p), ('message', ctypes.c_uint), ('wParam', ctypes.c_size_t),
                ('lParam', ctypes.c_ssize_t), ('time', ctypes.c_ulong), ('pt', Point)]


class NcCalcSizeParams(ctypes.Structure):
    """The rectangles of ``WM_NCCALCSIZE`` (NCCALCSIZE_PARAMS): the first one is the client area."""
    _fields_ = [('rgrc', Rect * 3), ('lppos', ctypes.c_void_p)]


class Margins(ctypes.Structure):
    """The margins of the frame extended into the client area (MARGINS)."""
    _fields_ = [('cxLeftWidth', ctypes.c_int), ('cxRightWidth', ctypes.c_int),
                ('cyTopHeight', ctypes.c_int), ('cyBottomHeight', ctypes.c_int)]


class TrackMouseEventParams(ctypes.Structure):
    """What ``TrackMouseEvent`` follows (TRACKMOUSEEVENT)."""
    _fields_ = [('cbSize', ctypes.c_uint), ('dwFlags', ctypes.c_uint),
                ('hwndTrack', ctypes.c_void_p), ('dwHoverTime', ctypes.c_uint)]


def usesNativeFrame() -> bool:
    """Whether the windows of LUCK get the native frame: on Windows, with its platform of Qt."""
    return (sys.platform == 'win32' and QGuiApplication.instance() is not None
            and QGuiApplication.platformName() == 'windows')


def isDeleted(obj) -> bool:
    """Whether a Qt object was destroyed (an object that is not of Qt never is)."""
    return isinstance(obj, sip.simplewrapper) and sip.isdeleted(obj)


def edgeHitTest(width: int, height: int, pos: QPoint) -> int | None:
    """
    The hit test code of the edge or corner of a window under a position, or None away from
    the edges (the same zone as the edges resized by LUCK, ``WindowEdges``).

    Args:
        width (int): The width of the window.
        height (int): The height of the window.
        pos (QPoint): The position, in the coordinates of the window.

    Returns:
        int | None: The code of the edge or corner.
    """
    edges = edgesAt(QRect(0, 0, width, height), pos)
    return edgeCodes.get(edges) if edges is not None else None


def insetRect(rect: Rect, inset: int):
    """
    Moves each side of the rectangle inwards by `inset`.

    Args:
        rect (Rect): The rectangle, changed in place.
        inset (int): The distance, in physical pixels.
    """
    rect.left += inset
    rect.top += inset
    rect.right -= inset
    rect.bottom -= inset


class WindowsApi:
    """The functions of Windows used by the native frame, bound once."""

    def __init__(self):
        """Binds the functions of user32 and dwmapi."""
        user32 = ctypes.WinDLL('user32')
        dwmapi = ctypes.WinDLL('dwmapi')
        self.getWindowLongPtr = user32.GetWindowLongPtrW
        self.getWindowLongPtr.restype = ctypes.c_ssize_t
        self.getWindowLongPtr.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.setWindowLongPtr = user32.SetWindowLongPtrW
        self.setWindowLongPtr.restype = ctypes.c_ssize_t
        self.setWindowLongPtr.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        self.setWindowPos = user32.SetWindowPos
        self.setWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        self.isZoomedFunction = user32.IsZoomed
        self.isZoomedFunction.argtypes = [ctypes.c_void_p]
        self.getDpiForWindow = user32.GetDpiForWindow
        self.getDpiForWindow.argtypes = [ctypes.c_void_p]
        self.getDpiForSystem = user32.GetDpiForSystem
        self.getSystemMetricsForDpi = user32.GetSystemMetricsForDpi
        self.getSystemMetricsForDpi.argtypes = [ctypes.c_int, ctypes.c_uint]
        self.screenToClient = user32.ScreenToClient
        self.screenToClient.argtypes = [ctypes.c_void_p, ctypes.POINTER(Point)]
        self.extendFrame = dwmapi.DwmExtendFrameIntoClientArea
        self.extendFrame.argtypes = [ctypes.c_void_p, ctypes.POINTER(Margins)]
        self.trackMouseEvent = user32.TrackMouseEvent
        self.trackMouseEvent.argtypes = [ctypes.POINTER(TrackMouseEventParams)]
        self.postMessage = user32.PostMessageW
        self.postMessage.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]

    def isZoomed(self, hwnd) -> bool:
        """Whether the window is maximized."""
        return bool(self.isZoomedFunction(hwnd))

    def frameInset(self, hwnd) -> int:
        """The frame that Windows puts outside the monitor around a maximized window."""
        dpi = self.getDpiForWindow(hwnd) or self.getDpiForSystem()
        return self.getSystemMetricsForDpi(smCxSizeFrame, dpi) + self.getSystemMetricsForDpi(smCxPaddedBorder, dpi)

    def clientPoint(self, hwnd, x: int, y: int) -> tuple:
        """A point of the screen in the client area of the window, in physical pixels."""
        point = Point(x, y)
        self.screenToClient(hwnd, ctypes.byref(point))
        return point.x, point.y

    def trackFrameLeave(self, hwnd):
        """Asks Windows for ``WM_NCMOUSELEAVE`` when the pointer leaves the frame area."""
        params = TrackMouseEventParams(ctypes.sizeof(TrackMouseEventParams), tmeLeave | tmeNonClient, hwnd, 0)
        self.trackMouseEvent(ctypes.byref(params))

    def openSystemMenu(self, hwnd, point: int):
        """Opens the system menu of the window at `point`, the lParam of a mouse message of the frame."""
        self.postMessage(hwnd, wmPopupSystemMenu, 0, point)

    def applyFrame(self, hwnd):
        """Gives the window the styles of a resizable window with a caption, and the shadow."""
        style = self.getWindowLongPtr(hwnd, gwlStyle)
        self.setWindowLongPtr(hwnd, gwlStyle, style | wsCaption | wsThickFrame)
        margins = Margins(0, 0, 1, 0)
        self.extendFrame(hwnd, ctypes.byref(margins))
        self.setWindowPos(hwnd, None, 0, 0, 0, 0, frameChangedFlags)


class NativeFrameFilter(QAbstractNativeEventFilter):
    """
    Native event filter of the application: the frame messages of the windows with the
    native frame. Each window registers its native handle with its ``WindowFrame``.

    Attributes:
        frames (dict): The ``WindowFrame`` of each registered native handle.
        api (WindowsApi | None): The functions of Windows (replaced in the tests).
    """

    def __init__(self, api=None):
        """
        Starts with no window.

        Args:
            api (WindowsApi, optional): The functions of Windows; bound when None.
        """
        super().__init__()
        self.frames = {}
        self.api = api if api is not None else WindowsApi()

    def register(self, hwnd: int, frame):
        """Gives the window of `hwnd` the native frame of `frame`."""
        self.frames[hwnd] = frame

    def unregister(self, hwnd: int):
        """Forgets the window of `hwnd`."""
        self.frames.pop(hwnd, None)

    def nativeEventFilter(self, eventType, message):
        """
        Answers the frame messages of the registered windows.

        Args:
            eventType (bytes): The kind of native event.
            message (sip.voidptr): The address of the message.

        Returns:
            tuple: Whether the message was answered here, and its result.
        """
        if eventType != b'windows_generic_MSG':
            return False, 0
        msg = WindowMessage.from_address(int(message))
        frame = self.frames.get(msg.hwnd)
        if frame is None:
            return False, 0
        if isDeleted(frame) or isDeleted(frame.window):
            self.unregister(msg.hwnd)
            return False, 0
        if msg.message == wmNcCalcSize:
            if not msg.wParam:
                return False, 0
            if self.api.isZoomed(msg.hwnd):
                insetRect(NcCalcSizeParams.from_address(msg.lParam).rgrc[0], self.api.frameInset(msg.hwnd))
            return True, 0
        if msg.message == wmNcHitTest:
            #The point of the screen comes in the low and high words, with their sign
            x = ctypes.c_short(msg.lParam & 0xFFFF).value
            y = ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
            clientX, clientY = self.api.clientPoint(msg.hwnd, x, y)
            ratio = frame.window.devicePixelRatioF() or 1.0
            maximized = self.api.isZoomed(msg.hwnd)
            return True, frame.hitTest(QPoint(int(clientX / ratio), int(clientY / ratio)), maximized)
        if msg.message == wmExitSizeMove:
            frame.moveOrResizeFinished()
            return False, 0
        #A right click does not open the menu of the system over the caption that LUCK draws, so
        ##it is asked for
        if msg.message in (wmNcRButtonDown, wmNcRButtonUp) and msg.wParam == htCaption:
            if msg.message == wmNcRButtonUp:
                self.api.openSystemMenu(msg.hwnd, msg.lParam)
            return True, 0
        return self.maximizeButtonMessage(msg, frame)

    def maximizeButtonMessage(self, msg, frame) -> tuple:
        """
        Gives the maximize button the mouse messages of the frame: the hover with the
        pointer over it, the press, and the click when the button is released over it.

        Args:
            msg (WindowMessage): The message; its wParam is the hit test code of the pointer.
            frame (WindowFrame): The frame of the window.

        Returns:
            tuple: Whether the message was answered here (the press and the release over the
            button, kept from the system), and its result.
        """
        overButton = msg.wParam == htMaxButton
        if msg.message == wmNcMouseMove:
            frame.setMaximizeHover(overButton)
            if overButton:
                self.api.trackFrameLeave(msg.hwnd)
        elif msg.message == wmNcMouseLeave:
            frame.setMaximizeHover(False)
        elif msg.message in (wmNcLButtonDown, wmNcLButtonDblClk) and overButton:
            frame.pressMaximize()
            return True, 0
        elif msg.message == wmNcLButtonUp and overButton:
            frame.releaseMaximize()
            return True, 0
        return False, 0


def nativeFrameFilter() -> NativeFrameFilter:
    """
    The native frame filter of the application, installed on first use and kept by the
    application (``nativeFrameFilter``).

    Returns:
        NativeFrameFilter: The filter.
    """
    app = QGuiApplication.instance()
    nativeFilter = getattr(app, 'nativeFrameFilter', None)
    if nativeFilter is None:
        nativeFilter = NativeFrameFilter()
        app.installNativeEventFilter(nativeFilter)
        app.nativeFrameFilter = nativeFilter
    return nativeFilter
