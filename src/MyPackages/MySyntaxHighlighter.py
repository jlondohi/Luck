# SPDX-License-Identifier: GPL-3.0-or-later
"""
SQL syntax highlighting of the editor, with the colors of the style profile and colored
parentheses, and the YAML highlighting of the settings tabs (``SettingsHighlighter``).
"""
#Importing own PyQt6 packages
from PyQt6.QtGui import (QTextCharFormat, QColor
    , QFont, QSyntaxHighlighter)
from PyQt6.QtCore import QRegularExpression

from MyPackages.core.sqlText import utf16Length, utf16Positions
#====================================================
### Creating a custom class for SQL syntax highlighting
#====================================================
#Rules of the block headings, applied only to lines with --#
blockHeadingRules = ('Bloques', 'Bloques_i')

class MySyntaxHighlighter(QSyntaxHighlighter):
    """
    Custom QSyntaxHighlighter for SQL syntax highlighting with support for color profiles and parenthesis coloring.

    It reads the profile of the session, the color profiles and the limits of the coloring from
    an ``AppContext``, not from the main window, so it can be built without one.

    Attributes:
        context (AppContext): The services of the application (cfg_session, dict_profiles, cfg_app).
        syntaxList (object): Syntax list for highlighting.
        profiles (dict): Color and style profiles for highlighting.
        rules (dict): Dictionary of syntax highlighting rules.
        otherColors (dict): Dictionary of color settings for different elements.
        _blocks (int): Number of colored blocks.
        _parenthesis (int): Number of colored parenthesis.
        blocksPalette (list): List of colors for block highlighting.
        parenthesisPalette (list): List of colors for parenthesis highlighting.

    Methods:
        __init__(self, document, syntaxList, context): Initializes the syntax highlighter.
        generateAnalogousColors(hexColor: str, count: int = 5, hueStep: int = 15) -> list: Generates a palette of analogous colors.
        myFormat(self, elemnt:str, upper=False, *args): Returns a QTextCharFormat for a given element.
        myFormatB(self, elemnt:int, *args): Returns a QTextCharFormat for a block element.
        updateSettings(self, profileName, *args): Updates the highlighter settings and rules.
        wordPattern(word: str) -> str: Returns the escaped pattern of a word of the syntax lists.
        blockCommentRanges(text: str, inComment: bool) -> tuple: Finds the ``/* */`` comments of a line.
        highlightBlock(self, text, *args): Applies syntax highlighting to a block of text.
        getParenFormat(self, colorIndex: int, *args) -> QTextCharFormat: Returns a QTextCharFormat for parenthesis coloring.
    """
    def __init__(self, document, syntaxList, context):
        """
        Initializes the syntax highlighter with the given document, syntax list, and context.

        Args:
            document (QTextDocument): The document to highlight.
            syntaxList (object): Syntax list for highlighting.
            context (AppContext): The session settings (profile of the session), the color
                profiles and the application settings (limits of the coloring).
        """
        super().__init__(document)
        self.context = context
        self.syntaxList = syntaxList
        #Loading profiles
        profileName = self.context.cfg_session.index.get('internal_profile')
        self.profiles = self.context.dict_profiles[profileName]
        #Running the rule generator with its formats
        self.rules = []
        self.updateSettings(profileName)
        
    #Function to create an analog color palette
    @staticmethod
    def generateAnalogousColors(hexColor: str, count: int = 5, hueStep: int = 15) -> list:
        """
        Generates a list of analogous colors based on a base color.

        Args:
            hexColor (str): The base color in hex format.
            count (int, optional): Number of colors to generate. Defaults to 5.
            hueStep (int, optional): Step size for hue shift. Defaults to 15.

        Returns:
            list: List of color hex strings.
        """
        base = QColor(hexColor)
        h, s, l, _ = base.getHsl()
        half = count // 2
        offsets = [i for i in range(-half, half + 1)]  # [-2, -1, 0, 1, 2]
        #Resorting: 0 (base), -1, 1, -2, 2...
        orderedOffsets = sorted(offsets, key=lambda x: (abs(x), x))
        colors = []
        for i in orderedOffsets:
            newHue = (h + i * hueStep) % 360
            c = QColor()
            c.setHsl(newHue, s, l)
            colors.append(c.name())
        return colors
    
    #Function to load and set Qt format
    def myFormat(self, elemnt:str, upper=False, *args):
        """
        Returns a QTextCharFormat for the given element.

        Args:
            elemnt (str): The element key for color lookup.
            upper (bool, optional): Whether to use uppercase formatting. Defaults to False.
            *args: Additional arguments (unused).

        Returns:
            QTextCharFormat: The configured text format.
        """
        color = self.otherColors[elemnt]
        format = QTextCharFormat()
        format.setForeground(QColor(color[0]))
        format.setFontWeight(QFont.Weight.Bold) if color[1] else format.setFontWeight(QFont.Weight.Normal)
        if upper:
            if color[2]:
                format.setFontCapitalization(QFont.Capitalization.AllUppercase)
        return format
    
    #Function to load and set Qt format for blocks
    def myFormatB(self, elemnt:int, *args):
        """
        Returns a QTextCharFormat for a block element.

        Args:
            elemnt (int): Index for the block color.
            *args: Additional arguments (unused).

        Returns:
            QTextCharFormat: The configured text format.
        """
        color = list(self.otherColors['block_format'])
        color[0] = self.blocksPalette[elemnt]
        format = QTextCharFormat()
        format.setForeground(QColor(color[0]))
        format.setFontWeight(QFont.Weight.Bold) if color[1] else format.setFontWeight(QFont.Weight.Normal)
        return format

    @staticmethod
    def wordPattern(word: str) -> str:
        """
        Returns the pattern that matches a word of the syntax lists as written.

        The word is escaped, so characters such as '(' or '+' are not read as part of the
        regular expression. A word boundary is only required next to a letter, digit or
        underscore, since there is no boundary between ')' and a space.

        Args:
            word (str): The word of the list.

        Returns:
            str: The pattern of the word.
        """
        word = str(word)
        pattern = QRegularExpression.escape(word)
        isWordChar = lambda char: char.isalnum() or char == '_'
        start = r'\b' if word and isWordChar(word[0]) else ''
        end = r'\b' if word and isWordChar(word[-1]) else ''
        return start + pattern + end

    @staticmethod
    def blockCommentRanges(text: str, inComment: bool) -> tuple:
        """
        Finds the ``/* */`` comments of a line, which can start on a previous line.

        A ``/*`` written inside quotes or after ``--`` does not start a comment, as in the
        query preparation.

        Args:
            text (str): The text of the line.
            inComment (bool): Whether the line starts inside a comment opened before.

        Returns:
            tuple: The (start, length) ranges of the comments, and whether the line ends
            inside a comment.
        """
        ranges = []
        length = len(text)
        #Start of the comment being read, or None outside a comment
        start = 0 if inComment else None
        index = 0
        while index < length:
            if start is not None:
                end = text.find('*/', index)
                if end == -1:
                    break
                ranges.append((start, end + 2 - start))
                index = end + 2
                start = None
                continue
            char = text[index]
            if char in ('\'', '"', '`'):
                #Skipping the quoted text; a doubled quote reopens it at once
                end = text.find(char, index + 1)
                index = length if end == -1 else end + 1
            elif text.startswith('--', index):
                break
            elif text.startswith('/*', index):
                start = index
                index += 2
            else:
                index += 1
        if start is not None and start < length:
            ranges.append((start, length - start))
        return ranges, start is not None

    def updateSettings(self, profileName, *args):
        """
        Updates the highlighter settings and rules based on the given profile name.

        Args:
            profileName (str): The profile name to use.
            *args: Additional arguments (unused).
        """
        #Getting the default profile
        self.profiles = self.context.dict_profiles[profileName]
        ##Getting colors for the Highlighter
        self.otherColors = self.profiles['other_colors']
        #Number of Numbered Blocks
        self._blocks = self.context.cfg_app.index.get('max-colored-blocks', 11)
        self._parenthesis = self.context.cfg_app.index.get('max-colored-parenthesis', 11)
        base_color = self.otherColors['block_format'][0]
        self.blocksPalette = self.generateAnalogousColors(base_color, count=self._blocks)
        base_color = self.otherColors['parenthesis'][0]
        self.parenthesisPalette = self.generateAnalogousColors(base_color, count=self._parenthesis)
        
        #Note: be careful, the order entered in rules matters
        rules = {}

        #Adding unique formats
        #-------------------------
        sensitive = QRegularExpression.PatternOption.CaseInsensitiveOption
        #Semicolon
        rules['PyC'] = (QRegularExpression(r'\;', sensitive), self.myFormat('semicolon'))
        #Numbers
        rules['Numbers'] = (QRegularExpression(r'\b\d+\b', sensitive), self.myFormat('numbers'))
        #User-defined syntax lists
        count = 0
        for elemnt in self.syntaxList.index.keys():
            #Concatenating all the elements that belong to the pattern (| means OR)
            pattern = '|'.join(self.wordPattern(word) for word in self.syntaxList.index[elemnt])
            #Defining format set
            set_ = (QRegularExpression(r'(?:{})'.format(pattern), sensitive), self.myFormat(elemnt, True))
            rules[f'List{count}'] = set_
            count += 1
        #Strings
        rules['String1'] = (QRegularExpression(r"'([^']*)'", sensitive), self.myFormat('strings')) #Between ''
        rules['String2'] = (QRegularExpression(r'"([^"]*)"', sensitive), self.myFormat('strings')) #Between ""
        #In parameters
        rules['Par'] = (QRegularExpression(r'\{([^{}]*)\}', sensitive), self.myFormat('parameter_format'))
        #Comments
        format = self.myFormat('comment_format')
        rules['Coment1'] = (QRegularExpression(r'--[^\n]*', sensitive), format) #Started with --
        rules['Coment2'] = (None, format) #Between /* and */, also across lines (see highlightBlock)
        #Blocks
        format = self.myFormat('block_format')
        rules['Bloques'] = (QRegularExpression(r'--#([^0-9]|$)[^\n]*', sensitive), format) #Started with --#
        #Numbered Blocks: --# and a number, each number with its color (numberedBlockFormats);
        ##one expression finds them all (see highlightNumberedBlocks)
        format = self.myFormatB(self._blocks-1)
        rules['Bloques_i'] = (QRegularExpression(r'--#(\d+)', sensitive), format)
        self.numberedBlockFormats = [self.myFormatB(i) for i in range(self._blocks)]

        #Bringing rules to the classroom slot
        self.rules = rules
        return None

    def highlightBlock(self, text, *args):
        """
        Applies syntax highlighting to a block of text.

        Args:
            text (str): The text block to highlight.
            *args: Additional arguments (unused).
        """
        #Formatting parenthesis
        #----------------------
        block_data = self.currentBlock().userData()
        if block_data is not None:
            #Positions of Qt (UTF-16), as setFormat expects
            columns = utf16Positions(text, [p.col for p in block_data.parens])
            for column, p in zip(columns, block_data.parens):
                self.setFormat(column, 1, self.getParenFormat(p.color))

        #Formatting according to rules
        #-----------------------------
        #The rules of the block headings only apply to lines with --#
        hasHeading = '--#' in text
        for key, (regex, char_format) in self.rules.items():
            if regex is None:
                #/* */ comments: the block state tells whether the line starts inside one
                ranges, inComment = self.blockCommentRanges(text, self.previousBlockState() == 1)
                for index, length in ranges:
                    start, end = utf16Positions(text, (index, index + length))
                    self.setFormat(start, end - start, char_format)
                self.setCurrentBlockState(1 if inComment else 0)
                continue
            if key in blockHeadingRules and not hasHeading:
                continue
            if key == 'Bloques_i':
                self.highlightNumberedBlocks(text, regex, char_format)
                continue
            match = regex.match(text)
            while match.hasMatch():
                index = match.capturedStart()
                length = match.capturedLength() 
                self.setFormat(index, length, char_format)
                #Finding the next match
                match = regex.match(text, match.capturedEnd())

    def highlightNumberedBlocks(self, text, regex, lastFormat, *args):
        """
        Colors the numbered block headings (``--#`` and a number) of a line, to its end.

        From the first heading, the line takes `lastFormat`; then, for each number below
        ``max-colored-blocks`` in increasing order, the text from its first heading takes the
        color of that number. A number with leading zeros (``--#01``) keeps `lastFormat`. This
        is what one expression per number did, with a single expression.

        Args:
            text (str): The text of the line.
            regex (QRegularExpression): ``--#(\\d+)``.
            lastFormat (QTextCharFormat): The format of numbers without a color of their own.
        """
        #Positions of Qt (UTF-16), as setFormat expects
        lineLength = utf16Length(text)
        firstOf = {}
        matches = regex.globalMatch(text)
        while matches.hasNext():
            match = matches.next()
            firstOf.setdefault(match.captured(1), match.capturedStart())
        if not firstOf:
            return
        start = min(firstOf.values())
        self.setFormat(start, lineLength - start, lastFormat)
        for number, blockFormat in enumerate(self.numberedBlockFormats):
            start = firstOf.get(str(number))
            if start is not None:
                self.setFormat(start, lineLength - start, blockFormat)

    def getParenFormat(self, colorIndex: int, *args) -> QTextCharFormat:
        """
        Returns a QTextCharFormat for parenthesis coloring.

        Args:
            colorIndex (int): Index for the parenthesis color.
            *args: Additional arguments (unused).

        Returns:
            QTextCharFormat: The configured text format for parenthesis.
        """
        format = QTextCharFormat()

        #Obtaining the color palette for parentheses from the topic configuration
        palette = self.parenthesisPalette
        bold = self.otherColors['parenthesis'][1]
        error_color = self.otherColors['error'][0]
        error_bold= self.otherColors['error'][1]

        #If there is imbalance, special color will be used, for example red
        if colorIndex == 999:
            format.setForeground(QColor(error_color))
            format.setFontWeight(QFont.Weight.Bold if error_bold else QFont.Weight.Normal)
            return format

        #Appling a cyclic color if the index is greater than the number of colors
        colorCode = palette[colorIndex % len(palette)]
        format.setForeground(QColor(colorCode))

        #Appling bold style if you configure like this
        format.setFontWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
        return format

#====================================================
### YAML highlighting of the settings tabs
#====================================================
class SettingsHighlighter(QSyntaxHighlighter):
    """
    YAML highlighting of a settings tab, with the colors of the style profile: the keys, the
    texts in quotes, the numbers and the words true, false and null, the dashes of the lists,
    the ``{}`` of the shortcuts and of the parameters, and the comments. It replaces the SQL
    highlighting in the editor of a settings tab, so the SQL rules do not change.

    Attributes:
        context (AppContext): The services of the application (cfg_session, dict_profiles).
        rules (list): Pairs of a regular expression and its format, applied in order; a later
            rule paints over an earlier one.
        commentFormat (QTextCharFormat): The format of the comments, applied last.

    Methods:
        __init__(self, document, context): Initializes the highlighter.
        charFormat(color): Returns the format of a color of the profile.
        updateSettings(self, profileName, *args): Builds the rules with the colors of a profile.
        commentStart(text): Returns where the comment of a line starts, or -1.
        highlightBlock(self, text, *args): Highlights one line.
    """
    def __init__(self, document, context):
        """
        Initializes the highlighter with the profile of the session.

        Args:
            document (QTextDocument): The document to highlight.
            context (AppContext): The session settings (profile of the session) and the color
                profiles.
        """
        super().__init__(document)
        self.context = context
        self.rules = []
        self.commentFormat = QTextCharFormat()
        self.updateSettings(self.context.cfg_session.index.get('internal_profile'))

    @staticmethod
    def charFormat(color) -> QTextCharFormat:
        """
        Returns the format of a color of the profile: ``[hex color, bold, ...]``.

        Args:
            color (list): The color of the profile.

        Returns:
            QTextCharFormat: The format.
        """
        format = QTextCharFormat()
        format.setForeground(QColor(color[0]))
        format.setFontWeight(QFont.Weight.Bold if len(color) > 1 and color[1] else QFont.Weight.Normal)
        return format

    def updateSettings(self, profileName, *args):
        """
        Builds the rules with the colors of the profile `profileName` and highlights again.

        Args:
            profileName (str): The style profile.
        """
        colors = self.context.dict_profiles[profileName]['other_colors']
        self.rules = [
            #The key of a mapping, also after the dash of a list
            (QRegularExpression(r'^\s*(?:-\s+)?[^\s#\'"][^:#]*?(?=:(\s|$))'), self.charFormat(colors['command_format'])),
            (QRegularExpression(r'(?<=[:\-]\s)\s*(true|false|null|yes|no|~|-?\d+(\.\d+)?)\s*$'), self.charFormat(colors['numbers'])),
            (QRegularExpression(r'^\s*-(?=\s|$)|:(?=\s|$)|[|>](?=\s*$)'), self.charFormat(colors['operator_format'])),
            (QRegularExpression(r'\'(?:[^\']|\'\')*\'|"(?:[^"\\]|\\.)*"'), self.charFormat(colors['strings'])),
            (QRegularExpression(r'\{[^{}\n]*\}'), self.charFormat(colors['parameter_format'])),
        ]
        self.commentFormat = self.charFormat(colors['comment_format'])
        self.rehighlight()

    @staticmethod
    def commentStart(text: str) -> int:
        """
        Returns where the comment of a YAML line starts: a ``#`` at the start or after a space,
        outside quotes; -1 when the line has none.

        Args:
            text (str): The line.

        Returns:
            int: The position of the ``#``, or -1.
        """
        quote = ''
        for index, char in enumerate(text):
            if quote:
                if char == quote:
                    quote = ''
            elif char in ('"', "'"):
                quote = char
            elif char == '#' and (index == 0 or text[index - 1] in ' \t'):
                return index
        return -1

    def highlightBlock(self, text, *args):
        """
        Highlights one line: the rules in order, then the comment over them.

        Args:
            text (str): The line.
        """
        for expression, format in self.rules:
            matches = expression.globalMatch(text)
            while matches.hasNext():
                match = matches.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), format)
        start = self.commentStart(text)
        if start >= 0:
            start, end = utf16Positions(text, (start, len(text)))
            self.setFormat(start, end - start, self.commentFormat)
