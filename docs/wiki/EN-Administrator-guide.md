# Administrator guide

[Home](Home) · [Español](ES-Guia-para-administradores)

How to install LUCK for the users of an organization, choose its settings and give them the assistants and the data source names of the organization. A person who uses LUCK on their own computer does not need any of this.

## In short

1. Install LUCK and the ODBC driver on each computer.
2. Take `admin/policy.yaml` from the folder of LUCK and change what you need.
3. Check it: `Luck-cli.exe --check-policy policy.yaml`.
4. Copy it to each computer, with the pack of your organization if it has one, in the folder of LUCK for administrators.

| | Windows | Linux |
|---|---|---|
| Policy | `C:\ProgramData\Luck\policy.yaml` | `/etc/luck/policy.yaml` |
| Packs | `C:\ProgramData\Luck\packs` | `/etc/luck/packs` |

`C:\ProgramData` is a hidden folder: write its path in the address bar of the file explorer. LUCK never creates nor writes these files.

## Installing LUCK

LUCK needs no installer: extract it to a folder where users can read and not write, such as `C:\Program Files\Luck` or `/opt/luck`. The settings, the sessions and the logs of each user go to their own folder (see [Installation](EN-Installation#where-luck-keeps-your-data)). The Windows build is not code-signed yet: where only signed programs are allowed, you have to allow it.

LUCK connects only to the [ODBC data sources](EN-ODBC-data-sources) that exist on the computer. Create them as system DSNs to give them to every user.

To update LUCK, replace its folder. The settings of the users are kept, and your policy file is still valid: a setting that it does not have takes the value of LUCK.

## The policy file

`admin/policy.yaml` has every setting that you can choose, with an explanation, the values that it accepts and the value of LUCK. As it comes, it changes nothing. Each setting has two lines:

```yaml
login-timeout:
  value: 0
  user-can-change: yes
```

| You want | Change |
|---|---|
| To leave the setting as it is | Nothing |
| To propose another value, which each user can change | `value` |
| To set a value that nobody can change | `value`, and `user-can-change: no` |
| To keep the value of LUCK so that nobody can change it | Only `user-can-change: no` |

A proposed value reaches also the users who already have LUCK, unless they chose another one. When you change it later, or take it away, they follow it too. A setting left as it was follows the value of each version of LUCK.

You can delete the settings that you do not change, or keep the whole file.

### The settings

| Setting | Value of LUCK | What it does |
|---|---|---|
| `settings-pack` | none | The [pack](#the-pack-of-the-organization) of the organization or of the area |
| `default-pack` | `true` | Uses the assistants and templates of LUCK for tables with ingestion dates |
| `query-review-rules` | three rules | The rules of the [review before a query runs](EN-Editor-and-queries#review-before-running) |
| `query-review-confirm` | `true` | Asks before running a query with a finding of the review |
| `login-timeout` | 0 | Seconds that a connection waits, up to 3600; 0 leaves it to the driver |
| `history-rows` | 100 | Rows of the query history, 1 to 10000 |
| `schedule-enabled` | `true` | Allows [scheduling a run](EN-Editor-and-queries#scheduling-a-run) |
| `schedule-max-attempts` | 3 | Most attempts of a scheduled run, 1 to 10 |
| `update-check-days` | 0 | Days between two checks for a new version, up to 365; 0 turns them off |
| `single-instance` | `true` | One window of LUCK for each user |
| `keep-awake-enabled` | `true` | Offers to [keep the computer awake](EN-Settings#keeping-the-computer-awake) |
| `moon-chase-enabled` | `true` | Offers the animation of Luck |
| `log-max-mb` | 5 | Size of the debug log, 1 to 100 MB |
| `log-backup-count` | 3 | Older debug log files, 1 to 20 |

### An example

An organization sets its pack and the review of the queries, and proposes a limit for the connections:

```yaml
settings-pack:
  value: acme
  user-can-change: no

query-review-confirm:
  value: true
  user-can-change: no

login-timeout:
  value: 30
  user-can-change: yes
```

## Checking it

`Luck-cli.exe --check-policy policy.yaml` (on Linux, `./Luck --check-policy policy.yaml`) says what the file sets, what it proposes and what is wrong, such as a name with a mistake or a value out of its limits:

```
The user cannot change:
  settings-pack: acme
  query-review-confirm: true
Proposed, the user can change:
  login-timeout: 30
LUCK can use the policy.
```

It ends with code 0 when the file is right and 2 when it has problems. Without a file, it checks the one of the computer, to see whether it arrived. LUCK ignores a setting with a problem and uses the others; it always starts.

## Giving it to the users

Copy the folder with `policy.yaml` and `packs` to every computer with the tool that you already use, such as Intune, Configuration Manager, a group policy or Ansible. For example, on Windows, as an administrator:

```
robocopy "\\server\software\Luck-policy" "C:\ProgramData\Luck" /E
icacls "C:\ProgramData\Luck" /inheritance:r /grant "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-545:(OI)(CI)RX"
```

The second line lets only the administrators and the system write there. It matters: a user who can write in that folder can change the policy. On Linux, the files belong to `root` and the others only read them.

LUCK reads the files when it starts: a change arrives the next time that each user opens it.

## The pack of the organization

A pack gives the users the assistants, the templates, the autocompletion words, the names and colors of the data sources, and the help of your organization or of an area. [Writing a pack for an organization](EN-Writing-a-pack) explains how to make one.

1. Check it: `Luck-cli.exe --check-pack packs/acme`.
2. Copy its folder to `packs`, next to `policy.yaml`. For an area, copy also the one of its organization.
3. Write its `id` in `settings-pack`.

When the user cannot change it, **Settings** > **Organization pack** shows it with the line **Set by the administrator**.

## What the policy does not do

It is not a security barrier of the database: the permissions are the ones of the data source and its user. The review of a query warns about a mistake, and the user can go on.

LUCK never sends the policy, the packs nor any data of the users. The debug log of each user (`Logs/Luck-Debug.log`) says where the value of some settings comes from and names the problems of the policy.

## The former sections

The files with the sections `locked` and `defaults` still work: what is in `locked` cannot be changed, and what is in `defaults` is proposed. Use the new form for a new file.

---

[← Menu reference](EN-Menu-reference) · [Home](Home) · [Writing a pack for an organization →](EN-Writing-a-pack)
