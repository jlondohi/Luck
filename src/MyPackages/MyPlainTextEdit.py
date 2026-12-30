# SPDX-License-Identifier: GPL-3.0-or-later
"""
The SQL editor of LUCK: line numbers, syntax highlighting, autocompletion and several
cursors.
"""
#Importing native packages
import re
import time

#Importing PyQt6 packages
from PyQt6.QtWidgets import (QApplication, QTextEdit
    , QPlainTextEdit, QCompleter)
from PyQt6.QtGui import (QTextCursor, QColor
    , QFont, QPainter, QTextFormat, QPalette)
from PyQt6.QtCore import (Qt, pyqtSignal, QRect
    , QRect, QStringListModel, QTimer)
from MyPackages.MyLineNumberArea import MyLineNumberArea
from MyPackages.core.completionNames import completionWords
from MyPackages.core.sqlText import indexFromUtf16

#Importing SyntaxHighlighter as Class
from MyPackages.MySyntaxHighlighter import MySyntaxHighlighter

#Words of the autocompletion list measured for its width (the first ones, as it shows them)
completionWidthRows = 50
#Optional key of the style profiles with the color of the selections of several cursors,
##and the color used when a profile does not have it or its value is not a color (orange,
##half transparent: #AARRGGBB)
multiCursorKey = 'editor-multicursor'
defaultMultiCursorColor = '#7FFFA500'

def multiCursorColor(profile) -> QColor:
    """
    Color of the selections of several cursors in a style profile (``editor-multicursor``);
    the default color when the profile does not have it or its value is not a color.

    Args:
        profile (dict): The style profile.

    Returns:
        QColor: The color.
    """
    color = profile.get(multiCursorKey) if isinstance(profile, dict) else None
    if isinstance(color, str) and QColor.isValidColorName(color):
        return QColor(color)
    return QColor(defaultMultiCursorColor)
#Keys that the completer handles while its list is open: Tab and Enter insert the
##selected word, Escape and Shift+Tab close the list
completerKeys = (Qt.Key.Key_Tab, Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape,
                 Qt.Key.Key_Backtab)

#A name of SQL: plain, in double quotes, in backquotes or in brackets
sqlName = r'(?:[A-Za-z_][\w$]*|"[^"\n]+"|`[^`\n]+`|\[[^\]\n]+\])'
#The text before the cursor ends with one or two names, a dot and the start of a word
##(``p.``, ``p.tot``, ``ventas.pedidos.``): the list shows what the names name
qualifiedWord = re.compile(rf'(?<![\w$.])(?:(?P<first>{sqlName})\.)?(?P<second>{sqlName})\.(?P<word>\w*)$')

def unquoteName(name: str) -> str:
    """Return a name of SQL without its double quotes, backquotes or brackets."""
    if len(name) > 1 and (name[0], name[-1]) in (('"', '"'), ('`', '`'), ('[', ']')):
        return name[1:-1]
    return name

#Shortest pause (ms) after which the text is processed (parameters and parentheses): the
##gaps between the keys of normal typing are shorter
typingPauseMs = 150

#==================================================
### Creating a custom QPlainTextEdit class
#==================================================
class MyPlainTextEdit(QPlainTextEdit):
    """
    Custom QPlainTextEdit with line numbering, syntax highlighting, autocomplete, and multicursor support.

    Signals:
        sizeChanged (QFont): Emitted when the font size changes.
        focusIn (): Emitted when the editor gains focus.
        focusOut (): Emitted when the editor loses focus.
        textReady (object, str): Emitted when typing stops, passing the editor and its text.
        textModified (object): Emitted with the editor when its text changes (not while suppressTextChanged is set).
        totalLinesText (str): Emitted with the text of the total of lines when it changes.
        lineBlockText (str): Emitted with the text of the line and column of the cursor, or of the selection.

    Attributes:
        multiCursorList (list): List of QTextCursor objects for multicursor mode.
        multiCursorEnabled (bool): Whether multicursor mode is enabled.
        searchedWord (str or None): The current searched word for highlighting.
        suppressTextChanged (bool): Flag to suppress textChanged events.
        app (QApplication): Reference to the QApplication instance.
        context (AppContext): The services of the application (i18nNes, cfg_session, dict_profiles).
        i18nNes (callable): Internationalization function.
        tabSpaces (int): Number of spaces per tab.
        lineNumberArea (QWidget): Widget for displaying line numbers.
        previousLine (int): Previously highlighted line number.
        completer (QCompleter): Autocomplete completer.
        completerModel (QStringListModel): Model for autocomplete suggestions.
        qualifiedModel (QStringListModel): The names that a name before a dot names (the
            columns of ``p.``), shown instead of the words of ``completerModel``.
        qualifierNames (callable | None): Set by the window: called with the editor and the
            name before the dot (one or two parts); returns the names it names, or None when
            it is not resolved. Without it, a dot does not open a list.
        levelOne (list): List of autocomplete suggestions.
        blinkTimer (QTimer): Timer for blinking multicursors.
        blinkState (bool): State for blinking cursors.
        highlighter (MySyntaxHighlighter): Syntax highlighter instance.
        typingTimer (QTimer): Timer for detecting typing pauses.
        parenthesisBlocks (list): The blocks of the lines with parentheses and their data,
            from the last results applied (applyParentheses).
        reservedShortcuts (set): Set of reserved keyboard shortcuts.
        font (dict): Font configuration.
        internalProfile (str): Name of the internal profile.
        profile (dict): Profile configuration.
        lineColor (QColor): Color for highlighting the current line.
        painterColor (QColor): Background color for the editor.
        fontLineNumer (QFont): Font for line numbers.
        colorNumer (QColor): Color for line numbers.

    Methods:
        __init__(self, syntaxList, autoCompleteList, context, parent=None): Initializes the editor.
        scrollContentsBy(self, dx, dy, *args): Handles scrolling and re-highlighting.
        onTextChanged(self, *args): Handles textChanged events.
        onTypingStopped(self, *args): Handles typing pause and emits textReady.
        updateSettings(self, *args): Updates editor settings from configuration.
        focusInEvent(self, event, *args): Handles focus in events.
        focusOutEvent(self, event, *args): Handles focus out events.
        lineNumberAreaWidth(self, *args): Returns the width for the line number area.
        updateLineNumberAreaWidth(self, _, *args): Updates the viewport margins for line numbers.
        updateLineNumberArea(self, rect, dy, *args): Updates the line number area.
        resizeEvent(self, event, *args): Handles resize events.
        highlightCurrentLine(self, update=False, *args): Highlights the current line.
        lineNumberAreaPaintEvent(self, event, *args): Paints the line number area.
        wheelEvent(self, event, *args): Handles mouse wheel events for font size changes.
        changeFontSize(self, delta, *args): Changes the font size by delta.
        mouseDoubleClickEvent(self, event, *args): Handles double-click events, especially in multicursor mode.
        mousePressEvent(self, event, *args): Handles mouse press events for multicursor and context menu.
        cursorChanged(self, *args): Updates the status bar with cursor/selection info.
        manageAutocomplete(self, event): Handles autocomplete popup logic.
        qualifiedPrefix(self): Returns the name before a dot and the word after it.
        showQualifiedCompletion(self): Shows the names that the name before a dot names.
        refreshQualifiedCompletion(self): Shows that list again when its names arrive.
        keyPressEvent(self, event, *args): Handles a key, then updates the autocompletion list.
        handleKeyPress(self, event, *args): Handles key press events, including multicursor logic.
        nextChar(self, cursor=None, *args): Returns the next character after the cursor.
        identifyBlocks(self, *args): Identifies the start and end blocks of the selection.
        indentSelection(self, *args): Indents selected lines.
        unindentSelection(self, *args): Unindents selected lines.
        unindentLine(self, cursor, *args): Unindents a single line.
        commentSelection(self, plus='', *args): Comments selected lines.
        uncommentSelection(self, *args): Uncomments selected lines.
        insertCompletion(self, completion, *args): Inserts an autocomplete completion.
        setCompletionModel(self, model, *args): Takes the words of the autocompletion from a shared model.
        completionListWidth(self, *args): Returns the width of the first words of the autocompletion list.
        textUnderCursor(self, *args): Returns the text under the cursor for autocomplete.
        changeWrapMode(self, status, *args): Changes the line wrap mode.
        startMultiCursor(self, *args): Starts multicursor mode.
        stopMultiCursor(self, *args): Stops multicursor mode.
        blinkCursors(self, *args): Handles blinking of multicursors.
        paintEvent(self, event, *args): Paints the editor, including multicursor and search highlights.
    """
    #Personalized signals
    sizeChanged = pyqtSignal(QFont)
    focusIn     = pyqtSignal()
    focusOut    = pyqtSignal()
    textReady = pyqtSignal(object, str)
    textModified   = pyqtSignal(object)
    totalLinesText = pyqtSignal(str)
    lineBlockText  = pyqtSignal(str)

    def __init__(self, syntaxList, autoCompleteList, context, parent=None):
        """
        Creates the editor of a script tab: line numbers, highlighting of the current line,
        SQL syntax highlighting, the autocompletion list and the timer of several cursors.

        It takes its texts, settings and profiles from an ``AppContext`` and changes nothing
        of a window: the window that creates it (``newScriptTab``) connects its signals.

        Args:
            syntaxList: Syntax lists of the highlighter (``MySyntaxHighlighter``).
            autoCompleteList: Settings with the words of the autocompletion (``levelOne``).
            context (AppContext): The services of the application: texts, session settings
                and style profiles.
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(parent)
        #Slots
        self.multiCursorList     = []
        self.multiCursorEnabled  = False
        self.searchedWord        = None
        self.suppressTextChanged = False
        
        self.app = QApplication.instance()
        self.context = context
        
        #Language
        self.i18nNes = context.i18nNes
        
        #Tab spaces
        self.tabSpaces = self.context.cfg_session.index.get('tab-spaces')

        #Area for line numbering
        self.lineNumberArea = MyLineNumberArea(self)
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, 0, 0)
        #Configuring and connecting signals for line numbering
        self.blockCountChanged.connect(self.updateLineNumberAreaWidth)
        #The label is read at each change: the language may have changed since
        self.blockCountChanged.connect(
            lambda count: self.totalLinesText.emit(f"{self.i18nNes('status-bar', 'lines')} {count:,}")
        )
        self.updateRequest.connect(self.updateLineNumberArea)
        self.cursorPositionChanged.connect(self.highlightCurrentLine)
        self.cursorPositionChanged.connect(self.cursorChanged)
        self.updateLineNumberAreaWidth(0)
        #Slots necessary for proper functioning
        self.previousLine = 0
        self.updateSettings()
        #Setting up autocomplete
        self.completer = QCompleter()
        self.completer.setWidget(self)
        self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.activated.connect(self.insertCompletion)

        #Loading lists
        self.levelOne = autoCompleteList.index['levelOne']
        #The words are kept sorted without case, so the completer searches them by halves
        ##(the names of a large source would make a full reading slow on each key)
        self.completerModel = QStringListModel()
        self.completerModel.setStringList(completionWords(self.levelOne))
        self.completer.setModel(self.completerModel)
        self.completer.setModelSorting(QCompleter.ModelSorting.CaseInsensitivelySortedModel)
        #Rows of one height: the list lays out thousands of matches without measuring each one
        self.completer.popup().setUniformItemSizes(True)
        #The names after a dot (``p.``): their own small list, given by the window
        self.qualifiedModel = QStringListModel(self)
        self.qualifierNames = None
        #Functions associated with the flashing cursor in multicursor mode
        self.blinkTimer = QTimer(self)
        self.blinkTimer.setInterval(500)
        self.blinkTimer.timeout.connect(self.blinkCursors)
        self.blinkState = True
        #Adding SQL syntax highlighting
        self.highlighter = MySyntaxHighlighter(self.document(), syntaxList, self.context)
        #Establishing a timer to respond to changes in text
        #The blocks of the lines with parentheses and their data (applyParentheses)
        self.parenthesisBlocks = []
        self.typingTimer = QTimer(self)
        self.typingTimer.setInterval(typingPauseMs)
        self.typingTimer.setSingleShot(True)
        self.typingTimer.timeout.connect(self.onTypingStopped)
        self.textChanged.connect(self.onTextChanged)

        #Set shortcuts reserved
        self.reservedShortcuts = {
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_A),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_C),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_V),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_X),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_Z),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_Y),
            (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Right),
            (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Left),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_Right),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_Left),
            (Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Right),
            (Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Up),
            (Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Left),
            (Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Down),
            (Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Backtab),  # Shift+Tab
            (Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Tab),
            (Qt.KeyboardModifier.NoModifier, Qt.Key.Key_Tab),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_Home),
            (Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_End),
            (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_Home),
            (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier, Qt.Key.Key_End),
        }

    def scrollContentsBy(self, dx, dy, *args):
        """
        Scrolls the text and highlights again the visible lines, without marking the tab as
        changed.
        """
        self.suppressTextChanged = True
        super().scrollContentsBy(dx, dy)
        #When making scroll, the visible blocks to restore all the formats are shown.
        viewport = self.viewport()
        visible_rect = viewport.rect()
        top_left = self.cursorForPosition(visible_rect.topLeft())
        bottom_left = self.cursorForPosition(visible_rect.bottomLeft())
        start_block = top_left.block().blockNumber()
        end_block = bottom_left.block().blockNumber()
        highlighter = self.highlighter
        for block_number in range(start_block, end_block + 1):
            block = self.document().findBlockByNumber(block_number)
            if block.isValid():
                highlighter.rehighlightBlock(block)
        self.suppressTextChanged = False
        
    def onTextChanged(self, *args):
        """
        Starts the typing timer and emits ``textModified`` with this editor, so that the
        window marks the tab that owns it as not saved (markEditorUnsaved). Does nothing while
        ``suppressTextChanged`` is set.
        """
        #Handling the changed text suppressor
        if self.suppressTextChanged:
            return
        self.typingTimer.start()
        self.textModified.emit(self)
            
    
    def onTypingStopped(self, *args):
        """
        Emits ``textReady`` with the editor and its text when typing stops, and sets the next
        interval of the typing timer to the time that reading the text took, plus 10 ms, and
        never less than ``typingPauseMs``.
        """
        #Note, a time is calculated to dynamically modify Typingtimer Timer
        start = time.perf_counter()
        #Transformando
        plainText = self.toPlainText()
        #Setting with new value the timer
        end = time.perf_counter()
        lasted = int(round((end - start)*1000, 0)+10)
        #A pause between two keys is not the end of the typing: the parameters and the
        ##parentheses of the whole text are processed after a real pause
        self.typingTimer.setInterval(max(lasted, typingPauseMs))
        self.textReady.emit(self, plainText)
    
    #Function to update the general profile presentation
    def updateSettings(self, *args):
        """
        Reads the font and the colors of the current profile from the session settings: the
        color of the current line, the background and the font and color of the line numbers.
        """
        cfg_session = self.context.cfg_session
        profile = self.context.dict_profiles
        self.dict_paramsEtl = {}
        #Extracting font, color and profile information
        self.font = cfg_session.index.get('prede_font')
        self.internalProfile = cfg_session.index.get('internal_profile')
        self.profile = profile[self.internalProfile]
        #Defining colors from here so as not to search for it in each function
        self.lineColor = QColor(self.profile['editor-line-highlight']).lighter(160)
        self.painterColor = QColor(self.profile['editor-background-color'])
        self.fontLineNumer = QFont(self.font['editor-font'], int(self.font['editor-size']-1))
        self.colorNumer = QColor(self.profile['editor-color_num'])
        self.multiCursorColor = multiCursorColor(self.profile)

    #Function to emit signal when focus is activated
    def focusInEvent(self, event, *args):
        """
        Emits ``focusIn`` and lets Qt handle the focus.
        """
        self.focusIn.emit()
        super().focusInEvent(event)
        
    #Function to emit signal when focus is deactivated
    def focusOutEvent(self, event, *args):
        """
        Emits ``focusOut`` and lets Qt handle the loss of focus.
        """
        self.focusOut.emit()
        super().focusOutEvent(event)
        
    #Function to define the size of the area with line number
    def lineNumberAreaWidth(self, *args):
        """
        Returns the width in pixels of the line number area: room for the digits of the number
        of lines, plus 3.
        """
        digits = len(str(self.blockCount()))
        space = 3 + self.fontMetrics().horizontalAdvance('9') * digits
        return space
    
    #Function to update the size of the area with line number
    def updateLineNumberAreaWidth(self, _, *args):
        """
        Sets the left margin of the text to the width of the line number area.
        """
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, 0, 0)
    
    #Function to update the area with line number
    def updateLineNumberArea(self, rect, dy, *args):
        """
        Scrolls or repaints the line number area along with the text (Qt's ``updateRequest``),
        and updates its width when the whole visible area changes.

        Args:
            rect (QRect): Area of the text to update.
            dy (int): Vertical scroll in pixels; 0 when there is none.
        """
        if dy:
            self.lineNumberArea.scroll(0, dy)
        else:
            self.lineNumberArea.update(0, rect.y(), self.lineNumberArea.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.updateLineNumberAreaWidth(0)

    #Function for when the rescaling event is activated
    def resizeEvent(self, event, *args):
        """
        Resizes the editor and fits the line number area to its new height.
        """
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.lineNumberArea.setGeometry(QRect(cr.left(), cr.top(), self.lineNumberAreaWidth(), cr.height()))
        
    #Highlighted on the current line (all line)
    def highlightCurrentLine(self, update=False, *args):
            """
            Paints the background of the whole line of the cursor, when the cursor changes line
            or when `update` is true.

            Args:
                update (bool): Paint it again even if the line is the same (after a change of
                    profile).
            """
            currentLine = self.textCursor().blockNumber()
            if (self.previousLine != currentLine) or (update):
                self.previousLine = currentLine
                #Determining selection
                extraSelections = []
                selection = QTextEdit.ExtraSelection()
                selection.format.setBackground(self.lineColor)
                selection.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                cursor = self.textCursor()
                cursor.clearSelection()
                selection.cursor = cursor
                extraSelections.append(selection)
                self.setExtraSelections(extraSelections)

    #Function that is activated when the paint event is activated
    def lineNumberAreaPaintEvent(self, event, *args):
        """
        Paints the line number area: its background and the number of each visible line,
        aligned to the right.
        """
        painter = QPainter(self.lineNumberArea)
        painter.fillRect(event.rect(), self.painterColor)
        block = self.firstVisibleBlock()
        blockNumber = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        height = self.fontMetrics().height()
        painter.setFont(self.fontLineNumer)

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible():
                number = str(blockNumber + 1)
                painter.setPen( self.colorNumer )
                painter.drawText(0, int(top), int(self.lineNumberArea.width()), int(height), Qt.AlignmentFlag.AlignRight, number)

            block = block.next()
            top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
            blockNumber += 1
    
    #Defining event for how much the mouse scroll is touched     
    def wheelEvent(self, event, *args):
        """
        With Ctrl, the mouse wheel makes the font bigger or smaller by one point; without
        it, the text scrolls.
        """
        #Check if the Control key is pressed when scrolling with the mouse
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.angleDelta().y() > 0:
                self.changeFontSize(1)
            else:
                self.changeFontSize(-1)
        else:
            super().wheelEvent(event)
        
    #Creating a function that will change the font size
    def changeFontSize(self, delta, *args):
        """
        Changes the font size of the editor by `delta` points, keeps the new size in the
        session settings (``prede_font``) and emits ``sizeChanged`` with the new font.

        Args:
            delta (int): Points to add; negative to make the font smaller.
        """
        #Getting current font size
        current_font = self.document().defaultFont()
        font_size = current_font.pointSizeF()
        #Adjust font size
        font_size += delta
        #Set the new font with the modified size
        new_font = QFont(current_font)
        new_font.setPointSizeF(font_size)
        self.setFont(new_font)
        #Saving the new size in the config file
        self.context.cfg_session.index.get('prede_font')['editor-size'] = int(font_size)
        self.sizeChanged.emit(new_font)

    def mouseDoubleClickEvent(self, event, *args):
        """
        With several cursors, a double click (with Ctrl, as the press adds the cursor)
        selects the word of the last cursor added; otherwise Qt handles it.
        """
        #If the event was a double click within a multicursor, the position is modified
        if self.multiCursorEnabled:
            self.cursorChanged()
            cursor = self.multiCursorList[-1]
            cursor.movePosition(QTextCursor.MoveOperation.StartOfWord)
            cursor.movePosition(QTextCursor.MoveOperation.EndOfWord, QTextCursor.MoveMode.KeepAnchor)
            self.multiCursorList[-1] = cursor
            return 
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event, *args):
        """
        Handles the clicks of several cursors and of the context menu.

        - Ctrl+click adds a cursor where it is clicked (starting several cursors with the
          current one), or removes the cursor that is already there.
        - A click with several cursors stops them.
        - A right click inside the selection keeps it; outside, the cursor moves there.
        """
        #Flow if Ctrl + Click is pressed
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.button() == Qt.MouseButton.LeftButton:
            #Obtaining the position of the cursor according to click
            cursorPos = self.cursorForPosition(event.pos())
            #If the multicursor was disabled, add the current one
            if not self.multiCursorEnabled:
                actual = self.textCursor()
                self.multiCursorList.append(actual)
                self.startMultiCursor()
            #Adding or deleting cursor
            if cursorPos in self.multiCursorList:
                self.multiCursorList.remove(cursorPos)
            else:
                self.multiCursorList.append(cursorPos)
            self.cursorChanged()
            return
        #Route if clicked when the multicursor is activated
        elif self.multiCursorEnabled and event.button() == Qt.MouseButton.LeftButton:
            #Obtaining the position of the cursor according to click
            cursorPos = self.cursorForPosition(event.pos())
            #Disabling multicursor mode
            self.stopMultiCursor()
        #Setting cursor where to right click
        elif event.button() == Qt.MouseButton.RightButton:
            cursorPos = self.cursorForPosition(event.pos())
            currentCursor = self.textCursor()
            #Checking if there is an active selection and if the click occurred within it
            if currentCursor.hasSelection() and currentCursor.selectionStart() <= cursorPos.position() <= currentCursor.selectionEnd():
                #Keeps the selection but moves the visual position of the cursor
                currentCursor.setPosition(cursorPos.position(), QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(currentCursor)
            else:
                #Default behavior: move the cursor and clear the selection
                self.setTextCursor(cursorPos)
        super().mousePressEvent(event)
    
    #Function to show on status information about selections, cursors or cursor location
    def cursorChanged(self, *args):
        """
        Shows in the status bar the line and column of the cursor, or the number of selected
        lines, of cursors or of selections when there are several cursors.
        """
        #General Message
        _line, _block   = self.i18nNes('status-bar', 'line-block')
        _selected_lines = self.i18nNes('status-bar', 'selected-lines')
        _cursors        = self.i18nNes('status-bar', 'cursors')
        _selections     = self.i18nNes('status-bar', 'selections')

        text = f'{_line}: {self.textCursor().blockNumber()+1}, {_block}: {self.textCursor().columnNumber()+1}'
        #Message if there are multiple selected lines
        cursor = self.textCursor()
        if cursor.hasSelection() and self.multiCursorEnabled:
            text = f'{_selections}: {len(self.multiCursorList)}'
        elif cursor.hasSelection() and not self.multiCursorEnabled:
            start = cursor.selectionStart()
            end = cursor.selectionEnd()
            cursor.setPosition(start)
            start_line = cursor.blockNumber()
            cursor.setPosition(end)
            end_line = cursor.blockNumber()
            text = f'{_selected_lines}: {1 + end_line - start_line}'
        #Message if the multicursor is activated
        elif self.multiCursorEnabled:
            text = f'{_cursors}: {len(self.multiCursorList):,}'
        
        #Setting text
        self.lineBlockText.emit(text)
    
    #Function to handle the Autocomplete
    def manageAutocomplete(self, event):
        """
        Shows the autocompletion list for the word before the cursor when it has three or more
        letters, and hides it when there is none. It is called after the key is applied
        (``keyPressEvent``), so the word includes the key just pressed. The keys of the open
        list (Tab, Enter, Escape) are left to the completer by ``keyPressEvent``. After a name
        and a dot (``p.``), the list of what that name names is shown instead, from the dot on
        (``showQualifiedCompletion``); a name that is not resolved keeps the usual list.

        Args:
            event (QKeyEvent): The key pressed.
        """
        if self.showQualifiedCompletion():
            return
        #Back to the words of the editor after a list of names after a dot
        if self.completer.model() is not self.completerModel:
            self.completer.setModel(self.completerModel)
            self.completer.setCompletionPrefix('')
        completionPrefix = self.textUnderCursor()
        if len(completionPrefix) < 1:
            self.completer.popup().hide()
        elif len(completionPrefix) >= 3 and completionPrefix != self.completer.completionPrefix():
            self.completer.setCompletionPrefix(completionPrefix)
            popup = self.completer.popup()
            popup.setCurrentIndex(self.completer.completionModel().index(0, 0))
            cr = self.cursorRect()
            cr.setWidth(self.completionListWidth() + popup.verticalScrollBar().sizeHint().width())
            self.completer.complete(cr)
    
    #The name before a dot and the word after it
    def qualifiedPrefix(self, *args):
        """
        Return (name, word) when the text before the cursor ends with a name, a dot and the
        start of a word (``p.to``): the name in one or two parts, without quotes, and the word,
        maybe empty. Return None otherwise.
        """
        cursor = self.textCursor()
        line = cursor.block().text()
        match = qualifiedWord.search(line[:indexFromUtf16(line, cursor.positionInBlock())])
        if match is None:
            return None
        parts = tuple(unquoteName(part) for part in (match.group('first'), match.group('second')) if part)
        return parts, match.group('word')

    #The list of the names after a dot
    def showQualifiedCompletion(self, *args) -> bool:
        """
        Shows the names that the name before the dot names (``qualifierNames``), filtered by
        the letters written after the dot, without the minimum of three letters. Returns
        whether the text before the cursor has a name that the window resolved (the list is
        then the one of that name, also while it is empty, until its columns arrive).
        """
        qualified = self.qualifiedPrefix() if self.qualifierNames is not None else None
        names = self.qualifierNames(self, qualified[0]) if qualified else None
        if names is None:
            return False
        self.qualifiedModel.setStringList(names)
        if self.completer.model() is not self.qualifiedModel:
            self.completer.setModel(self.qualifiedModel)
        self.completer.setCompletionPrefix(qualified[1])
        popup = self.completer.popup()
        if self.completer.completionCount() == 0:
            popup.hide()
            return True
        popup.setCurrentIndex(self.completer.completionModel().index(0, 0))
        cr = self.cursorRect()
        cr.setWidth(self.completionListWidth() + popup.verticalScrollBar().sizeHint().width())
        self.completer.complete(cr)
        return True

    #Refreshing the list of the names after a dot when names arrive
    def refreshQualifiedCompletion(self, *args):
        """
        Shows again the list of the names after a dot, when it is the list of the editor (the
        columns of a table arrived after the dot was written). Called by the window.
        """
        if self.completer.model() is self.qualifiedModel and self.hasFocus():
            self.showQualifiedCompletion()

    #Width of the autocompletion list
    def completionListWidth(self, *args) -> int:
        """
        Returns the width of the widest of the first words of the autocompletion list.

        Only the first words are measured (``completionWidthRows``): with the names of a large
        source, a short prefix can match thousands of words, and measuring them all would make
        each key wait.
        """
        popup = self.completer.popup()
        model = self.completer.completionModel()
        rows = min(model.rowCount(), completionWidthRows)
        return max((popup.sizeHintForIndex(model.index(row, 0)).width() for row in range(rows)), default=0)

    #Defining event for when special keys are pressed
    def keyPressEvent(self, event, *args):
        """
        Handles the key (``handleKeyPress``) and then updates the autocompletion list with the
        text as it is after the key. A key the editor leaves to the window (an
        ignored shortcut) does not update it.

        With the autocompletion list open, Tab and Enter insert the selected word and Escape
        closes the list: the editor ignores those keys, and the completer, which
        gives every key to the editor first, then handles them (its ``activated`` signal
        calls ``insertCompletion``).

        Args:
            event (QKeyEvent): The key pressed.
        """
        if self.completer.popup().isVisible() and event.key() in completerKeys:
            event.ignore()
            return
        self.handleKeyPress(event)
        if event.isAccepted():
            self.manageAutocomplete(event)

    def handleKeyPress(self, event, *args):
        """
        Handles the keys of the editor.

        - Shortcuts with Ctrl or Alt that the editor does not keep (``reservedShortcuts``) are
          ignored, so the actions of the window get them.
        - With several cursors, the editing and moving keys apply to every cursor: typing,
          Backspace, Delete, Home, End, arrows (with Ctrl and Shift), Tab, Shift+Tab, Ctrl+Z,
          Ctrl+Y, Ctrl+C (the selections, one per line) and Ctrl+V (one line per cursor when the
          numbers match, otherwise the whole text at each one). Escape stops them; Up and Down
          drop the cursors that cannot move, and stop several cursors when one is left.
        - With one cursor: Escape clears the selection (the cursor goes to its end), Enter keeps
          the indentation of the line, Tab and Shift+Tab indent and unindent the line or the
          selected lines, and Ctrl+V pastes the clipboard without its final line feed (nothing
          when the clipboard has no text).
        - Quotes, parentheses, brackets and braces are closed as they are opened (or wrap the
          selection), and a closing one already next to the cursor is skipped.
        """
        mods = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        keyCombo = (event.modifiers(), event.key())
        #Enter only if the event has a modifier (Ctrl, Alt or Shift)
        if mods != Qt.KeyboardModifier.NoModifier:
            #Enter only if the modifier is Ctrl or Alt, or combinations with them
            if event.modifiers() != Qt.KeyboardModifier.ShiftModifier:
                #Enter if the key combination is not on the list of reserved shortcuts
                if keyCombo not in self.reservedShortcuts:
                    event.ignore()
                    return
        
        key  = event.key()
        char = event.text()
        #Open-to-close character mapping dictionary
        char_map = {'"': '"', "'": "'", '(': ')', '{': '}', '[': ']'}
        
        #Trim newline at the end of clipboard text
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_V:
            clipboard_mod = self.app.clipboard().text()
            #With no text in the clipboard (an image, a file) the text is empty
            if clipboard_mod.endswith('\n'):
                clipboard_mod = clipboard_mod[:-1]
        
        #The autocompletion list is updated after the key, in keyPressEvent

        #If multicursor is active
        #------------------------
        if self.multiCursorEnabled:
            self.startMultiCursor()
            #Scape
            if key == Qt.Key.Key_Escape:
                self.stopMultiCursor()  
            #Backspace
            elif key == Qt.Key.Key_Backspace:
                for cursor in self.multiCursorList:
                    if not cursor.isNull() and cursor.hasSelection():
                        cursor.removeSelectedText()
                    else:
                        cursor.deletePreviousChar()
                return
            #Delete
            elif key == Qt.Key.Key_Delete:
                for cursor in self.multiCursorList:
                    if not cursor.isNull() and cursor.hasSelection():
                        cursor.removeSelectedText()
                    else:
                        cursor.deleteChar()
                return
            #Home/Ini
            elif event.modifiers() == Qt.KeyboardModifier.NoModifier and key == Qt.Key.Key_Home:
                for cursor in self.multiCursorList:
                    if not cursor.isNull() and cursor.hasSelection():
                        cursor.movePosition(QTextCursor.MoveOperation.EndOfWord)
                        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock, QTextCursor.MoveMode.KeepAnchor)
                    else:
                        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
                return
            #End
            elif event.modifiers() == Qt.KeyboardModifier.NoModifier and key == Qt.Key.Key_End:
                for cursor in self.multiCursorList:
                    if not cursor.isNull() and cursor.hasSelection():
                        cursor.movePosition(QTextCursor.MoveOperation.EndOfWord)
                        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
                    else:
                        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
                return
            #Ctrl + Z
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_Z:
                undo_count = len(self.multiCursorList)
                for _ in range(undo_count):
                    self.undo()
                return
            #Ctrl + Y
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_Y:
                redo_count = len(self.multiCursorList)
                for _ in range(redo_count):
                    self.redo()
                return
            #Ctrl + C
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_C:
                num_cursors = len(self.multiCursorList)
                if num_cursors > 0:
                    concated_text = ''
                    for cursor in self.multiCursorList:
                        concated_text += cursor.selectedText() + '\n'
                    #Removing the last extra line break at the end
                    if concated_text.endswith('\n'):
                        concated_text = concated_text[:-1]
                    #Setting concatenated text to the clipboard
                    clipboard = self.app.clipboard()
                    clipboard.setText(concated_text)
                else:
                    #Handle the case when there are no cursors, if necessary
                    clipboard = self.app.clipboard()
                    clipboard.clear()
                return
            #Ctrl + V
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_V:
                #Copying clipboard
                text = clipboard_mod
                #Counting the number of line breaks
                lines = text.split('\n')
                line_count = len(lines)
                #Counting number of cursors
                num_cursors = len(self.multiCursorList)
                #The paste is one undo step, apart from the text typed before it: the edit
                ##block belongs to the document, so it groups the insertions of every cursor
                editBlock = QTextCursor(self.document())
                editBlock.beginEditBlock()
                try:
                    #Comparing both
                    if line_count == num_cursors:
                        #If the number of lines is equal to the number of cursors,
                        #paste each line at each cursor
                        for i, cursor in enumerate(self.multiCursorList):
                            if i < line_count:
                                cursor.insertText(lines[i])
                    else:
                        #If the number of lines is not equal to the number of cursors,
                        #paste the full text at each cursor
                        for cursor in self.multiCursorList:
                            cursor.insertText(text)
                finally:
                    editBlock.endEditBlock()
                return
            #Ctrl + Shift + Right
            elif event.modifiers() == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier) and key == Qt.Key.Key_Right:
                for i, cursor in enumerate(self.multiCursorList):
                    cursor.movePosition(QTextCursor.MoveOperation.NextWord, QTextCursor.MoveMode.KeepAnchor)
                    self.multiCursorList[i] = cursor
                return
            #Ctrl + Shift + Left
            elif event.modifiers() == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier) and key == Qt.Key.Key_Left:
                for i, cursor in enumerate(self.multiCursorList):
                    cursor.movePosition(QTextCursor.MoveOperation.PreviousWord, QTextCursor.MoveMode.KeepAnchor)
                    self.multiCursorList[i] = cursor
                return
            #Ctrl + Right
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_Right:
                for cursor in self.multiCursorList:
                    cursor.movePosition(QTextCursor.MoveOperation.NextWord)
                return
            #Ctrl + Left
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_Left:
                for cursor in self.multiCursorList:
                    cursor.movePosition(QTextCursor.MoveOperation.PreviousWord)
                return
            #Shift + Right
            elif event.modifiers() == Qt.KeyboardModifier.ShiftModifier and key == Qt.Key.Key_Right:
                for i, cursor in enumerate(self.multiCursorList):
                    cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
                    self.multiCursorList[i] = cursor
                return
            #Shift + Left
            elif event.modifiers() == Qt.KeyboardModifier.ShiftModifier and key == Qt.Key.Key_Left:
                for i, cursor in enumerate(self.multiCursorList):
                    cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor)
                    self.multiCursorList[i] = cursor
                return
            #Shift + Tab (Unindent)
            elif key == Qt.Key.Key_Backtab:
                for cursor in self.multiCursorList:
                    self.unindentLine(cursor)
                return
            #Shift + Home/Ini
            elif event.modifiers() == Qt.KeyboardModifier.ShiftModifier and key == Qt.Key.Key_Home:
                for cursor in self.multiCursorList:
                    cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock, QTextCursor.MoveMode.KeepAnchor)
                return
            #Shift + End
            elif event.modifiers() == Qt.KeyboardModifier.ShiftModifier and key == Qt.Key.Key_End:
                for cursor in self.multiCursorList:
                    cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
                return
            #Tab (indent)
            elif key == Qt.Key.Key_Tab:
                for cursor in self.multiCursorList:
                    cursor.insertText(' '*self.tabSpaces)
                return        
            #Right
            elif key == Qt.Key.Key_Right:
                for cursor in self.multiCursorList:
                    cursor.movePosition(QTextCursor.MoveOperation.Right)
                return
            #Left
            elif key == Qt.Key.Key_Left:
                for cursor in self.multiCursorList:
                    cursor.movePosition(QTextCursor.MoveOperation.Left)
                return
            #Up
            elif key == Qt.Key.Key_Up:
                indices_a_eliminar = []
                #Iterating over list of cursors to determine which indexes to delete
                for i, cursor in enumerate(self.multiCursorList):
                    if cursor.blockNumber() == 0:
                        indices_a_eliminar.append(i)
                    else:
                        cursor.movePosition(QTextCursor.MoveOperation.Up)

                #Deleting elements by their indexes, in reverse order to avoid index problems
                for index in reversed(indices_a_eliminar):
                    if len(self.multiCursorList)>1:
                        del self.multiCursorList[index]

                #Adjust the main cursor and disable multicursor if necessary
                if len(self.multiCursorList) == 1:
                    self.setTextCursor(self.multiCursorList[0])
                    self.stopMultiCursor()
                return
            #Down
            elif key == Qt.Key.Key_Down:
                indices_a_eliminar = []
                #Iterating over list of cursors to determine which indexes to delete
                for i, cursor in enumerate(self.multiCursorList):
                    if cursor.blockNumber() == cursor.document().blockCount() - 1:
                        indices_a_eliminar.append(i)
                    else:
                        cursor.movePosition(QTextCursor.MoveOperation.Down)

                #Deleting elements by their indexes, in reverse order to avoid index problems
                for index in reversed(indices_a_eliminar):
                    if len(self.multiCursorList)>1:
                        del self.multiCursorList[index]

                #Adjust the main cursor and disable multicursor if necessary
                if len(self.multiCursorList) == 1:
                    self.setTextCursor(self.multiCursorList[0])
                    self.stopMultiCursor()
                return
            #Self-closing characters
            elif char in char_map:
                for cursor in self.multiCursorList:
                    if cursor.hasSelection():
                        selection = cursor.selectedText()
                        cursor.insertText(f'{char}{selection}{char_map[char]}')
                    elif self.nextChar(cursor) == char:
                        cursor.insertText(char)
                    else:
                        #Inserting opening and closing character
                        cursor.insertText(f'{char}{char_map[char]}')
                        #Moving cursor one position to the left
                        cursor.movePosition(QTextCursor.MoveOperation.Left)
                return
            #Avoiding double closure
            elif char in [')', ']', '}']:
                for cursor in self.multiCursorList:
                    if self.nextChar(cursor) == char:
                        #Skipping entering the character and moving to the right
                        cursor.movePosition(QTextCursor.MoveOperation.Right)
                    else:
                        cursor.insertText(char)
                return
            else:
                for cursor in self.multiCursorList:
                    cursor.insertText(event.text())
                self.ensureCursorVisible()
                return
            
        #If the multicursor is not active
        #--------------------------------
        if not self.multiCursorEnabled:
            cursor = self.textCursor()
            #Escape
            if key == Qt.Key.Key_Escape:
                if cursor.hasSelection():
                    # Move the cursor to the start of the selection and delete the visual selection
                    cursor.setPosition(cursor.selectionEnd())
                    self.setTextCursor(cursor)
                    return
            #Ctrl + V
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_V:
                #One undo step, apart from the text typed before it
                cursor.beginEditBlock()
                cursor.insertText(clipboard_mod)
                cursor.endEditBlock()
                return
            #Enter - maintains indentation
            elif key in(Qt.Key.Key_Return, Qt.Key.Key_Enter):
                cursor_pos = cursor.position()
                #Moving the cursor to the start of the current line
                cursor.movePosition(QTextCursor.MoveOperation.StartOfLine, QTextCursor.MoveMode.KeepAnchor)
                current_line = cursor.selectedText()
                #Clearing the selection
                cursor.clearSelection()
                cursor.setPosition(cursor_pos)
                #Getting the indentation of the current line
                indent = ''
                for char in current_line:
                    if char in [' ', '\t']:
                        indent += char
                    else:
                        break
                #Inserting new line
                cursor.insertText(f'\n{indent}')
                self.ensureCursorVisible()
                return
            #Shift+Tab
            elif key == Qt.Key.Key_Backtab:
                if cursor.hasSelection():
                    self.unindentSelection()
                else:
                    self.unindentLine(cursor)
                return
            #Tab
            elif key == Qt.Key.Key_Tab:
                if cursor.hasSelection():
                    self.indentSelection()
                else:
                    cursor.insertText(' '*self.tabSpaces)
                return
            #Ctrl+Shift+Home
            elif event.modifiers() == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier) and key == Qt.Key.Key_Home:
                cursor.movePosition(QTextCursor.MoveOperation.Start, QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
                return
            #Ctrl+Shift+End
            elif event.modifiers() == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier) and key == Qt.Key.Key_End:
                cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
                return
            #Inserting automatic opening and closing characters
            elif char in char_map:
                if cursor.hasSelection():
                    selection = cursor.selectedText()
                    cursor.insertText(f'{char}{selection}{char_map[char]}')
                elif self.nextChar() == char:
                    cursor.insertText(char)
                else:
                    #Inserting opening and closing character
                    cursor.insertText(f'{char}{char_map[char]}')
                    #Moving cursor one position to the left
                    cursor.movePosition(QTextCursor.MoveOperation.Left)
                    self.setTextCursor(cursor)
                return
            
            #Deleting next character if the same is entered    
            elif char in [')', ']', '}']:
                next_char = self.nextChar()
                # Checking if next character is equal to character in char_map
                if next_char == char:
                    #Skipping entering the character and moving to the right
                    cursor.movePosition(QTextCursor.MoveOperation.Right)
                    self.setTextCursor(cursor)
                    return
            #Continuing with default actions
            super().keyPressEvent(event)

    #Function to identify the next character
    def nextChar(self, cursor=None, *args):
        """
        Returns the character after `cursor` (the cursor of the editor by default), or an
        empty text at the end of the document.

        Args:
            cursor (QTextCursor): Cursor to look from; it is left at its position.
        """
        if not cursor:
            cursor = self.textCursor()
        #Getting the next character
        cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
        next_char = cursor.selectedText()
        #Restoring original position
        cursor.movePosition(QTextCursor.MoveOperation.Left)
        return next_char

    #Identifying blocks
    def identifyBlocks(self, *args):
        """
        Returns the numbers of the first and the last line of the selection.
        """
        cursor = self.textCursor()
        start = cursor.selectionStart()
        end = cursor.selectionEnd()
        cursor.setPosition(end)
        end_block = cursor.blockNumber()
        cursor.setPosition(start)
        start_block = cursor.blockNumber()
        return start_block, end_block

    #Managing and identifying multiple lines 
    def indentSelection(self, *args):
        """
        Indents every selected line with the spaces of one tab, as one undo step.
        """
        #Identifying selected blocks
        start_block, end_block = self.identifyBlocks()
        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.setPosition(cursor.selectionStart())
        #Moving through each block
        for _ in range(start_block, end_block + 1):
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            cursor.insertText(' '*self.tabSpaces)
            cursor.movePosition(QTextCursor.MoveOperation.NextBlock)
        cursor.endEditBlock()
  
    #Managing and separating multiple lines
    def unindentSelection(self, *args):
        """
        Removes the indentation of one tab from every selected line, as one undo step: a tab
        character at the start of the line, or else up to ``tabSpaces`` leading spaces.
        """
        #Identifying selected blocks
        start_block, end_block = self.identifyBlocks()
        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.setPosition(cursor.selectionStart())
        
        #Moving through each block
        for _ in range(start_block, end_block + 1):
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            line_text = cursor.block().text()
            #One tab character, or else up to the spaces of one tab
            if line_text.startswith('\t'):
                cursor.deleteChar()
            else:
                spaces = len(line_text) - len(line_text.lstrip(' '))
                for _ in range(min(spaces, self.tabSpaces)):
                    cursor.deleteChar()
            cursor.movePosition(QTextCursor.MoveOperation.NextBlock)
        cursor.endEditBlock()

    #Longing for a line
    def unindentLine(self, cursor, *args):
        """
        Removes the indentation of one tab (its spaces, or a tab character) from the line of
        `cursor`, keeping the cursor at the same place of the text.

        Args:
            cursor (QTextCursor): Cursor of the line; one of several cursors, or the cursor of
                the editor.
        """
        #Saving the cursor position
        current_position = cursor.position()
        #unindent
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        line_text = cursor.block().text()
        cursor.beginEditBlock()
        count = 0
        if line_text.startswith(' '):
            for _ in range(self.tabSpaces):
                if line_text.startswith(' '):
                    cursor.deleteChar()
                    line_text = cursor.block().text()
                    count += 1
        if line_text.startswith('\t'):
            cursor.deleteChar()
            count += 1
        cursor.endEditBlock()
        #Restoring cursor position
        cursor.setPosition(current_position)
        #Modifying cursor in multicursor list
        if self.multiCursorEnabled:
            for _ in range(count):
                cursor.movePosition(QTextCursor.MoveOperation.Left)

    #Managing and commenting on multiple lines
    def commentSelection(self, plus='', *args):
        """
        Comments every selected line by adding ``--``, `plus` and a space at its start, as one
        undo step. The super comment uses `plus` ``'#'``.

        Args:
            plus (str): Text added after ``--``.
        """
        #Identifying selected blocks
        start_block, end_block = self.identifyBlocks()
        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.setPosition(cursor.selectionStart())
        #Moving through each block
        for _ in range(start_block, end_block + 1):
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            cursor.insertText(f'--{plus} ')
            cursor.movePosition(QTextCursor.MoveOperation.NextBlock)
        cursor.endEditBlock()
  
    #Managing and separating multiple lines 
    def uncommentSelection(self, *args):
        """
        Removes from the start of every selected line the comment marks that
        ``commentSelection`` adds: ``--``, ``--#`` or ``--#-``, and the space after them. It is
        one undo step.
        """
        #Identifying selected blocks
        start_block, end_block = self.identifyBlocks()
        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.setPosition(cursor.selectionStart())
        #Moving through each block
        for _ in range(start_block, end_block + 1):
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            line_text = cursor.block().text()
            cursor.deleteChar() if line_text.startswith('--') else None
            cursor.deleteChar() if line_text.startswith('--') else None
            cursor.deleteChar() if line_text.startswith(('-- ','--#')) else None
            cursor.deleteChar() if line_text.startswith(('--# ', '--#-')) else None
            cursor.deleteChar() if line_text.startswith('--#- ') else None
            cursor.movePosition(QTextCursor.MoveOperation.NextBlock)
        cursor.endEditBlock()
    
    #Insert autocomplete plugin
    def insertCompletion(self, completion, *args):
        """
        Inserts the part of `completion` that is missing after the word under the cursor (after
        a dot, the letters written after it).

        Args:
            completion (str): The word chosen in the autocompletion list.
        """
        if self.completer.widget() != self:
            return
        cursor = self.textCursor()

        #Getting current cursor position
        cursor_pos = cursor.position()
        #The word written: after a dot, the letters after it (maybe none)
        if self.completer.model() is self.qualifiedModel:
            current_text = self.completer.completionPrefix()
        else:
            #Moving the cursor to the beginning of the word under the cursor
            cursor.movePosition(QTextCursor.MoveOperation.StartOfWord, QTextCursor.MoveMode.KeepAnchor)
            #Getting the text under the cursor
            current_text = cursor.selectedText()
        #Inserting missing autocomplete text, as its own undo step: without the edit block,
        ##the document merges it with the letters typed before, and Ctrl+Z removed both
        extra = completion[len(current_text):]
        cursor.clearSelection()
        cursor.setPosition(cursor_pos)
        cursor.beginEditBlock()
        cursor.insertText(extra)
        cursor.endEditBlock()
        self.setTextCursor(cursor)

    #Replacing the words of the autocompletion
    def setCompletionModel(self, model, *args):
        """
        Takes the words of the autocompletion from `model`: the window gives one model to all
        its editors, so that the names of the source are kept and replaced once.

        Args:
            model (QStringListModel): Words sorted without regard to case
                (``completionNames.completionWords``).
        """
        self.completerModel = model
        self.completer.setModel(model)

    #Identifying text under the cursor for autocomplete
    def textUnderCursor(self, *args):
        """
        Returns the text from the start of the word of the cursor up to the cursor.
        """
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.StartOfWord, QTextCursor.MoveMode.KeepAnchor)
        return cursor.selectedText()

    #Changing the mode (Wrap, noWrap)
    def changeWrapMode(self, status, *args):
        """
        Wraps the long lines to the width of the editor, or not.

        Args:
            status (bool): True to wrap the lines.
        """
        if status:
            self.currentWrapMode = QPlainTextEdit.LineWrapMode.WidgetWidth
        elif not status:
            self.currentWrapMode = QPlainTextEdit.LineWrapMode.NoWrap
        self.setLineWrapMode(self.currentWrapMode)

    #Functions associated with the multicursor and its flash
    #-----------------------------------------------------------
    def startMultiCursor(self, *args):
        """
        Starts several cursors: the cursor of the editor is hidden, the cursors of
        ``multiCursorList`` blink and the status bar is updated.
        """
        self.blinkState = True
        self.multiCursorEnabled = True
        self.blinkTimer.start()
        self.setTextCursor(QTextCursor())
        self.viewport().update()
        self.cursorChanged()

    def stopMultiCursor(self, *args):
        """
        Stops several cursors: the first one becomes the cursor of the editor and the others
        are removed.
        """
        self.setTextCursor(self.multiCursorList[0])
        self.multiCursorList.clear()
        self.blinkState = False
        self.multiCursorEnabled = False
        self.blinkTimer.stop()
        self.viewport().update()
        self.cursorChanged()

    def blinkCursors(self, *args):
        """
        Shows or hides the cursors of several cursors (every 500 ms).
        """
        self.blinkState = not self.blinkState
        self.viewport().update()

    def paintEvent(self, event, *args):
        """
        Paints the text, and over it the cursors and selections of several cursors, or, with
        one cursor, every occurrence of the searched word (``searchedWord``).
        """
        super().paintEvent(event)
        painter = QPainter(self.viewport())

        #Painting depending on whether the multicursor is active or not
        ##Multicursor active
        if self.multiCursorEnabled:
            #The selections, in the color of the style profile
            painter.setBrush(self.multiCursorColor)

            for cursor in self.multiCursorList:
                if cursor.hasSelection():
                    start = cursor.selectionStart()
                    end = cursor.selectionEnd()
                    #Creating a new temporary cursor so as not to modify the original
                    temp_cursor = QTextCursor(cursor)
                    temp_cursor.setPosition(start)
                    rect_start = self.cursorRect(temp_cursor)
                    temp_cursor.setPosition(end)
                    rect_end = self.cursorRect(temp_cursor)
                    #Creating a rectangle that covers the selection
                    selection_rect = QRect(rect_start.topLeft(), rect_end.bottomRight())
                    #Drawing the rectangle with rounded edges without border
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawRoundedRect(selection_rect, 2, 2)

                #Drawing the blinking cursor
                rect = self.cursorRect(cursor)
                if self.blinkState:
                    painter.setPen(self.palette().color(QPalette.ColorRole.Text))
                    painter.drawLine(rect.topRight(), rect.bottomRight())
                else:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawLine(rect.topRight(), rect.bottomRight())
        ##Multicursor not active
        else:
            #Coloring self.searchedWord
            if hasattr(self, 'searchedWord') and self.searchedWord:
                doc = self.document()
                cursor = QTextCursor(doc)
                color = QColor(self.profile['other_colors']['searching'])
                color.setAlpha(127)
                painter.setBrush(color)

                while not cursor.isNull() and not cursor.atEnd():
                    cursor = doc.find(self.searchedWord, cursor)
                    if not cursor.isNull():
                        start = cursor.selectionStart()
                        end = cursor.selectionEnd()

                        #Creating a temporary cursor to get the position of the rectangle
                        temp_cursor = QTextCursor(cursor)
                        temp_cursor.setPosition(start)
                        rect_start = self.cursorRect(temp_cursor)
                        temp_cursor.setPosition(end)
                        rect_end = self.cursorRect(temp_cursor)

                        #Creating a rectangle that covers the selection
                        selection_rect = QRect(rect_start.topLeft(), rect_end.bottomRight())

                        #Drawing the yellow rectangle
                        painter.setPen(Qt.PenStyle.NoPen)
                        painter.drawRoundedRect(selection_rect, 2, 2)

        painter.end()