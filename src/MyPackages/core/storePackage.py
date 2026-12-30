# SPDX-License-Identifier: GPL-3.0-or-later
"""
Tells whether LUCK runs from its Microsoft Store package (MSIX), which the Store updates.

No environment variable says it: Windows gives the identity of the package to the process.
"""
import ctypes
import sys
from pathlib import Path

#Answers of GetCurrentPackagePath: the text needs this length; the process has no package
insufficientBuffer = 122


def currentPackageFolder() -> Path | None:
    """Return the folder of the Windows package that gives its identity to this process, or None."""
    if sys.platform != 'win32':
        return None
    getPath = ctypes.windll.kernel32.GetCurrentPackagePath
    length = ctypes.c_uint32(0)
    if getPath(ctypes.byref(length), None) != insufficientBuffer:
        return None
    text = ctypes.create_unicode_buffer(length.value)
    return Path(text.value) if getPath(ctypes.byref(length), text) == 0 else None


def isStorePackage() -> bool:
    """
    Return True when LUCK runs from its own package. A LUCK started by another packaged program
    can receive the identity of that program: its executable is not in that package.
    """
    folder = currentPackageFolder()
    return folder is not None and Path(sys.executable).resolve().is_relative_to(folder.resolve())
