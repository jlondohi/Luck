<!--
Audit preservation file.
- Audit date: 2026-12-02
- Branch analyzed: dev_1.2.0 (latest commit: cde5219)
- Analysis author: Claude Code (Opus 5.5), at the developer's request.
- Nature: static analysis (code reading) plus two read-only scripts that compared YAML keys
  (i18n, profiles and shortcuts). Neither the application nor the tests were run.
- Content: the original report, without altering its conclusions. The report was originally
  delivered in Spanish and has been translated into English following the project's
  language policy (CLAUDE.md, section 1).
- Note: file links in the original report are relative to the repository root,
  not to this folder.
- This report complements and partially corrects 2026-12-02_audit_part1_architecture.md.
-->

# LUCK Technical Audit — Part 2: Pending Modules

# Review of LUCK's Pending Modules

With this, all Python code in `src/` and all resources have been reviewed: `.ui`, CSS, profiles, i18n and `docs/`. The most important findings are a bug that shows the previous session's parameters in the wrong tab when the application opens, and that the numeric filters of the results table can give incorrect results with large identifiers. In addition, in the first report I flagged a possible shortcut inversion that is not actually a bug.

I did not modify any file. Besides reading the code, I ran two read-only scripts in `.venv` (with `python -I`, without importing project modules) to compare the YAML keys with the ones the code uses. I did not run the application or the tests.

## 1. What each module does

| Module | What it does and its condition |
|---|---|
| `MySyntaxHighlighter` | Colors SQL with regular expressions. Keywords come from `config_syntax_list.yaml`, colors from the active profile, and `--#n` blocks and parentheses use a palette generated from a base color. Parenthesis colors are precomputed by `AsyncEditor`. |
| `MyLineNumberArea` | Line-number column of the editor (standard Qt pattern). |
| `MyParamsManager` | `{x}` parameter panel. It remembers the last values used (up to `max-param-memory`) and has a menu to copy and paste as JSON, clear, open and save `.sqlp`. `MyFlowLayout` places the fields one after another and wraps when they do not fit. |
| `MyTooltip` | Floating window with the value of a cell or the last error. It blinks, can be pinned and copied, and closes on its own after 5 s. |
| `MySearchWidget` | Find-and-replace bar inside the editor. It communicates with `plain_text_edit_methods` through signals. |
| `AboutWidget` | "About" window, which loads `About.ui` and `About.html`. It only has links to the GPL, Flaticon and GitHub. |
| `MyTitleBar` | Custom title bar. The export (`bt_export`) and unlink (`bt_unlink`) buttons are connected to `print`: these are features not yet implemented in 1.2.0. |
| `MyTreeView` | Tree of databases and tables, with search and context menus. Clicking a table runs `DESCRIBE`. |
| `MyResultTable` | Results table on top of a Polars `DataFrame`: colors by data type, copying in several formats, sorting and filters. |
| `MyPlainTextEdit` | SQL editor: multi-cursor, autocomplete, reserved shortcuts, mouse and wheel events. |
| `create_menus`, `set_shortcuts`, `tabs_methods` | Menus (including the DSN menu, built with `pyodbc.dataSources()`), shortcuts and tab closing with an unsaved-changes warning. |
| Resources | The `.ui` files are loaded at runtime; there are no absolute paths and no compiled Qt resources. The CSS files receive `resourcesPath` with `/` separators. |

## 2. New problems found

### 🟠 High
1. **Parameters are restored in the wrong tab when the application opens.**
   - When restoring the session, [MainWindow.py:594](src/MyPackages/MainWindow.py#L594) calls `updatePManager((params_manager, dict))`. That function clears the panel of the correct tab, but `addParamToManager` adds the fields to `self.current_pManager`, which at that moment is the panel of the last tab created.
   - Consequence: the fields of all tabs end up in the panel of the last one, and the others remain empty until the text is edited.
   - There is also a debug `print(...)` on line 595.
2. **The numeric filters of the results table can be wrong** ([MyResultTable.py:885](src/MyPackages/MyResultTable.py#L885)).
   - The column is cast to `pl.Float32`, which is only exact up to about 7 digits. An "equal to 123456789" filter on an integer ID can return the wrong rows or none.
   - If the user types something that is not a number, `float(value)` raises an exception that nobody catches.

### 🟡 Medium
3. **Pop-up windows that display text with `<` or `&` incorrectly.** `MyTooltip.setText` passes the text to `setHtml` without escaping it, so values with `<`, `>` or `&` (XML, ODBC errors, comparisons) are shown incorrectly or disappear. In addition, the HTML it generates is malformed (`<div pre-wrap;'>`).
4. **Text filters with special characters.** "Contains" and "Does not contain" use `str.contains` in regular-expression mode. Text with `(`, `[` or `*` raises an error or filters incorrectly.
5. **Slow clipboard copy.** `copyWholeTable`, `copySelectedValue` and the rest iterate over the cells one by one in Python. With 10,000 rows or more the interface freezes.
6. **Filters that never appear.** "Between", "Top 10", "Above/below average" have no text in `filtersTexts`, so the menu treats them as separators. If they were enabled, they would also fail, because `float(value)` runs before the filter type is checked.
7. **The documentation probably does not build** (I did not run it). `docs/source/conf.py` adds `../../../src` to the path, which points outside the repository (`C:\src`), while the `.rst` files import `src.MyPackages.*`. In addition, the stated version is `v1.0.0` and the current one is 1.1.0. On Linux, the `import winreg` would also break it.

### 🟢 Low
8. **`MyLineNumberArea.sizeHint`** uses `self.editor`, an attribute that does not exist (it should be `codeEditor`). It is not called today because the geometry is set manually, so it is a latent bug.
9. **`MySyntaxHighlighter.getParenFormat`:** the line `error_color = bold = ...` overwrites `bold` with a color, so parentheses are always bold, ignoring the profile. The words from `config_syntax_list.yaml` are not escaped when building the regular expression. Multi-line `/* */` comments are only colored on their first line.
10. **`MyPlainTextEdit.mousePressEvent`** contains many debug `print(1)` … `print(10)` calls.
11. **`MyParamsManager`:**
    - Pasting JSON that is not an object (a list, for example) raises `TypeError`.
    - The "Save" action is created but not added to the menu.
12. **`MyTreeView`:**
    - A database with no tables is treated as if it were a table, so it cannot be refreshed on its own.
    - `updateTables` only adds new tables and never removes deleted ones.
    - `saveState` stores indexes of the filtered model that become invalid when the filter changes.
13. **`MyResultTable`:**
    - Copy as filter does not escape single quotes in values.
    - A non-rectangular selection copies the cross product of rows and columns.
    - `self.cellMenu` replaces the method of the same name. It works, but fragilely.
14. **Missing language strings:**
    - `update-app.title4` does not exist, so the MSIX dialog has no title.
    - `sql.query-file` does not exist either; I did not find where it is used.
    - Otherwise, `en-US` and `es-CO` have the same 282 keys and the 5 profiles have the same structure (checked with a script).
15. **`lightenFrame`** uses the `'Clasico'` profile hard-coded. If that profile is renamed, the application fails.
16. **`replaceAll`** does not group the replacements into a single undo step, so Ctrl+Z reverts them one by one.

## 3. Corrections to the previous report
- **Tab shortcuts (previously point 20):** this is not a bug. In i18n, `pt` means "Next tab" and `nt` "Previous tab", and they are used consistently that way. The only thing is that Ctrl+PgUp opens the *next* tab, the opposite of browsers and VS Code. It is a design decision for you to confirm.
- **Search panel:** it does not have the Wayland positioning problem. `setParent(textEditor)` turns it into a child widget of the editor, not an independent window.

## 4. Linux compatibility (resources)
- The `.ui` files set the `Segoe UI` font in `MainWindow.ui` and `UploadLZ.ui`. On Linux Qt substitutes another font; it only changes the appearance.
- There are no absolute paths or Windows-dependent resources in the `.ui` files or the CSS.
- `pyodbc.dataSources()` on Linux depends on unixODBC. If it fails, the menu shows a message, so it is well guarded.

## 5. Priorities
1. 🔴 Make Linux start (`winreg`, `LOCALAPPDATA`) and stop `cleanQ` and `split(';')` from altering SQL.
2. 🟠 pyodbc connection shared across threads, `AsyncEditor` modifying the document from another thread, `AsynTree` error handling, Settings overwritten on update, insecure updater, parameters restored in the wrong tab, and `Float32` filters.
3. 🟡 HTML escaping in pop-up windows, regular-expression filters, slow copy, thread shutdown, outdated documentation and tests.
4. 🟢 Debug leftovers (`print`), latent bugs and minor inconsistencies.

I have not made any change. When you tell me where to start, I will present the plan for that part before touching anything.
