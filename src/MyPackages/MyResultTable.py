# SPDX-License-Identifier: GPL-3.0-or-later
"""
The results table.

``MyResultTable`` shows a Polars DataFrame through ``PolarsModel`` and
``CustomDelegate``, with filters, copy formats and the summary of the selection. The
functions at module level hold the logic of the filters, the copy and the summary,
without widgets.
"""
from operator import index
import polars as pl
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR, localcontext
from functools import partial
from typing import NamedTuple
from PyQt6.QtWidgets import (QApplication, QTableView
    , QMenu, QHeaderView, QInputDialog, QAbstractItemView
    , QStyledItemDelegate, QMessageBox, QStyle, QStyleOptionViewItem)
from PyQt6.QtGui import (QAction, QFont, QColor, QBrush, QPen
    , QPalette)
from PyQt6.QtCore import (Qt, pyqtSignal, QAbstractTableModel
    , QModelIndex, QPoint, QItemSelectionModel)
from MyPackages.MyTooltip import MyTooltip
from MyPackages.core.numberText import compactDecimalText, dataTypeName, elideNumber, fullScaleLimit
from MyPackages.core.selectionTotals import selectionTotals
from MyPackages.utils.set_shortcuts import addKeyedActions
from PyQt6 import sip

#========================================
### Exact numeric filters
#========================================
#Numeric filters that compare the column with one value typed by the user
singleValueNumFilters = ('num_equal', 'num_not_equal', 'greater', 'greater_equal',
                         'lesser', 'lesser_equal')

#Bits of each integer type, used to know its range
integerBits = {pl.Int8: 8, pl.Int16: 16, pl.Int32: 32, pl.Int64: 64, pl.Int128: 128,
               pl.UInt8: 8, pl.UInt16: 16, pl.UInt32: 32, pl.UInt64: 64, pl.UInt128: 128}

def parseFilterNumber(text, *args) -> Decimal:
    """Convert the text typed in a numeric filter into an exact Decimal.

    Raises:
        ValueError: if the text is not a finite number (e.g. 'abc', '1,5', 'NaN').
    """
    try:
        number = Decimal(str(text).strip())
    except InvalidOperation:
        raise ValueError(f'Not a number: {text!r}') from None
    if not number.is_finite():
        raise ValueError(f'Not a finite number: {text!r}')
    return number

def frameToClipboardText(frame: pl.DataFrame, withHeader: bool = False, mask: list | None = None, *args) -> str:
    """Text of `frame` for the clipboard: one line per row, values separated by tabs
    and written with str() (a null is 'None'), with the column names first if
    `withHeader`. The rows are converted by polars at once: reading the cells one by
    one froze the interface with large results.
    `mask` (one list of booleans per row, see MyResultTable.selectedCellMask) leaves
    empty the cells that were not selected."""
    if mask is None:
        lines = ['\t'.join(map(str, row)) for row in frame.rows()]
    else:
        lines = ['\t'.join(str(value) if selected else '' for value, selected in zip(row, rowMask))
                 for row, rowMask in zip(frame.rows(), mask)]
    if withHeader:
        lines.insert(0, '\t'.join(frame.columns))
    return '\n'.join(lines)

#========================================
### Selection read by ranges
#========================================
class SelectionSummary(NamedTuple):
    """Rows, columns and cells of a selection, computed from its ranges.

    Attributes:
        rowSpans: merged (first, last) intervals of the rows with selected cells.
        columnSpans: merged (first, last) intervals of the columns with selected cells.
        cellCount: number of selected cells, each one counted once.
        fullRowCount: rows with every column selected (like Qt's selectedRows()).
        fullColumnCount: columns with every row selected (like Qt's selectedColumns()).
    """
    rowSpans: list
    columnSpans: list
    cellCount: int
    fullRowCount: int
    fullColumnCount: int

    def rows(self) -> list:
        """
        Every row with selected cells, in order.

        Returns:
            list: The row indexes of the merged row intervals.
        """
        return [row for first, last in self.rowSpans for row in range(first, last + 1)]

    def columns(self) -> list:
        """
        Every column with selected cells, in order.

        Returns:
            list: The column indexes of the merged column intervals.
        """
        return [column for first, last in self.columnSpans for column in range(first, last + 1)]

def sqlStringLiteral(value) -> str:
    """SQL text literal of `value`: between single quotes, with its single quotes
    doubled, so that O'Brien gives 'O''Brien'."""
    return "'" + str(value).replace("'", "''") + "'"

def mergeSpans(spans) -> list:
    """Join overlapping or adjacent (first, last) intervals, sorted."""
    merged = []
    for first, last in sorted(spans):
        if merged and first <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], last))
        else:
            merged.append((first, last))
    return merged

def sweepSpans(blocks):
    """Split an axis into bands crossed by the same blocks.

    `blocks` are (first, last, crossFirst, crossLast) tuples, the first two along the
    axis. Yields (first, last, crossSpans) for every band with selected cells, with
    the merged intervals of the other axis that the band crosses.
    """
    bounds = sorted({block[0] for block in blocks} | {block[1] + 1 for block in blocks})
    for first, nextFirst in zip(bounds, bounds[1:]):
        crossSpans = [(crossFirst, crossLast) for blockFirst, blockLast, crossFirst, crossLast
                      in blocks if blockFirst <= first <= blockLast]
        if crossSpans:
            yield first, nextFirst - 1, mergeSpans(crossSpans)

def summarizeSelection(blocks, rowCount: int, columnCount: int, *args) -> SelectionSummary:
    """Summary of the selected (top, bottom, left, right) blocks of a table with
    `rowCount` rows and `columnCount` columns. Asking Qt for the selected indexes,
    rows or columns creates one object per cell, which blocked the interface with
    large selections; the blocks are only a few."""
    rowSpans, cellCount, fullRowCount = [], 0, 0
    for first, last, columnSpans in sweepSpans(blocks):
        height = last - first + 1
        rowSpans.append((first, last))
        cellCount += height * sum(spanLast - spanFirst + 1 for spanFirst, spanLast in columnSpans)
        if columnSpans == [(0, columnCount - 1)]:
            fullRowCount += height
    columnSpans, fullColumnCount = [], 0
    for first, last, bandRowSpans in sweepSpans([(left, right, top, bottom)
                                                  for top, bottom, left, right in blocks]):
        columnSpans.append((first, last))
        if bandRowSpans == [(0, rowCount - 1)]:
            fullColumnCount += last - first + 1
    return SelectionSummary(mergeSpans(rowSpans), mergeSpans(columnSpans), cellCount,
                            fullRowCount, fullColumnCount)

def numericFilterMask(series: pl.Series, filter_type: str, number: Decimal, *args) -> pl.Series:
    """Boolean mask of `series` compared with `number`, without losing precision.

    Float columns are compared in their own type. Integer and Decimal columns
    hold multiples of 10**-scale (scale 0 for integers), so the value is turned
    into an exact threshold on that grid (rounded down or up as the operator
    requires) and values outside the type's range are resolved without a
    comparison. Null cells never match, as before.
    """
    dtype = series.dtype
    if dtype.is_float():
        value = float(number)
        comparisons = {
            'num_equal':     lambda: series == value,
            'num_not_equal': lambda: series != value,
            'greater':       lambda: series > value,
            'greater_equal': lambda: series >= value,
            'lesser':        lambda: series < value,
            'lesser_equal':  lambda: series <= value,
        }
        return comparisons[filter_type]()

    #Exact types: grid of the column and its range, in grid units
    if dtype == pl.Decimal:
        scale = dtype.scale or 0
        high = 10 ** (dtype.precision or 38) - 1
        low = -high
    else:
        scale = 0
        bits = integerBits[dtype]
        low, high = (-2 ** (bits - 1), 2 ** (bits - 1) - 1) if dtype.is_signed_integer() else (0, 2 ** bits - 1)
    #The default decimal context rounds to 28 digits: a wider one keeps the
    #arithmetic exact for 38-digit decimals and 128-bit integers. Values beyond
    #10**80 are outside every range, so they are bounded to keep ints small.
    with localcontext() as context:
        context.prec = 200
        limit = Decimal(10) ** 80
        units = max(min(number, limit), -limit).scaleb(scale)
        floorUnits = int(units.to_integral_value(rounding=ROUND_FLOOR))
        ceilUnits = int(units.to_integral_value(rounding=ROUND_CEILING))

    def toLiteral(gridUnits: int):
        """
        Value of a number of grid units in the column's type: the integer itself for integer
        columns, or a Decimal with the column's scale for decimal columns.

        Args:
            gridUnits (int): The number of units of the smallest step of the column.
        """
        if dtype != pl.Decimal:
            return gridUnits
        with localcontext() as context:
            context.prec = 200
            return Decimal(gridUnits).scaleb(-scale)

    noRows = series.is_not_null() & False
    allRows = series.is_not_null()
    if filter_type in ('num_equal', 'num_not_equal'):
        #A value that is not on the grid or outside the range equals no cell
        exists = floorUnits == ceilUnits and low <= floorUnits <= high
        if filter_type == 'num_equal':
            return series == toLiteral(floorUnits) if exists else noRows
        return series != toLiteral(floorUnits) if exists else allRows
    if filter_type == 'greater':        #x > v  <=>  x > floor(v)
        threshold = floorUnits
        if threshold >= high: return noRows
        if threshold < low:   return allRows
        return series > toLiteral(threshold)
    if filter_type == 'greater_equal':  #x >= v <=>  x >= ceil(v)
        threshold = ceilUnits
        if threshold > high:  return noRows
        if threshold <= low:  return allRows
        return series >= toLiteral(threshold)
    if filter_type == 'lesser':         #x < v  <=>  x < ceil(v)
        threshold = ceilUnits
        if threshold <= low:  return noRows
        if threshold > high:  return allRows
        return series < toLiteral(threshold)
    if filter_type == 'lesser_equal':   #x <= v <=>  x <= floor(v)
        threshold = floorUnits
        if threshold < low:   return noRows
        if threshold >= high: return allRows
        return series <= toLiteral(threshold)
    raise ValueError(f'Unknown numeric filter: {filter_type}')

#========================================
### Creating class to draw results table
#========================================
class CustomDelegate(QStyledItemDelegate):
    """
    Custom delegate for painting table cells in the results table, supporting color profiles and data types.

    It takes its texts, the color profiles and the base setter of the session from an
    ``AppContext``, without the main window.

    Attributes:
        context (AppContext): The services of the application (i18nNes, dict_profiles,
            cfg_session).
        rType (str): Type of result ('base', 'status', 'result').
        tl_1, tl_2, tl_3 (str): Traffic light colors.
        backgroundColor (str): Background color for even rows.
        alterBackgroundColor (str): Background color for odd rows.
        gridlineColor (str): Color for grid lines.
        alignLeft, alignRight, alignCenter (Qt.AlignmentFlag): Alignment options.
        intTypes, floatTypes, catTypes, booleanTypes, stringTypes, dateTypes (list): Supported polars data types.
        i18nNes (callable): Internationalization function.
        _status, _query, _shape, _time, _resources, _error (str): Localized header strings.
        _running, _executed, _failed (str): Localized status strings.
        schema (dict): DataFrame schema.
        columnNames (list): List of column names.
        lengths (dict): Dictionary indicating columns with constant length.
        textQColor, rowBrushes, gridPen, statusBrushes, typeQColors: The Qt objects of the
            profile's colors, built by updatePaint.
        textMargin (int or None): The margin Qt leaves on each side of the text of a cell,
            read from the style once and again after a change of profile.
        textNumbers (dict): The columns of numbers kept as exact text, shortened as numbers.

    Methods:
        __init__(self, context, parent=None): Initializes the delegate and loads language strings.
        updatePaint(self, profileName, *args): Updates color and style settings from the profile.
        typeColor(self, dataType): Text color of a data type.
        paint(self, painter, option, index, *args): Custom paint logic for table cells.
        shortNumberText(self, option, index, text=None, *args): The text of a number shortened to its cell.
        paintNumber(self, painter, option, index, text=None, *args): Paints a number shortened to its cell.
    """
    #Defining Slots
    #--------------
    #Boolean for status or other results
    rType   = 'base' #('base', 'status', 'result')
    #Trafficlight
    tl_1    = 'white'
    tl_2    = 'white'
    tl_3    = 'white'
    #Other attributes
    backgroundColor        = 'white'
    alterBackgroundColor  = 'white'
    gridlineColor          = 'black'
    #Margin of the text of a cell, read from the style when a number is painted
    textMargin             = None

    #Alignment
    alignLeft      = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
    alignRight     = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight
    alignCenter    = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignCenter

    #Data types
    intTypes       = [pl.Int8, pl.Int16, pl.Int32, pl.Int64 \
                        , pl.UInt8, pl.UInt16, pl.UInt32, pl.UInt64]
    floatTypes     = [pl.Float32, pl.Float64]
    catTypes       = [pl.Categorical]
    booleanTypes   = [pl.Boolean]
    stringTypes    = [pl.Utf8, pl.String, pl.Object]
    dateTypes      = [pl.Date, pl.Datetime, pl.Time, pl.Duration]

    def __init__(self, context, parent=None):
        """
        Initializes the delegate: the translated status texts of the status table and the empty
        schema, column names and constant-length columns of the data shown.

        Args:
            context (AppContext): The services of the application: translations, profiles
                and settings.
            parent (QObject, optional): The owner of the delegate (its table).
        """
        super().__init__(parent)
        self.context = context

        #Language
        self.i18nNes = context.i18nNes
        self.loadTexts()
        
        #Table Properties according to data
        self.schema         = {}
        self.columnNames   = []
        self.lengths        = {}
        self.textNumbers    = {}

    def loadTexts(self):
        """
        Reads the texts of the status table in the language of LUCK: its headers and states, and
        the colors of the states, which are found by their text. Called again when the language
        changes.
        """
        #Headers
        self._status = self.i18nNes('execution', 'header', 'status')
        self._query = self.i18nNes('execution', 'header', 'query')
        self._shape = self.i18nNes('execution', 'header', 'shape')
        self._time = self.i18nNes('execution', 'header', 'time')
        self._resources = self.i18nNes('execution', 'header', 'resources')
        self._error = self.i18nNes('execution', 'header', 'error')
        #States
        self._running = self.i18nNes('execution', 'status', 'running')
        self._executed = self.i18nNes('execution', 'status', 'executed')
        self._failed = self.i18nNes('execution', 'status', 'failed')
        if hasattr(self, 'tl_1'):
            self.buildStatusBrushes()

    def buildStatusBrushes(self):
        """The brush of each state of the status table, by its text: the traffic light of the profile."""
        self.statusBrushes = {self._executed: QBrush(QColor(self.tl_1)),
                              self._running: QBrush(QColor(self.tl_2)),
                              self._failed: QBrush(QColor(self.tl_3))}

    def updatePaint(self, profileName, *args):
        """
        Takes the colors of a profile: traffic light of the states, backgrounds, grid lines and
        the text color of each data type.

        Args:
            profileName (str): The name of the profile in the profiles of the context.
        """
        self.profile = self.context.dict_profiles[profileName]
        self.textMargin = None
        self.tl_1, self.tl_2, self.tl_3 = self.profile['result-trafficlight']
        self.backgroundColor = self.profile['result-background-color']
        self.alterBackgroundColor = self.profile['result-alternate-background-color']
        self.gridlineColor = self.profile['result-gridline-color']

        #Setting colors for different types of data
        self.text_color    = self.profile['result-color_text']
        self.numbers_color = self.profile['result-color_number']
        self.floats_color  = self.profile['result-color_float']
        self.boleans_color = self.profile['result-color_bolean']
        self.strings_color = self.profile['result-color_string']
        self.dates_color   = self.profile['result-color_date']
        self.cats_color    = self.profile['result-color_cat']

        #The Qt objects of these colors, built once per profile instead of once per cell
        self.textQColor = QColor(self.text_color)
        self.rowBrushes = (QBrush(QColor(self.backgroundColor)), QBrush(QColor(self.alterBackgroundColor)))
        self.gridPen = QPen(QColor(self.gridlineColor))
        self.buildStatusBrushes()
        typeColors = ((self.intTypes, self.numbers_color), (self.floatTypes, self.floats_color),
                      (self.booleanTypes, self.boleans_color), (self.stringTypes, self.strings_color),
                      (self.dateTypes, self.dates_color), (self.catTypes, self.cats_color))
        self.typeQColors = tuple((types, QColor(color)) for types, color in typeColors)
        self.floatQColor = QColor(self.floats_color)

    def typeColor(self, dataType):
        """
        Text color of a data type in a table of results.

        Args:
            dataType (pl.DataType): The type of the column.

        Returns:
            QColor: The color of the type, or the text color for other types.
        """
        #A decimal has decimals: the color of the floats
        if dataType.is_decimal():
            return self.floatQColor
        for types, color in self.typeQColors:
            if dataType in types:
                return color
        return self.textQColor

    def paint(self, painter, option, index, *args):
        """
        Paints a cell.

        The rows have alternate backgrounds. In a status table the status column is painted like a
        traffic light (executed, running, failed); in a table of results the text takes the color of
        its data type, unless the base colors are set in the session settings. Floats, and texts
        whose length changes from row to row, are aligned to the left; the rest are centered. Null
        values are written in bold. A number of a table of results that does not fit its cell is
        shortened without losing its scale (``paintNumber``).

        Args:
            painter (QPainter): The painter of the view.
            option (QStyleOptionViewItem): The style options of the cell.
            index (QModelIndex): The cell.
        """
        #Early output if there are no data types
        if not index.isValid() or not self.schema:
            return
        
        # -------
        # Default
        # -------
        align = self.alignCenter
        value = index.data(Qt.ItemDataRole.DisplayRole)
        color = self.textQColor
        
        #Cell information
        _col = index.column()
        if 0 <= _col < len(self.columnNames):
            _column_name = self.columnNames[_col]
        else:
            _column_name = ''
        _type = self.schema.get(_column_name, pl.Boolean)

        #Aligning floats and decimals
        if _type in self.floatTypes or _type.is_decimal():
            align = self.alignLeft
        #Aligning text according to type of data or its lengths
        elif _type in self.stringTypes and not self.lengths.get(_column_name, False):
            align = self.alignLeft
        
        # ------------------------------
        # Modifying cell characteristics
        # ------------------------------
        #1. Alternate background color
        bg_color = self.rowBrushes[index.row() % 2]

        #If it is status, paint the background according to state
        baseSetter = self.context.cfg_session.index.get('baseSetter')
        if self.rType == 'status':
            #Traffic light
            bg_color = self.statusBrushes.get(value, bg_color)
        elif self.rType == 'result' and not baseSetter:
            #Changing colors
            color = self.typeColor(_type)

        #Using the defined color
        option.palette.setColor(QPalette.ColorRole.Text, color)

        #2. Paint cell background
        painter.fillRect(option.rect, bg_color)
        #3. Paint cell edges
        painter.setPen(self.gridPen)
        painter.drawRect(option.rect)
        #4. Call base paint
        option.displayAlignment = align
        option.backgroundBrush  = bg_color
        #5. Paint Nones
        if value == str(None):
            font = option.font
            font.setBold(True)
            option.font = font
        #6. Numbers that do not fit keep their sign, decimal point and exponent
        elif (self.rType != 'status' and (_type.is_numeric() or _column_name in self.textNumbers)
              and self.paintNumber(painter, option, index, value)):
            return
        super().paint(painter, option, index)

    def shortNumberText(self, option, index, text=None, *args) -> str | None:
        """
        The text of the number of a cell, shortened by ``elideNumber`` to the room of the cell.

        Args:
            option (QStyleOptionViewItem): The style options of the cell (its rectangle, font
                metrics and widget).
            index (QModelIndex): The cell.
            text (str, optional): Its text, when the caller has read it already.

        Returns:
            str | None: The shortened text, or None when the text fits or is not a number
            (a null).
        """
        if text is None:
            text = index.data(Qt.ItemDataRole.DisplayRole)
            if text is None:
                return None
        #The room for the text: the cell less the margins Qt leaves on both sides. Reading the
        ##style costs as much as measuring the text, so the margin is kept
        if self.textMargin is None:
            widget = option.widget
            style = widget.style() if widget is not None else QApplication.style()
            self.textMargin = style.pixelMetric(QStyle.PixelMetric.PM_FocusFrameHMargin, None, widget) + 1
        width = option.rect.width() - 2 * self.textMargin
        metrics = option.fontMetrics
        #Most numbers fit: one measurement, before the number is read
        if metrics.horizontalAdvance(text) <= width:
            return None
        shortened = elideNumber(text, lambda candidate: metrics.horizontalAdvance(candidate) <= width)
        return None if shortened == text else shortened

    def paintNumber(self, painter, option, index, text=None, *args) -> bool:
        """
        Paints a number that does not fit its cell shortened by ``elideNumber``
        (``532…632.923…``) instead of cut at its right end by Qt (``532…``), which can hide its
        size or its decimals: ``0.0234`` was painted as ``0…``. The tooltip and the copies keep
        the whole value.

        Args:
            painter (QPainter): The painter of the view.
            option (QStyleOptionViewItem): The style options of the cell, with its colors set.
            index (QModelIndex): The cell.
            text (str, optional): Its text, when the caller has read it already.

        Returns:
            bool: True when the number was painted; False when it fits, or is not a number
            (a null), and the cell is left to the usual painting.
        """
        shortened = self.shortNumberText(option, index, text)
        if shortened is None:
            return False
        widget = option.widget
        style = widget.style() if widget is not None else QApplication.style()
        #The same painting as QStyledItemDelegate.paint, with the shortened text
        cellOption = QStyleOptionViewItem(option)
        self.initStyleOption(cellOption, index)
        cellOption.text = shortened
        cellOption.textElideMode = Qt.TextElideMode.ElideNone
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, cellOption, painter, widget)
        return True

#Rows measured, besides the visible ones, to fit the columns of a result to their contents
resizeContentsRows = 250
#The actions of the status table menu, by their name in the menu and in the shortcut file
statusActionKeys = ('go-to-query', 'stop', 'abandon', 'rerun-previous', 'rerun-current',
                    'run-current-following')

#The two roles PolarsModel.data() answers, read once: looking them up on Qt costs more
##than the rest of a call for a cell
displayRole = Qt.ItemDataRole.DisplayRole
toolTipRole = Qt.ItemDataRole.ToolTipRole


def compactDecimalColumns(df) -> set:
    """
    The columns of a DataFrame whose decimals are shown without their last zeros: the decimal
    columns whose scale is larger than ``fullScaleLimit``.

    Args:
        df (pl.DataFrame): The data.

    Returns:
        set[int]: The positions of the columns.
    """
    return {position for position, dataType in enumerate(df.dtypes)
            if dataType.is_decimal() and (dataType.scale or 0) > fullScaleLimit}

#This is a class that is used to create a table model from a Polars Dataframe
class PolarsModel(QAbstractTableModel):
    """
    Table model for displaying a Polars DataFrame in a QTableView.

    It takes its texts and the truncation of long cells from an ``AppContext``, without the
    main window.

    Attributes:
        ResultDF (pl.DataFrame): The DataFrame being displayed.
        context (AppContext): The services of the application (i18nNes, cfg_app).
        i18nNes (callable): Internationalization function.
        _trunc (str): Truncation message.
        truncValue (int or None): Maximum cell length before truncation.
        textNumbers (dict): The columns of numbers kept as exact text, with their reasons: their
            header shows a warning icon and explains it in its tooltip.

    Methods:
        __init__(self, df, context, parent=None): Initializes the model.
        rowCount(self, parent=QModelIndex(), *args): Returns the number of rows (0 for a valid parent).
        columnCount(self, parent=QModelIndex(), *args): Returns the number of columns (0 for a valid parent).
        data(self, index, role=Qt.ItemDataRole.DisplayRole, *args): Returns the data for a cell.
        headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole, *args): Returns the header data.
        setDataFrame(self, df, *args): Sets the DataFrame for the model.
    """
    def __init__(self, df, context, parent=None):
        """
        Initializes the model with a DataFrame and reads the truncation settings.

        Args:
            df (pl.DataFrame): The DataFrame to show.
            context (AppContext): The services of the application: translations and the
                application settings (``truncate-after``).
            parent (QObject, optional): The owner of the model (its table).
        """
        super().__init__(parent)
        self.ResultDF = df
        self.context = context
        self.i18nNes = context.i18nNes

        #Truncation
        self.loadTexts()
        truncate_after = self.context.cfg_app.index.get('truncate-after')
        self.truncValue = int(truncate_after) if truncate_after is not None else None
        #Columns of numbers kept as text, set by the table with each result
        self.textNumbers = {}
        self.warningIcon = None
        self.compactColumns = compactDecimalColumns(df)
        
    def loadTexts(self):
        """Reads the mark of a truncated cell in the language of LUCK; again when it changes."""
        self._trunc = self.i18nNes('tab-result', 'cell', 'truncated')

    #Method to count rows
    def rowCount(self, parent=QModelIndex(), *args):
        """
        Number of rows of the DataFrame.

        Args:
            parent (QModelIndex, optional): The parent index. A valid one gives 0: the cells have no
                children.

        Returns:
            int: The number of rows.
        """
        #Table model: the cells have no children, as Qt requires
        if parent.isValid():
            return 0
        return self.ResultDF.height

    #Method to count the columns
    def columnCount(self, parent=QModelIndex(), *args):
        """
        Number of columns of the DataFrame.

        Args:
            parent (QModelIndex, optional): The parent index. A valid one gives 0: the cells have no
                children.

        Returns:
            int: The number of columns.
        """
        #Table model: the cells have no children, as Qt requires
        if parent.isValid():
            return 0
        return self.ResultDF.width

    #Method to define the value of each cell
    def data(self, index, role=Qt.ItemDataRole.DisplayRole, *args):
        """
        Text of a cell.

        For the display role the text is truncated after the length set by the user, followed by
        the translated truncation mark, except in numeric columns: a number is only shortened to
        the width of its cell by the delegate, keeping its scale. A decimal of a column with a
        scale larger than ``fullScaleLimit`` is shown without the zeros after its last decimal.
        For the tooltip role the text is complete and exact.

        Args:
            index (QModelIndex): The cell.
            role (Qt.ItemDataRole, optional): The role requested.

        Returns:
            str or None: The text, or None for an invalid index or another role.
        """
        #Qt asks for many roles per cell: only these two use the value
        if (role != displayRole and role != toolTipRole) or not index.isValid():
            return None
        #Value to paint: a decimal of a large scale without its last zeros; the tooltip, exact
        cell = self.ResultDF[index.row(), index.column()]
        if role == displayRole and cell is not None and index.column() in self.compactColumns:
            return compactDecimalText(cell)
        value = str(cell)
        #Truncating value in cell if the user has defined it
        if (role == displayRole and self.truncValue and len(value) > self.truncValue
                and not self.ResultDF.dtypes[index.column()].is_numeric()):
            return f'{value[:self.truncValue]} {self._trunc}'
        return value

    #Method to define the header of the table
    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole, *args):
        """
        Text of a header: the column name, or the row number starting at 0. The tooltip of a
        column gives its type (such as ``Decimal(38, 15)``); the header of a column of numbers
        kept as exact text also has a warning icon, and its tooltip says why.

        Args:
            section (int): The column or row.
            orientation (Qt.Orientation): Horizontal for columns, vertical for rows.
            role (Qt.ItemDataRole, optional): The display role gives the text; the decoration
                and tooltip roles, the warning of a column kept as text.

        Returns:
            str, QIcon or None: The text, icon or tooltip of the header.
        """
        if (orientation == Qt.Orientation.Horizontal and 0 <= section < self.ResultDF.width
                and role in (Qt.ItemDataRole.DecorationRole, Qt.ItemDataRole.ToolTipRole)):
            reason = self.textNumbers.get(str(self.ResultDF.columns[section]))
            if role == Qt.ItemDataRole.ToolTipRole:
                #The type of the column, and why a column of numbers is kept as text
                typeName = dataTypeName(self.ResultDF.dtypes[section])
                if reason is None:
                    return typeName
                return f"{typeName}\n{self.i18nNes('tab-result', 'text-number', reason)}"
            if reason is None:
                return None
            if self.warningIcon is None:
                self.warningIcon = QApplication.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxWarning)
            return self.warningIcon
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            return str(self.ResultDF.columns[section])
        else:
            return str(section)

    #Method to set the DataFrame
    def setDataFrame(self, df, *args):
        """
        Replaces the data with a copy of a DataFrame and resets the model.

        Args:
            df (pl.DataFrame): The new data.
        """
        self.beginResetModel()
        self.ResultDF = df.clone()
        self.compactColumns = compactDecimalColumns(self.ResultDF)
        self.endResetModel()

#========================================
### Creating class for results table
#========================================
class MyResultTable(QTableView):
    """
    Custom QTableView for displaying query results with advanced features like filtering, copying, and custom menus.

    It takes its texts, settings, profiles and style sheets from an ``AppContext``, and changes
    nothing of a window: the window that creates it (``createResultTable``) connects its
    signals and gives it the widget over which the window of a cell is shown
    (``tooltipHost``).

    Signals:
        columnSorted (int, Qt.SortOrder): Emitted when a column is sorted.
        columnSizeChanged (tuple): Emitted when a column size changes.
        sizeChanged (QFont): Emitted when the font size changes.
        selectionCounted (int, int, int, object): Emitted with the rows, the columns, the selected cells and their totals (``SelectionTotals`` or None) when the selection changes.
        statusMenuRequested (MyResultTable, int, QPoint): Emitted with the table, the row and the global position of a right click on a status table.
        statusActionRequested (MyResultTable, int, str): Emitted with the table, the row of the current cell and the name of an action of the status table menu, by its key.
        profileRequested (MyResultTable): Emitted with the table by the Profile action of the cell menu.
        compareRequested (MyResultTable): Emitted with the table by the Compare action of the cell menu.

    Attributes:
        rType (str): Type of result ('base', 'status', 'result').
        app (QApplication): Application instance.
        context (AppContext): The services of the application (i18nNes, cfg_app, cfg_session, dict_profiles, dict_styledSheets).
        tooltipHost (QWidget or None): The widget over which the window of a cell is shown.
        i18nNes (callable): Internationalization function.
        df_bkp (pl.DataFrame or None): Backup DataFrame for restoring.
        textNumbers (dict): The columns of numbers of the result kept as exact text, with their
            reasons; kept while the result is sorted or filtered.
        _status, _error (str): Localized header strings.
        _running, _executed, _failed (str): Localized status strings.
        menuTexts (dict): Texts for context menu actions.
        filtersTexts (dict): Texts for filter actions.
        numFilterActions (list): List of number filter actions.
        textFilterActions (list): List of text filter actions.
        maxColumnWidth (int): Maximum column width.
        minColumnWidth (int): Minimum column width.
        delegate (CustomDelegate): Custom delegate for painting cells.
        profile (dict): Profile configuration.
        model (PolarsModel): Table model for the results.
        updateTableSizes (bool): Whether to update column sizes.
        headerMenu (QMenu): Context menu for column headers.
        copyColumnAction, sortAscAction, sortDescAction, restoreAction (QAction): Header menu actions.
        numFilterMenu, textFilterMenu (QMenu): Submenus for filters.
        cellContextMenu (QMenu): Context menu for cells, shown by the cellMenu method.
        copyAction (QAction): Action for copying with Ctrl+C.

    Methods:
        __init__(self, context, parent=None): Initializes the results table and its menus.
        selectionSummary(self, *args) -> SelectionSummary: Rows, columns and cells of the selection, read by ranges.
        onSelectionChanged(self, selected, deselected, *args): Updates status bar on selection change.
        showCellInfo(self, row, column, *args): Shows a tooltip with cell information.
        applyColumnSizes(self, *args): Applies saved column sizes.
        updateColumnSizes(self, logicalIndex, oldSize, newSize, *args): Updates column sizes in config.
        columnsWithConstantLength(self, df: pl.DataFrame, *args) -> dict[str, bool]: Finds columns with constant length.
        resizeEvent(self, event, *args): Handles resize events.
        loadData(self, df, rType:str=None, drop_bkp=False, textNumbers=None, *args): Loads data into the table.
        mouseDoubleClickEvent(self, event, *args): Shows cell info on double click.
        wheelEvent(self, event, *args): Handles font size changes with mouse wheel.
        changeFontSize(self, delta, *args): Changes the font size.
        copySelected(self, *args): Returns selected data as a DataFrame.
        copyAsFilter(self, *args): Copies selected data as a filter string.
        controlC(self, *args): Handles Ctrl+C for copying.
        copySelectedValue(self, *args): Copies selected cell values.
        copyWholeTable(self, *args): Copies the entire table.
        restoreTable(self, *args): Restores the table from backup.
        sortsAndFilters(self, *args) -> bool: Whether the table can be sorted and filtered (not a status table).
        sortByColumn(self, logical_index, order, *args): Sorts the table by a column.
        copySelectedValueH(self, *args): Copies selected values with headers.
        copyWholeColumn(self, col_index, *args): Copies an entire column.
        showNumFilterInput(self, logical_index, filter_type, *args): Shows input dialog for number filters.
        showTxtFilterInput(self, logical_index, filter_type, *args): Shows input dialog for text filters.
        filterNumColumn(self, column_name, filter_type, value, *args): Applies a number filter.
        filterTextColumn(self, column_name, filter_type, value, *args): Applies a text filter.
        copySelectedRow(self, *args): Copies the selected row.
        copySelectedRowWithHeader(self, *args): Copies the selected row with headers.
        cellMenu(self, pos, *args): Shows the cell context menu.
        headerMenuH(self, pos, *args): Shows the column header context menu.
        headerMenuV(self, pos, *args): Shows the row header context menu.
    """
    #Signs
    columnSorted = pyqtSignal(int, Qt.SortOrder)
    columnSizeChanged = pyqtSignal(tuple)
    sizeChanged  = pyqtSignal(QFont)
    selectionCounted    = pyqtSignal(int, int, int, object)
    statusMenuRequested = pyqtSignal(object, int, QPoint)
    statusActionRequested = pyqtSignal(object, int, str)
    profileRequested    = pyqtSignal(object)
    compareRequested    = pyqtSignal(object)
    
    def __init__(self, context, parent=None):
        """
        Initializes the table: translated texts of the menus and filters, column width limits from
        the application settings (70 px when not valid), the delegate with the session's internal
        profile, the model, the header menus, the cell menu and the Ctrl+C action.

        Args:
            context (AppContext): The services of the application: translations, settings,
                profiles and style sheets.
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(parent)
        #Slots
        self.rType = 'base'

        self.app = QApplication.instance()
        self.context = context
        self.i18nNes = context.i18nNes
        #The widget over which the window of a cell is shown (given by the window)
        self.tooltipHost = None
        self.df_bkp = None
        #Last window opened with the content of a cell
        self.tooltip = None

        self.loadTexts()

        #Defining internal profile
        profileName = self.context.cfg_session.index.get('internal_profile')
        _max = self.context.cfg_app.index.get('max-width-result-column')
        _max = str(_max).replace('px','')
        _max = int(_max) if _max.isdigit() else 70
        self.maxColumnWidth = _max

        _min = self.context.cfg_app.index.get('min-width-result-column')
        _min = str(_min).replace('px','')
        _min = int(_min) if _min.isdigit() else 70
        self.minColumnWidth = _min

        #Defining style delegator
        #The table owns its delegate and its model, so that closing it frees them and the data
        self.delegate = CustomDelegate(self.context, self)
        self.profile = self.context.dict_profiles[profileName]
        _, _, self.tl_3, = self.profile['result-trafficlight']
        self.delegate.updatePaint(profileName)
        self.setItemDelegate(self.delegate)
        
        #Setting the model
        self.model = PolarsModel(pl.DataFrame(), self.context, self)
        self.setModel(self.model)
        self.textNumbers = {}
        #Enabling mouse tracking
        self.setMouseTracking(True)
        #Column properties
        self.horizontalHeader().setDefaultSectionSize(150)
        #Fitting the columns measures the visible rows and up to this many more (Qt: 1000), which
        ##took most of the load time of a wide result
        self.horizontalHeader().setResizeContentsPrecision(resizeContentsRows)
        self.horizontalHeader().setSectionsClickable(True)
        self.horizontalHeader().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.horizontalHeader().customContextMenuRequested.connect(self.headerMenuH)
        self.horizontalHeader().sectionResized.connect(self.updateColumnSizes)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        #Row Properties
        self.verticalHeader().setSectionsClickable(True)
        self.verticalHeader().setDefaultSectionSize(30)
        self.verticalHeader().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.verticalHeader().customContextMenuRequested.connect(self.headerMenuV)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.verticalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        
        #Disabling table editability
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        #Configuring contextual menu
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.cellMenu)
        
        #Conectando Ctrl+C a copyAction
        self.copyAction = QAction(self)
        self.copyAction.setShortcut('Ctrl+C')
        self.copyAction.triggered.connect(self.controlC)
        self.addAction(self.copyAction)

        #Connect selection signal
        self.selectionModel().selectionChanged.connect(self.onSelectionChanged)

        #Attribute to determine whether or not to update sizes headers
        self.updateTableSizes = False

        #Creating transverse Menus and actions to the entire results table
        #-------------------------------------------------------
        #Principal menus
        self.headerMenu = QMenu(self)

        #Creating actions for the header menu. They act on the current column: the menu
        ##makes the clicked column the current one, and a key acts on the column of the
        ##current cell
        self.headerColumn = -1
        self.copyColumnAction = QAction(self.menuTexts['copy_column'], self)
        self.sortAscAction = QAction(self.menuTexts['sort_asc'], self)
        self.sortDescAction = QAction(self.menuTexts['sort_des'], self)
        self.restoreAction = QAction(self.menuTexts['restore'], self)
        self.copyColumnAction.triggered.connect(lambda *args: self.copyWholeColumn(self.actionColumn()))
        self.sortAscAction.triggered.connect(lambda *args: self.sortCurrentColumn(Qt.SortOrder.AscendingOrder))
        self.sortDescAction.triggered.connect(lambda *args: self.sortCurrentColumn(Qt.SortOrder.DescendingOrder))
        self.restoreAction.triggered.connect(self.restoreTable)
        self.numFilterMenu = QMenu(self.menuTexts['numbers_filter'], self)
        self.textFilterMenu = QMenu(self.menuTexts['texts_filter'], self)
       
        #Creatting the cell menu
        #--------------------------------------
        #Names of the menu options
        _copy_value = self.i18nNes('tab-result', 'cell-menu', 'copy-value')
        _copy_value_header = self.i18nNes('tab-result', 'cell-menu', 'copy-value-header')
        _copy_vale_filter = self.i18nNes('tab-result', 'cell-menu', 'copy-vale-filter')
        _copy_table = self.i18nNes('tab-result', 'cell-menu', 'copy-table')
        
        #Creating the context menu. Named apart from the cellMenu method: assigning the
        ##menu to self.cellMenu replaced that method on the instance
        self.cellContextMenu = QMenu(self)
        #The actions of the cell menu are for tables of results (resultAction): a status
        ##table has its own menu, and a key of these does nothing in it
        #Action to copy cell value
        self.copyValueAction = QAction(_copy_value, self)
        self.copyValueAction.triggered.connect(self.resultAction(self.copySelectedValue))
        self.cellContextMenu.addAction(self.copyValueAction)
        #Action to copy cell value
        self.copyValueActionH = QAction(_copy_value_header, self)
        self.copyValueActionH.triggered.connect(self.resultAction(self.copySelectedValueH))
        self.cellContextMenu.addAction(self.copyValueActionH)
        #Action to copy as filter
        self.copyAsFilterAction = QAction(_copy_vale_filter, self)
        self.copyAsFilterAction.triggered.connect(self.resultAction(self.copyAsFilter))
        self.cellContextMenu.addAction(self.copyAsFilterAction)
        self.cellContextMenu.addSeparator()
        #Action to copy the entire table
        self.copyTableAction = QAction(_copy_table, self)
        self.copyTableAction.triggered.connect(self.resultAction(self.copyWholeTable))
        self.cellContextMenu.addAction(self.copyTableAction)
        self.cellContextMenu.addSeparator()
        #Action to profile the results: nulls, distinct values, ranges, frequent values
        self.profileAction = QAction(self.i18nNes('tab-result', 'cell-menu', 'profile'), self)
        self.profileAction.triggered.connect(self.resultAction(lambda: self.profileRequested.emit(self)))
        self.cellContextMenu.addAction(self.profileAction)
        #Action to compare the results with another result: added, removed and changed rows
        self.compareAction = QAction(self.i18nNes('tab-result', 'cell-menu', 'compare'), self)
        self.compareAction.triggered.connect(self.resultAction(lambda: self.compareRequested.emit(self)))
        self.cellContextMenu.addAction(self.compareAction)

        #Creating the row menu: copy the row of the current cell, with or without headers
        self.rowMenu = QMenu(self)
        self.copyRowAction = QAction(self.i18nNes('tab-result', 'headerMenuV', 'copy-row'), self)
        self.copyRowAction.triggered.connect(self.copySelectedRow)
        self.rowMenu.addAction(self.copyRowAction)
        self.copyRowWHAction = QAction(self.i18nNes('tab-result', 'headerMenuV', 'copy-row-header'), self)
        self.copyRowWHAction.triggered.connect(self.copySelectedRowWithHeader)
        self.rowMenu.addAction(self.copyRowWHAction)
        self.rowMenu.addSeparator()

        #The actions of the status table menu, for a key: they act on the row of the current
        ##cell, through the menu the window builds for that row (statusActionRequested)
        statusActions = {}
        for key in statusActionKeys:
            action = QAction(self)
            action.triggered.connect(partial(self.requestStatusAction, key))
            statusActions[key] = action

        #Keys of the shortcut file for the actions of the menus (empty by default)
        addKeyedActions(self, 'result-table', {
            'copy-value': self.copyValueAction, 'copy-value-header': self.copyValueActionH,
            'copy-as-filter': self.copyAsFilterAction, 'copy-table': self.copyTableAction,
            'profile': self.profileAction, 'compare': self.compareAction,
            'copy-row': self.copyRowAction, 'copy-row-header': self.copyRowWHAction,
            'copy-column': self.copyColumnAction, 'sort-asc': self.sortAscAction,
            'sort-desc': self.sortDescAction, 'restore': self.restoreAction})
        addKeyedActions(self, 'status-table', statusActions)

    def loadTexts(self):
        """
        Reads the texts kept by the table in the language of LUCK: the headers and states of the
        status table, the names of the menus of the headers and of the filters. Called again
        when the language changes.
        """
        #Headers
        self._status = self.i18nNes('execution', 'header', 'status')
        self._error = self.i18nNes('execution', 'header', 'error')
        #States
        self._running = self.i18nNes('execution', 'status', 'running')
        self._executed = self.i18nNes('execution', 'status', 'executed')
        self._failed = self.i18nNes('execution', 'status', 'failed')
        
        #Menus
        self.menuTexts = {
            'copy_column': self.i18nNes('tab-result', 'headerMenuH', 'copy-column'),
            'sort_asc': self.i18nNes('tab-result', 'headerMenuH', 'sort-asc'),
            'sort_des': self.i18nNes('tab-result', 'headerMenuH', 'sort-des'),
            'restore': self.i18nNes('tab-result', 'headerMenuH', 'restore'),
            'numbers_filter': self.i18nNes('tab-result', 'headerMenuH', 'numbers-filter'),
            'texts_filter': self.i18nNes('tab-result', 'headerMenuH', 'texts-filter'),
        }

        #Setting msgs of filters
        self.filtersTexts = {
            #Numerical filters
            'num_equal': self.i18nNes('tab-result', 'filter-value-num', 'num-equal'),
            'num_not_equal': self.i18nNes('tab-result', 'filter-value-num', 'num-not-equal'),
            'greater': self.i18nNes('tab-result', 'filter-value-num', 'greater'),
            'greater_equal': self.i18nNes('tab-result', 'filter-value-num', 'greater-equal'),
            'lesser': self.i18nNes('tab-result', 'filter-value-num', 'lesser'),
            'lesser_equal': self.i18nNes('tab-result', 'filter-value-num', 'lesser-equal'),
            #Without these texts the actions were taken as separators and hidden
            'between': self.i18nNes('tab-result', 'filter-value-num', 'between'),
            'top_10': self.i18nNes('tab-result', 'filter-value-num', 'top-10'),
            'above_avg': self.i18nNes('tab-result', 'filter-value-num', 'above-avg'),
            'below_avg': self.i18nNes('tab-result', 'filter-value-num', 'below-avg'),
            #Text filters
            'txt_equal': self.i18nNes('tab-result', 'filter-value-text', 'txt-equal'),
            'txt_not_equal': self.i18nNes('tab-result', 'filter-value-text', 'txt-not-equal'),
            'start_with': self.i18nNes('tab-result', 'filter-value-text', 'start-with'),
            'end_with': self.i18nNes('tab-result', 'filter-value-text', 'end-with'),
            'contains': self.i18nNes('tab-result', 'filter-value-text', 'contains'),
            'not_contains': self.i18nNes('tab-result', 'filter-value-text', 'not-contains')
        }

        #Defining number filter actions
        self.numFilterActions = [
            (self.filtersTexts.get('num_equal'), 'num_equal'),
            (self.filtersTexts.get('num_not_equal'), 'num_not_equal'),
            (None, None),  #Separator
            (self.filtersTexts.get('greater'), 'greater'),
            (self.filtersTexts.get('greater_equal'), 'greater_equal'),
            (self.filtersTexts.get('lesser'), 'lesser'),
            (self.filtersTexts.get('lesser_equal'), 'lesser_equal'),
            (self.filtersTexts.get('between'), 'between'),
            (None, None),  #Separator
            (self.filtersTexts.get('top_10'), 'top_10'),
            (self.filtersTexts.get('above_avg'), 'above_avg'),
            (self.filtersTexts.get('below_avg'), 'below_avg'),
        ]

        #Defining text filter actions
        self.textFilterActions = [
            (self.filtersTexts.get('txt_equal'), 'txt_equal'),
            (self.filtersTexts.get('txt_not_equal'), 'txt_not_equal'),
            (None, None),  #Separator
            (self.filtersTexts.get('start_with'), 'start_with'),
            (self.filtersTexts.get('end_with'), 'end_with'),
            (None, None),  #Separator
            (self.filtersTexts.get('contains'), 'contains'),
            (self.filtersTexts.get('not_contains'), 'not_contains'),
        ]

    #Function to keep an action of the cell menu for tables of results
    def resultAction(self, slot):
        """
        Returns a slot for `slot` that does nothing in a status table, which has its own menu.

        Args:
            slot (callable): Called without arguments.
        """
        def run(*args):
            """Calls the slot unless the table is a status table."""
            if self.rType != 'status':
                slot()
        return run

    #Function to read the column the header actions act on
    def actionColumn(self, *args) -> int:
        """
        The column of the current cell; in a table without rows, the last column whose header
        menu was opened (-1 when none).
        """
        current = self.selectionModel().currentIndex()
        return current.column() if current.isValid() else self.headerColumn

    #Function to sort by the current column
    def sortCurrentColumn(self, order, *args):
        """
        Sorts the table by the current column (``actionColumn``), when there is one.

        Args:
            order (Qt.SortOrder): Ascending or descending.
        """
        column = self.actionColumn()
        if self.model.ResultDF is not None and 0 <= column < self.model.ResultDF.width:
            self.sortByColumn(column, order)

    #Function to ask for an action of the status table menu
    def requestStatusAction(self, key, *args):
        """
        Asks the window for the action `key` of the status table menu on the row of the
        current cell (``statusActionRequested``); nothing in a table of results.

        Args:
            key (str): The name of the action, as in the status table menu.
        """
        if self.rType == 'status':
            self.statusActionRequested.emit(self, self.selectionModel().currentIndex().row(), key)

    #Function to read the ranges of the current selection
    def selectionBlocks(self, *args) -> list:
        """(top, bottom, left, right) of each range of the selection."""
        return [(block.top(), block.bottom(), block.left(), block.right())
                for block in self.selectionModel().selection()]

    #Function to summarize the current selection from its ranges
    def selectionSummary(self, *args) -> SelectionSummary:
        """
        Rows, columns and cells of the current selection, read by ranges.

        Returns:
            SelectionSummary: The summary of the selection.
        """
        return summarizeSelection(self.selectionBlocks(), self.model.rowCount(), self.model.columnCount())

    #Function to know which cells of the copied rectangle were selected
    def selectedCellMask(self, *args) -> list | None:
        """
        copySelected returns every selected row crossed with every selected column.
        For a selection that is not a rectangle (an L shape, separate cells), return one
        list of booleans per copied row telling which of its cells were selected.
        Return None when every cell of that rectangle is selected, the usual
        case, so nothing is computed for it.
        """
        summary = self.selectionSummary()
        rows, columns = summary.rows(), summary.columns()
        if not summary.cellCount or summary.cellCount == len(rows) * len(columns):
            return None
        blocks = self.selectionBlocks()
        rowSpans = {column: [(top, bottom) for top, bottom, left, right in blocks if left <= column <= right]
                    for column in columns}
        return [[any(top <= row <= bottom for top, bottom in rowSpans[column]) for column in columns]
                for row in rows]

    #Function to show in status bar information of the selection
    def onSelectionChanged(self, selected, deselected, *args):
        """
        Emits the rows and columns of the table, the number of selected cells and, with
        several, the sum and average of their numbers (selectionCounted), which the window shows in its status bar (showRowsCols).

        Args:
            selected (QItemSelection): The newly selected ranges.
            deselected (QItemSelection): The newly deselected ranges.
        """
        #Current total of selected, read by ranges
        count = self.selectionSummary().cellCount
        rows, cols = self.model.ResultDF.shape
        totals = None
        if count > 1 and self.rType != 'status':
            totals = selectionTotals(self.model.ResultDF, sweepSpans(self.selectionBlocks()))
        self.selectionCounted.emit(rows, cols, count, totals)
    
    #Function to show a window with the cell information
    def showCellInfo(self, row, column, *args):
        """
        Shows the full text of a cell in a window below it, with the focus on its text.

        The previous window is closed unless the user pinned it. Nothing is shown while
        the table is hidden.

        Args:
            row (int): The row of the cell.
            column (int): The column of the cell.
        """
        if not self.isVisible():
            return
        #Getting cell text
        index = self.model.index(row, column)
        cell_text = str(self.model.ResultDF[index.row(), index.column()])
        #Position of the cell in the table
        cell_rect = self.visualRect(index)
        #The previous window is closed (and destroyed) unless the user pinned it, so
        ##windows do not pile up, for example after many failed queries
        previous = self.tooltip
        if previous is not None and not sip.isdeleted(previous) and not previous.stateClose:
            previous.close()
        #Showing tooltip with information
        self.tooltip = MyTooltip(self)
        self.tooltip.setStyleSheet( self.context.dict_styledSheets['MyTooltip'] )
        #Shown over the widget that the window gives; without one it is a window of its own
        if self.tooltipHost is not None:
            self.tooltip.setParent(self.tooltipHost)
        self.tooltip.setText(cell_text)
        self.tooltip.myShow(cell_rect)
        self.tooltip.textContent.setFocus()
    
    #Function to apply custom size to columns
    def applyColumnSizes(self, *args):
        """
        Gives the columns of a status table the widths saved for its visible columns in the
        session settings (``status_frame``).
        """
        frame = self.context.cfg_session.index.get('status_frame')
        #Taking the size only of the active columns
        sizes = [val[1] for val in frame.values() if val[0] is True]
        header = self.horizontalHeader()
        for i in range(header.count()):
            header.resizeSection(i, sizes[i])
    
    #Modifying the parameters assigned by the user
    def updateColumnSizes(self, logicalIndex, oldSize, newSize, *args):
        """
        Keeps the width of a column after the user resizes it.

        In a status table the widths of the visible columns are saved in the session settings; in a
        table of results ``columnSizeChanged`` is emitted with the column and its new width. Nothing
        is done while the data is loading.

        Args:
            logicalIndex (int): The resized column.
            oldSize (int): Its previous width.
            newSize (int): Its new width.
        """
        if self.updateTableSizes and self.rType == 'status':
            #Editing the size only of the active columns
            frame = self.context.cfg_session.index.get('status_frame')
            #Taking the current columns sizes
            header = self.horizontalHeader()
            current_sizes = []
            for i in range(header.count()):
                current_sizes.append(header.sectionSize(i))
            #Keeping the sizes where appropriate
            count = 0
            for key, val in frame.items():
                if val[0] is True:
                    frame[key][1] = current_sizes[count]
                    count += 1
            #Saving the new frame dictionary
            self.context.cfg_session.index['status_frame'] = frame
        elif self.updateTableSizes and self.rType != 'status':
            _tuple = (logicalIndex, newSize)
            self.columnSizeChanged.emit(_tuple)

    #Function that returns a dictionary with the columns that have constant length
    def columnsWithConstantLength(self, df: pl.DataFrame, *args) -> dict[str, bool]:
        """
        Finds the text columns whose values all have the same length, which the delegate centers.
        It also gives the delegate the column names.

        Args:
            df (pl.DataFrame): The data shown.

        Returns:
            dict[str, bool]: For each text column, whether all its values have the same length.
        """
        result = {}
        schema = df.schema
        self.delegate.columnNames = df.columns
        
        #Iterating through the columns to check their types
        for col in schema:
            if schema[col] in self.delegate.stringTypes:
                #Calculate the lengths of all column strings
                lengths = df.select(pl.col(col).cast(pl.String).str.len_chars()).to_series()
                #Verify if all values ​​have the same length (without going through pure python)
                valores_unicos = lengths.unique()
                result[col] = valores_unicos.len() == 1
        return result
    
    #Function to identify table redimension event
    def resizeEvent(self, event, *args):
        """
        Resizes the table as QTableView does.

        Args:
            event (QResizeEvent): The resize event.
        """
        super().resizeEvent(event)
    
    #Function to load data from pl.DataFrame
    def loadData(self, df, rType:str=None, drop_bkp=False, textNumbers=None, *args):
        """
        Shows a DataFrame in the table.

        A status table keeps only the columns the user chose to see, with their translated names and
        their saved widths, and shows the error of the last failed query. A table of results fits
        its columns to their contents within the width limits. The delegate receives the type of
        result and the schema.

        Args:
            df (pl.DataFrame): The data to show.
            rType (str, optional): 'status', 'result' or 'base'. By default, the current type.
            drop_bkp (bool, optional): True to drop the copy kept before sorting or filtering.
            textNumbers (dict, optional): The columns of numbers kept as exact text, with their
                reasons, of a new result. None keeps the current ones (a sort or a filter of the
                same result); a status table has none.
        """
        #Indicating to delegate the data type
        if not rType:
            rType = self.rType
        self.rType = rType
        #Columns of numbers kept as text: marked in the header and shortened as numbers
        if rType == 'status':
            self.textNumbers = {}
        elif textNumbers is not None:
            self.textNumbers = dict(textNumbers)
        self.model.textNumbers = self.textNumbers
        self.delegate.textNumbers = self.textNumbers
        self.updateTableSizes = False

        #Differentiating between status and results
        if rType == 'status':
            #Modifying DF according to what the user wants to visualize
            frame = self.context.cfg_session.index.get('status_frame')
            #Taking translated values
            headers = self.i18nNes('execution', 'header')
            columns = []
            new_names = []
            for key, val in frame.items():
                if val[0] is True:
                    columns.append(key)
                    new_names.append(headers[key])
            #Setting the model with the DataFrame
            df = df.select(columns)
            df = df.rename(dict(zip(df.columns, new_names)))
            self.model.setDataFrame(df)
            #Modifying sizes
            self.applyColumnSizes()
            #Checking the msg of the last error and show message
            mask = pl.col(self._status) == self._failed
            matches = df.filter(mask)
            if matches.height > 0:
                df_with_idx = df.with_row_index(name='__idx', offset=0)
                last_idx = df_with_idx.filter(mask).select(pl.col('__idx')).to_series().to_list()[-1]
                col = df.columns.index(self._error)
                self.showCellInfo(last_idx, col)
        elif rType in ('result', 'base'):
            #Setting the model with the DataFrame
            self.model.setDataFrame(df)
            self.resizeColumnsToContents()
            #Adjust eachrow and column to the max value. Only once
            fontMetrics = self.fontMetrics()
            #If they are more than 10 columns, it is applied a fixed, if not, it fits the content           
            _columnCount = self.model.columnCount()
            for col in range(_columnCount):
                header_text = self.model.headerData(col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
                if header_text is None:
                    header_text = ''
                text_width = fontMetrics.horizontalAdvance(str(header_text))
                if _columnCount < 10:
                    _width = min(self.maxColumnWidth, self.columnWidth(col))
                else:
                    _prewidth = max(text_width+20, self.minColumnWidth)
                    _width = min(_prewidth, self.columnWidth(col))

                self.setColumnWidth(col, _width)

        #identifying columns with constant width
        self.delegate.rType = rType
        self.delegate.schema = df.schema
        self.delegate.lengths = self.columnsWithConstantLength(df)
        #Allowing the update of columan size values
        self.updateTableSizes = True

        #Dropping the backup if requested
        if drop_bkp:
            self.df_bkp = None
        
    #Function to detect double clicking on a cell
    def mouseDoubleClickEvent(self, event, *args):
        """
        Shows the full text of the cell under the mouse.

        Args:
            event (QMouseEvent): The double click.
        """
        index = self.indexAt(event.pos())
        if index.isValid():
            self.showCellInfo(index.row(), index.column())
    
    #Defining event for how much the mouse scroll is touched     
    def wheelEvent(self, event, *args):
        """
        Changes the font size with Ctrl and the wheel; otherwise scrolls.

        Args:
            event (QWheelEvent): The wheel event.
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
        Changes the font size of the table, saves it in the session settings and emits
        ``sizeChanged``.

        Args:
            delta (float): Points to add (negative to reduce).
        """
        #Getting current font size
        current_font = self.font()
        font_size = current_font.pointSizeF()
        #Adjust font size
        font_size += delta
        #Set the new font with the modified size
        new_font = QFont(current_font)
        new_font.setPointSizeF(font_size)
        self.setFont(new_font)
        #Saving the new size in the config file
        self.context.cfg_session.index.get('prede_font')['result-size'] = int(font_size)
        self.sizeChanged.emit(new_font)
    
    #-------------------------------------------
    #Functions associated with the Cell Menu
    #-------------------------------------------
    #Function to copy selected cells
    #This function is input for others later
    def copySelected(self, *args):
        """
        Data of the selection: the rows and columns that have selected cells.

        Returns:
            pl.DataFrame or None: The data, or None when nothing is selected.
        """
        #The selection is read by ranges, not by cells
        summary = self.selectionSummary()
        if not summary.cellCount:
            return None

        #Rows and columns with selected cells
        rows = summary.rows()
        cols = summary.columns()
        #Extract data directly from DataFrame
        data = self.model.ResultDF[rows, cols]
        return data
    
    #Function to copy as filter
    def copyAsFilter(self, *args):
        """
        Copies the selected cells as a SQL condition: ``column = value`` for one value, or
        ``column IN (...)`` for several, one condition per column joined by AND. Texts are quoted
        as SQL literals.
        """
        data = self.copySelected()
        if data is not None and data.height > 0:
            #Only the selected cells of each column
            mask = self.selectedCellMask()
            conditions = []
            for position, key in enumerate(data.columns):
                values = data[key].to_list()
                if mask is not None:
                    values = [value for value, rowMask in zip(values, mask) if rowMask[position]]
                if len(values) == 1:
                    value = values[0]
                    if isinstance(value, str):
                        conditions.append(f'{key} = {sqlStringLiteral(value)}')
                    else:
                        conditions.append(f'{key} = {value}')
                else:
                    all_numeric = all(isinstance(value, (int, float)) for value in values)
                    if all_numeric:
                        formatted_values = [str(value) for value in values]
                    else:
                        formatted_values = [sqlStringLiteral(value) for value in values]
                    values_str = ', '.join(formatted_values)
                    conditions.append(f'{key} IN ({values_str})')
            text = '\nAND '.join(conditions)
            self.app.clipboard().setText(text)
            
    #Function to identify what to copy
    def controlC(self, *args):
        """
        Copies with Ctrl+C: the whole table with headers when it is all selected, the selected
        values with headers when a whole row or column is selected, or only the selected values
        otherwise.
        """
        #Getting the total number of rows and columns
        num_rows = self.model.rowCount()
        num_columns = self.model.columnCount()
        
        #Checking if the table has only one row and column
        if num_rows == num_columns == 1:
            self.copySelectedValue()
            return

        #Counting the completely selected columns and rows, read by ranges:
        ##asking Qt for them created one object per cell
        summary = self.selectionSummary()

        #Checking if the entire table is selected
        if summary.fullColumnCount == num_columns and summary.fullRowCount == num_rows:
            self.copyWholeTable()
            return
        #Checking if any row or column is completely selected
        elif summary.fullColumnCount or summary.fullRowCount:
            self.copySelectedValueH()
            return
        else:
            self.copySelectedValue()
            return
 
    #Function to copy all selected cells
    def copySelectedValue(self, *args):
        """
        Copies the selected values, separated by tabs and without headers. The cells in the copied
        area that were not selected stay empty.
        """
        data = self.copySelected()
        if data is not None and data.height > 0:
            #Converts to tabular text (without heading); the cells that were not
            ##selected stay empty
            text = frameToClipboardText(data, mask=self.selectedCellMask())
            self.app.clipboard().setText(text)

    #Function to copy the entire table
    def copyWholeTable(self, *args):
        """
        Copies the whole table with its headers, separated by tabs.
        """
        df = self.model.ResultDF
        if df is not None and df.height > 0:
            #Headers and rows, separated by tabs
            text = frameToClipboardText(df, withHeader=True)
            clipboard = self.app.clipboard()
            clipboard.setText(text)

    #-------------------------------------------
    #Functions associated with the Column Menu
    #-------------------------------------------
    #Function to restore original after applying filters
    def restoreTable(self, *args):
        """
        Shows again the data kept before sorting or filtering, and drops that copy. A status table
        is not restored.
        """
        if self.df_bkp is not None and self.sortsAndFilters():
            self.loadData(self.df_bkp, drop_bkp=True)
      
    #Function to tell whether the table can be sorted and filtered
    def sortsAndFilters(self, *args) -> bool:
        """
        Tables of results are sorted and filtered. A status table is not: its rows are
        in the order they run, which the status table menu uses, and each
        change of status loads it again. Loading a sorted or filtered status table
        failed, because its columns already had their translated names.
        """
        return self.rType != 'status'

    #Sorting table according to column
    def sortByColumn(self, logical_index, order, *args):
        """
        Sorts the table by a column and emits ``columnSorted``. A status table is not sorted.

        Args:
            logical_index (int): The column.
            order (Qt.SortOrder): Ascending or descending.
        """
        if not self.sortsAndFilters():
            return
        #Getting the name of the column to order
        column_name = self.model.ResultDF.columns[logical_index]
        #Ordering the dataframe with polars
        ascending = (order == Qt.SortOrder.AscendingOrder)
        sorted_df = self.model.ResultDF.sort(column_name, descending=not ascending)
        #Updating the table with the ordered dataframe
        self.loadData(sorted_df)
        #Emitting signal
        self.columnSorted.emit(logical_index, order)
    
    #Function to copy all selected cells with header
    def copySelectedValueH(self, *args):
        """
        Copies the selected values with the headers of their columns, separated by tabs. The cells
        in the copied area that were not selected stay empty.
        """
        data = self.copySelected()
        if data is not None and data.height > 0:
            #Selected columns headers and selected rows; the cells that were not
            ##selected stay empty
            text = frameToClipboardText(data, withHeader=True, mask=self.selectedCellMask())
            self.app.clipboard().setText(text)
    
    #Function to copy the entire column
    def copyWholeColumn(self, col_index, *args):
        """
        Copies a column, its name first and one value per line.

        Args:
            col_index (int): The column.
        """
        #Verifing that the index is valid
        if self.model.ResultDF is not None and 0 <= col_index < self.model.ResultDF.width:
            #Getting the name of the column
            col_name = self.model.ResultDF.columns[col_index]
            #Getting the column data as a strings list
            col_data = [str(val) for val in self.model.ResultDF[col_name].to_list()]
            #Preparing the text with header
            text = f'{col_name}\n' + '\n'.join(col_data)
            #Coping to the clipboard
            clipboard = self.app.clipboard()
            clipboard.setText(text)
    
    #Function to show filter input dialog
    def showNumFilterInput(self, logical_index, filter_type, *args):       
        """
        Asks for the value of a numeric filter and applies it.

        The top 10 and above or below the average filters need no value; between asks for the
        minimum and the maximum.

        Args:
            logical_index (int): The column.
            filter_type (str): The filter, such as 'num_equal', 'greater' or 'between'.
        """
        column_name = self.model.ResultDF.columns[logical_index]
        #Getting text of filters
        _filter_title = self.i18nNes('tab-result', 'filter-value-num', 'title')
        _title_between = self.i18nNes('tab-result', 'between', 'title')
        _min = self.i18nNes('tab-result', 'between', 'min')
        _max = self.i18nNes('tab-result', 'between', 'max')
        #Filters that do not require user input
        if filter_type in ['top_10', 'above_avg', 'below_avg']:
            self.filterNumColumn(column_name, filter_type, None)
            return
        #Filters that require a range of values. They are typed as text and checked
        ##like the other numeric filters: getDouble allowed one decimal and values
        ##up to about 2*10**9 only
        if filter_type == 'between':
            min_value, ok_min = QInputDialog.getText(self, _title_between, f'{_min}:')
            if not ok_min:
                return
            max_value, ok_max = QInputDialog.getText(self, _title_between, f'{_max}:')
            if not ok_max:
                return
            self.filterNumColumn(column_name, filter_type, (min_value, max_value))
            return
        #If ok, filtering the column
        _msg = self.filtersTexts.get(filter_type)
        value, ok = QInputDialog.getText(self, _filter_title, f'{_msg}:')
        if ok:
            #Filtering the DataFrame based on the value input
            self.filterNumColumn(column_name, filter_type, value)

    #Function to apply specific text filter
    def showTxtFilterInput(self, logical_index, filter_type, *args):
        """
        Asks for the text of a text filter and applies it.

        Args:
            logical_index (int): The column.
            filter_type (str): The filter, such as 'txt_equal', 'start_with' or 'contains'.
        """
        #Getting text of filters
        _filter_title = self.i18nNes('tab-result', 'filter-value-text', 'title')
        _msg = self.filtersTexts.get(filter_type)
        #Getting the name of the column to filter
        column_name = self.model.ResultDF.columns[logical_index]
        value, ok = QInputDialog.getText(self, _filter_title, f'{_msg}:')
        if ok:
            #Filtering the DataFrame based on the text input
            self.filterTextColumn(column_name, filter_type, value)
      
    #Function to apply number filters
    def filterNumColumn(self, column_name, filter_type, value, *args):
        """
        Filters the table by a numeric condition on a column.

        The values typed are checked first and a warning is shown when one is not a number. The
        comparisons are made in the column's own type, without losing precision; the
        averages are computed as floats; the top 10 leaves out the nulls. The data before the first
        filter is kept to restore it. A status table is not filtered.

        Args:
            column_name (str): The column.
            filter_type (str): The filter.
            value: The value typed, a (minimum, maximum) tuple for between, or None.
        """
        if not self.sortsAndFilters():
            return
        #Validating the value typed by the user before changing anything
        if filter_type in singleValueNumFilters:
            try:
                number = parseFilterNumber(value)
            except ValueError:
                self.showInvalidNumber(value)
                return
        elif filter_type == 'between':
            if not isinstance(value, tuple):
                return
            limits = []
            for limit in value:
                try:
                    limits.append(parseFilterNumber(limit))
                except ValueError:
                    self.showInvalidNumber(limit)
                    return

        #Creating a backup of the original DataFrame
        if self.df_bkp is None:
            self.df_bkp = self.model.ResultDF.clone()

        #Taking the column series
        df = self.model.ResultDF

        if filter_type in singleValueNumFilters:
            #Compared in the column's own type, without losing precision
            mask = numericFilterMask(df[column_name], filter_type, number)
        elif filter_type == 'between':
            #Both limits included, compared without losing precision
            min_value, max_value = limits
            mask = (numericFilterMask(df[column_name], 'greater_equal', min_value)
                    & numericFilterMask(df[column_name], 'lesser_equal', max_value))
        #The averages are computed and compared as Float64 numbers
        elif filter_type == 'above_avg':
            series = df[column_name].cast(pl.Float64)
            mean_value = series.mean()
            mask = series > mean_value
        elif filter_type == 'below_avg':
            series = df[column_name].cast(pl.Float64)
            mean_value = series.mean()
            mask = series < mean_value
        elif filter_type == 'top_10':
            #The nulls are left out: sorted in descending order they came first
            filtered_df = (df.filter(pl.col(column_name).is_not_null())
                           .sort(column_name, descending=True).head(10))
            self.loadData(filtered_df)
            return
        else:
            return
        
        #Filter the dataframe using the mask
        filtered_df = df.filter(mask)
        #Showing the filtering data
        self.loadData(filtered_df)

    #Function to warn that the value of a numeric filter is not a number
    def showInvalidNumber(self, value, *args):
        """
        Warns that the value typed for a numeric filter is not a number.

        Args:
            value: The value typed.
        """
        msg = QMessageBox(self)
        msg.setStyleSheet( self.context.dict_styledSheets['QMessageBox'] )
        #The icon of the window that shows the table (the same in every window of LUCK)
        msg.setWindowIcon(self.window().windowIcon())
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle(self.i18nNes('tab-result', 'filter-value-num', 'title'))
        msg.setText(self.i18nNes('tab-result', 'filter-value-num', 'invalid'))
        msg.setInformativeText(str(value))
        msg.exec()

    #Function to apply text filters
    def filterTextColumn(self, column_name, filter_type, value, *args):
        """
        Filters the table by a text condition on a column, ignoring case. The text is searched
        literally, not as a regular expression. The data before the first filter is kept
        to restore it. A status table is not filtered.

        Args:
            column_name (str): The column.
            filter_type (str): The filter.
            value (str): The text typed.
        """
        if not self.sortsAndFilters():
            return
        #Creating a backup of the original DataFrame
        if self.df_bkp is None:
            self.df_bkp = self.model.ResultDF.clone()

        #Turnnig everything to string and lowercase for capital comparison to capital letters
        df = self.model.ResultDF
        series = df[column_name].cast(pl.String).str.to_lowercase()
        value = value.lower()
        #Creating a mask based on the filter type
        if filter_type == 'txt_equal':
            mask = series == value
        elif filter_type == 'txt_not_equal':
            mask = series != value
        elif filter_type == 'start_with':
            mask = series.str.starts_with(value)
        elif filter_type == 'end_with':
            mask = series.str.ends_with(value)
        #The text is searched literally, as typed: as a regular expression, '.' matched
        ##any character and '(', '[' or '*' raised an error
        elif filter_type == 'contains':
            mask = series.str.contains(value, literal=True)
        elif filter_type == 'not_contains':
            mask = ~series.str.contains(value, literal=True)
        else:
            return

        #Filter the dataframe using the mask
        filtered_df = df.filter(mask)
        #Showing the filtering data
        self.loadData(filtered_df)
        return

    #-------------------------------------------
    #Functions associated with the Row Menu
    #-------------------------------------------
    #Function to copy the entire row
    def copySelectedRow(self, *args):
        """
        Copies the row of the current cell, separated by tabs.
        """
        #Getting the selected row index
        selection = self.selectionModel().currentIndex()
        if selection.isValid():
            row_idx = selection.row()
            #Getting the data from the row directly from the dataframe and coping it
            ##to the clipboard, separated by tabulators
            row_data = frameToClipboardText(self.model.ResultDF.slice(row_idx, 1))
            self.app.clipboard().setText(row_data)

    #Function to copy the entire row with header
    def copySelectedRowWithHeader(self, *args):
        """
        Copies the row of the current cell with the headers, separated by tabs.
        """
        #Getting the selected row index
        selection = self.selectionModel().currentIndex()
        if selection.isValid():
            row_idx = selection.row()
            #Getting headers and row data from Dataframe and coping them to the
            ##clipboard, separated by tabulators
            data_with_header = frameToClipboardText(self.model.ResultDF.slice(row_idx, 1), withHeader=True)
            self.app.clipboard().setText(data_with_header)

    #-------------------------------------------
    #Functions to create Menus
    #-------------------------------------------
    #Menu for cells
    #--------------
    #Showing contextual menu
    def cellMenu(self, pos, *args):
        """
        Shows the menu of the cells. A status table asks the window for its own menu
        (statusMenuRequested); a status table that is not of a tab has none.

        Args:
            pos (QPoint): The position of the click in the table.
        """
        #The copy actions are only for tables of results. A status table of a tab has
        ##its own menu, shown by the window: go to the query, stop, abandon and run again;
        ##a status table that is not of a tab (a copy of results) has no menu
        if self.rType == 'status':
            self.statusMenuRequested.emit(self, self.indexAt(pos).row(), self.mapToGlobal(pos))
            return
        #Show menu at right click position
        self.cellContextMenu.exec(self.mapToGlobal(pos))

    #Column menu
    #------------------
    def headerMenuH(self, pos, *args):        
        """
        Selects the column and shows its header menu: copy the column and, except in a status
        table, sort, restore (when the table was sorted or filtered) and the numeric or text filters
        that suit the column's type.

        Args:
            pos (QPoint): The position of the click in the header.
        """
        #Start of the function code
        #--------------------------
        logical_index = self.horizontalHeader().logicalIndexAt(pos)
        self.selectColumn(logical_index)
        #The actions act on the current column (actionColumn): the clicked one
        self.headerColumn = logical_index
        current = self.selectionModel().currentIndex()
        self.selectionModel().setCurrentIndex(self.model.index(max(current.row(), 0), logical_index),
                                              QItemSelectionModel.SelectionFlag.NoUpdate)

        #Getting the name and type of the selected column
        column_name = self.model.ResultDF.columns[logical_index]
        _type = self.model.ResultDF.schema[column_name]

        #Cleannig and clearing the menus
        self.headerMenu.clear()
        self.numFilterMenu.clear()
        self.textFilterMenu.clear()

        #Adding general actions to the main menu
        self.headerMenu.addAction(self.copyColumnAction)
        #A status table is not sorted nor filtered: its rows are in the order they run,
        ##which its menu uses, and each change of status loads it again
        if not self.sortsAndFilters():
            self.headerMenu.exec(self.mapToGlobal(pos))
            return
        self.headerMenu.addSeparator()
        self.headerMenu.addAction(self.sortAscAction)
        self.headerMenu.addAction(self.sortDescAction)
        self.headerMenu.addSeparator()
        self.headerMenu.addAction(self.restoreAction)

        #Showing the menu for the header
        if self.df_bkp is None:
            self.restoreAction.setVisible(False)
        else:
            self.restoreAction.setVisible(True)

        #Filling the appropriate submenu and add it
        #Integers, floats and decimals (DECIMAL/NUMERIC columns from pyodbc)
        if _type.is_numeric():
            for text, filter_type in self.numFilterActions:
                if text is None:
                    self.numFilterMenu.addSeparator()
                else:
                    action = QAction(text, self)
                    action.triggered.connect(partial(self.showNumFilterInput, logical_index, filter_type))
                    self.numFilterMenu.addAction(action)
            self.headerMenu.addMenu(self.numFilterMenu)
        elif _type == pl.Utf8:
            for text, filter_type in self.textFilterActions:
                if text is None:
                    self.textFilterMenu.addSeparator()
                else:
                    action = QAction(text, self)
                    action.triggered.connect(partial(self.showTxtFilterInput, logical_index, filter_type))
                    self.textFilterMenu.addAction(action)
            self.headerMenu.addMenu(self.textFilterMenu)

        #Showing the text filter menu
        global_pos = self.mapToGlobal(pos)
        self.headerMenu.exec(global_pos)
    
    #Menu for rows
    #-------------
    def headerMenuV(self, pos, *args):
        """
        Selects the row and shows its header menu (``rowMenu``): copy the row, with or without
        headers. Its actions act on the row of the current cell, which selecting the row sets.

        Args:
            pos (QPoint): The position of the click in the header.
        """
        logical_index = self.verticalHeader().logicalIndexAt(pos)
        self.selectRow(logical_index)
        self.rowMenu.exec(self.mapToGlobal(pos))

