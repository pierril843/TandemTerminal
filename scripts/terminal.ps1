[CmdletBinding()]
param(
 [Parameter(Mandatory,Position=0)][ValidateSet('start','section','guest','local','finish')][string]$Action,
 [Parameter(Mandatory,Position=1)][string]$Folder,
 [Parameter(Position=2)][string]$Text=''
)
$python=$env:TANDEM_PYTHON
if(!$python){$python=(Get-Command python.exe -ErrorAction Stop).Source}
$dir=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Folder)
& $python -B (Join-Path $PSScriptRoot 'terminal.py') $Action $dir $Text
exit $LASTEXITCODE
