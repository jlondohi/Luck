# SPDX-License-Identifier: GPL-3.0-or-later
"""The tooltip window of LUCK, which can blink, be copied and be pinned."""
#Importing PyQt6 packages
import html
import math
import re
from functools import partial
from PyQt6 import uic
from PyQt6.QtWidgets import QMainWindow, QApplication
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
#Importing custom classes and methods
from MyPackages.MyTitleBar import startSystemMove
from MyPackages.utils.icon_methods import setNamedIcon

#Pointer to the position of an SQL error: a line made only of spaces, tabs and ^
pointerLinePattern = re.compile(r'[ \t]*\^[ \t^]*')
#Optional key of the style profiles with the color of that pointer, and the color used
##when a profile does not have it or its value is not a color
errorPointerKey = 'result-error-pointer'
defaultErrorPointerColor = '#FF8A80'

def textToHtml(text: str, pointerColor: str) -> str:
    """
    HTML of a text shown literally, line by line. In the lines that point to the position of
    an SQL error (only spaces, tabs and ^), the ^ are written in bold with `pointerColor`; a
    ^ in any other line, such as the XOR operator of a query, is left as it is.

    Args:
        text (str): The text to show.
        pointerColor (str): The color of the pointer, as a name or #RRGGBB.

    Returns:
        str: The escaped text, with <br> between the lines.
    """
    lines = []
    for line in text.split('\n'):
        shown = html.escape(line)
        if pointerLinePattern.fullmatch(line):
            shown = re.sub(r'\^+', lambda match: f'<span style="color: {pointerColor}; '
                           f'font-weight: bold;">{match.group(0)}</span>', shown)
        lines.append(shown)
    return '<br>'.join(lines)

#========================================================
### Creating the classes to handle ToolTips -For results
#========================================================
class MyTooltip(QMainWindow):
    """
    Custom QMainWindow for displaying and managing tooltips with advanced features like blinking, copy, and pin.

    Signals:
        returnKeyF (): Emitted when a return key event is triggered.

    Attributes:
        app (QApplication): Reference to the QApplication instance.
        i18nNes (callable): Internationalization function.
        showTimer (QTimer): Timer for auto-hiding the tooltip.
        blinkTimer (QTimer): Timer for blinking the copy button.
        blinkTimes (int): Counter for blink cycles.
        blinkerColor (str): Color used for blinking effect.
        originalStyle (str): Original style sheet of the copy button.
        stateClose (bool): Indicates if the tooltip is pinned.
        fixedFamily (str): Monospaced font family of the system, used for the text.
        context (AppContext): The services of the application, taken from the owner (its
            folders, and the style profile of the session, which gives the color of the
            pointer of the SQL errors).
        text (str): The current text displayed in the tooltip.
        clickPosition (QPoint): Last mouse click position for moving the window.

    Methods:
        __init__(self, parent): Initializes the tooltip window and its UI.
        initWindow(self, *args): Initializes window geometry and title.
        myShow(self, cell_rect, *args): Shows the tooltip at the specified cell rectangle.
        setText(self, text, *args): Sets and formats the tooltip text.
        errorPointerColor(self, *args) -> str: Color of the pointer of the SQL errors.
        toClipBoard(self, *args): Copies the tooltip text to the clipboard.
        leaveEvent(self, event, *args): Handles the event when the mouse leaves the tooltip.
        enterEvent(self, event, *args): Handles the event when the mouse enters the tooltip.
        keyPressEvent(self, event, *args): Handles key press events (e.g., Escape to close).
        blinker(self, *args): Handles the blinking effect for the copy button.
        toFix(self, *args): Pins or unpins the tooltip window.
        mousePressEvent(self, event, *args): Captures the mouse position for moving the window.
        mouseMoveEvent_fm(self, event, *args): Moves the window based on mouse movement.
    """

    #Defining signals
    returnKeyF = pyqtSignal()

    def __init__(self, parent):
        """
        Initializes the tooltip window, loads the UI, and sets up signals, timers, and styles.

        Args:
            parent (QWidget): The owner of the tooltip (a results table), which gives its
                texts (``i18nNes``), its context (``context``) and its blinking color (``tl_3``).
        """
        super().__init__()
        self.app = QApplication.instance()
        
        #Language
        self.i18nNes = parent.i18nNes
        
        self.context = parent.context
        uic.loadUi(str(self.context.paths.uiDir / 'Tooltip.ui'), self)
        setNamedIcon(self.bt_fijar, self.context, 'pin')
        setNamedIcon(self.bt_copiar, self.context, 'copy')
        self.setWindowFlags(Qt.WindowType.Tool)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        #Destroyed when it is closed: it has the tab widget as parent, so a closed window
        ##was only hidden and stayed in memory until LUCK ended
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowOpacity(1)
        self.initWindow()
        self.bt_copiar.clicked.connect(self.toClipBoard)
        self.bt_copiar.setToolTip(self.i18nNes('tooltips', 'ttp1'))
        self.bt_fijar.clicked.connect(self.toFix)
        self.bt_fijar.setToolTip(self.i18nNes('tooltips', 'ttp2'))
        self.fm_tooltip.mouseMoveEvent = self.mouseMoveEvent_fm
        #No click yet: moving the mouse does not move the window
        self.clickPosition = None
        #Creating a timer to alert you about the error message
        self.showTimer = QTimer()
        self.showTimer.setInterval(5000)
        self.showTimer.timeout.connect(partial(self.leaveEvent, None))
        #Creating a timer to flash and attract attention
        self.blinkTimer = QTimer()
        self.blinkTimer.setInterval(400)
        self.blinkTimer.timeout.connect(self.blinker)
        self.blinkTimes = 0
        self.blinkerColor = parent.tl_3
        self.originalStyle = self.bt_copiar.styleSheet()
        self.stateClose = False
        #Monospaced font of the system: text aligned with spaces, such as the ^ of SQL
        ##errors, keeps its columns. Quotes are removed to use it in the HTML
        self.fixedFamily = QFontDatabase.systemFont(
            QFontDatabase.SystemFont.FixedFont).family().replace('"', '').replace("'", '')
    
    def initWindow(self, *args):
        """
        Initializes the window geometry and title.

        Args:
            *args: Additional arguments (unused).
        """
        self.setGeometry(self.geometry().x(), self.geometry().y(), 500, 400)
        self.setWindowTitle('Tooltip')
    
    def myShow(self, cell_rect, *args):
        """
        Shows the tooltip at the specified cell rectangle, centering it over the parent if available.

        Args:
            cell_rect (QRect): The rectangle to center the tooltip on.
            *args: Additional arguments (unused).
        """
        geo = cell_rect.center()
        self.move(geo.x(), geo.y())
        if self.parent():
            #Getting the geometry of the parent
            parent_geometry = self.parent().geometry()
            #Getting the child window rectangle
            window_geometry = self.frameGeometry()
            #Calculating the position of the center of the parent
            parent_center = parent_geometry.center()
            #Moving the child window rectangle to the center of the parent
            window_geometry.moveCenter(parent_center)
            #Moving the child window to the new position
            self.move(window_geometry.topLeft())

        self.blinkTimer.start()
        self.show()

    #Function to enter and format text within the tooltip
    def setText(self, text, *args):
        """
        Sets and formats the tooltip text, adjusting the window size accordingly. The ^ that
        point to the position of an SQL error are highlighted (``textToHtml``).

        Args:
            text (str): The text to display.
            *args: Additional arguments (unused).
        """
        #The original text is kept to be copied as it is. It is escaped to be shown
        ##literally: values with <, > or & were read as HTML
        self.text = text
        shownText = textToHtml(text, self.errorPointerColor())
        #The family is set in the HTML, because the style sheet sets the font of the
        ##QTextEdit; the size of the profile is kept
        self.textContent.setHtml(
            f"<div style=\"white-space: pre-wrap; font-family: '{self.fixedFamily}', monospace;\">"
            f"{shownText}</div>")
        #Calculating text size and adjusting the window, with the font shown
        shownFont = QFont(self.textContent.font())
        shownFont.setFamily(self.fixedFamily)
        fm = QFontMetrics(shownFont)
        text_width = fm.horizontalAdvance(text)
        text_height = fm.height()
        if text_width > 600:
            factor = math.ceil(text_width/700)
            text_width = 600
            y_plus = 100
        else:
            factor = 1
            text_width = text_width+100
            y_plus = 60
        #Avoiding excessive size
        value_y = int(factor*text_height+y_plus)
        value_y = 800 if value_y > 800 else value_y
        self.resize(text_width, value_y)
        self.myShow(self.geometry())

    #Function to read the color of the pointer of the SQL errors
    def errorPointerColor(self, *args) -> str:
        """
        Color of the pointer of the SQL errors in the style profile of the session
        (``result-error-pointer``); the default color when the profile does not have it or its
        value is not a color.

        Returns:
            str: The color.
        """
        profileName = self.context.cfg_session.index.get('internal_profile')
        profile = self.context.dict_profiles.get(profileName) or {}
        color = profile.get(errorPointerKey)
        if isinstance(color, str) and QColor.isValidColorName(color):
            return color
        return defaultErrorPointerColor

    #Function to copy to clipboard    
    def toClipBoard(self, *args):
        """
        Copies the current tooltip text to the clipboard.

        Args:
            *args: Additional arguments (unused).
        """
        clipboard = self.app.clipboard()
        clipboard.setText(self.text)
    
    #Widget's own function (when the window is closed)
    def closeEvent(self, event, *args):
        """
        Stops the timers before the window is destroyed, so none of them
        fires on a deleted window.

        Args:
            event (QCloseEvent): The close event.
            *args: Additional arguments (unused).
        """
        self.showTimer.stop()
        self.blinkTimer.stop()
        super().closeEvent(event)

    #Widget's own function (when the mouse leaves focus)
    def leaveEvent(self, event, *args):
        """
        Handles the event when the mouse leaves the tooltip.

        Args:
            event (QEvent): The leave event.
            *args: Additional arguments (unused).
        """
        if self.stateClose:
            self.showTimer.stop()
        else:
            self.showTimer.stop()
            self.close()
    
    #Widget's own function, (when mouse focus input)
    def enterEvent(self, event, *args):
        """
        Handles the event when the mouse enters the tooltip.

        Args:
            event (QEvent): The enter event.
            *args: Additional arguments (unused).
        """
        self.bt_copiar.setStyleSheet(self.originalStyle)
        self.blinkTimer.stop()
        self.showTimer.stop()

    #Function to capture key events
    def keyPressEvent(self, event, *args):
        """
        Handles key press events, such as Escape to close the tooltip.

        Args:
            event (QKeyEvent): The key event.
            *args: Additional arguments (unused).
        """
        if event.key() == Qt.Key.Key_Escape:
            self.showTimer.stop()
            self.close()
    
    #Function to attract user attention
    def blinker(self, *args):
        """
        Handles the blinking effect for the copy button to attract user attention.

        Args:
            *args: Additional arguments (unused).
        """
        self.blinkTimes += 1
        if self.blinkTimes < 6:
            if self.blinkTimes % 2 == 1:
                self.bt_copiar.setStyleSheet(f'QPushButton{{ background-color: {self.blinkerColor}; }}')
            else:
                self.bt_copiar.setStyleSheet(self.originalStyle)
            self.blinkTimer.start()
        else:
            self.bt_copiar.setStyleSheet(self.originalStyle)
            self.blinkTimer.stop()
            self.showTimer.start()
    
    #Function to fix the message
    def toFix(self, *args):
        """
        Pins or unpins the tooltip window, toggling its close state.

        Args:
            *args: Additional arguments (unused).
        """
        if self.stateClose:
            self.close()
        else:
            self.stateClose = True
            setNamedIcon(self.bt_fijar, self.context, 'close')
            self.showTimer.stop()
    
    #Functions to move the window
    #-------------------------------
    #Click position grabber
    def mousePressEvent(self, event, *args):
        """
        Captures the mouse position for moving the tooltip window.

        Args:
            event (QMouseEvent): The mouse press event.
            *args: Additional arguments (unused).
        """
        #Capturing the mouse position. Globally
        self.clickPosition = event.globalPosition().toPoint()
    
    #Move window
    def mouseMoveEvent_fm(self, event, *args):
        """
        Moves the tooltip window based on mouse movement.

        Args:
            event (QMouseEvent): The mouse move event.
            *args: Additional arguments (unused).
        """
        #Moving screen
        if self.clickPosition:
            #On Wayland the system moves the window until the button is released
            if event.buttons() & Qt.MouseButton.LeftButton and startSystemMove(self):
                self.clickPosition = None
                return
            self.move(self.pos() + event.globalPosition().toPoint() - self.clickPosition)
            self.clickPosition = event.globalPosition().toPoint()
