# TandemTerminal

TandemTerminal shows you a live, searchable log of commands and their output in your browser. Use it on your own or with a coding assistant that has terminal access. You can also connect a second machine over SSH.

Each command runs in a fresh shell, so changing folders in one command won't affect the next. Local commands start in your current folder. Remote commands start in the SSH account's default folder.

**What gets recorded?** Only commands run through the launcher, their output, timestamps, machine labels and any section titles you add. TandemTerminal doesn't monitor your other terminals, editor or chats.

## Why use TandemTerminal?

- **See what your assistant ran.** Each command stays with its output. If a chat gives you only a summary, you can reopen the log offline and search for the details.
- **Follow a task across machines.** Watch a build on your computer and a test on a remote machine in one timeline. Timestamps and machine labels show what ran where. Filter for warnings and errors to find what went wrong.
- **Expandable theme framework.** Build on any of the 29 themes in the full version or create your own. Change the colors, fonts, layout and artwork without changing how commands run or how the log is saved.

## When to use it

Suppose your assistant builds a website on your computer, then tests it on a server. The build succeeds, but a logo is missing. Open **All** to follow both machines, **Commands** to check what the assistant ran, or **Alerts** to find the missing file.

<!-- theme-pack:start -->
![Sample session in Matrix. The local build succeeds in blue, then the remote check reports a missing logo in green.](docs/screenshots/timeline.png)
<!-- theme-pack:end -->

## Try it in a minute

You need **Python 3.10 or newer** and a local shell. No account, AI service, server, virtual machine or pip packages are required. Extract the entire folder first. Open a terminal there and use your Python command in place of `python` below (often `py -3` on Windows or `python3` on macOS and Linux).

```text
python scripts/terminal.py doctor
python scripts/terminal.py start ../tandem-example "First session"
python scripts/terminal.py local ../tandem-example "echo Hello from TandemTerminal"
python scripts/terminal.py section ../tandem-example "Next steps"
python scripts/terminal.py finish ../tandem-example
```

Open the HTML file printed by `start` to watch live or by `finish` to review the session. **You should see** a timestamped local greeting and a **Saved** indicator after the last step.

Keep `TandemTerminal.html` and `TandemTerminal.js` together. Use `section` for the next step in a live session. Once you run `finish`, the launcher won't write to that session again. Start each new session in a **new folder** outside your repository.

## Ask an existing chat to set it up

Open this folder in a tool that can read local files and run commands. Paste the following into the chat.

> Set up TandemTerminal from this folder for local use on this machine. Read README.md and docs/SETUP.md, find a working Python 3.10+ and local shell, and run doctor. Start a fresh session outside the checkout, record a harmless greeting, finish it and verify the saved output. Give me the local HTML path and a reusable command for this workspace. Keep my existing project instructions intact. Ask before installing missing software, editing shared settings, enabling SSH or publishing anything. Never log credentials.

For ongoing use, see [the setup guide](docs/SETUP.md) for a reusable workspace rule, examples for Copilot, Cursor and Codex, optional SSH and troubleshooting. You can also run the same commands in a regular terminal.

## Viewer controls

| Control | What it does |
| --- | --- |
| ![All](docs/screenshots/all.png) | Show commands, output and section headings that match the current filters. |
| ![Commands](docs/screenshots/commands.png) | Hide the output so you can review just the commands. |
| ![Alerts](docs/screenshots/alerts.png) | Show detected warnings, errors and unsuccessful exit codes. |
| ![Source](docs/screenshots/source.png) | Choose your computer, the remote machine or both. |
| ![Full history](docs/screenshots/range.png) | Switch between the whole session, the latest batch and earlier entries. |
| ![Search](docs/screenshots/search.png) | Find text or a timestamp. Press `/` to search and `Esc` to clear it. |
| ![Copy](docs/screenshots/copy.png) | Copy all matching lines with their timestamps. Filter first to copy just the errors. |
| ![Follow](docs/screenshots/follow.png) | Stay at the newest output. Scroll up to pause, then select **Follow** to catch up. |

<!-- theme-pack:start -->
| Full version | What it does |
| --- | --- |
| ![Theme](docs/screenshots/theme.png) | Open the theme list. Choose a design to change the look of the current session. |
| ![Save default](docs/screenshots/save-default.png) | Remember the theme for future sessions in this browser profile. |
| ![Artwork credits](docs/screenshots/credits.png) | View artwork credits and links to the original sources. |
| ![Close](docs/screenshots/close.png) | Close the credits and return to the log. |

## Theme examples

Compare the same build and test in three themes. Select a screenshot to see it at full size.

| Matrix | Desktop ’95 | NERV · MAGI |
| :---: | :---: | :---: |
| [![Matrix with green and blue text on a black terminal](docs/screenshots/matrix.png)](docs/screenshots/matrix.png) | [![Desktop ’95 with a silver toolbar and teal window frame](docs/screenshots/desktop-95.png)](docs/screenshots/desktop-95.png) | [![NERV with a red MAGI header and amber controls](docs/screenshots/nerv.png)](docs/screenshots/nerv.png) |
<!-- theme-pack:end -->

## What is included

- **Core** ships the Matrix viewer with search, source and alert filters, timestamps, copy and follow controls.
- **Full checkout** adds the theme picker, saved preferences, offline artwork and credits. Run `python scripts/terminal.py theme list` to see what your copy contains.
- **Local commands** use PowerShell on Windows or `sh` on Unix by default. The optional PowerShell wrapper is `scripts/terminal.ps1`.
- **Guest commands** require an explicitly configured, trusted SSH alias and Bash on the remote system. Local work requires no guest.

## Local privacy and sharing

**TandemTerminal saves logs in the folder you choose and doesn't upload them.** Choose a private folder outside cloud sync if you want the files to stay on this computer. When you use SSH, the remote machine receives the commands you send it.

Session files contain readable text and may include a remote address. Automatic masking can miss secrets. Keep passwords, keys and tokens out of commands and output. Review the files before sharing and open only trusted HTML and JavaScript pairs. See [publication notes](docs/PUBLICATION.md) before distributing source, history or artwork.

## Check a change

Run `python -B -m unittest discover -s tests -v` from the root. Tests use disposable folders. The full checkout also has `node tests/themes.cjs` and an optional `--browser` mode. See [testing](docs/SETUP.md#testing) for prerequisites.
