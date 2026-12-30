# SPDX-License-Identifier: GPL-3.0-or-later
"""The About window of LUCK, with the version and the information of the application."""
import html

from PyQt6 import uic
from PyQt6.QtWidgets import QMainWindow, QFrame
from PyQt6.QtCore import Qt
from MyPackages.MyTitleBar import MyTitleBar

#=============================
### Creating AboutWidget class
#=============================
class AboutWidget(QMainWindow):
    """
    AboutWidget displays the application's About dialog with version and metadata information.

    Inherits from:
        QMainWindow

    It takes the services of the application from an ``AppContext``, not from the main
    window, so it can be built without one.

    Attributes:
        context (AppContext): The services of the application.
        parent (QWidget): The window that opened it, or None.
        i18nNes (Callable): Texts of the interface, from the context.
        paths (AppPaths): Folders of the application, from the context.
        cfg_shortcut (YamlHandler): Shortcut configuration, from the context.
        parentWindow (QWidget): Reference to the parent window.
        fm_title (MyTitleBar): Custom title bar widget.
    
    Methods:
        __init__(self, context, parent=None):
            Initializes the AboutWidget, loads the UI, sets up the custom title bar, and displays version info.

        initWindow(self, *args):
            Initializes the window title and (optionally) geometry.
    """
    def __init__(self, context, parent=None):
        """
        Initializes the AboutWidget.

        Args:
            context (AppContext): The texts, paths, shortcuts and version of the application.
            parent (QWidget, optional): The window that opens it; kept as ``parent``, the
                About window stays a window of its own.

        Side Effects:
            - Loads the UI from 'resources/ui/About.ui'.
            - Loads HTML content into the QTextBrowser.
            - Replaces the default title bar with a custom one.
            - Sets the window to be frameless and always on top.
            - Displays the application version.

        Attributes Set:
            context, parent, i18nNes, paths, cfg_shortcut, parentWindow, fm_title
        """
        super().__init__()
        self.context = context
        self.parent = parent
        #Texts, shortcuts and folders of the application, used by this window
        self.i18nNes = context.i18nNes
        self.paths = context.paths
        self.cfg_shortcut = context.cfg_shortcut
        version = context.version
        
        self.parentWindow = self.window()
        #Loading GUI
        uic.loadUi(str(self.paths.uiDir / 'About.ui'), self)
        with open(str(self.paths.uiDir / 'About.html'), 'r', encoding='utf-8') as f:
            self.qtb_description.setHtml(f.read())
        self.qtb_description.setOpenExternalLinks(True)

        #Replacing title bar
        original_fm = self.findChild(QFrame, 'fm_title')
        self.fm_title = MyTitleBar(context, self, menus=False)
        self.fm_title.setObjectName('fm_title')
        layout = original_fm.parentWidget().layout()
        layout.replaceWidget(original_fm, self.fm_title)      
        original_fm.deleteLater()

        #Modifying key data
        _version = version.index.get('version') 
        text = f'<b>Version:</b> {_version}'
        #The pack of the organization; the name comes from a file, so it is not HTML
        inherited = context.inheritedSettings
        if inherited.get('pack'):
            packName = html.escape(f"{inherited.get('name', '')} {inherited.get('version', '')}".strip())
            text += f" · <b>{self.i18nNes('packs-msg', 'configured-for')}</b> {packName}"
        self.lbl_status.setText(text)
        self.initWindow()
        #Opening GUI without the windows native title bar
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint |
                           Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowOpacity(1)
    
    #Function to initialize the window harmoniously with the monitor
    def initWindow(self, *args):
        """
        Initializes the window title and geometry.

        Args:
            *args: Additional arguments (unused).

        Side Effects:
            - Sets the window title to 'Luck'.
            - (Commented) Optionally sets geometry and QTextBrowser size based on document and monitor size.
        """
        self.setWindowTitle('Luck')
        # #Loading geometry
        # geometria = self.parent.cfg_session.index.get('prede_geo')
        # #Get main monitor geometry
        # self.screen_width = self.screen().size().width()
        # self.screen_height = self.screen().size().height()
        # #Set the initial window size relative to the monitor size
        # x = int(self.screen_width * geometria[0] + 100)
        # y = int(self.screen_height * geometria[1] + 100)
        
        # #Get the ideal document size
        # doc_size = self.qtb_description.document().size().toSize()
        # #Defines maximums
        # max_width = 500
        # max_height = 300
        # #Calculate limited final size
        # width = min(doc_size.width() + 40, max_width)
        # height = min(doc_size.height() + 40, max_height)
        # #Apply size to QTextBrowser
        # self.qtb_description.setFixedSize(width, height)
        # #Adjust the window to respect this size
        # self.qtb_description.window().adjustSize()
        # # self.setGeometry(x, y, 400, 200)