"""
Settings that an administrator sets for every user of a machine.

The administrator writes a YAML file in a system folder that users cannot write:

- Windows: ``%ProgramData%\\Luck\\policy.yaml``
- Linux (and other systems): ``/etc/luck/policy.yaml``

The file has two optional sections, with the same keys as ``config_app.yaml``::

    locked:            # always used: the value of the user is ignored
      log-max-mb: 10
    defaults:          # used when the user has not set a value
      log-backup-count: 5

A value is taken, in this order, from ``locked``, from the user's settings, from
``defaults`` and, at last, from the value built into LUCK. It can be a whole number in a
range (``resolveInt``), true or false (``resolveBool``), one of some texts
(``resolveChoice``) or a list of texts (``resolveList``). A missing or unreadable file
means no policy. An invalid value is skipped with a warning and the next source is used:
LUCK never fails to start because of the policy.

The problems found are kept in ``warnings`` instead of being logged here, because the
debug log is configured with these values (``Luck.setupLogging``).
"""
import os
import sys
from pathlib import Path

import yaml

policyFileName = 'policy.yaml'
policySections = ('locked', 'defaults')


def policyFilePath() -> Path:
    """Return the path of the administrator's policy file of this system."""
    if sys.platform == 'win32':
        programData = os.environ.get('PROGRAMDATA') or r'C:\ProgramData'
        return Path(programData) / 'Luck' / policyFileName
    return Path('/etc/luck') / policyFileName


class AdminPolicy:
    """
    Values that the administrator set in the policy file, and the resolution of a setting
    between the policy, the user's settings and the built-in default.

    Attributes:
        path (Path): The policy file.
        locked (dict): Values that the user cannot change.
        defaults (dict): Values used when the user has not set one.
        warnings (list[str]): Problems found in the policy and in the values resolved.
    """

    def __init__(self, path: Path | None = None):
        """
        Reads the policy file.

        Args:
            path (Path | None): The policy file; the one of this system when None.
        """
        self.path = Path(path) if path is not None else policyFilePath()
        self.locked = {}
        self.defaults = {}
        self.warnings = []
        self.load()

    def load(self):
        """Read the policy file. A missing file is no policy; a damaged one is ignored."""
        try:
            with open(self.path, 'r', encoding='utf-8') as file:
                data = yaml.safe_load(file)
        except FileNotFoundError:
            return
        except (OSError, UnicodeError, yaml.YAMLError) as e:
            self.warnings.append(f"The administrator's policy {self.path} cannot be read and is ignored: {e}")
            return
        if data is None:
            return
        if not isinstance(data, dict):
            self.warnings.append(f"The administrator's policy {self.path} is ignored: it holds "
                                 f"{type(data).__name__}, not a dictionary")
            return
        for name in data:
            if name not in policySections:
                self.warnings.append(f"Unknown section '{name}' in the administrator's policy is ignored")
        for name in policySections:
            section = data.get(name)
            if section is None:
                continue
            if not isinstance(section, dict):
                self.warnings.append(f"The section '{name}' of the administrator's policy is ignored: "
                                     f"it is not a dictionary")
                continue
            setattr(self, name, dict(section))

    def resolveInt(self, key: str, userSettings: dict | None, default: int, minimum: int,
                   maximum: int) -> tuple[int, str]:
        """
        Return the whole number in effect for the setting `key`, and where it comes from.

        Args:
            key (str): Name of the setting, as in ``config_app.yaml``.
            userSettings (dict | None): The user's settings; None when there are none yet.
            default (int): Built-in value, used when no source has a valid one.
            minimum (int): Smallest valid value.
            maximum (int): Largest valid value.

        Returns:
            tuple[int, str]: The value and its source: 'administrator (locked)', 'user',
            'administrator (default)' or 'default'.
        """
        #bool is a subclass of int, but true or false is not a number of the user
        return self.resolveValue(
            key, userSettings, default,
            lambda value: isinstance(value, int) and not isinstance(value, bool) and minimum <= value <= maximum,
            f'a whole number from {minimum} to {maximum}')

    def resolveBool(self, key: str, userSettings: dict | None, default: bool) -> tuple[bool, str]:
        """
        Return whether the setting `key` is on (``true`` or ``false`` in YAML), and where the
        value comes from. Texts and numbers such as ``'yes'`` or ``1`` are not accepted.

        Args:
            key (str): Name of the setting, as in ``config_app.yaml``.
            userSettings (dict | None): The user's settings; None when there are none yet.
            default (bool): Built-in value, used when no source has a valid one.

        Returns:
            tuple[bool, str]: The value and its source (see ``resolveInt``).
        """
        return self.resolveValue(key, userSettings, default, lambda value: isinstance(value, bool),
                                 'true or false')

    def resolveChoice(self, key: str, userSettings: dict | None, default: str,
                      choices: tuple | list) -> tuple[str, str]:
        """
        Return the value of the setting `key` among `choices`, and where it comes from.

        Args:
            key (str): Name of the setting, as in ``config_app.yaml``.
            userSettings (dict | None): The user's settings; None when there are none yet.
            default (str): Built-in value, used when no source has a valid one.
            choices (tuple | list): The valid values, written exactly.

        Returns:
            tuple[str, str]: The value and its source (see ``resolveInt``).
        """
        return self.resolveValue(key, userSettings, default, lambda value: isinstance(value, str) and value in choices,
                                 'one of ' + ', '.join(str(choice) for choice in choices))

    def resolveList(self, key: str, userSettings: dict | None, default: list,
                    allowed: tuple | list | None = None) -> tuple[list, str]:
        """
        Return the list of texts of the setting `key`, and where it comes from. An empty
        list is a valid value (for example, nothing allowed).

        Args:
            key (str): Name of the setting, as in ``config_app.yaml``.
            userSettings (dict | None): The user's settings; None when there are none yet.
            default (list): Built-in value, used when no source has a valid one.
            allowed (tuple | list | None): The valid items; any text when None.

        Returns:
            tuple[list, str]: A copy of the value and its source (see ``resolveInt``).
        """
        def valid(value):
            """Return True when `value` is a list of texts, all of them allowed."""
            return (isinstance(value, list) and all(isinstance(item, str) for item in value)
                    and (allowed is None or all(item in allowed for item in value)))
        expected = 'a list of texts' if allowed is None else 'a list of ' + ', '.join(str(item) for item in allowed)
        value, source = self.resolveValue(key, userSettings, default, valid, expected)
        return list(value), source

    def resolveValue(self, key: str, userSettings: dict | None, default, isValid, expected: str) -> tuple:
        """
        Return the first valid value of the setting `key`, from ``locked``, the user's
        settings and ``defaults``, or `default`; and where it comes from. An invalid value
        is added to ``warnings`` and the next source is used.

        Args:
            key (str): Name of the setting.
            userSettings (dict | None): The user's settings; None when there are none yet.
            default: Built-in value.
            isValid (callable): Tells whether a value can be used.
            expected (str): What a valid value is, for the warning.

        Returns:
            tuple: The value and its source: 'administrator (locked)', 'user',
            'administrator (default)' or 'default'.
        """
        sources = (('administrator (locked)', self.locked), ('user', userSettings or {}),
                   ('administrator (default)', self.defaults))
        for source, values in sources:
            if key not in values or values[key] is None:
                continue
            value = values[key]
            if isValid(value):
                return value, source
            self.warnings.append(f"Invalid value {value!r} of '{key}' ({source}) is ignored: "
                                 f"{expected} is expected")
        return default, 'default'
