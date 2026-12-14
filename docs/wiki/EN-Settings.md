# Settings

[Español](ES-Configuracion)

## Language

**View** > **Language** offers English (`en-US`) and Spanish (`es-CO`). LUCK restarts to apply it, and your tabs are restored.

## Appearance

| Menu | Shortcut | What it changes |
|---|---|---|
| **View** > **Style profile** | | The colors of LUCK: Classic, Classic green goblin, Gray green goblin, Dark gray or Monokai. A profile of your own is shown by its file name |
| **View** > **Font** > **Editor** | | The font of the editor |
| **View** > **Font** > **Results** | | The font of the results |
| **View** > **Increase editor font size** | `Ctrl++` | |
| **View** > **Decrease editor font size** | `Ctrl+-` | |
| **View** > **Increase results font size** | `Ctrl+Shift++` | |
| **View** > **Decrease results font size** | `Ctrl+Shift+-` | |
| **View** > **Word wrap** | `Alt+Z` | Wraps long lines of the editor |
| **View** > **Set spaces per tab** | | The width of a tab in the editor (4 by default) |
| **View** > **Set results fetch limit** | | The rows shown in the results (10,000 by default) |

The status bar at the bottom shows the connection, the state of the last run, the position of the cursor and the size of the results. Click its items to reconnect, to stop a run, to record a log, to go to a line, or to change the spaces per tab or the results fetch limit.

## Shortcuts

The shortcuts are in `Settings/config_shortcut.yaml`, in your user folder (see [Installation](EN-Installation#where-luck-keeps-your-data)). To change one, close LUCK, edit the file and start LUCK again. Each line pairs an action with its keys, written in English with no spaces, such as `run-query: F9` or `save-as: Ctrl+Shift+S`. Leave a value empty for no shortcut.

The menus open with `Alt` and a letter of their name. Do not give an action a key that the editor already uses, such as `Ctrl+C`, `Ctrl+Z` or `Tab`: the file lists them at its top.

## Other settings

`Settings/config_app.yaml` holds a few more settings:

| Setting | Default | What it does |
|---|---|---|
| `update-check-days` | 0 | Checks for a new version at start, at most once every that many days (up to 365); 0 turns it off |
| `log-max-mb` | 5 | Size at which the debug log starts a new file (1 to 100 MB) |
| `log-backup-count` | 3 | Older debug log files kept (1 to 20) |
| `login-timeout` | 0 | Seconds a connection attempt waits for the data source before it fails (up to 3600); 0 leaves the wait to the ODBC driver |
| `history-rows` | 100 | Rows kept in the query history of the **Ecosystem** tab (1 to 10000) |
| `query-review-rules` | `[dml-without-where, join-without-condition, drop-or-truncate]` | Rules of the [review before a query runs](EN-Editor-and-queries#review-before-running); add `select-star` to check `SELECT *`, or write `[]` for none |
| `query-review-confirm` | `true` | Asks before running a query with a finding of the review; `false` only writes the findings to the debug log |
| `single-instance` | `true` | A second start of LUCK [opens its files in the running window](EN-Editor-and-queries#files) and ends; `false` opens a window for every start |

An administrator can fix these settings for every user of a computer in `%ProgramData%\Luck\policy.yaml` on Windows or `/etc/luck/policy.yaml` on Linux: values under `locked` always apply, and values under `defaults` apply when the user has not set one.

`session-backup-folder` (empty by default) is the folder of the [session backup](EN-Tabs-sessions-and-history#session-backup). Set it with **File** > **Session backup** > **Choose backup folder...**, which checks that LUCK can write in it.

If a settings file cannot be read, LUCK restores its default values at start, keeps a copy of the damaged file and tells you.
