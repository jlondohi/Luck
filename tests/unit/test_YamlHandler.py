# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for MyPackages.YamlHandler (configuration loading and saving)."""
import logging

import pytest
import yaml

from MyPackages.AppPaths import AppPaths
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import file_methods


def writeYaml(folder, text: str):
    path = folder / 'config.yaml'
    path.write_text(text, encoding='utf-8')
    return path


def testLoadsExistingFileOnCreation(tmp_path):
    path = writeYaml(tmp_path, 'language: en-US\nfetch: 500\n')

    handler = YamlHandler(str(path))

    assert handler.index == {'language': 'en-US', 'fetch': 500}


def testMissingFileLeavesEmptyIndex(tmp_path):
    handler = YamlHandler(str(tmp_path / 'missing.yaml'))

    assert handler.index == {}
    assert handler.load() is False


def testInvalidYamlIsReportedAsFailure(tmp_path):
    path = writeYaml(tmp_path, 'key: [unclosed\n')
    handler = YamlHandler()
    handler.yaml_path = str(path)

    assert handler.load() is False


def testGetNestedReturnsDeepValue(tmp_path):
    path = writeYaml(tmp_path, 'execution:\n  status:\n    failed: Failed\n')

    handler = YamlHandler(str(path))

    assert handler.getNested('execution', 'status', 'failed') == 'Failed'


def testGetNestedReturnsDefaultForMissingOrEmptyValues(tmp_path):
    path = writeYaml(tmp_path, 'a:\n  empty: {}\n  none:\n  value: 1\n')
    handler = YamlHandler(str(path))

    assert handler.getNested('a', 'missing') == ''
    assert handler.getNested('a', 'empty') == ''
    assert handler.getNested('a', 'none') == ''
    assert handler.getNested('a', 'value', 'deeper') == ''


def testSaveAndReloadPreservesUnicodeAndOrder(tmp_path):
    path = tmp_path / 'saved.yaml'
    handler = YamlHandler(str(path))
    handler.index = {'zeta': 'Configuración', 'alpha': [1, 2]}

    assert handler.save() is True

    reloaded = YamlHandler(str(path))
    assert reloaded.index == {'zeta': 'Configuración', 'alpha': [1, 2]}
    assert list(reloaded.index) == ['zeta', 'alpha']
    assert 'Configuración' in path.read_text(encoding='utf-8')


#Atomic save
#----------------------
def textModeSave(path, index):
    """The save of YamlHandler before atomic writes, to compare the bytes it wrote."""
    with open(path, 'w', encoding='utf-8') as file:
        yaml.dump(index, file, indent=4, allow_unicode=True, sort_keys=False)


@pytest.mark.parametrize('fileName', ['config_app.yaml', 'config_session.yaml', 'config_shortcut.yaml',
                                      'config_templates.yaml', 'version.yaml'])
def testSaveWritesTheSameBytesAsBefore(srcPath, tmp_path, fileName):
    index = YamlHandler(str(AppPaths(srcPath).settingsDir / fileName)).index
    handler = YamlHandler(str(tmp_path / fileName))
    handler.index = index

    assert handler.save() is True

    textModeSave(tmp_path / 'expected.yaml', index)
    assert (tmp_path / fileName).read_bytes() == (tmp_path / 'expected.yaml').read_bytes()


def testAnInterruptedSaveKeepsThePreviousFile(tmp_path, monkeypatch, caplog):
    """Before atomic writes the file was emptied first, so a failed write left it empty or truncated."""
    path = writeYaml(tmp_path, 'language: es-CO\nfetch: 500\n')
    handler = YamlHandler(str(path))
    handler.index['fetch'] = 1000

    def fullDisk(fd):
        raise OSError(28, 'No space left on device (test)')

    monkeypatch.setattr(file_methods.os, 'fsync', fullDisk)
    with caplog.at_level(logging.ERROR):
        assert handler.save() is False

    assert path.read_text(encoding='utf-8') == 'language: es-CO\nfetch: 500\n'
    assert [p.name for p in tmp_path.iterdir()] == ['config.yaml']
    assert 'Error saving parameters' in caplog.text


def testAValueThatCannotBeConvertedKeepsThePreviousFile(tmp_path, monkeypatch):
    path = writeYaml(tmp_path, 'language: es-CO\n')
    handler = YamlHandler(str(path))

    def failingDump(*args, **kwargs):
        raise yaml.representer.RepresenterError('cannot represent an object (test)')

    monkeypatch.setattr(yaml, 'dump', failingDump)

    assert handler.save() is False
    assert path.read_text(encoding='utf-8') == 'language: es-CO\n'


def testSaveInAMissingFolderFailsAsBefore(tmp_path):
    handler = YamlHandler(str(tmp_path / 'missing' / 'config.yaml'))
    handler.index = {'a': 1}

    assert handler.save() is False
    assert not (tmp_path / 'missing').exists()
