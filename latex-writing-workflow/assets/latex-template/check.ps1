[CmdletBinding()]
param([switch]$Publish, [switch]$Reviewed)
$ErrorActionPreference = 'Stop'
$ToolArgs = @((Join-Path $PSScriptRoot 'scripts/workflow.py'), 'check', '--project', $PSScriptRoot)
if ($Publish) { $ToolArgs += '--publish' }
if ($Reviewed) { $ToolArgs += '--reviewed' }
& (Get-Command python -ErrorAction Stop).Source -X utf8 @ToolArgs
if ($LASTEXITCODE -ne 0) { throw 'Check or publication failed. See the error above.' }
