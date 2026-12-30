# SPDX-License-Identifier: GPL-3.0-or-later
"""
The language of LUCK: the one of the system until the user chooses one, without Qt.

The session settings start with ``language: system``. The first start replaces it with the
code of a language of LUCK and writes the same code in ``system-language``. While both are
equal, LUCK follows the system; choosing a language empties the second one. So the session
always has a code that an earlier version can read, and the sessions of those versions, which
have no ``system-language``, keep their language.
"""
import locale
import os
import sys

#Value of ``language`` before the first start
followSystem = 'system'
#Setting with the code that came from the system the last time
systemLanguageSetting = 'system-language'
#Language used when LUCK has none of the ones of the system, or it cannot be read
defaultLanguage = 'en-US'


def systemLanguageCodes() -> list[str]:
    """
    Return the languages of the system, the preferred one first, as it writes them
    (``es_ES``, ``es_CO.UTF-8``); empty when it does not say any.
    """
    if sys.platform == 'win32':
        import ctypes
        code = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage())
        return [code] if code else []
    #The order of the C library: the first one that is not empty
    code = next((os.environ[name] for name in ('LC_ALL', 'LC_MESSAGES', 'LANG') if os.environ.get(name)), '')
    if code.split('.')[0] in ('', 'C', 'POSIX'):
        return []
    return [item for item in os.environ.get('LANGUAGE', '').split(':') if item] + [code]


def matchLanguage(codes: list[str], available) -> str:
    """
    Return the language of LUCK for the ones of the system.

    Args:
        codes (list[str]): The languages of the system, the preferred one first.
        available: The codes of the languages of LUCK.

    Returns:
        str: For the first one that LUCK has, the same code, or the same language of another
        country; English when there is none.
    """
    languages = {code.lower(): code for code in sorted(available)}
    for code in codes:
        code = code.split('.')[0].split('@')[0].replace('_', '-').lower()
        if code in languages:
            return languages[code]
        same = [found for name, found in languages.items() if name.split('-')[0] == code.split('-')[0]]
        if same:
            #English of any country is the one that LUCK uses by default
            return defaultLanguage if defaultLanguage in same else same[0]
    return defaultLanguage


def sessionLanguage(session: dict | None, available) -> tuple[str, bool]:
    """
    Return the language to use, and whether it follows the one of the system.

    Args:
        session (dict | None): The session settings.
        available: The codes of the languages of LUCK.

    Returns:
        tuple[str, bool]: The code, always one of `available` or English. A followed language
        is kept when the system does not say its own (for example, in a remote session).
    """
    session = session if isinstance(session, dict) else {}
    saved = session.get('language')
    if saved in (None, '', followSystem) or saved == session.get(systemLanguageSetting):
        codes = systemLanguageCodes()
        return (saved if not codes and saved in available else matchLanguage(codes, available)), True
    return (saved if saved in available else defaultLanguage), False
