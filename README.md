# t3-code-overlay

Small mods for the official T3 Code desktop app on macOS.

## Install

1. Clone this repo and run `python3 build.py` in its folder.
2. In T3 Code, open **View → Use Custom Frontend…** and paste the printed path.

## How it works

![build.py takes a copy of the T3 Code interface and adds the scripts from the mods folder. T3 Code opens the result instead of its own interface.](docs/images/how-it-works.svg)

## Mods

- **[Switch projects](mods/project-switch.js)** with <kbd>⌥</kbd> <kbd>⌘</kbd> <kbd>[</kbd> and <kbd>⌥</kbd> <kbd>⌘</kbd> <kbd>]</kbd>, while your open thread stays put.
- **[Session usage](mods/session-usage.js)** shows the limits of every account your chat and its subagents used, right in the thread panel.

## Adding a mod

Put a `.js` file in `mods/`, run `python3 build.py` and add a line to the list above. If it has to change T3 Code itself, add a `.patch.json` with the same name, like [`session-usage`](mods/session-usage.patch.json) does.

Mods have full access to T3 Code, including your threads and agents. Only add scripts you have read.

## Uninstall

Choose **View → Restore Bundled Frontend** and run `python3 build.py --uninstall`.
