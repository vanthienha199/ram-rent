# Security

**Found a problem?** Please use [a private report](https://github.com/vanthienha199/ram-rent/security/advisories/new) and not a public issue. Tell us what you did and what happened. This is a small project without a bounty.

## What ram-rent may do

- Read the list of running programs, their memory, and where they are on the disk. On macOS with `top` and `footprint`, on Linux from `/proc`, on Windows with one PowerShell question.
- Compare the start arguments of programs with short fixed patterns, to find coding agents, MCP helpers and browser engines. On macOS these are your own programs only. On Linux and Windows they are all programs whose arguments the system lets you read. Arguments can hold passwords, so they are never printed, saved or put into `--json`.
- Save a picture in the folder you name. It uses `qlmanage` and `sips` on macOS, or a drawing tool that is already there on Linux.
- Ask one app to quit, and only after a person at the keyboard typed `y`.
- Use a temporary folder and remove it again.

## What it never does

- It never asks for a password and never needs `sudo`.
- It never forces a program to stop. It never asks the system, coding agents or the terminal you type in to quit. An app you do ask to quit may close what runs inside it.
- It has no network code. The price list is a file in this repository.
- An app that is not on the public list in `ramrent/data/apps.csv` never gets its name into a picture. `--no-names` leaves out all of them.

These points are checked in [tests/test_package.py](tests/test_package.py), [tests/test_tenants.py](tests/test_tenants.py) and [tests/test_cli.py](tests/test_cli.py).

## How it gets to you

`npx github:vanthienha199/ram-rent` runs the newest code of the main branch. The package has no dependencies and no install script. `install.sh` downloads one archive over HTTPS and checks its SHA-256 before it unpacks anything. The checksum is in the script itself, so it helps against a damaged download, not against somebody who takes over the GitHub account. If that worries you, clone the repository, read the code and run `scripts/ram-rent`.
