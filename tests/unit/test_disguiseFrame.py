# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the hidden message of MyPackages.utils.window_methods.disguiseFrame.

The system temporary folder is replaced by an empty folder of the test, so the old
``%TEMP%/Luck`` folder does not exist, as on a fresh system.
"""
import tempfile
from pathlib import Path

import pytest

from MyPackages.utils import window_methods
from helpers.fakes import makeFakeMain


@pytest.fixture
def emptyTemp(tmp_path, monkeypatch) -> Path:
    temp = tmp_path / 'temp'
    temp.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(temp))
    return temp


def testMessageOpensWithoutTheLuckTempFolder(emptyTemp):
    opened = []

    def newScriptTab(path):
        opened.append((path, Path(path).read_text(encoding='utf-8')))

    window_methods.disguiseFrame(makeFakeMain(newScriptTab=newScriptTab))

    [(path, text)] = opened
    assert text.strip()
    assert path.endswith('.sql') and Path(path).parent.parent == emptyTemp
    #Nothing is left in the temporary folder
    assert list(emptyTemp.iterdir()) == []


def testTemporaryFileIsRemovedWhenLoadingFails(emptyTemp):
    def newScriptTab(path):
        raise ValueError('cannot load')

    with pytest.raises(ValueError):
        window_methods.disguiseFrame(makeFakeMain(newScriptTab=newScriptTab))

    assert list(emptyTemp.iterdir()) == []
