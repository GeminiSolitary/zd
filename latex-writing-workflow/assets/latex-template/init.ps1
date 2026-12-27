[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Destination,
    [string]$Title, [string]$Author, [string]$StudentId, [string]$Course,
    [string]$OutputName, [switch]$Bibliography, [switch]$MergeMissing
)
$ErrorActionPreference = 'Stop'
$ToolArgs = @((Join-Path $PSScriptRoot 'scripts/workflow.py'), 'init', $Destination)
foreach ($Pair in @(@('Title','--title'),@('Author','--author'),@('StudentId','--student-id'),@('Course','--course'),@('OutputName','--output-name'))) {
    if ($PSBoundParameters.ContainsKey($Pair[0])) { $ToolArgs += @($Pair[1], $PSBoundParameters[$Pair[0]]) }
}
if ($Bibliography) { $ToolArgs += '--bibliography' }
if ($MergeMissing) { $ToolArgs += '--merge-missing' }
& (Get-Command python -ErrorAction Stop).Source -X utf8 @ToolArgs
if ($LASTEXITCODE -ne 0) { throw 'Initialization failed. See the error above.' }
