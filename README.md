# t3-code-overlay

Small mods for the official T3 Code desktop app on macOS. The app itself is not modified: `build.py` copies its bundled frontend, adds every script from `mods/`, and T3 Code loads the result as a custom frontend.

## Install

1. Run `python3 build.py`.
2. In T3 Code, open View → Use Custom Frontend… and enter the full path to the `frontend` folder.

To go back, use View → Restore Bundled Frontend.

Run `python3 build.py` again after every T3 Code update and after every change in `mods/`. An old frontend stays in use until you do.

## Mods

| File | What it does |
|---|---|
| `mods/project-switch.js` | `⌥⌘]` and `⌥⌘[` switch the sidebar project filter to the next or previous project |

Tested with T3 Code 0.1.17.

## Adding a mod

Put one `.js` file per mod in `mods/`. Scripts load in alphabetical order, before the app starts, with the full rights of the T3 Code window. Do not add scripts you have not read.

`frontend/` is a copy of T3 Code and is not committed.
