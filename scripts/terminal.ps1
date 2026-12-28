# Optional convenience wrapper. The same actions are available through terminal.py.
[CmdletBinding()]
param(
    [Parameter(Mandatory,Position=0)]
    [ValidateSet('start','section','guest','local','finish','theme','doctor','help','workflows','add')]
    [string]$Action,
    [Parameter(Position=1)][Alias('ThemeId')][string]$Folder,
    [Parameter(Position=2)][AllowEmptyString()][string]$Text
)
$ErrorActionPreference = 'Stop'
$preferred = $env:TANDEM_PYTHON
$config = Join-Path $PSScriptRoot 'terminal.local.json'
if (!$preferred -and (Test-Path -LiteralPath $config -PathType Leaf)) {
    $preferred = (Get-Content -Raw -Encoding UTF8 -LiteralPath $config | ConvertFrom-Json).python
}
$candidates = if ($preferred) { @($preferred) } else { @('py','python3','python') }
$chosen = $null
foreach ($candidate in $candidates) {
    foreach ($exe in @(Get-Command -Name $candidate -CommandType Application -All -ErrorAction SilentlyContinue)) {
        # Skip Windows Store install prompts when Python isn't installed.
        if (!$preferred -and $exe.Source -match '\\Microsoft\\WindowsApps\\python3?\.exe$') { continue }
        $prefix = @()
        if ($exe.Name -eq 'py.exe') { $prefix = @('-3') }
        & $exe.Source @prefix -I -S -c 'import sys;sys.exit(sys.version_info < (3,10))'
        if ($LASTEXITCODE -eq 0) { $chosen = $exe.Source; break }
    }
    if ($chosen) { break }
}
if (!$chosen) { throw 'TandemTerminal requires Python 3.10+. Set TANDEM_PYTHON to the Python executable or run scripts/terminal.py directly.' }
$arguments = @('-B', (Join-Path $PSScriptRoot 'terminal.py'), $Action.ToLowerInvariant())
if ($Action -notin @('doctor','help','workflows')) {
    if (!$Folder) { throw 'Supply a session folder or theme ID.' }
    if ($Action -ne 'theme') {
        $Folder = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Folder)
    }
    $arguments += $Folder
}
if ($Text) { $arguments += $Text }
& $chosen @prefix @arguments
exit $LASTEXITCODE
