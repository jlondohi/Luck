# Settings

[Home](Home) · [Español](ES-Configuracion)

## Language

LUCK starts in the language of your system, or in English when it does not have it. **Settings** > **Language** offers English (`en-US`) and Spanish (`es-CO`); once you choose one, LUCK keeps it, and **System language** follows the system again. LUCK shows it at once, without restarting: your connection, tabs and results stay as they are, and the status tables and the history are shown in the new language.

## Appearance

| Menu | Shortcut | What it changes |
|---|---|---|
| **Settings** > **Style profile** | | The colors of LUCK: Classic, Classic green goblin, Gray green goblin, Dark gray or Monokai. A profile of your own is shown by its file name |
| **Settings** > **Font** > **Editor** | | The font of the editor |
| **Settings** > **Font** > **Results** | | The font of the results |
| **View** > **Increase editor font size** | `Ctrl++` | |
| **View** > **Decrease editor font size** | `Ctrl+-` | |
| **View** > **Increase results font size** | `Ctrl+Shift++` | |
| **View** > **Decrease results font size** | `Ctrl+Shift+-` | |
| **View** > **Word wrap** | `Alt+Z` | Wraps long lines of the editor |
| **Settings** > **Set spaces per tab** | | The width of a tab in the editor (4 by default) |
| **Settings** > **Set results fetch limit** | | The rows shown in the results (10,000 by default) |

The font menus offer the eight fonts distributed with LUCK, the same on Windows and on Linux. Five are monospaced, for the editor: Cascadia Mono, DejaVu Sans Mono, IBM Plex Mono, JetBrains Mono NL and Roboto Mono; three are for text: Inter, IBM Plex Sans and Noto Sans. Any of them can be chosen for the editor or the results. The editor starts with Cascadia Mono and the results with Noto Sans; a font chosen with an earlier version of LUCK that is no longer offered goes back to these.

The status bar at the bottom shows the connection, the data source of the tab shown, the state of the last run, the position of the cursor and the size of the results. Click its items to reconnect, to choose the data source of the tab, to stop a run, to record a log, to keep the computer awake, to go to a line, or to change the spaces per tab or the results fetch limit.

Its messages take the free width of the bar. A message longer than that width scrolls slowly to show the rest, and starts over; it stops while the mouse rests on it, and its tooltip then shows the whole message.

### High contrast

**Settings** > **High contrast** makes the window easier to read on a screen with little contrast or brightness: light icons on the dark areas, dark texts over the light blue, borders and separators that stand out, and clearer colors in the editor and the results. It changes at once and LUCK remembers it; choose it again to go back to the original look, the one of a new installation. It works with every style profile, also with one of your own, whose file does not change.

![LUCK with the high contrast](images/en/high-contrast.png)

## Keeping the computer awake

**Settings** > **Keep computer awake** keeps the computer from going to sleep and the display from turning off while LUCK is open, so that sleep does not stop a long query or export. It is off when LUCK starts; choose it again to turn it off. It lasts until LUCK closes: LUCK does not remember it for the next start, also after a restart made by LUCK, and when LUCK closes the computer sleeps again as its own settings say.

The button with the moon of LUCK in the status bar, next to the record button, turns the option on and off too: the moon is in color while the computer is kept awake and gray otherwise, and its tooltip says which.

- On Windows, LUCK asks Windows not to sleep, as a video player does.
- On Linux, LUCK asks the desktop over D-Bus: GNOME, and the desktops that offer the freedesktop screen saver or power management services, such as KDE or Xfce. If the desktop offers none of them, LUCK tells you and the option stays off.

It does not prevent a lock that you start, the lock of a screen saver with a password or of a company policy, or a forced shutdown or suspend. An administrator can hide the option with `keep-awake-enabled` (see [Other settings](#other-settings)).

### Luck chases the moon

While the computer is kept awake, Luck shows it: the blue moon comes out of the LUCK logo of the title bar and falls towards the nearer side of the screen (to the right from the middle), turning into a ball. It bounces there and down to the bottom edge of the screen, and keeps bouncing; Luck, sitting on that edge below the window, notices it and chases it from screen to screen. He catches it in his mouth, jumping for it when it comes down within his reach, sits with it, then drops it in front of his paws and taps it away to chase it again. After a few minutes he lies down with the ball beside him. Shortly before he wakes up, the ball fades away beside him, the moon comes out of the logo again and falls, and Luck gets up when the ball comes near him. They stay above the other windows but take no clicks and no keys: you keep working through them.

**Settings** > **Show Luck** turns the animation off or on again; it is on by default and LUCK remembers the choice. Turning it off does not change **Keep computer awake**: the computer is still kept awake. An administrator can hide the option with `moon-chase-enabled`.

On Linux with Wayland, the desktop does not let LUCK place windows on it: Luck chases the moon inside the window of LUCK instead.

## Opening .sql files with LUCK

On Windows, **Settings** > **Offer LUCK in "Open with"** adds LUCK to the programs of "Open with", in the menu that a right click on a `.sql` file opens. It is off at first, it needs no administrator, and it does not change the program that opens those files with a double click: Windows asks which one to use when there is none. The file opens in the window of LUCK that is already open.

- Turn the option off before deleting the folder of LUCK, or its entry stays in the list.
- If you move the folder, the next start of LUCK from the new one corrects the entry.
- The option is not shown in the Microsoft Store version, nor when LUCK runs from its source code.

On Linux, the menu entry of LUCK does it: run `./install-desktop-entry.sh` in the folder of the package (again, if you installed it with an earlier version).

## Shortcuts

The shortcuts are in `Settings/config_shortcut.yaml`, in your user folder (see [Installation](EN-Installation#where-luck-keeps-your-data)). To change one, open the file with **Settings** > **Edit settings** > **Shortcuts** (see [Editing the settings files](#editing-the-settings-files)) and save it: the new shortcut works at once. Each line pairs an action with its keys, written in English with no spaces, such as `run-query: F9` or `save-as: Ctrl+Shift+S`. Leave a value empty for no shortcut.

Every action of the menus has its line, so any of them can get a shortcut; most have none by default, such as `uppercase`, `abandon-run`, `query-results`, `query-plan`, `run-selected`, `backup-choose`, `backup-stop`, `backup-restore`, and in the `settings` section `keep-awake`, `moon-chase` and `restore-defaults`. A line of a submenu opens it at the pointer: `language`, `profile` and `font` in `view`, `session-backup` in `file`, `sel-dsn` and `packs` in `sql`, and `edit` in `settings`.

The context menus have their sections too, with every key empty by default: `result-table` (the cell, column and row menus of a result), `status-table` (the menu of the status table of a block run), `tree` (the tree of the **Ecosystem** tab) and `params` (the parameter bar). Such a key works while that part of the window has the focus, and acts on its current cell, row, column or item, as the menu acts on the one you click; the menu shows the key next to its action. Two of these parts can share a key, such as `copy` in `tree` and `copy-value` in `result-table`, but none of them can take a key of the other sections, which work in the whole window.

Each menu of the title bar opens with `Alt` and the letter underlined in its name, which depends on the language of LUCK. In English: File (F), Edit (E), Selection (S), View (V), Go (G), SQL (Q), Settings (T) and Help (H); in Spanish they are other letters. The `header` section of the file holds them as `file: Alt+{}`, where `{}` is that letter: write other keys, or leave the value empty for no shortcut. Do not give an action a key that the editor already uses, such as `Ctrl+C`, `Ctrl+Z` or `Tab`: the file lists them at its top.

When the window is too narrow for every menu, the menus that do not fit leave the title bar, from the right, and the **More menus** button (`…`) after the last visible menu holds them. Their `Alt` shortcuts still open them, below that button.

## Other settings

`Settings/config_app.yaml` holds a few more settings:

| Setting | Default | What it does |
|---|---|---|
| `update-check-days` | 0 | Checks for a new version at start, at most once every that many days (up to 365); 0 turns it off |
| `log-max-mb` | 5 | Size at which the debug log starts a new file (1 to 100 MB) |
| `log-backup-count` | 3 | Older debug log files kept (1 to 20) |
| `login-timeout` | 0 | Seconds a connection attempt waits for the data source before it fails (up to 3600); 0 leaves the wait to the ODBC driver |
| `default-pack` | `true` | Uses the [default assistants and templates](EN-Editor-and-queries); `false` starts LUCK without them |
| `history-rows` | 100 | Rows kept in the query history of the **Ecosystem** tab (1 to 10000) |
| `query-review-rules` | `[dml-without-where, join-without-condition, drop-or-truncate]` | Rules of the [review before a query runs](EN-Editor-and-queries#review-before-running); add `select-star` to check `SELECT *`, or write `[]` for none |
| `query-review-confirm` | `true` | Asks before running a query with a finding of the review; `false` only writes the findings to the debug log |
| `schedule-enabled` | `true` | Allows [scheduling a run](EN-Editor-and-queries#scheduling-a-run); `false` hides **Schedule run...** and **Scheduled runs** |
| `keep-awake-enabled` | `true` | Offers [keeping the computer awake](#keeping-the-computer-awake); `false` hides **Keep computer awake** and LUCK no longer keeps the computer awake |
| `moon-chase-enabled` | `true` | Offers **Show Luck**, [Luck chasing the moon](#luck-chases-the-moon) while the computer is kept awake; `false` hides it and the animation |
| `schedule-max-attempts` | `3` | Most attempts of a scheduled run whose query fails, from `1` (no retry) to `10` |
| `single-instance` | `true` | A second start of LUCK [opens its files in the running window](EN-Editor-and-queries#files) and ends; `false` opens a window for every start |

An administrator can set most of these settings for every user of a computer: see the [administrator guide](EN-Administrator-guide).

`session-backup-folder` (empty by default) is the folder of the [session backup](EN-Tabs-sessions-and-history#session-backup). Set it with **Settings** > **Session backup** > **Choose backup folder...**, which checks that LUCK can write in it.

The other settings of the file are sizes and limits of the interface, such as the width of the tabs and of the columns of the results, the fonts of the menus and how many parameters LUCK remembers. Each one has a comment that explains it.

If a settings file cannot be read, LUCK restores its default values at start, keeps a copy of the damaged file and tells you.

## Editing the settings files

![The file of the templates in a tab of LUCK](images/en/edit-settings.png)

**Settings** > **Edit settings** opens a settings file of your `Settings` folder in a tab of LUCK, with the YAML in the colors of your style profile: **Assistants** (`config_assistant.yaml`), **Templates** (`config_templates.yaml`), **Shortcuts** (`config_shortcut.yaml`), **Autocompletion words** (`config_autocomplete_list.yaml`) and **Syntax words** (`config_syntax_list.yaml`). The tab shows the path of the file. A file that is already open shows its tab.

Save with `Ctrl+S`, as a script. Before it writes the file, LUCK checks it, and nothing is written while there is a problem. A problem can be text that is not valid YAML, a repeated key, a key that LUCK needs and is missing, a value that is not a text or a list, a shortcut that does not exist, one that the editor keeps for itself, or one that is already given to another action. LUCK lists each problem with its line and moves the cursor to the first one.

A saved file applies at once, without a restart: the assistant and template menus, the shortcuts and the tooltips of the title bar, the autocompletion and the syntax colors of every open tab change. A window of results that is already open takes new shortcuts when it opens again. If LUCK cannot read the saved file again, it keeps the values it had and tells you.

**Restore this file**, at the top of the tab, puts back the file of the installed version, on disk and in the tab, after asking, and applies it at once. Only that file changes.

A settings tab is not a script: it cannot run, the actions of the scripts are disabled while it is shown, and it is not kept in the session. When you close it or LUCK with unsaved changes, LUCK asks whether to save them.

## Settings of an organization

![The menu of the pack of the organization](images/en/organization-pack.png)

An organization can give its users assistants, templates, autocompletion words, names for its data sources and options with a [pack](EN-Writing-a-pack). Import the file that your organization gives you in **Settings** > **Organization pack** > **Import a pack...**, unless an administrator already installed it. Choose **None** in the same menu to stop using it. When the menu says **Set by the administrator**, only the administrator can change it. **Help** > **About** says for whom LUCK is configured, and the **Help** menu can also have the contact and the links of your organization. What you add, change or remove is always kept, and what you leave as it was follows the updates of the pack.

LUCK keeps in `inherited.yaml`, in your `Settings` folder, what came from LUCK and from the packs: do not edit it.

## Exporting and importing your preferences

**Settings** > **Export preferences...** saves in a file what you changed in LUCK: assistants, templates, autocompletion words, shortcuts and options, such as the language, the style profile and the fonts. Use it to keep a copy or to take them to another computer, with Windows or Linux. It has no passwords, data sources, tabs, history nor folders of the computer; your assistants and templates are there as you wrote them, so check them before you share the file.

**Settings** > **Import preferences...** shows what a file has and offers two ways to use it:

- **Complete** adds what you do not have and keeps everything that you changed.
- **Replace** puts the ones of the file in place of yours.

LUCK first keeps a copy in the folder `before-import` of your `Settings` folder, and restarts. A file that is damaged, or made with a newer version of LUCK, changes nothing, and what the administrator fixed stays. A shortcut that another action has is not imported, and LUCK tells you.

## Restoring the default settings

**Settings** > **Restore default settings** puts back the settings of the installed version: every file of your `Settings` folder that LUCK installs is replaced, so your language, style profile, fonts, shortcuts, assistants, templates, autocompletion, selected data source and other options go back to their defaults. LUCK asks first, then restarts. Nothing is merged and no copy is kept. Your session (tabs and history), the administrator's policy and files of your own in the folder are kept.

---

[← Tabs, sessions and history](EN-Tabs-sessions-and-history) · [Home](Home) · [Silent mode →](EN-Silent-mode)
