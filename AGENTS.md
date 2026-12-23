# t3-code-overlay

Read [README.md](README.md) for what this repo does and how it is built.

## 1. Record the user's decisions and their reasons

Every new task goes through the `/grill-with-docs` flow. That skill cannot be started by an agent, so run the two it combines: `grilling` to settle the open decisions with the user, and `domain-modeling` to write them down as the answers come.

- The reason is the point of the record. Write why the user decided so, in their terms. If they gave no reason, ask for it; do not make one up.
- Record only what the user decided or explicitly confirmed. An agent's own choice or recommendation is not a decision.
- `domain-modeling` defines when a decision deserves an ADR and what the ADR looks like. Only the file name differs: use the format below instead of sequential numbers.
- If the task leaves nothing to decide, skip the questions and the ADR.

File name: `docs/adr/yyyyMMdd-HHmm-<descriptive-slug>.md`, with the local date and time of the decision. The slug may be long: the name alone must tell what the decision is about.

- Good: `20261223-1830-hotkeys-switch-the-sidebar-filter-and-keep-the-open-thread.md`
- Bad: `20261223-1830-hotkeys.md`

When a decision changes, write a new ADR and mark the old one as superseded by it.

## 2. Keep commits concise

A commit message is one short line that says what changed. No body and no trailers, including `Co-Authored-By` and other AI attribution.

- Good: `feat: add project switch hotkeys`
- Bad: `update files`

## 3. Keep personal data out of the repo

This repo is public. Nothing in it may identify the user or describe their setup: code, docs, ADRs, commit messages and screenshots included.

- No names, emails, account names, employer or client names.
- No home folder paths, host names, IP addresses, or names of the user's projects and threads. Use neutral examples such as `/path/to/t3-code-overlay`.
- No tokens, pairing links or other secrets.
- Write "the user" when a doc needs to mention them.

Check the diff for this before every commit.

## 4. Tag supported T3 Code versions

- Put the tag `t3-<version>`, for example `t3-0.1.17`, on the first commit that supports that T3 Code version. Every later commit supports it too, until the next tag.
- Check every mod in that T3 Code version before you tag. The nearest tag turns the mods on without asking.
- One tag per T3 Code version. Never move or delete a pushed tag.

## 5. Push only finished work to `main`

Installed copies with auto-update pull `main` by themselves, so every push reaches people within hours. Keep unfinished work on another branch.
