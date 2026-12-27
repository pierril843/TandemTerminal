---
name: syslog-terminal
description: Record selected Windows and optional remote Bash commands in an offline session.
---

# Ubuntu VM terminal

Use the PowerShell helper below to start a separate log for each chat. Prefer a new subfolder of the chat's outputs, outside project repositories. Send a clickable link to the generated HTML early. Keep its companion JS file beside it. All commands routed through the helper appear in the page, with Local blue, Bash and its observed guest IP green, separate headers and millisecond Windows receipt times. It does not monitor unrelated terminals.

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
