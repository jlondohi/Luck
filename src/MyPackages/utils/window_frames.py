#==================================================================
#Frames of the secondary windows of LUCK (LUCK-114)
#==================================================================
"""
Frames of the secondary windows of LUCK (LUCK-114): ``buildWindowFrames`` gives a window
the frames that the theme styles in the main window.
"""
#The theme styles the main window by the names of its frames: a bordered
##'centralFrame' that holds the title bar 'fm_title', the work area 'fm_principal'
##and the status bar 'fm_bar', as siblings. The title bar must not be inside
##'fm_principal': the rule '#fm_principal QFrame' is more specific than '#fm_title'
##and gave it the background of the work area.
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout

#Margins of the work area of the main window (MainWindow.ui), and its bottom margin
##when there is no status bar
workAreaMargins = (10, 0, 10, 0)
bottomMarginWithoutStatusBar = 10
#Height of the status bar of the main window (MainWindow.ui)
statusBarHeight = 25


def buildWindowFrames(window, titleBar, statusBar: bool = False):
    """
    Builds in `window` the frames of the main window and returns where the content goes.

    The window must have ``mouseMoveEvent_fmPrincipal`` and, with a status bar,
    ``mouseMoveEvent_fmBarra`` (the resize helpers of ``window_methods``).

    Args:
        window (QMainWindow): The secondary window.
        titleBar (MyTitleBar): Its title bar, which gets the name 'fm_title'.
        statusBar (bool, optional): Whether to add a status bar ('fm_bar'). Defaults to False.

    Returns:
        tuple: The layout of the work area, and the layout of the status bar (None without it).
    """
    centralFrame = QFrame(window)
    centralFrame.setObjectName('centralFrame')
    centralLayout = QVBoxLayout(centralFrame)
    centralLayout.setContentsMargins(0, 0, 0, 0)
    centralLayout.setSpacing(0)
    window.setCentralWidget(centralFrame)

    titleBar.setObjectName('fm_title')
    centralLayout.addWidget(titleBar)

    workArea = QFrame()
    workArea.setObjectName('fm_principal')
    workArea.setMouseTracking(True)
    workArea.mouseMoveEvent = window.mouseMoveEvent_fmPrincipal
    workLayout = QVBoxLayout(workArea)
    left, top, right, bottom = workAreaMargins
    workLayout.setContentsMargins(left, top, right, bottom if statusBar else bottomMarginWithoutStatusBar)
    workLayout.setSpacing(4)
    centralLayout.addWidget(workArea, 1)

    statusLayout = None
    if statusBar:
        bar = QFrame()
        bar.setObjectName('fm_bar')
        bar.setFixedHeight(statusBarHeight)
        bar.setMouseTracking(True)
        bar.mouseMoveEvent = window.mouseMoveEvent_fmBarra
        statusLayout = QHBoxLayout(bar)
        statusLayout.setContentsMargins(10, 0, 10, 0)
        centralLayout.addWidget(bar)
    return workLayout, statusLayout
