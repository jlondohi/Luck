"""Unit tests for MyPackages.JsonHandler (JSON loading and saving)."""
from MyPackages.JsonHandler import JsonHandler


def testSaveAndReloadRoundTrip(tmp_path):
    path = tmp_path / 'data.json'
    handler = JsonHandler(str(path))
    handler.index = {'tabs': ['Query 1', 'Query 2'], 'fetch': 500}

    handler.save()

    assert JsonHandler(str(path)).index == {'tabs': ['Query 1', 'Query 2'], 'fetch': 500}


def testMissingFileLeavesEmptyIndex(tmp_path):
    assert JsonHandler(str(tmp_path / 'missing.json')).index == {}


def testInvalidJsonLeavesEmptyIndex(tmp_path):
    path = tmp_path / 'broken.json'
    path.write_text('{"unclosed": ', encoding='utf-8')

    assert JsonHandler(str(path)).index == {}
