$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
fly auth whoami
if ($LASTEXITCODE -ne 0) { fly auth login }
if ($LASTEXITCODE -ne 0) { throw 'Sign in failed' }
fly apps create remitwatch-uz
if ($LASTEXITCODE -ne 0) { throw 'App creation failed. Check the name and organization before deploying.' }
fly deploy --remote-only --ha=false
if ($LASTEXITCODE -ne 0) { throw 'Deploy failed' }
fly status
