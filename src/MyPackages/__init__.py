# SPDX-License-Identifier: GPL-3.0-or-later
"""
The application package of LUCK: windows, widgets, workers and handlers.

Each class is imported from its module (``from MyPackages.YamlHandler import YamlHandler``).
The package imports nothing when it loads, so that the silent mode and the core without Qt
(``MyPackages.core``) do not load the widgets. For compatibility, the main classes can still
be imported from the package (``from MyPackages import YamlHandler``): they are loaded the first
time they are asked for. As before, the name of the package is the class, also after its module
was imported (``sys.modules`` gives the module). The functions bound to the main window are in
the modules of ``MyPackages.utils``.
"""
import importlib
import sys
import types

#Classes that can be imported from the package, and the module of each one
lazyClasses = {name: name for name in (
    'AboutWidget', 'MySearchWidget', 'YamlHandler', 'MyLineNumberArea', 'MyResultTable',
    'SessionHandler', 'AsyncConnectionManager', 'AsyncEditor', 'AsyncMetadata', 'AsyncExecute',
    'AsyncTree', 'MyPlainTextEdit', 'MyParamsManager', 'MyTooltip', 'MyTitleBar', 'MyTreeView',
    'Updater', 'CssHandler')}
lazyClasses['MyFlowLayout'] = 'MyParamsManager'


class LazyPackage(types.ModuleType):
    """
    The package module. Python makes each imported module an attribute of its package; for a
    module that holds a class of the same name, the attribute is the class, as it was when the
    package imported every class at once.
    """

    def __setattr__(self, name, value):
        """Keep the class of a module of `lazyClasses` instead of the module itself."""
        if (isinstance(value, types.ModuleType) and lazyClasses.get(name) == name
                and value.__name__ == f'{self.__name__}.{name}' and hasattr(value, name)):
            value = getattr(value, name)
        super().__setattr__(name, value)


def __getattr__(name):
    """Load a class of the package the first time it is asked for (PEP 562)."""
    moduleName = lazyClasses.get(name)
    if moduleName is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(f'{__name__}.{moduleName}'), name)
    globals()[name] = value
    return value


sys.modules[__name__].__class__ = LazyPackage
