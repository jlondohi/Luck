Code reference
==============

One page for each module of ``src``, grouped by area. Each page documents the classes and
functions of the module, with links to its source code.

Start
-----

The entry point, the package and the paths of the files distributed with LUCK.

.. toctree::
   :maxdepth: 1

   Luck
   MyPackages
   MyPackages.AppPaths
   MyPackages.AppContext

Main window
-----------

The main window and the modules whose functions become its methods.

.. toctree::
   :maxdepth: 1

   MyPackages.MainWindow
   MyPackages.utils.create_menus
   MyPackages.utils.set_shortcuts
   MyPackages.utils.window_methods
   MyPackages.utils.execute_methods
   MyPackages.utils.plain_text_edit_methods
   MyPackages.utils.results_table_methods
   MyPackages.utils.tabs_methods
   MyPackages.utils.ecosystem_methods
   MyPackages.utils.font_methods
   MyPackages.utils.ai_methods

Shared helpers
--------------

Functions used by several windows, workers and handlers.

.. toctree::
   :maxdepth: 1

   MyPackages.utils.file_methods
   MyPackages.utils.polars_methods
   MyPackages.utils.window_frames

Widgets and windows
-------------------

The editor, the results tables and the other widgets and secondary windows.

.. toctree::
   :maxdepth: 1

   MyPackages.MyPlainTextEdit
   MyPackages.MyLineNumberArea
   MyPackages.MySyntaxHighlighter
   MyPackages.MyParamsManager
   MyPackages.MySearchWidget
   MyPackages.MyResultTable
   MyPackages.ResultCopyWindow
   MyPackages.UnlinkedResultsWindow
   MyPackages.MyTreeView
   MyPackages.MyTitleBar
   MyPackages.WindowEdges
   MyPackages.MyTooltip
   MyPackages.MySplashScreen
   MyPackages.SingleInstance
   MyPackages.AboutWidget

Workers
-------

The tasks that run outside the interface thread and report back with signals.

.. toctree::
   :maxdepth: 1

   MyPackages.AsyncExecute
   MyPackages.AsyncExport
   MyPackages.ResultExport
   MyPackages.AsyncConnectionManager
   MyPackages.AsyncMetadata
   MyPackages.AsyncTree
   MyPackages.AsynTree
   MyPackages.AsyncEditor
   MyPackages.Updater

Settings, styles and sessions
-----------------------------

The settings and policy files, the options of the connections, the style sheets and the saved
sessions.

.. toctree::
   :maxdepth: 1

   MyPackages.YamlHandler
   MyPackages.AdminPolicy
   MyPackages.ConnectionOptions
   MyPackages.CssHandler
   MyPackages.SessionHandler

Silent mode and core without Qt
-------------------------------

Running a SQL file from the command line, without windows, and the SQL text and result rows
that the silent mode shares with the window, without Qt.

.. toctree::
   :maxdepth: 1

   MyPackages.SilentRun
   MyPackages.core
   MyPackages.core.sqlText
   MyPackages.core.queryRows
   MyPackages.core.queryRunner
   MyPackages.core.metadataCatalog
   MyPackages.core.resultProfile
   MyPackages.core.resultCompare
   MyPackages.core.localSql
   MyPackages.core.completionNames
   MyPackages.core.queryPlan
   MyPackages.core.queryReview
   MyPackages.core.rowAssertions
   MyPackages.core.typedParameters
