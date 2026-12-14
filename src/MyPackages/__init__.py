"""
The application package of LUCK: windows, widgets, workers and handlers.

Each class is imported from its module (``from MyPackages.YamlHandler import YamlHandler``).
The package imports nothing when it loads, so that the silent mode and the core without Qt
(``MyPackages.core``) do not load the widgets. For compatibility, the main classes can still
be imported from the package (``from MyPackages import YamlHandler``): they are loaded the first
time they are asked for. The functions bound to the main window are in the modules of
``MyPackages.utils``.
"""
import importlib

#Classes that can be imported from the package, and the module of each one
lazyClasses = {name: name for name in (
    'AboutWidget', 'MySearchWidget', 'YamlHandler', 'MyLineNumberArea', 'MyResultTable',
    'SessionHandler', 'AsyncConnectionManager', 'AsyncEditor', 'AsyncMetadata', 'AsyncExecute',
    'AsynTree', 'MyPlainTextEdit', 'MyParamsManager', 'MyTooltip', 'MyTitleBar', 'MyTreeView',
    'Updater', 'CssHandler')}
lazyClasses['MyFlowLayout'] = 'MyParamsManager'


def __getattr__(name):
    """
    Load a class of the package the first time it is asked for (PEP 562).

    A module of the package that was imported before is an attribute of the package with the
    same name, so ``from MyPackages import X`` may then give the module: import the class from
    its module instead.
    """
    moduleName = lazyClasses.get(name)
    if moduleName is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(f'{__name__}.{moduleName}'), name)
    globals()[name] = value
    return value
