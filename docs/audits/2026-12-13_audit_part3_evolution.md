<!--
Audit preservation file.
- Audit date: 2026-12-13
- Branch analyzed: release/1.3.0 (latest commit: 8e7f036)
- Analysis author: Claude Code (Opus 5.5), at the developer's request, coordinating four
  specialist reviews (software architecture, performance, data engineering and AI,
  correctness and tests). Every finding marked Confirmed was read again in the code by
  the coordinator.
- Nature: static analysis (code reading) only. Neither the application nor the tests were
  run, and nothing was measured. Git status was the same before and after the analysis.
- Content: the report delivered to the developer, translated from Spanish into English
  following the project's language policy (CLAUDE.md, section 1). Its findings were
  registered in the roadmap as LUCK-153 to LUCK-204, with the developer's decisions.
- Note: file links and line numbers refer to commit 8e7f036 and are relative to the
  repository root, not to this folder.
- This report complements 2026-12-02_audit_part1_architecture.md (A1) and
  2026-12-02_audit_part2_pending_modules.md (A2). It does not repeat their findings.
-->

# LUCK Technical Audit — Part 3: Technical State and Product Evolution

## 0. Scope, method and status vocabulary

The audit had two goals. The first was to find real defects that remain after the work of version 1.2.0 (143 of the 149 roadmap tasks were VERIFIED). The second was to evaluate LUCK as a tool for data engineers: architecture, performance, language consistency, public identifiers, data-engineering capabilities, Visual Studio Code integration, AI assistance and tests. It follows `docs/AI/LUCK_EVOLUTION_STRATEGY.md`.

Status of each finding (CLAUDE.md, section 17):

- **Confirmed:** verified by reading the code, with evidence. Not reproduced by running the application unless stated.
- **Needs verification:** a well-founded possibility that needs a test or a measurement.
- **Recommendation:** an improvement or a new capability; not a defect.

Findings already in the roadmap were not reported again. None of the earlier fixes that were read looked regressed.

## 1. Current technical state

- **Quality of defects:** mature. There are 149 tasks, 143 of them VERIFIED, and 872 test functions in unit, sql, export, gui and integration folders. CI runs on `windows-latest` and `ubuntu-24.04`, `xfail_strict` is enabled and no `xfail` is pending. Pending before this audit: LUCK-041, LUCK-101, LUCK-105, LUCK-106 (signing on hold), and LUCK-088 and LUCK-152 IMPLEMENTED.
- **Architecture:** monolithic around `MainWindow`. It receives **161 functions** from 10 `utils` modules (`MainWindow.py:781-967`). Widgets read its state through **159 accesses to `self.parent.<attribute>`** in 17 files, and 20 classes store `self.parent`, hiding `QObject.parent()`. The largest modules are `window_methods.py` (2076 lines), `execute_methods.py` (1878), `MyResultTable.py` (1713), `plain_text_edit_methods.py` (1305) and `MyPlainTextEdit.py` (1237).
- **Product:** tied to Impala and to one organization's conventions. The schema tree runs `SHOW DATABASES` / `SHOW TABLES IN`, and the assistants and templates use `F_ANALISIS`, `proceso.`, `ingestion_*` and "zones LZ". The default DSN shipped is `dsn_impala`.
- **AI:** planned but empty. The AI button of the title bar is disabled and hidden (`MyTitleBar.py:367-371`), its two actions are connected to nothing (`create_menus.py:116-117`), and `utils/ai_methods.py` defines no function.

## 2. Strengths to preserve

1. Secondary threads (execution, metadata, tree) have their own connections and talk to the interface through signals. A query can be stopped or abandoned.
2. A single SQL splitter that respects quotes and comments, shared by the window and the silent mode.
3. Settings are written atomically and merged on version changes. Sessions are JSON plus Arrow IPC, not pickle. Paths go through `AppPaths`; `AdminPolicy` gives administrators control.
4. Polars is the internal format, with `fetch+1` to detect truncation. Clones share buffers, so copy windows do not double the memory.
5. The silent mode is usable today, with exit codes 0, 1, 2, 3 and 130. `runSilent(..., connect=)` takes the connect function as a parameter, which is a pattern worth copying.
6. Tests also guard conventions: i18n keys, docstrings, wiki, `print` calls, silenced exceptions.

## 3. Confirmed defects

| # | Finding | Evidence | Impact | Task |
|---|---|---|---|---|
| C1 | Changing the DSN while a connection is being opened can leave the queries on the previous database. `QThread.start()` does nothing while the thread runs; `run` reads the DSN once; `connectedDSN` reads `prede_dsn` again, so the status bar and the metadata connection show the new DSN B while `self.conn` is on A. | `execute_methods.py:182-189`, `:221-237`; `AsyncConnectionManager.py:66,76` (no login timeout) | SQL, destructive statements included, runs on a database other than the one shown. Not reproduced. | LUCK-153 |
| C2 | `AsyncExecute.run` does not always end with `executionFinished`. `self.conn.cursor()` is outside any `try`, and the worker writes `parent.tabInfo[tab]['fetched']`, which raises `KeyError` if the tab was closed during the query (`closeTab` does not check whether a query runs). | `AsyncExecute.py:193-195`, `:446-450`; `tabs_methods.py` | LUCK stays "working" until the user abandons. LUCK-086 fixed one path of this kind, not the general one. | LUCK-154 |
| C3 | A tab whose title starts with "Log" (for example a file `Logistics.sql`) cannot be closed with its button and is left out of the saved session. The Log tab no longer exists. | `tabs_methods.py:26-29`; `SessionHandler.py:467-470` | A script is lost from the session. | LUCK-155 |
| C4 | `cleanQ` removes every comment, including optimizer hints (`/*+ … */`, `/* +SHUFFLE */`, `-- +BROADCAST`). | `execute_methods.py:620-643` | The query runs with another plan, without warning (Impala, Hive, Spark). | LUCK-156 |
| C5 | Saving a user's `.sql` opens it with `'w'` and writes in place. | `tabs_methods.py:170`, `:196` | A failed write (full disk, network share) loses the original script. | LUCK-157 |
| C6 | CSV and Excel exports are written on the interface thread; Excel goes through `to_pandas()` (a second full copy). | `execute_methods.py:1612-1676` | The window freezes on large results (Excel accepts up to about 1M rows). | LUCK-160 |
| C7 | Closed tabs are never freed: `removeTab` without `deleteLater()`. The page keeps its parent, so the editor, its highlighter, the `PolarsModel` with `ResultDF` and `df_bkp`, and the parameters manager stay alive until LUCK exits. | `tabs_methods.py:41,53,60` | Memory grows over long sessions. Confirm with a test (`findChildren`). | LUCK-158 |
| C8 | Missing parameters: the window refuses to run, while the silent mode warns and runs the statement with `{x}` left as written. | `SilentRun.py:164-168` | Different results for the same script. | LUCK-159 |
| C9 | The schema tree and the assistants only work with Impala or Hive. The portable ODBC catalog functions (`cursor.tables()`, `cursor.columns()`, `getinfo(SQL_DBMS_NAME)`) are never used. | `AsynTree.py:97,107` | With SQL Server, PostgreSQL or SQLite the tree stays empty. | LUCK-164 |
| C10 | The silent mode is not really headless. Importing `execute_methods` loads `QtWidgets`, `MyPlainTextEdit` and `window_methods`; `MyPackages/__init__.py` imports every widget. The Windows build has `console=False`. | `SilentRun.py:27-28`; `execute_methods.py:27-33`; `luck.spec:69` | It limits automation and integration with other tools; no stdout on Windows. | LUCK-167, LUCK-197 |
| C11 | The update check takes `releases[0]` of `/releases`, which includes pre-releases and is ordered by date; `decomposeVersion` raises `ValueError` on tags such as `v1.3.0-rc1`; in the manual check `compareVersion` runs outside the `try`. | `Updater.py:84-91,133`; `window_methods.py:1750,1875` | A wrong version announced, or an error. | LUCK-161 |
| C12 | `checkVersion` assumes three numeric parts and runs outside the `try` of `loadSession`. | `SessionHandler.py:363,742-743` | A malformed version in the session file stops the start. | LUCK-162 |
| C13 | The defaults shipped belong to one environment: `prede_dsn: dsn_impala`, assistants and templates with one organization's tables and zones (a `DROP TABLE … PURGE` template included). | `config_session.yaml:4`; `config_assistant.yaml`; `config_templates.yaml`; `MyTreeView.ingestionCountQuery` | Confusing for other users and other databases. | LUCK-165 |
| C14 | `gc.collect()` runs before every query of the queue: `'data' in locals()` is always true because `data = None` is set first. | `AsyncExecute.py:209,266-268` | A full collection, holding the GIL, per query of a block. | LUCK-163 |

**Design limitations to document (Recommendation, LUCK-166).** Inside quotes, a backslash is always an escape (`findQuotedEnd`, `execute_methods.py:66-69`). That is right for Impala, Hive and MySQL, but wrong for SQL Server, Oracle and PostgreSQL (`'C:\'` never closes). `$$` bodies, nested comments, `#` comments and `GO` batches are not handled. Parameters are replaced as plain text with no quoting (`AsyncExecute.applyParams`, `:16-26`), and `applyParams` has no direct test.

## 4. Needs verification

| # | Hypothesis | How to verify | Task |
|---|---|---|---|
| H1 | The silent mode fails at import on a minimal Linux server without libGL or xkb. | Run `--silent` in a container without the Qt system libraries. | LUCK-167 |
| H2 | `rowsToFrame` infers wrong types: an all-NULL column becomes `pl.Null`; Decimal values with different scales; an int column with one float. | Unit tests with those inputs. | LUCK-176 |
| H3 | The "file" mode (`pl.read_database`, `AsyncExecute.py:473`) and the console path (`rowsToFrame`) give different column types for the same query. | Compare the schemas of both paths on the same data. | LUCK-176 |
| H4 | `tests/gui/test_asyncMetadata.py:155-158` uses 200 ms waits against a 0.4 s idle timeout and may be flaky on slow runners. | Repeat the test under load. | LUCK-172 |
| H5 | `pl.DataFrame.write_excel` (xlsxwriter, no pandas) would allow removing pandas and pyarrow from the start and the package. | Re-test the native Windows crash of LUCK-067, then compare start time and package size. | LUCK-178 |

## 5. Recommended improvements (not defects)

| Recommendation | Impact | Complexity | Risk | Depends on | Benefit | Task |
|---|---|---|---|---|---|---|
| A core without Qt, in steps: (1) the pure SQL helpers in their own module, re-exported so that the current names keep working; (2) lazy package imports; (3) one query runner shared by `AsyncExecute` and `SilentRun`; (4) exports that return results instead of showing `QMessageBox`, run in a worker | High | Low → medium | Low → medium | (1) and (2) nothing; (3) on (1) | Headless tests; a base for profiling, quality checks, the CLI and editor integration | LUCK-167, LUCK-179, LUCK-160 |
| A small application context (settings, i18n, paths) passed to widgets instead of `MainWindow`, one widget at a time | High in the long term | High | Medium | LUCK-179 | Fewer of the 159 coupled accesses | LUCK-180 |
| Coverage in CI (`concurrency = thread`) and hang protection (`faulthandler_timeout`) | Medium | Low | Low | — | Visible gaps; a stuck thread no longer uses the 30-minute job timeout | LUCK-168 |
| An opt-in job against a real ODBC database (SQLite ODBC on Linux) | High | Medium | Low | — | Today every SQL test uses a mocked pyodbc | LUCK-169 |
| Direct tests of `applyParams`, `decomposeVersion`, `compareVersion`; dialect cases of the splitter; use `MainWindow.re_parameters` instead of the 5 copies of the regex in tests | Medium | Low | Low | — | Coverage of C11 and of the parameter substitution | LUCK-170 |
| A performance baseline (simple timings of `rowsToFrame` and `PolarsModel` with about 100k rows) | Medium | Low | Low | — | Needed before any optimization | LUCK-171 |

## 6. Optimization opportunities (none measured)

| Opportunity | Evidence | Complexity / risk | How to measure | Task |
|---|---|---|---|---|
| `PolarsModel.data()` runs `str(self.ResultDF[row, col])` before checking the role; Qt asks for about 8 roles per painted cell. The delegate's `paint` creates `QColor`/`QBrush`/`QPen` objects and reads the settings per cell. `resizeColumnsToContents` measures up to 1000 rows per column. | `MyResultTable.py:531`, `:369-438`, `:1069` | Low / low | 10⁵ calls per role; cProfile of a repaint of 10k × 200 | LUCK-173 |
| Exports in a worker; Excel without the pandas copy | C6, H5 | Medium / medium | 1M × 20 rows, CSV and Excel | LUCK-160, LUCK-178 |
| The typing timer waits 10 ms plus the time of `toPlainText`; each pause runs three passes over the whole document on the interface thread | `MyPlainTextEdit.py:255-268`; `plain_text_edit_methods.py:475,501-515,572` | Low / low | Typing in a 20k-line file | LUCK-174 |
| The tree filter runs on every keystroke | `MyTreeView.py:164-180` | Low / low | About 10k tables | LUCK-175 |
| `rowsToFrame` builds columns in pure Python and lets polars guess the types; `orient='row'` with a schema from `cursor.description` | `AsyncExecute.py:28-35` | Low / medium (types may change) | `tracemalloc` and time, 10k–1M rows | LUCK-176 |
| The highlighter runs 20+ regular expressions per block, 11 of them for `Bloque_i`, and builds an unused `special_format` | `MySyntaxHighlighter.py:277-296` | Low / low | `rehighlight()` of 20k lines | LUCK-177 |
| `gc.collect()` per query (C14) | — | Trivial | A block of 200 small queries | LUCK-163 |

## 7. Language and naming

**Current state.** The Python identifiers are in English and every visible text goes through `i18nNes` (guarded by `test_i18nKeys`). Spanish remains in five comments and in some identifiers and serialized values.

Comments (safe; LUCK-181): `Luck.py:41` "Importación de paquetes propios"; `AsyncEditor.py:132` "avanzar hasta línea correcta"; `MyResultTable.py:1623` and `:1632` "Desconectar acciones previas…", "Conectar acciones…"; `MyTitleBar.py:187` "Mostrar el menú del sistema de Windows"; `MyParamsManager.py:161` "menú" with an accent.

Identifiers and serialized names (report only; the developer decided on 2026-12-13 to rename the low and medium risk ones, the medium ones with compatibility aliases):

| Symbol | Problem | Where it is used | Risk | Task |
|---|---|---|---|---|
| `manuTemplates`, `actionAnalize`, `actionFluffAnalize` | Typos | Internal (5 and 2 uses) | Low | LUCK-182 |
| `showAcercaDe`, `firstConexionSignal` | Spanish | Injected method, signal; tests (`test_asyncMetadata.py:382`, `test_connectionLifecycle.py:41`); A1 | Medium | LUCK-183 |
| Module and class `AsynTree` | Typo | Imports, `tests/sql/test_AsynTree.py`, Sphinx (`MyPackages.AsynTree.rst`), wiki architecture pages | Medium | LUCK-183 |
| i18n keys `wating`, `analize-query1`, `analize-query2` | Typos | Both language files; tests (`test_statusTableMenu.py:25`, `test_statusRerun.py:17`); custom language files of users | Medium | LUCK-183 |
| `prede_dsn`, `prede_font`, `prede_geo`, `worldWrap` | Spanish or typo, **serialized** in the user's settings | User YAML files, `AdminPolicy` | High: not renamed | — |
| Style profile names `Gris oscuro`, `Clasico`, `Clasico duende verde`, `Gris duende verde` | Spanish, **file names and saved values**, shown as they are in every language | User settings, wiki | High: files not renamed; translated display names proposed | LUCK-184 |
| Session JSON keys (`dict_paramsEtl`, `rType`, …), status table columns, CLI options and exit codes, `.sqlp` | Persisted or documented contract | Sessions, wiki, tests | High: not renamed | — |

Other inconsistencies, kept as they are: the setting keys mix `kebab-case`, `snake_case` and `camelCase`; many i18n keys are opaque (`msg0`…`msg15`, `sb1`…`sb11`, `tb1`…`tb12`).

## 8. Proposed capabilities for data engineers

No new dependency is needed for any of them.

| # | Capability | Value | Complexity | Risk | Depends on | Task |
|---|---|---|---|---|---|---|
| F1 | Portable metadata provider: the current Impala SQL when the DBMS is Impala or Hive, ODBC catalog functions otherwise; lazy loading and a cache | Very high | Medium | Medium (slow catalogs) | — | LUCK-164 |
| F1b | Autocompletion with table and column names | High | Medium | Low | LUCK-164 | LUCK-185 |
| F2 | Richer, searchable history: DSN, duration, status, rows; migration in `normalizeHistory` | High | Low–medium | Low (session format) | — | LUCK-186 |
| F3 | Result profiling: null %, distinct, min/max, top values, histogram; partial results stated | High | Low–medium | Low | — | LUCK-187 |
| F4 | Parquet and NDJSON exports (window and silent mode) | Medium | Low | Low | — | LUCK-188 |
| F5 | Data-quality assertions in block headings (`--#assert …`), status in the status table, exit code 4 in silent mode | High | Medium | Medium (`--#` syntax) | — | LUCK-189 |
| F6 | Opt-in typed parameters: `{x:str}`, `{ids:list}`, `{d:date=today-1}` | High | Medium | Medium (the current pattern accepts `:`) | — | LUCK-190 |
| F7 | Assistants and templates by dialect, the current ones as an optional profile | Medium | Medium | Low | — | LUCK-165 |
| F8 | Result diff on key columns | Medium | Medium | Low (memory) | — | LUCK-191 |
| F9 | Plan viewer (EXPLAIN by dialect, Impala warnings) | Medium | Medium | Low | LUCK-164 | LUCK-192 |
| F10 | Local SQL over results and files (`pl.SQLContext`) | Medium | Medium–high | Medium | LUCK-179 | LUCK-193 |
| F11 | One DSN per tab | High | High | High (architecture) | LUCK-153, LUCK-179 | LUCK-194 |
| F12 | Database-to-database copy | Medium | High | High (writes data) | Deferred | LUCK-195 |

## 9. Visual Studio Code integration

LUCK must stay independent of VS Code. The public contract is the command line, the `.sql`/`.sqlp` pair of files and a versioned JSON summary.

What exists: `--silent`, `--path`, `--dsn`, `--params` (a JSON object), `--output` (a CSV per statement), `--log`, `--debug`; exit codes 0, 1, 2, 3 and 130 (`SilentRun.py:31-35`); argument checks in `Luck.py:236-262`; progress lines through `say`.

What is missing: stdout on the Windows build (`console=False`; `Luck.py:623-625` sends the output to devnull); machine-readable output; the `.sqlp` companion file in silent mode; a way to list or test DSNs; "open this file" in a running LUCK.

| Stage | Content | Complexity | Risk | Depends on | Task |
|---|---|---|---|---|---|
| 0 | Lazy imports; SQL helpers outside the interface modules (C10) | Low | Low | — | LUCK-167 |
| 1 | Extend the CLI without changing current options: `--params-file`, `--format`, `--summary` (JSON per statement), `--list-dsn`, `--check-dsn`; missing parameters refused (C8) | Low–medium | Low | LUCK-159 | LUCK-196 |
| 2 | Console executable in the same PyInstaller bundle | Medium | Medium (signing, as LUCK-105) | LUCK-196 | LUCK-197 |
| 3 | Thin VS Code extension: run the active file through the CLI, show the summary, open the outputs, map errors to lines | Medium | Low | LUCK-196, LUCK-197 | LUCK-198 |
| 4 | "Open in LUCK": positional file argument and single instance with `QLocalServer` | Medium | Medium | — | LUCK-199 |
| 5 | Local JSON-RPC or LSP-like service: deferred until the core exists; it opens a local socket and needs a security review | High | High | LUCK-179 | LUCK-200 |

## 10. AI assistance

**Without AI first (LUCK-201):** deterministic query review: `SELECT *`, no partition filter, a JOIN without a condition, DML without WHERE. It is useful, with no privacy risk.

**With AI, from most useful and safe:**
1. Error diagnosis: the query and the driver error, with its `^`.
2. SQL explanation.
3. Natural language to SQL with schema context (needs LUCK-164).
4. Table documentation.
5. Data-quality rule suggestions (with LUCK-187 and LUCK-189).

**Recommended architecture (LUCK-202, LUCK-203, LUCK-204):**
- An `AiProvider` interface run in a QThread. First implementation: OpenAI-compatible HTTP, which covers Ollama, the llama.cpp server, LM Studio, vLLM and corporate gateways, with the existing `requests` + `truststore`. No vendor SDK.
- Off by default, lockable by an administrator. `AdminPolicy` only resolves integers today (`resolveInt`); it needs booleans, choices and lists for `ai-enabled`, `ai-local-only`, `ai-allowed-endpoints` and `ai-max-context-level`.
- Context levels: 0 nothing; 1 query and error; 2 plus the names and types of the tables and columns referenced; 3 plus statistics or sample rows (off unless requested).
- Redaction: never DSN names, host names, file paths or parameter values. A preview shows the exact payload and the endpoint.
- API keys only from an environment variable or the system keychain (`keyring` would be a new dependency to evaluate); never in YAML, sessions, backups or logs.
- Prompt injection: column comments, cell values and SQL comments may carry instructions. The answer is never run automatically: it is inserted as a suggestion, DDL and DML are flagged, and there is no tool calling in the first version.
- `PRIVACY-POLICY.md` and the privacy pages of the wiki promise that LUCK only connects to the internet for the update check: any change needs the developer's explicit authorization (CLAUDE.md, section 11).

## 11. Proposed order (phases)

| Phase | Content | Tasks |
|---|---|---|
| A — Correctness | DSN race, guaranteed end of the query thread, "Log" tabs, atomic save of scripts, optimizer hints, closed tabs freed, missing parameters in silent mode | LUCK-153 to LUCK-159 |
| B — Tests as an enabler | Coverage and hang protection, real ODBC database, missing direct tests, performance baseline, possible flaky test | LUCK-168 to LUCK-172 |
| C — Responsiveness | Exports in a worker, results table rendering, editor, tree filter, `rowsToFrame`, highlighter, `gc.collect`, update check, session version, Excel without pandas | LUCK-160 to LUCK-163, LUCK-173 to LUCK-178 |
| D — Foundations | Headless silent mode and SQL helpers, shared query runner, application context, documented SQL limitations | LUCK-166, LUCK-167, LUCK-179, LUCK-180 |
| E — Data-engineering capabilities | Portable metadata, optional organization profile, autocompletion, history, profiling, exports, assertions, typed parameters, diff, plans, local SQL, DSN per tab, copy between databases | LUCK-164, LUCK-165, LUCK-185 to LUCK-195 |
| F — Automation and VS Code | CLI, console executable, extension, open in LUCK, local service | LUCK-196 to LUCK-200 |
| G — AI | Deterministic review, administrator policy, opt-in AI, schema context | LUCK-201 to LUCK-204 |
| Language | Comments, low and medium risk renames, profile display names | LUCK-181 to LUCK-184 |

## 12. Decisions of the developer (2026-12-13)

1. Register the proposed roadmap with the existing nomenclature, complemented where needed.
2. The silent mode must refuse to run with missing parameters, following the rules of the window (LUCK-159).
3. The organization-specific assistants, templates and default DSN become an optional profile (LUCK-165).
4. Rename the low risk identifiers, and the medium risk ones with compatibility aliases (LUCK-182, LUCK-183). The high risk ones (serialized keys and values, CLI, session format) are not renamed.
5. Nothing is started yet: the findings are registered and documented first.
