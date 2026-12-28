# <a name="tandemterminal"></a>![TandemTerminal](docs/readme/banner.svg)

<p align="center">
  <strong>Local and remote commands in one live log.</strong><br>
  Work on your own or with a coding assistant. Search the log in your browser, even offline.
</p>

<p align="center">
  <a href="#try-it-in-a-minute"><img src="docs/readme/nav-try.svg" alt="Quick start"></a>
  <a href="#ask-an-existing-chat-to-set-it-up"><img src="docs/readme/nav-ask.svg" alt="Assistant setup"></a>
  <a href="#switch-between-workflows"><img src="docs/readme/nav-workflows.svg" alt="Workflows"></a>
  <a href="#viewer-controls"><img src="docs/readme/nav-viewer.svg" alt="Controls"></a>
  <a href="#theme-examples"><img src="docs/readme/nav-theme.svg" alt="Themes"></a>
  <a href="#local-privacy-and-sharing"><img src="docs/readme/nav-local.svg" alt="Privacy"></a>
</p>

TandemTerminal records only commands run through its launcher, along with their output, timestamps, machine labels and any section titles you add. It doesn't monitor your other terminals, editor or chats.

## Why use TandemTerminal?

<img src="docs/readme/square-terminal.svg" width="21" align="center" alt=""> **See what your assistant ran.** Go from a chat summary to the exact command and its output.

<img src="docs/readme/workflow.svg" width="21" align="center" alt=""> **Follow a task across machines.** Trace a local build and a remote test in one timeline, or filter by machine.

<img src="docs/readme/paintbrush.svg" width="21" align="center" alt=""> **Expandable theme framework.** Adapt any of 30 themes or create your own with custom colors, fonts and artwork.

## When to use it

**The build passed. Why is the logo missing?** This sample follows a website from a local build to a test server.

![TandemTerminal in GNOME showing a successful local build and a remote test that flags a missing logo.](docs/screenshots/timeline.png)

Use **All** to follow both machines, **Commands** to check how the files got there and **Alerts** to find the missing `images/logo.svg`.

## Try it in a minute

You need **Python 3.10+** and a local shell. This example runs offline without an account, AI service, server, virtual machine or extra packages.

Open a terminal in the project folder. If needed, use [`py -3` on Windows](docs/SETUP.md#windows-powershell) or [`python3` on macOS or Linux](docs/SETUP.md#macos-or-linux) in place of `python`.

```sh
python scripts/terminal.py doctor
python scripts/terminal.py start ../tandem-example "First session"
python scripts/terminal.py local ../tandem-example "echo Hello from TandemTerminal"
python scripts/terminal.py section ../tandem-example "Next steps"
python scripts/terminal.py finish ../tandem-example
```

Open the HTML path printed by `start` to watch live or by `finish` to review the session. Look for a timestamped greeting and a **Saved** indicator.

> [!TIP]
> Use `section` for the next step in a live session. After `finish`, the launcher won't write to that session again. Choose a **new folder** outside your repository for each run, and keep `TandemTerminal.html` and `TandemTerminal.js` together.

## Ask an existing chat to set it up

Open the project in a coding assistant that can read local files and run commands. Copy this into your chat.

```text
Set up TandemTerminal locally from this folder. Read README.md and
docs/SETUP.md, find Python 3.10+ and a local shell, then run doctor.

Start a fresh session outside the checkout, record a harmless greeting,
finish the session and verify the saved output. Give me the local HTML
path and a reusable command for this workspace.

Keep my project instructions intact. Ask before installing software,
editing shared settings, enabling SSH or publishing anything.
Never log credentials.
```

For ongoing use, see [the setup guide](docs/SETUP.md) for a reusable workspace rule, examples for Copilot, Cursor and Codex, optional SSH and troubleshooting. You can also run the same commands in a regular terminal.

## Switch between workflows

To follow several chats or revisit a saved log in one tab, start the local viewer in a separate terminal.

```sh
python scripts/terminal.py workflows
```

Open the address it prints. Select **Workflows** to search by title and switch logs. Each chat keeps writing to its own folder.

<img src="docs/screenshots/workflows.png" width="480" alt="The Workflows menu with a starred release check, two open workflows and a saved documentation review.">

- Select **☆** to keep a workflow in history until you unstar it.
- Set **Keep history for** to one day, one week or one month (30 days by default). This applies across browsers using the same local profile. Only finished, unstarred entries expire. The original files stay on disk.
- Run `python scripts/terminal.py add FOLDER` to include a trusted older session. Replace `FOLDER` with the path to its log folder.

Press <kbd>Ctrl</kbd> + <kbd>C</kbd> in the viewer terminal to stop it. Individual HTML logs still open offline. See [workflow setup](docs/SETUP.md#workflow-history) for details.

## Viewer controls

Press <kbd>/</kbd> to search and <kbd>Esc</kbd> to clear the search. Scroll up to pause automatic scrolling.

| Control | What it does |
| --- | --- |
| ![All](docs/screenshots/all.png) | Show commands, output and section headings that match the current filters. |
| ![Commands](docs/screenshots/commands.png) | Hide the output so you can review just the commands. |
| ![Alerts](docs/screenshots/alerts.png) | Show detected warnings, errors and unsuccessful exit codes. |
| ![Source](docs/screenshots/source.png) | Choose your computer, the remote machine or both. |
| ![Full history](docs/screenshots/range.png) | Switch between the whole session, the latest batch and earlier entries. |
| ![Search](docs/screenshots/search.png) | Find text or a timestamp within the current filters. |
| ![Copy](docs/screenshots/copy.png) | Copy all matching lines with their timestamps. Filter first to copy just the errors. |
| ![Follow](docs/screenshots/follow.png) | Jump to the latest line and follow new output as it arrives. |

| Theme control | What it does |
| --- | --- |
| ![Theme](docs/screenshots/theme.png) | Open the theme list. Choose a design to change the look of the current session. |
| ![Save default](docs/screenshots/save-default.png) | Remember the theme for future sessions in this browser profile. |
| ![Artwork credits](docs/screenshots/credits.png) | View artwork credits and links to the original sources. |
| ![Close](docs/screenshots/close.png) | Close the credits and return to the log. |

## Theme examples

New sessions open in **GNOME** unless you’ve saved another theme. Here’s the same session in four more designs. Select a screenshot to see it at full size.

<table>
  <tr>
    <td width="50%" align="center">
      <a href="docs/screenshots/matrix.png"><img src="docs/screenshots/matrix.png" alt="Matrix with blue and green text on a black terminal"></a><br>
      <strong>🟢 Matrix</strong>
    </td>
    <td width="50%" align="center">
      <a href="docs/screenshots/desktop-95.png"><img src="docs/screenshots/desktop-95.png" alt="Desktop ’95 with a silver toolbar and teal window frame"></a><br>
      <strong>💾 Desktop ’95</strong>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <a href="docs/screenshots/nerv.png"><img src="docs/screenshots/nerv.png" alt="NERV with a red MAGI header and amber controls"></a><br>
      <strong>🔺 NERV · MAGI</strong>
    </td>
    <td width="50%" align="center">
      <a href="docs/screenshots/star-trek.png"><img src="docs/screenshots/star-trek.png" alt="Star Trek with an Enterprise schematic and curved LCARS controls"></a><br>
      <strong>🖖 Star Trek · LCARS</strong>
    </td>
  </tr>
</table>

Run `python scripts/terminal.py theme list` to list every theme. With the log focused, press <kbd>1</kbd> for Matrix, <kbd>2</kbd> for Amber Relay, <kbd>3</kbd> for Midnight Drive or <kbd>4</kbd> for Desktop ’95.

## Local and remote commands

Each command runs in a fresh shell. Changing folders in one command won't affect the next.

<img src="docs/readme/monitor.svg" width="20" align="center" alt=""> **Local** commands start in your current folder. The default shell is PowerShell on Windows or `sh` on Unix. Windows users can also use the [PowerShell wrapper](scripts/terminal.ps1).

<img src="docs/readme/server.svg" width="20" align="center" alt=""> **Remote** commands start in the SSH account's default folder. You'll need a trusted SSH alias and Bash on the remote machine. SSH is optional.

## Local privacy and sharing

> [!IMPORTANT]
> **TandemTerminal saves logs in the folder you choose and doesn't upload them.** Choose a private folder outside cloud sync to keep them on this computer. When you use SSH, the remote machine receives the commands you send it.

**Workflow history** stores session titles and folder locations locally. Set `TANDEM_HISTORY=off` before starting a session to leave it out of the list. The optional viewer listens only on this computer. Keep its address private because it gives access to the listed logs.

Session files contain readable text and may include a remote address. Automatic masking can miss secrets. Keep passwords, keys and tokens out of commands and output. Review the files before sharing and open only trusted HTML and JavaScript pairs. See [publication notes](docs/PUBLICATION.md) before distributing source, history or artwork.

## Check a change

Run these checks from the project root. They use disposable sessions. See [testing](docs/SETUP.md#testing) for prerequisites.

| Check | Command |
| --- | --- |
| Launcher and saved sessions | `python -B -m unittest discover -s tests -v` |
| Themes and offline assets | `node tests/themes.cjs` |
| Desktop and mobile viewer, including workflow switching | `node tests/themes.cjs --browser` |

<p align="right"><a href="#tandemterminal">Back to top ↑</a></p>
