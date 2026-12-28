# Set up TandemTerminal

## 1. Keep the folder together

Unpack the ZIP or use a trusted checkout in a stable location. If you have a Git checkout, select the branch containing TandemTerminal before following this guide. The launcher reads the assets beside it. You can move the whole folder and update any saved paths. There is no installer, background service, browser extension or package download.

Run from a local terminal with Python 3.10 or newer. On Windows, try `py -3 --version` or `python --version`. On macOS and Linux, try `python3 --version`. If necessary, use the [Python downloads page](https://www.python.org/downloads/) or your system's package manager. No pip packages are needed.

## 2. Check the host and make a log

Use one of the following examples from the folder containing the README. Each uses a fresh directory in your home folder. Run individual lines if you want to open the printed HTML path while the log is still live.

### Windows PowerShell

```powershell
$t = (Resolve-Path .\scripts\terminal.ps1).Path
$log = Join-Path $HOME ("TandemSessions\" + [guid]::NewGuid())
& $t doctor
& $t start $log "Local check"
& $t local $log 'Write-Output "Hello from Windows"'
& $t finish $log
```

If scripts are restricted or you prefer the direct interface, use `py -3 scripts/terminal.py` in place of `& $t` from the repository root. Keep your execution policy in place. If the wrapper cannot find Python, set `$env:TANDEM_PYTHON` to the full path of a working Python executable. The wrapper tries the Windows Python launcher, then `python3` and `python`.

### macOS or Linux

```sh
t="$PWD/scripts/terminal.py"
log="$HOME/TandemSessions/$(date +%Y%m%d-%H%M%S)-$$"
python3 "$t" doctor
python3 "$t" start "$log" 'Local check'
python3 "$t" local "$log" 'echo "Hello from my shell"'
python3 "$t" finish "$log"
```

Open `TandemTerminal.html` next to `TandemTerminal.js`. Confirm the greeting, millisecond timestamps and Saved indicator. Search for the greeting and use Copy to check that the timestamp stays beside its line. The hidden writer lock can stay in the session folder. Only the HTML and JS are needed to view a finished session. Use a new directory if you repeat the example.

## 3. Use from any workspace

Use the absolute path to the launcher while working in your project. The shell starts in your current working directory. A new process runs each command. Changes to the current directory or environment inside one command will not carry over to the next. Pass a compound command as one quoted argument when you need shared state. Check the exit status after each call.

| Action after the launcher | Effect |
| --- | --- |
| `doctor` | Check shell and assets without contacting a guest |
| `start FOLDER "Title"` | Create a new session and print the HTML path |
| `section FOLDER "Heading"` | Add a heading |
| `local FOLDER "command"` | Run a local shell command |
| `guest FOLDER "command"` | Run a Bash command on the configured SSH host |
| `finish FOLDER` | Save the session and reject further writes |
| `theme list` or `theme get` | List available IDs or show the saved launcher preference |
| `theme ID` | Save a default for future sessions |
| `workflows` | Start the local workflow viewer and print its private address |
| `add FOLDER` | Add a trusted existing session to workflow history |

Work in one trusted, private folder per session. Keep sessions outside repositories and shared drives. Use one writer at a time. The viewer refreshes about every three seconds. Output appears as the process emits complete lines. Prefer separate sessions for long or very large jobs because the writer rewrites the snapshot as output grows.

## Workflow history

Give each workflow a distinct session title and a separate folder. Start the viewer in another terminal using `python scripts/terminal.py workflows` or `& $t workflows` in PowerShell. Open the address it prints. It changes each time you launch the viewer. Anyone on this computer with that address can read the listed logs, so keep the address out of recorded commands, screenshots and shared chats. Press `Ctrl+C` to stop the viewer. Recording and the individual offline pages work independently.

Open **Workflows** to search by title. Select a result or press Enter for the first match. The list groups starred, open and saved sessions. An open workflow may show **Idle** when it hasn't produced recent output. Switching clears the filters and follows the selected log. It never redirects commands, reopens a finished log for writing or reads chat transcripts.

The viewer gets a new local address each time it starts. Browser theme preferences can be tied to that address. Use `python scripts/terminal.py theme ID` to keep a theme across restarts. Stars and the history window are saved in your local configuration and work across restarts automatically.

New sessions appear automatically. To include an older session, run `python scripts/terminal.py add FOLDER` with the path to its trusted log folder. No folders are scanned. Keep the original files together. Adding a folder records its location and reads the snapshot as data without executing its JavaScript.

The launcher stores titles, folder paths, timestamps, completion state and stars in `workflows.sqlite3` in your local configuration directory. The same profile works across browsers. Switching to a different configuration directory creates a separate history. Use `TANDEM_HISTORY=off` to exclude new sessions. This setting does not remove existing entries.

Choose **Keep history for** to set a one-day, seven-day or 30-day window for the profile. Expiry is checked as you use history. The window starts at the last recorded activity or explicit addition, whichever is later. Viewing a log does not extend the window. Active and starred sessions stay listed. Unstarring an older entry can remove it from history immediately. No session files are deleted, and you can add a folder again.

## 4. Connect a coding assistant

No assistant integration is required. An assistant with access to a workspace terminal can call the same launcher. A cloud agent needs the files and Python in its own environment. A remote sandbox cannot use an installation path that only exists on your PC. A text-only chat can generate commands for you to review and run.

Start with the [copyable setup request](../README.md#ask-an-existing-chat-to-set-it-up). To make the behavior repeatable, adapt this short instruction to the target workspace. Replace the bracketed value with the verified **absolute** launcher command. Use local settings for personal paths.

> When I ask for a TandemTerminal session, use [launcher command] to start one fresh session outside the repository and share the printed HTML path. For approved, non-sensitive commands, call local with the same session path and one quoted command. Use section for headings. Check each exit status and finish once. Keep credentials and unrelated output out of logs. Do not run remote commands unless I explicitly request them.

- **GitHub Copilot** — In a supported workspace, add the adapted instruction to the existing `.github/copilot-instructions.md` if you want a project rule. [GitHub's instructions guide](https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/customize-copilot/configure-custom-instructions/add-repository-instructions-in-your-ide) describes client differences.
- **Cursor** — Use a project rule or a root `AGENTS.md` where supported. See [Cursor rules](https://cursor.com/docs/context/rules). For a one-off session, paste the instruction in the current chat.
- **Codex or another skill-aware tool** — Point the chat at [SKILL.md](../SKILL.md), or install the whole package in its supported skill directory. Keep the scripts, assets and guide together. Existing customized installations may retain their original skill name.
- **Any other terminal-capable tool** — Supply the launcher path and the short instruction. No plugin protocol is required. Confirm the greeting actually appears in the HTML before relying on the integration.

Append or merge rules with the user's agreement. Preserve existing instructions. A user still controls tool approvals. The launcher cannot capture commands the assistant runs outside it.

## 5. Optional configuration

| Setting | Purpose |
| --- | --- |
| `TANDEM_PYTHON` | Full Python executable path for the PowerShell wrapper |
| `TANDEM_SHELL` | `pwsh`, `powershell`, `sh` or `bash`. Defaults to PowerShell 7 then Windows PowerShell on Windows, and `sh` elsewhere |
| `TANDEM_SSH_HOST` | One trusted OpenSSH host alias, with no command options |
| `TANDEM_CONFIG_DIR` | Override the private directory for theme preferences and workflow history. The default is under local app data on Windows or the XDG configuration directory on Unix |
| `TANDEM_HISTORY` | Set to `off` to skip automatic history registration and updates |

For a private installation you can create `scripts/terminal.local.json`, ignored by Git. All fields are optional. For example, `{"shell":"bash","ssh_host":"my-lab"}` selects an installed Bash and a preconfigured SSH alias. The optional `python` field specifies the wrapper's interpreter path. Environment variables take precedence. Never include credentials. Keep this file out of packages.

**Remote use is opt-in.** Configure a working SSH alias and verify the host key independently first. The remote must have Bash, with authentication available non-interactively. Set the alias in the terminal that will run the launcher, then use `guest` in a live session. For example, in PowerShell use `$env:TANDEM_SSH_HOST = 'my-lab'` and `& $t guest $log 'uname -s'` before finishing. On Unix use `TANDEM_SSH_HOST=my-lab python3 "$t" guest "$log" 'uname -s'`. The folder must be the same as the one used for start. The launcher keeps strict host key checks and does not prompt for passwords. The guest address can appear in the viewer.

**Preferences and old sessions.** New sessions open in GNOME unless you have a saved preference. Use **Save default** in the viewer to remember a theme in your browser profile. Browser profiles may isolate local files. The more recent valid browser or launcher preference wins. Append `?theme=ID` to the viewer URL for one preview. Older sessions retain their embedded viewer. A previous Windows preference can still be read. New sessions always use the TandemTerminal filenames.

## Troubleshooting

- **No greeting** — Confirm the command ran through this launcher and the HTML and JS names match. Open the HTML in a browser that allows local scripts. Avoid preview panes that strip scripts. Never lower browser security for a log.
- **Missing shell** — Select an installed shell with `TANDEM_SHELL`. Run `doctor` from the same terminal or assistant environment.
- **Guest unavailable** — Check the alias, network route and trusted host key outside the log. Local use still works without SSH.
- **Private output** — Redaction is best effort. Never send sensitive commands through the logger. A saved session contains executable viewer code and plaintext data. Only open trusted pairs.
- **Folder already exists or saved** — Start a new folder. Do not delete a previous log to reuse its name.

## Testing

Use `python -B -m unittest discover -s tests -v` for offline tests. The PowerShell wrapper test needs PowerShell 7. Some checks skip when the corresponding shell is absent. For the optional theme tests, use Node.js 20+ and `node tests/themes.cjs`. Set `TANDEM_PYTHON` if necessary. For `node tests/themes.cjs --browser`, provide the Playwright module and its Chromium browser or Microsoft Edge on Windows. These developer tools are independent of normal installation.
