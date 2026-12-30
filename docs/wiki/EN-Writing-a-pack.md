# Writing a pack for an organization

[Home](Home) · [Español](ES-Escribir-un-paquete)

A pack gives LUCK the assistants, templates, autocompletion words, data source names and options of an organization, or of one of its areas. It is a folder with text files: it cannot have programs, must never have passwords, and nothing of it runs until the user chooses it.

## The files

```
packs
├── acme
│   ├── pack.yaml
│   ├── config_assistant.yaml
│   ├── config_templates.yaml
│   ├── config_autocomplete_list.yaml
│   └── data-sources.yaml
└── acme-finance
    ├── pack.yaml
    └── config_assistant.yaml
```

Only `pack.yaml` is needed; a pack has the other files that it uses. This is the one of an organization:

```yaml
# packs/acme/pack.yaml
id: acme
name: Acme
version: 1.0.0
format: 1
tree-assistants:
- Sales by month
date-columns: [load_year, load_month, load_day]
options:
  history-rows: 500
  query-review-rules: [dml-without-where, drop-or-truncate, select-star]
  style-profile: monokai
help:
  contact: Data team, extension 12
  links:
  - name: Guide of the warehouse
    url: https://intranet.acme.example/warehouse
```

```yaml
# packs/acme/config_assistant.yaml
Sales by month: SELECT load_year, load_month, COUNT(1) FROM {table} GROUP BY 1, 2 ORDER BY 1 DESC, 2 DESC
```

```yaml
# packs/acme/config_templates.yaml
Sales of a month: |-
  SELECT *
  FROM sales
  WHERE load_year = {load_year} AND load_month = {load_month}
```

```yaml
# packs/acme/config_autocomplete_list.yaml
levelOne:
- sales
- customers
```

```yaml
# packs/acme/data-sources.yaml
dsn_warehouse:
  name: Warehouse
  color: "#EB5757"
  confirm-changes: true
```

And the one of an area, which adds to it:

```yaml
# packs/acme-finance/pack.yaml
id: acme-finance
name: Finance
version: 1.0.0
format: 1
extends: acme
```

```yaml
# packs/acme-finance/config_assistant.yaml
Unpaid invoices: SELECT * FROM {table} WHERE paid_date IS NULL
```

- `id` is the name of the folder, in lowercase letters, numbers and hyphens. `format` is `1`.
- `extends` is only for an area, and names the pack of its organization.
- `luck-min` can say the oldest version of LUCK that can use the pack.
- `version` is for people: raise it with each change. **Help** > **About** shows it.

## Assistants, templates and words

They are written like the files of the `Settings` folder of a user. An assistant uses `{table}` for the table of the cursor, and a name between braces, such as `{load_year}`, is a [parameter](EN-Parameters).

`tree-assistants` adds assistants to the menu of a table of the tree, which runs them at once, so only a query that reads is offered there. `date-columns` goes from the longest period to the shortest: the assistant `Count by ingestion` counts the rows by the ones that the table has.

## Data sources

`data-sources.yaml` describes the data sources by the name of their DSN. It does not create them.

- `name` is shown alone in the status bar, whose tooltip also has the DSN, and with the DSN in **Select DSN** and in the tooltip of the tabs. Give each data source a name of its own: when two have the same one, the status bar adds the DSN. A very long one is cut there. `color` is the one of its square. Choose the words and the colors that your users know, such as `Sales - live` in red. The tabs show their square only when they use more than one data source.
- With `confirm-changes: true`, LUCK asks before it runs a query that may change data there, also when the user turned off the review of the queries. It is useful in a data source where a mistake is expensive. LUCK decides it by the text of the query, so it does not replace the permissions of the database; the [silent mode](EN-Silent-mode) does not ask. The user cannot turn it off, and an area keeps the value of its organization unless it writes another one.

## Options

The `options` that a pack can give are `query-review-rules`, `query-review-confirm`, `login-timeout`, `query-queue-limit`, `history-rows`, `schedule-enabled`, `schedule-max-attempts`, `keep-awake-enabled`, `moon-chase-enabled` and `tree-update-in`, as in [Other settings](EN-Settings#other-settings), and also `fetch-limit` (the rows a query brings) and `style-profile` (the file name of the profile: `classic`, `classic-green-goblin`, `gray-green-goblin`, `dark-gray` or `monokai`). They are the first value: users can change them. To fix one, the administrator writes it under `locked` in `policy.yaml`, when it is one of the options that the policy accepts.

## Help

`help` adds to the menu **Help** who to ask in the organization (`contact`, plain text) and up to ten `links`, each one with its `name` and its `url`, which has to start with `https://`. The pointer over a link shows its address, and LUCK opens it in the browser only when the user chooses it. An area adds its links to the ones of its organization, and its contact replaces that one.

## Checking the pack

```
Luck-cli --check-pack packs/acme
```

It says what the pack has, every problem for which LUCK would not use it, and what is probably a mistake, such as something that looks like a password. On Linux and from the source code, use `Luck --check-pack` or `python src/Luck.py --check-pack`. To check an area, keep the folder of its organization next to it.

## Installing it

A user can import it, without an administrator: compress the folder of the pack, or the one of the organization together with the ones of its areas, in a `.zip` file, and choose it in **Settings** > **Organization pack** > **Import a pack...**. LUCK shows its content, checks it, asks which one to use when there are several, and restarts. The same menu changes the pack or removes it.

For every user of a computer, an administrator:

1. Copies the folders to `%ProgramData%\Luck\packs` on Windows or `/etc/luck/packs` on Linux, where only administrators should be able to write.
2. Writes the one to use in `policy.yaml`, in the folder above: the area, when there is one.

```yaml
settings-pack:
  value: acme-finance
  user-can-change: no
```

With `user-can-change: yes`, users can choose another one. The [administrator guide](EN-Administrator-guide) explains the whole file. A pack of the administrator is always used instead of an imported one with the same `id`.

LUCK reads the pack at each start, so to update it, replace the folder; an imported one is updated by importing the new file. An organization can also build LUCK with its pack inside: `python packaging/build.py --pack packs/acme --pack packs/acme-finance` includes both and uses the last one, unless `policy.yaml` names another. Keep the packs in a private repository of the organization, and never in a public one: they have the names of its databases.

## What the user sees

Each level completes or replaces the previous one: LUCK, its default pack, the organization, the area, and the user. What a user adds, changes or removes is always kept. What they leave as it was follows the updates of the pack; without the pack, its items go away. An assistant or a template with an empty value removes the one of the previous levels.

If the pack cannot be used, LUCK keeps the settings it had and tells the user once.

---

[← Administrator guide](EN-Administrator-guide) · [Home](Home) · [Troubleshooting and privacy →](EN-Troubleshooting-and-privacy)
