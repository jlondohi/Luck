# Menu reference

[Home](Home) · [Español](ES-Referencia-de-menus)

Every menu, submenu and button of LUCK, with its shortcut and the page that explains it. A shortcut can be changed, and most entries can get one: see [Settings](EN-Settings). An entry in gray cannot be chosen now.

## File

| Entry | Shortcut | What it does |
|---|---|---|
| **File** > **New** | `Ctrl+N` | Opens an empty tab. [More](EN-Editor-and-queries#files) |
| **File** > **Open** | `Ctrl+O` | Opens `.sql` files, each in its tab. [More](EN-Editor-and-queries#files) |
| **File** > **Open in block** | `Ctrl+Shift+O` | Joins several files in one script. [More](EN-Editor-and-queries#files) |
| **File** > **Reload** | `Ctrl+R` | Reads the file of the tab again. [More](EN-Editor-and-queries#files) |
| **File** > **Save** | `Ctrl+S` | Saves the script, or the settings file shown. [More](EN-Editor-and-queries#files) |
| **File** > **Save As** | `Ctrl+Shift+S` | Saves the script in another file. [More](EN-Editor-and-queries#files) |
| **File** > **Open parameters** | | Loads a file of parameters. [More](EN-Parameters#parameter-files) |
| **File** > **Open parameters in block** | | Loads several files of parameters. [More](EN-Parameters#parameter-files) |
| **File** > **Save parameters** | | Saves the parameters of the tab. [More](EN-Parameters#parameter-files) |
| **File** > **Save parameters as** | | Saves them in another file. [More](EN-Parameters#parameter-files) |
| **File** > **Close tab** | `Ctrl+F4` | Closes the tab shown. [More](EN-Tabs-sessions-and-history) |
| **File** > **Close** | `Alt+F4` | Closes LUCK, which keeps your session. [More](EN-Tabs-sessions-and-history) |

## Edit

| Entry | Shortcut | What it does |
|---|---|---|
| **Edit** > **Search** | `Ctrl+F` | Opens the search window. [More](EN-Editor-and-queries#searching) |
| **Edit** > **Replace** | `Ctrl+H` | Opens it with the replacement. [More](EN-Editor-and-queries#searching) |
| **Edit** > **Comment/Uncomment** | `Ctrl+}` | Comments the selected lines, or removes the comment. [More](EN-Editor-and-queries#comments-and-blocks) |
| **Edit** > **Insert super comment** | `Ctrl+Shift+}` | Turns the line into a comment that stands out. [More](EN-Editor-and-queries#comments-and-blocks) |
| **Edit** > **Convert keywords to uppercase** | | Writes the SQL words in uppercase. [More](EN-Editor-and-queries#editing) |

## Selection

| Entry | Shortcut | What it does |
|---|---|---|
| **Selection** > **Sel. up to previous query** | `Ctrl+Shift+Up` | Selects up to the previous query. [More](EN-Editor-and-queries#editing) |
| **Selection** > **Sel. until next query** | `Ctrl+Shift+Down` | Selects up to the next query. [More](EN-Editor-and-queries#editing) |
| **Selection** > **Sel. sig. occurrence** | `Ctrl+D` | Selects the next place with the same text. [More](EN-Editor-and-queries#several-cursors) |
| **Selection** > **Add cursor to end of lines** | `Ctrl+I` | A cursor at the end of each selected line. [More](EN-Editor-and-queries#several-cursors) |
| **Selection** > **Add cursor to start of lines** | `Ctrl+Shift+I` | A cursor at the start of each selected line. [More](EN-Editor-and-queries#several-cursors) |
| **Selection** > **Add cursor up** | `Ctrl+Alt+Up` | A cursor in the line above. [More](EN-Editor-and-queries#several-cursors) |
| **Selection** > **Add cursor down** | `Ctrl+Alt+Down` | A cursor in the line below. [More](EN-Editor-and-queries#several-cursors) |

## View

| Entry | Shortcut | What it does |
|---|---|---|
| **View** > **Increase editor font size** | `Ctrl++` | Larger letters in the editor. [More](EN-Settings#appearance) |
| **View** > **Decrease editor font size** | `Ctrl+-` | Smaller letters in the editor. [More](EN-Settings#appearance) |
| **View** > **Increase results font size** | `Ctrl+Shift++` | Larger letters in the results. [More](EN-Settings#appearance) |
| **View** > **Decrease results font size** | `Ctrl+Shift+-` | Smaller letters in the results. [More](EN-Settings#appearance) |
| **View** > **Word wrap** | `Alt+Z` | Shows the long lines in several ones. [More](EN-Settings#appearance) |

## Go

| Entry | Shortcut | What it does |
|---|---|---|
| **Go** > **Go to start** | | The start of the script. [More](EN-Editor-and-queries#moving-around) |
| **Go** > **Go to end** | | The end of the script. [More](EN-Editor-and-queries#moving-around) |
| **Go** > **Go to line, column** | `Ctrl+G` | The line, or the line and column, that you write. [More](EN-Editor-and-queries#moving-around) |
| **Go** > **Previous query** | `Ctrl+Up` | The previous query. [More](EN-Editor-and-queries#moving-around) |
| **Go** > **Next query** | `Ctrl+Down` | The next query. [More](EN-Editor-and-queries#moving-around) |
| **Go** > **Previous block** | `Ctrl+Q` | The previous block. [More](EN-Editor-and-queries#moving-around) |
| **Go** > **Next block** | `Ctrl+W` | The next block. [More](EN-Editor-and-queries#moving-around) |
| **Go** > **Next tab** | `Ctrl+PgDown` | The tab on the right. [More](EN-Editor-and-queries#moving-around) |
| **Go** > **Previous tab** | `Ctrl+PgUp` | The tab on the left. [More](EN-Editor-and-queries#moving-around) |

## SQL

| Entry | Shortcut | What it does |
|---|---|---|
| **SQL** > **Select DSN** | | The data source of the tab. [More](EN-ODBC-data-sources#connecting-from-luck) |
| **SQL** > **Connect/Reconnect DSN** | | Connects to it, or again. [More](EN-ODBC-data-sources#connecting-from-luck) |
| **SQL** > **Stop execution** | | Asks the database to cancel the query. [More](EN-Editor-and-queries#running-queries) |
| **SQL** > **Abandon query** | | Stops waiting for it, with a new connection. [More](EN-Editor-and-queries#running-queries) |
| **SQL** > **Run query** | `F9` | Runs the query of the cursor. [More](EN-Editor-and-queries#running-queries) |
| **SQL** > **Run selected** | | Runs the selected text. [More](EN-Editor-and-queries#running-queries) |
| **SQL** > **Run all** | `F10` | Runs the whole script. [More](EN-Block-execution) |
| **SQL** > **Run queries above** | | Runs the queries before the cursor. [More](EN-Block-execution) |
| **SQL** > **Run query and below** | | Runs the one of the cursor and the next ones. [More](EN-Block-execution) |
| **SQL** > **Schedule run...** | | Runs later, at a time that you choose. [More](EN-Editor-and-queries#scheduling-a-run) |
| **SQL** > **Scheduled runs** | | The list of the scheduled runs. [More](EN-Editor-and-queries#scheduling-a-run) |
| **SQL** > **Query and save** | `F5` | Runs the query and saves every row in a CSV file. [More](EN-Results#saving-results) |
| **SQL** > **Query and save as** | `Shift+F5` | The same, in the file and format that you choose. [More](EN-Results#saving-results) |
| **SQL** > **Query the results** | | SQL over the results already shown. [More](EN-Results#sql-over-the-results) |
| **SQL** > **View the execution plan** | | How the database would run the query. [More](EN-Editor-and-queries#execution-plan) |
| **SQL** > **Templates** | `F7` | Writes a ready-made piece of SQL. [More](EN-Editor-and-queries#templates) |
| **SQL** > **Assistant** | `F8` | Actions on the table of the cursor. [More](EN-Editor-and-queries#assistants) |
| **SQL** > **Start recording** | `Ctrl+L` | Writes in a file each query that runs. While it does, the entry is **Stop recording**. [More](EN-Tabs-sessions-and-history#recording-a-log) |

## Settings

| Entry | Shortcut | What it does |
|---|---|---|
| **Settings** > **Language** | | English, Spanish, or **System language**. [More](EN-Settings#language) |
| **Settings** > **Style profile** | | The colors of the editor and the results. [More](EN-Settings#appearance) |
| **Settings** > **Font** | | The font of the **Editor** and of the **Results**. [More](EN-Settings#appearance) |
| **Settings** > **High contrast** | | A look for screens with little contrast. [More](EN-Settings#high-contrast) |
| **Settings** > **Set spaces per tab** | | The width of the tabulator. [More](EN-Settings#appearance) |
| **Settings** > **Set results fetch limit** | | The most rows shown. [More](EN-Results#how-many-rows-are-shown) |
| **Settings** > **Keep computer awake** | | The computer does not sleep while LUCK is open. [More](EN-Settings#keeping-the-computer-awake) |
| **Settings** > **Show Luck** | | Luck plays on the desktop meanwhile. [More](EN-Settings#luck-chases-the-moon) |
| **Settings** > **Offer LUCK in "Open with"** | | Only on Windows: LUCK in the "Open with" of the `.sql` files. [More](EN-Settings#opening-sql-files-with-luck) |
| **Settings** > **Default assistants and templates** | | The ones for tables with ingestion dates. [More](EN-Editor-and-queries#templates) |
| **Settings** > **Organization pack** | | **None**, a pack, **Import a pack...** or **Remove the imported pack...**. [More](EN-Settings#settings-of-an-organization) |
| **Settings** > **Session backup** | | **Choose backup folder...**, **Stop backup** or **Restore session from backup...**. [More](EN-Tabs-sessions-and-history#session-backup) |
| **Settings** > **Edit settings** | | **Assistants**, **Templates**, **Shortcuts**, **Autocompletion words** or **Syntax words**. [More](EN-Settings#editing-the-settings-files) |
| **Settings** > **Export preferences...** | | Saves in a file what you changed in LUCK. [More](EN-Settings#exporting-and-importing-your-preferences) |
| **Settings** > **Import preferences...** | | Takes it from a file. [More](EN-Settings#exporting-and-importing-your-preferences) |
| **Settings** > **Restore default settings** | | Puts back the settings of a new installation. [More](EN-Settings#restoring-the-default-settings) |

## Help

| Entry | Shortcut | What it does |
|---|---|---|
| **Help** > **Documentation** | `F1` | Opens this wiki. [More](EN-First-steps) |
| **Help** > **Report a problem** | | Opens the page where problems are reported. [More](EN-Troubleshooting-and-privacy) |
| **Help** > **About** | `Ctrl+J` | The version, the license and the organization of LUCK. [More](EN-Installation) |
| **Help** > **Update** | `Ctrl+U` | Looks for a newer version. [More](EN-Installation#updates) |

## Context menus

They open with the right button of the mouse.

### The menu of the editor

It is the one of **SQL** > **Assistant**: it runs queries and works on the table of the cursor. See [Assistants](EN-Editor-and-queries#assistants).

### The menu of the database tree

[More](EN-Tabs-sessions-and-history#the-ecosystem-tab).

| Entry | What it does |
|---|---|
| **Copy table** | The name of the table, as a query writes it (also `Ctrl+C`) |
| **Assistant** | The assistants that only read, on that table |
| **Update DB** | Reads the tables of a database again |
| **Update all** | Reads everything again |
| **Expand** | Opens the database |
| **Collapse** | Closes it |
| **Expand all** | Opens every one |
| **Collapse all** | Closes every one |

### The menu of a cell of the results

[More](EN-Results#copying).

| Entry | What it does |
|---|---|
| **Copy value** | The selected cells |
| **Copy value with header** | With their column names |
| **Copy as filter** | As a condition for a `WHERE` |
| **Copy full table** | Every row |
| **Profile the results** | A summary of each column |
| **Compare with another result** | The differences with another result |

### The menu of a column name

[More](EN-Results#sorting-and-filtering).

| Entry | What it does |
|---|---|
| **Copy column** | The name and its values |
| **Sort ascending** | From lowest to highest |
| **Sort descending** | From highest to lowest |
| **Number filters** | **Equals**, **Not equal**, **Greater than**, **Greater or equal**, **Less than**, **Less or equal**, **Between**, **Top ten**, **Above average**, **Below average** |
| **Text filters** | **Equals**, **Not equal**, **Starts with**, **Ends with**, **Contains**, **Does not contain** |
| **Restore original table** | Removes the order and the filters |

### The menu of a row number

[More](EN-Results#copying).

| Entry | What it does |
|---|---|
| **Copy row** | The row |
| **Copy row with header** | With the column names |

### The menu of the status table of a block

[More](EN-Block-execution#the-status-table-menu).

| Entry | What it does |
|---|---|
| **Go to query** | Its place in the script |
| **Stop the execution** | Cancels the query that runs |
| **Abandon the execution** | Stops waiting for the block |
| **Run the previous ones again** | The queries above |
| **Run this one again** | This query |
| **Run this one and the following ones** | This one and the ones below |

### The menu of the parameters

[More](EN-Parameters#the-parameter-panel).

| Entry | What it does |
|---|---|
| **Copy parameters** | To the clipboard |
| **Paste parameters** | From the clipboard |
| **Delete parameters** | Their values and the remembered ones |
| **Clear memory** | Only the remembered values |
| **Open parameters** | From a file |
| **Save parameters** | In the file of the tab |
| **Save parameters as** | In another file |

## Buttons of the title bar

[More](EN-Results#buttons-of-the-title-bar).

| Button | Shortcut | What it does |
|---|---|---|
| **Open downloads folder** | | The folder where LUCK saves its files |
| **Styled mode** | | Colors the values by their type; **Basic mode** shows them plain |
| **Highlight** | `F11` | Light results for a moment; **Normalize** goes back |
| **Copy the results to a separate window** | | A copy that stays |
| **Expand** | `F12` | The whole window for the results; **Collapse** goes back |
| **Show the results in a separate window** | | The results on another screen |

## With the mouse and the keyboard

| Action | What it does |
|---|---|
| `Ctrl` and a click in the editor | Adds a cursor, or removes it |
| `Esc` | Ends the several cursors, or closes the list of words |
| `Ctrl` and the wheel | Changes the size of the letters of the editor or the results |
| Double click on a cell | Shows its whole text in a window |
| Drop `.sql` files on LUCK | Opens them |
| Drop `.sqlp` or `.txt` files on the parameters | Loads their values |
| Click on the status bar | Connects, stops the query, records a log, changes the data source, goes to a line, or sets the spaces and the rows shown |

## The icon next to the clock

On the desktops that have that area, the icon of LUCK changes with the state of the query, so you can follow a long one while you work in another window. Its menu has **Stop execution**, **Abandon query** and **Close**.

---

[← Silent mode](EN-Silent-mode) · [Home](Home) · [Administrator guide →](EN-Administrator-guide)
