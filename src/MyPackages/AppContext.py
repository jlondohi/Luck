# SPDX-License-Identifier: GPL-3.0-or-later
"""
The services of the application that a widget needs, without the main window.

A widget that receives an ``AppContext`` can be built and tested without a ``MainWindow``:
it reads the texts, the paths, the shortcuts and the version from the context instead of
from the window. The main window builds one context when it starts (``appContext``) and
gives it to the widgets that take one. The widgets move to the context one at a time, and
its fields grow with them.
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

#=====================================
### Services of the application
#=====================================
@dataclass(frozen=True)
class AppContext:
    """
    The services of the application given to a widget.

    The fields cannot be replaced once the context is built; the objects they hold (the
    settings) are the same ones that the main window uses.

    Attributes:
        i18nNes (Callable[..., str]): Returns the text of the interface for a key path
            (``i18nNes('tab-result', 'plan', 'title')``).
        paths (AppPaths): The folders of the application (icons, interface files, i18n).
        cfg_shortcut (YamlHandler): The keyboard shortcuts (``config_shortcut.yaml``).
        version (YamlHandler): The version of LUCK (``version.yaml``).
        cfg_app (YamlHandler): The settings of the application (``config_app.yaml``).
        cfg_session (YamlHandler): The settings of the session (``config_session.yaml``),
            such as its style profile.
        dict_profiles (dict): The style profiles, by name.
        list_assist (YamlHandler): The assistants of the user (``config_assistant.yaml``).
        dict_styledSheets (dict): The style sheets of the widgets, by class name.
        inheritedSettings (dict): What the settings inherit from the packs of the
            organization (``core.settingPacks.readInherited``); empty without them.
    """
    i18nNes: Callable[..., str]
    paths: Any
    cfg_shortcut: Any
    version: Any
    cfg_app: Any
    cfg_session: Any
    dict_profiles: dict
    list_assist: Any
    dict_styledSheets: dict
    inheritedSettings: dict = field(default_factory=dict)
