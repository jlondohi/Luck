"""
The font and the fetch limit of the results tables; the table itself is
``MyPackages.MyResultTable``. Its functions are bound to ``MainWindow`` as methods, so
they take the window as ``self``.
"""
#Importing native packages
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QInputDialog, QLineEdit
from MyPackages.utils.plain_text_edit_methods import warnInvalidNumber
#==================================================================
#Creating Functions related to results tabs
#==================================================================    
#Function to change the size of the results font
def changeFontSizeResult(self, delta, *args):
    """
    Changes the font size of the results table of the current tab by `delta` points.

    Args:
        delta (int | float): Points to add; negative to make the font smaller.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    self.current_result.changeFontSize(delta)

#Function to apply formatting according to source
def applyFontResult(self, *args):
    """
    Applies the font chosen in the font menu (the text of the action that sent the signal) to
    every results table, and records it in the session settings.
    """
    action = self.sender()
    #Verifying that the action is not null and getting its text
    if action is not None:
        font = self.cfg_session.index.get('prede_font')
        font['result-font'] = action.text()
        #Applying changes to each result widget
        for result in self.resultTables():
            result.setFont( QFont(font['result-font'], font['result-size']) )

#Function to change the fetch of the system
def changeFetch(self, *args):
    """
    Asks for the fetch limit (the maximum number of rows a query brings) and saves it in the
    session settings. A value that is not a whole number is reported to the user.
    """
    current_fetch = self.cfg_session.index.get('fetch-limit')
    #Getting text of msg
    _input_title = self.i18nNes('status-bar', 'fetch-title')
    _input_msg   = self.i18nNes('status-bar', 'fetch-msg')
    #Showing the message
    value, ok = QInputDialog.getText(self, _input_title, _input_msg, QLineEdit.EchoMode.Normal, str(current_fetch))
    if not ok:
        return
    try:    
        value = int(value)
    except ValueError:
        #Not a whole number: the user is told instead of nothing happening (LUCK-005)
        warnInvalidNumber(self, _input_title, self.i18nNes('status-bar', 'invalid-integer'), value)
        return
    #Making changes
    if ok and isinstance(value, int):
        #Changing system value
        self.cfg_session.index['fetch-limit'] = value
        self.cfg_session.save()
        self.fetch = value
        