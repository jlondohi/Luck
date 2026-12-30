# SPDX-License-Identifier: GPL-3.0-or-later
"""
The core of LUCK without Qt: the SQL text and the rows of a result, shared by the window and
the silent mode. Nothing in this package imports PyQt6, so the silent mode runs without a
display and without the Qt libraries.
"""
