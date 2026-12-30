# Security policy

## Supported versions

Only the [latest version](https://github.com/jlondohi/Luck/releases/latest) of LUCK gets security fixes.

## Reporting a problem

Do not open a public issue. Use the
[private report](https://github.com/jlondohi/Luck/security/advisories/new) of GitHub, which only the
maintainer can read. You can write in English or in Spanish. Say:

- the version of LUCK, your system and your ODBC driver;
- what an attacker could do, and the steps to reproduce it;
- if you know it, what would correct it.

Never include real data, connection strings, passwords or the names of your databases.

LUCK is maintained by one person, so an answer can take some days. A confirmed problem is corrected
in a new version, whose notes name you if you want.

## What to know

- LUCK keeps no password: they belong to the DSN and its driver. A DSN that stores one keeps it out of
  LUCK, on your computer.
- LUCK runs the SQL that you write, with the permissions of the user of the DSN. The review before
  running and the confirmations of an organization help a person; they are not an access control.
- The scripts, the sessions with their results, the history and the logs are kept on your computer
  without encryption.
- The packages of Windows are not code-signed yet. Download them only from the releases page, and check
  them with `SHA256SUMS.txt`.
