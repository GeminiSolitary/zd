[CmdletBinding()]
param([switch]$Doctor)
$ErrorActionPreference = 'Stop'
$Action = if ($Doctor) { 'doctor' } else { 'build' }
& (Get-Command python -ErrorAction Stop).Source -X utf8 (Join-Path $PSScriptRoot 'scripts/workflow.py') $Action --project $PSScriptRoot
if ($LASTEXITCODE -ne 0) { throw 'Build or tool check failed. See the error above; published PDF is unchanged.' }
