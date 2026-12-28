# TandemTerminal

TandemTerminal opens a live, searchable log of commands and their output in your browser. You can use it yourself or with a coding assistant that has terminal access. It works on your computer alone or with a second machine connected over SSH.

TandemTerminal records only the commands you run through its launcher. It doesn't monitor your shell, editor or chats. Each command starts in a fresh process, so changing folders in one command won't affect the next. Local commands start in your current folder. Remote commands start in the SSH account's default folder.

## Why use TandemTerminal?

- **See what your assistant ran.** Each command stays with its output. If a chat gives you only a summary, you can reopen the log offline and search for the details.
- **Follow a task across machines.** Watch a build on your computer and a test on a remote machine in one timeline. Timestamps and machine labels show what ran where. Filter for warnings and errors to find what went wrong.
- **Expandable theme framework.** Build on any of the 29 themes in the full version or create your own. Change the colors, fonts, layout and artwork without changing how commands run or how the log is saved.

## Try it in a minute

You need **Python 3.10 or newer** and a local shell. No account, AI service, server, virtual machine or pip packages are required. Extract the entire folder first. Open a terminal there and use your Python command in place of `python` below (often `py -3` on Windows or `python3` on macOS and Linux).

```text
python scripts/terminal.py doctor
python scripts/terminal.py start ../tandem-example "First session"
python scripts/terminal.py local ../tandem-example "echo Hello from TandemTerminal"
python scripts/terminal.py section ../tandem-example "Next steps"
python scripts/terminal.py finish ../tandem-example
```

Open the HTML path printed by `start` to watch live, or by `finish` to review the saved session. Expect a timestamp, a Local entry, the greeting and a Saved indicator. Keep `TandemTerminal.html` and `TandemTerminal.js` together. Start each new session in a **new folder**, outside your source repository. Change the example folder name before running it again.

## Ask an existing chat to set it up

Open this folder in a tool that can read local files and run commands. Paste the following into the chat.

> Set up TandemTerminal from this folder for local use on this machine. Read README.md and docs/SETUP.md, find a working Python 3.10+ and local shell, and run doctor. Start a fresh session outside the checkout, record a harmless greeting, finish it and verify the saved output. Give me the local HTML path and a reusable command for this workspace. Keep my existing project instructions intact. Ask before installing missing software, editing shared settings, enabling SSH or publishing anything. Never log credentials.

For ongoing use, see [the setup guide](docs/SETUP.md) for a reusable workspace rule, examples for Copilot, Cursor and Codex, optional SSH and troubleshooting. You can also run the same commands in a regular terminal.

## What is included

- **Core** ships the Matrix viewer with search, source and alert filters, timestamps, copy and follow controls.
- **Full checkout** adds the theme picker, saved preferences, offline artwork and credits. Run `python scripts/terminal.py theme list` to see what your copy contains.
- **Local commands** use PowerShell on Windows or `sh` on Unix by default. The optional PowerShell wrapper is `scripts/terminal.ps1`.
- **Guest commands** require an explicitly configured, trusted SSH alias and Bash on the remote system. Local work requires no guest.

## Before using real data

Treat every session as private. Commands, output, timestamps and possibly the remote address are stored as readable text. Pattern-based masking can miss secrets. Avoid credential prompts, private keys, tokens and commands that dump the environment. Review logs before sharing. Open only trusted HTML and JavaScript pairs. See [publication notes](docs/PUBLICATION.md) before distributing source, history or artwork.

## Check a change

Run `python -B -m unittest discover -s tests -v` from the root. Tests use disposable folders. The full checkout also has `node tests/themes.cjs` and an optional `--browser` mode. See [testing](docs/SETUP.md#testing) for prerequisites.
