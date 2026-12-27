# SYSLOG

This historical version records Windows commands and optional Bash sessions. Set TANDEM_SSH_HOST to a trusted SSH alias for remote work.

## Using the terminal

The [skill guide](SKILL.md) covers starting, recording and saving sessions. The [PowerShell launcher](scripts/terminal.ps1) calls the [Python writer](scripts/terminal.py). Keep the generated HTML and its companion JavaScript log together.

The picker previews any of the [29 themes](assets/themes.json). Save default remembers the choice for the browser profile. A Windows preference can also be saved through the launcher. Matrix is the fallback. [Artwork credits](assets/sources.json) are available inside each offline log.

## Testing and installing

From this checkout, run `node tests/themes.cjs` with Node.js 20+, PowerShell 7 and Python 3.10+ on PATH or configured in TANDEM_PYTHON. Add `--browser` with Playwright available to Node and Microsoft Edge installed. The tests create disposable logs and preferences, run a local command, check desktop and phone layouts and simulate clipboard events. They leave the VM and real preferences untouched.

After testing, copy the tracked runtime files from `SKILL.md`, `agents/`, `assets/` and `scripts/` into the matching installed folders. Keep Git metadata in this checkout. Start a fresh local session using the installed launcher to verify the generated page. Existing saved sessions retain their original embedded assets.
