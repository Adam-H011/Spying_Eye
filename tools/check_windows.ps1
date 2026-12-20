# For a disposable GitHub-hosted Windows runner only.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
if (!$IsWindows -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Requires a GitHub-hosted Windows runner'
}
$exe = (Resolve-Path 'dist/Spying-Eye-Windows-x64.exe').Path
$hook = $PROFILE.CurrentUserAllHosts
if (Test-Path -LiteralPath $hook) { throw 'Refusing to change an existing profile' }
$env:APPDATA = Join-Path $env:RUNNER_TEMP ([guid]::NewGuid().ToString())
$root = Join-Path $env:APPDATA 'spying-eye'
$settings = Join-Path $root 'settings.json'
$manifest = Join-Path $root 'installation.json'
$expected = & $exe --version
if ((& $exe themes | Measure-Object).Count -ne 43) { throw 'Unexpected theme count' }
& $exe install --non-interactive
. $hook
if ((spying-eye --version) -ne $expected) { throw 'Installed version mismatch' }
spying-eye theme kokushibo --layout six --hd
$hash = (Get-FileHash $settings).Hash
& $exe install --non-interactive
. $hook
spying-eye uninstall
if ((Test-Path $hook) -or (Test-Path $manifest)) { throw 'Hook removal failed' }
if ((Get-FileHash $settings).Hash -ne $hash) { throw 'Settings changed' }
