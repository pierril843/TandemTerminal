---
name: syslog-terminal
description: Record selected Windows and optional remote Bash commands in an offline session.
---

# Ubuntu VM terminal

Use the launcher in this checkout. Configure TANDEM_SSH_HOST with a trusted alias before using guest.

Use the PowerShell helper below to start a separate log for each chat. Prefer a new subfolder of the chat's outputs, outside project repositories. Send a clickable link to the generated HTML early. Keep its companion JS file beside it. All commands routed through the helper appear in the page with separate headers, the observed guest IP and millisecond Windows receipt times. It does not monitor unrelated terminals.

```powershell
$t = (Resolve-Path './scripts/terminal.ps1').Path
$log = Join-Path (Get-Location) 'outputs\VM session'
& $t start $log 'Build checks'
& $t local $log 'Write-Output "Local check"'
& $t section $log 'Ubuntu tools'
if ($env:TANDEM_SSH_HOST) { & $t guest $log 'uname -m' }
& $t finish $log
```

Run only the relevant commands. Reuse the same absolute log folder across shell calls in the chat. Serialize writers. Use `section` for labels. `local` runs PowerShell 7, `guest` runs Bash via an existing trusted SSH alias in TANDEM_SSH_HOST. They run in fresh processes so set working directories explicitly. Multi-line scripts work as a single string. Check exit codes. Use `finish` once at the end. The log stays readable offline. Start a new folder for another session.

Keep passwords, private keys, tokens and sensitive output outside logs. Use an interactive local terminal for user-approved sudo prompts. Report only the nonsecret result. No unattended password capture, global transcripts or automatic VM restarts.

## SYSLOG themes

Every new log contains the theme picker, offline artwork and credits. Leave the theme alone unless the user requests a change. Matrix is the built-in fallback with blue Local, green Bash and red Other. Other is reserved. Alternative themes have their own source colors. Never infer a device connection from a color.

The bottom picker previews a theme. Save default keeps it across local logs sharing that browser profile. When the user asks in chat to set a default for this Windows account, run `& $t theme <id>` and check with `& $t theme get`. This writes only the selected ID in `%LOCALAPPDATA%\Codex\SYSLOG\theme.txt`. Each new HTML file captures that preference. A newer browser save takes precedence. Existing HTML files keep their original Windows snapshot. A one-time link can append `?theme=<id>` without changing defaults.

The 29 IDs, icons and picker labels are listed in `assets/themes.json`. New theme IDs include `mother`, `aperture`, `flynn`, `hackers`, `lain`, `ibn`, `section9`, `codec`, `eureka`, `lcars`, `winamp`, `roci`, `capsule`, `ribbon`. Run `node tests/themes.cjs` in the skill folder for a Windows self-test using isolated temporary preferences and a disposable local log.
