# SPDX-License-Identifier: GPL-3.0-or-later
"""Worker thread that writes a result to a file (``ResultExport``) away from the interface."""
import logging

import polars as pl
from PyQt6.QtCore import QThread, pyqtSignal

from MyPackages.ResultExport import ExportOutcome, ExportPlan, describeError, exportResult


class AsyncExport(QThread):
    """
    Writes one result as an ``ExportPlan`` says and reports the ``ExportOutcome``.

    Signals:
        exported (object): The ``ExportOutcome``, emitted once when the export ends.
    """
    exported = pyqtSignal(object)

    def __init__(self, data: pl.DataFrame, plan: ExportPlan, opener=None, parent=None):
        """
        Args:
            data (pl.DataFrame): The result.
            plan (ExportPlan): Where and how to write it.
            opener (callable): Opens the file of a quick export (see ``exportResult``).
            parent (QObject): The QObject parent.
        """
        super().__init__(parent)
        self.data = data
        self.plan = plan
        self.opener = opener

    def run(self):
        """Write the result; an unexpected error is reported as a failed export."""
        try:
            outcome = exportResult(self.data, self.plan, self.opener)
        except Exception as exc:
            logging.exception(f'The export to {self.plan.path} failed')
            outcome = ExportOutcome('failed', self.plan.path, error=describeError(exc))
        #The frame is no longer needed: free it before the interface handles the outcome
        self.data = None
        self.exported.emit(outcome)
