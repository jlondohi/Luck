# SPDX-License-Identifier: GPL-3.0-or-later
"""The splash screen shown while LUCK starts."""
#Importing PyQt6 packages
from PyQt6.QtWidgets import (QMainWindow, QApplication
    , QLabel, QVBoxLayout, QWidget, QMessageBox)
from PyQt6.QtGui import QPixmap, QIcon
from PyQt6.QtCore import Qt, QTimer
#Importing own PyQt6 packages
from MyPackages.AppPaths import AppPaths
from MyPackages.MainWindow import MainWindow
from MyPackages.utils.window_methods import (NoValidProfileError, reportPackProblem, reportRestoredSettings
    , reportUnusableSession)

class MySplashScreen(QMainWindow):
    """
    Custom splash screen window for displaying a startup image before loading the main application window.

    Attributes:
        app (QApplication): Reference to the QApplication instance.
        _width (int): Width of the splash screen window.
        _height (int): Height of the splash screen window.
        settings (object): Placeholder for settings (unused).
        icon (QIcon): Window icon.
        loadingTimer (QTimer): Timer for transitioning to the main window.
        restoredSettings (list): Name and copy of each damaged settings file restored at the start.

    Methods:
        __init__(self): Initializes the splash screen and UI.
        initUI(self, *args): Sets up the splash screen UI and starts the loading timer.
        showMainWindow(self, *args): Stops the timer and shows the main application window.
    """
    def __init__(self, baseDir, UserDataDir, restoredSettings=None, startFiles=None, instanceServer=None):
        """
        Initializes the splash screen and sets up the UI.

        Args:
            baseDir (Path): Application folder.
            UserDataDir (Path): User data folder.
            restoredSettings (list, optional): Name and copy of each damaged settings file
                restored at the start, to tell the user once the main window is open.
            startFiles (list, optional): SQL files of the command line, opened once the main
                window is open.
            instanceServer (InstanceServer, optional): Receives the files of later starts of
                LUCK; they are opened in the main window.
        """
        super().__init__()
        #Setting the base directory
        self.baseDir = baseDir
        self.paths = AppPaths(baseDir)
        self.UserDataDir = UserDataDir
        self.restoredSettings = restoredSettings or []
        self.startFiles = list(startFiles or [])
        self.instanceServer = instanceServer
        
        self.app = QApplication.instance()
        #Defining default size
        self._width   = 350
        self._height  = 350
        self.settings = None
        #Initiating
        self.initUI()

    def initUI(self, *args):
        """
        Sets up the splash screen UI, including the image, layout, and timer.

        Args:
            *args: Additional arguments (unused).
        """
        #Window configuration
        self.icon = QIcon(str(self.paths.appIconsDir / 'icon0.ico'))
        self.setWindowIcon(self.icon)
        self.setWindowTitle('Splash Screen')
        self.resize(self._width, self._height)
        #Getting screen geometry
        size = self.geometry()
        center_x = (self.screen().size().width() - size.width()) // 2
        center_y = (self.screen().size().height() - size.height()) // 2
        self.move(center_x, center_y)

        #Setting the window to transparent
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        #Setting the center widget as a QLabel for the image
        pixmap = QPixmap(str(self.paths.imagesDir / 'start.png'))
        scaled_pixmap = pixmap.scaledToWidth(self._width - 1, Qt.TransformationMode.SmoothTransformation)
        label = QLabel(self)
        label.setPixmap(scaled_pixmap)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        #Adding widgets to the layout
        layout = QVBoxLayout()
        layout.addWidget(label)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container = QWidget(self)
        container.setLayout(layout)
        container.setStyleSheet('background-color: transparent;')
        self.setCentralWidget(container)

        #Requesting to load main window
        self.loadingTimer = QTimer(self)
        self.loadingTimer.timeout.connect(self.showMainWindow)
        self.loadingTimer.start(1000)

    #Loading main window
    def showMainWindow(self, *args):
        """
        Stops the loading timer and shows the main application window.

        Args:
            *args: Additional arguments (unused).
        """
        self.loadingTimer.stop()
        #Loading main window
        try:
            window = MainWindow(self.baseDir, self.UserDataDir)
        except NoValidProfileError as exc:
            #Without a style profile LUCK cannot be used: the user is told and LUCK
            ##closes, instead of staying in front of the splash screen
            self.close()
            QMessageBox.critical(None, exc.title, exc.text)
            self.app.exit(1)
            return
        window.show()
        self.close()
        #The user is told which damaged settings files were restored
        if self.restoredSettings:
            reportRestoredSettings(window, self.restoredSettings)
        #The user is told when the pack of their organization cannot be used
        reportPackProblem(window)
        #The user is told where the session that could not be used is kept
        if window.actualSession.unusableSession is not None:
            reportUnusableSession(window, window.actualSession.unusableSession)
        #The files of the command line, and the ones of later starts of LUCK
        if self.startFiles:
            window.openReceivedFiles(self.startFiles)
        if self.instanceServer is not None:
            window.instanceServer = self.instanceServer
            self.instanceServer.setReceiver(window.openReceivedFiles)
        #Automatic update check, disabled by default
        window.startAutomaticUpdateCheck()