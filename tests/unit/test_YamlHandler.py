"""Unit tests for MyPackages.YamlHandler (configuration loading and saving)."""
from MyPackages.YamlHandler import YamlHandler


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
