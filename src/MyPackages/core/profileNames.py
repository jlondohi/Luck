# SPDX-License-Identifier: GPL-3.0-or-later
"""
The names of the style profiles, without Qt.

The name of the file of a profile (without its extension) is the one saved in the session and
written in a pack. The name shown is in the profile itself (``names``), by the code of the
language, so a profile brings its own names and adding one changes no other file.
"""

#Key of a profile with the names to show: {code of the language: name}
namesKey = 'names'
#Language of the name shown when the profile has none for the one of LUCK
fallbackLanguage = 'en-US'
#Names that the files of the distributed profiles had up to LUCK 1.2.0: they are still in
##the sessions of the users
formerProfileNames = {
    'Clasico': 'classic',
    'Clasico duende verde': 'classic-green-goblin',
    'Gris duende verde': 'gray-green-goblin',
    'Gris oscuro': 'dark-gray',
    'Monokai': 'monokai',
}


def currentProfileName(name, available):
    """
    Return the name that the profile `name` has now.

    Args:
        name (str): A name of a session or of a pack, maybe a former one.
        available: The names of the profiles that exist.

    Returns:
        str: `name` when there is such a profile (also one of the user with a former name) or
        it is not known; otherwise the new name of the distributed profile.
    """
    if not isinstance(name, str) or name in available:
        return name
    return formerProfileNames.get(name, name)


def hasValidNames(profile: dict) -> bool:
    """Return True when the names of a profile can be used, or it has none, which is valid."""
    names = profile.get(namesKey)
    return names is None or (isinstance(names, dict) and all(
        isinstance(language, str) and isinstance(name, str) and name.strip() for language, name in names.items()))


def profileDisplayName(profile: dict, fileName: str, language: str) -> str:
    """
    Return the name of a style profile to show.

    Args:
        profile (dict): The content of the profile.
        fileName (str): The name of its file, without the extension.
        language (str): The code of the language of LUCK.

    Returns:
        str: The name in that language, or in English, or the name of the file.
    """
    names = profile.get(namesKey) if isinstance(profile, dict) else None
    if isinstance(names, dict):
        for code in (language, fallbackLanguage):
            if isinstance(names.get(code), str) and names[code].strip():
                return names[code]
    return fileName
