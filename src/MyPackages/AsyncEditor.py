# SPDX-License-Identifier: GPL-3.0-or-later
"""
Parenthesis matching of the editor, outside the interface thread.

``AsyncEditor`` finds the pairs of parentheses of the text and keeps them in each block
of the document as ``ParenthesisBlockData``, which the editor uses to color them.
"""
import re, logging
from itertools import accumulate
from dataclasses import dataclass

from PyQt6.QtCore import pyqtSignal, QObject
from PyQt6.QtGui import QTextBlockUserData

#==============================================================================
### Creating AsyncEditor (Execution in second thread)
#==============================================================================
@dataclass
class ParenthesisInfo:
    """
    A parenthesis of a line: its character, its column, whether it has no pair, and its color
    (0 paired, 1 unbalanced).
    """
    char:            str            #'(' or ')'
    col:             int            #Column on the line
    unmatched_open:  bool = False
    unmatched_close: bool = False
    color:           int = 0        #0: paired, 1: unbalanced

class ParenthesisBlockData(QTextBlockUserData):
    """
    Data that ``AsyncEditor`` keeps in a block of the document: the parentheses of the line,
    read when the block is colored.
    """
    def __init__(self, parens=None):
        """
        Args:
            parens (list[ParenthesisInfo] | None): The parentheses of the block; none by default.
        """
        super().__init__()
        self.parens = parens if parens is not None else []

class AsyncEditor(QObject):
    """
    Asynchronous editor processor for parenthesis highlighting in a QTextDocument.

    It runs in a second thread and only computes plain Python results; the document
    belongs to the interface thread, where the results are applied.

    Inherits from:
        QObject

    Signals:
        finished (object, object): Emitted when processing is finished, passing the
            text editor and the results ({line number: [ParenthesisInfo, ...]}).

    Attributes:
        working (bool): Indicates if the processor is currently working.
        parent (QObject): Parent object.
        paren_pattern (re.Pattern): Compiled regex pattern to match parentheses.

    Methods:
        __init__(self, parent): Initializes the AsyncEditor.
        processTextEditor(self, textEditor, text: str, *args): Processes the text for parenthesis matching.
        findParentheses(self, text: str, *args) -> dict: Matches the parentheses of a text.
    """

    finished = pyqtSignal(object, object)

    def __init__(self, parent):
        """
        Initializes the AsyncEditor.

        Args:
            parent (QObject): The parent QObject.
        """
        super().__init__()
        self.working = False
        self.parent = parent
        self.paren_pattern = re.compile(r'[()]')

    #Function that processes the entire text
    def processTextEditor(self, textEditor, text: str, *args):
        """
        Processes the entire text for parenthesis matching.

        The text editor and its document are not used here: they belong to the
        interface thread. The editor is only sent back with the results.

        Args:
            textEditor: The text editor widget containing the document.
            text (str): The text to process.
            *args: Additional arguments (unused).

        Emits:
            finished (object, object): The text editor and the results when processing is complete.
                The results are None if they could not be computed: finished is always
                emitted, because the interface waits for it to send the next text.
        """
        self.working = True
        try:
            results = self.findParentheses(text)
        except Exception as exc:
            logging.error(f'The parentheses could not be computed: {exc}', exc_info=True)
            results = None
        #The results are applied to the document on the interface thread (paintParentheses)
        self.working = False
        self.finished.emit(textEditor, results)

    #Function that matches the parentheses of a text
    def findParentheses(self, text: str, *args) -> dict:
        """
        Matches the parentheses of a text.

        Args:
            text (str): The text to process.
            *args: Additional arguments (unused).

        Returns:
            dict: {line number: [ParenthesisInfo, ...]} for the lines with parentheses.
        """
        lines = text.splitlines(keepends=True)
        line_offsets = [0] + list(accumulate(len(l) for l in lines[:-1]))
        results = {}

        stack = []
        line_idx = 0
        next_offset = line_offsets[1] if len(line_offsets) > 1 else len(text)

        for match in self.paren_pattern.finditer(text):
            char = match.group()
            abs_pos = match.start()
            #Move to the right line
            while abs_pos >= next_offset and line_idx < len(lines) - 1:
                line_idx += 1
                next_offset = line_offsets[line_idx+1] if line_idx+1 < len(line_offsets) else len(text)

            col = abs_pos - line_offsets[line_idx]

            if line_idx not in results:
                results[line_idx] = []

            if char == '(':
                depth = len(stack)
                stack.append((line_idx, col, depth))
            else:
                if stack:
                    open_line, open_col, depth = stack.pop()
                    results.setdefault(open_line, []).append(
                        ParenthesisInfo(char='(', col=open_col, color=depth))
                    results[line_idx].append(
                        ParenthesisInfo(char=')', col=col, color=depth))
                else:
                    results[line_idx].append(
                        ParenthesisInfo(char=')', col=col, unmatched_close=True, color=999))

        #Open parenthesis without closing
        for open_line, open_col, depth in stack:
            results.setdefault(open_line, []).append(
                ParenthesisInfo(char='(', col=open_col, unmatched_open=True, color=999))
        return results