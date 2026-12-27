[CmdletBinding()]
param(
 [Parameter(Mandatory,Position=0)][ValidateSet('start','section','guest','local','finish','theme')][string]$Action,
 [Parameter(Mandatory,Position=1)][Alias('ThemeId')][string]$Folder,
 [Parameter(Position=2)][string]$Text=''
)
$python=$env:TANDEM_PYTHON
if(!$python){$python=(Get-Command python.exe -ErrorAction Stop).Source}
$target=if($Action -eq 'theme'){$Folder}else{$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Folder)}
& $python -B (Join-Path $PSScriptRoot 'terminal.py') $Action.ToLowerInvariant() $target $Text
exit $LASTEXITCODE
