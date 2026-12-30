# SPDX-License-Identifier: GPL-3.0-or-later
"""The window reads the login timeout once at start and every connection uses it.

The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
"""
import logging

from MyPackages.YamlHandler import YamlHandler
from test_MainWindow import connectCalls, fakeDsn, userDataDir  # noqa: F401  (fixtures)


def testTheUserLimitReachesTheConnectionAndTheLog(qtbot, srcPath, userDataDir, connectCalls, caplog,
                                                  monkeypatch, tmp_path):
    from MyPackages import AdminPolicy as adminPolicyModule
    from MyPackages.MainWindow import MainWindow
    #No administrator's policy, whatever the machine has
    monkeypatch.setattr(adminPolicyModule, 'policyFilePath', lambda: tmp_path / 'none' / 'policy.yaml')
    settings = YamlHandler(str(userDataDir / 'Settings' / 'config_app.yaml'))
    settings.index['login-timeout'] = 12
    assert settings.save()

    with caplog.at_level(logging.INFO):
        window = MainWindow(srcPath, userDataDir)
        qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)

    assert window.loginTimeout == 12
    assert window.asyncMetadata.loginTimeout == 12
    assert connectCalls[0] == ((f'DSN={fakeDsn}',), {'autocommit': True, 'timeout': 12})
    assert 'Login timeout of the connections: 12 s (user)' in caplog.text
    window.close()
