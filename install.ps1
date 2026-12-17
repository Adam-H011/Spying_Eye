param([switch]$NonInteractive)
& {
    $ErrorActionPreference = 'Stop'
    if ($env:OS -ne 'Windows_NT') { throw 'Use install.sh on Linux' }
    $arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
    $asset = if ($arch -eq 'AMD64') { 'Spying-Eye-Windows-x64.exe' } else { 'spying-eye.pyz' }
    $tmp = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid()))
    $base = 'https://github.com/Adam-H011/Spying_Eye/releases'
    function Fetch($release, $name) {
        Invoke-WebRequest -UseBasicParsing -Uri "$base/$release/$name" -OutFile (Join-Path $tmp.FullName $name) -TimeoutSec 120
    }
    $rsa = [Security.Cryptography.RSA]::Create()
    try {
        Fetch 'latest/download' 'SHA256SUMS'
        Fetch 'latest/download' 'SHA256SUMS.sig'
        $params = New-Object Security.Cryptography.RSAParameters
        $params.Modulus = [Convert]::FromBase64String('xRh3taaaV2crKROuOA7GWZxOsWMwUxToocCE918h2x+JRDk80TIt43dQ8uZ3mnlNcRqRCRAHE8EXcjL6Mkc3KVQj8/16bwEGKTd7Ec20eOyrOEOHh2Jb1vzT+rUo7DdorWCOFUYJ1wWDDOTm8cexSg5vx2h1+ZaWpOW4EANiReydWY5aDRjM64qDlqDHbw83G0wxddU4KbyseUxqoR52HOYRumAJqDRt/MLDiuo4NsVOWhTsJ+Xcy6NpkT2lHpkcBJn6xYb3Fu908XJI3XkwxvdcA/KiqXr3TXmloGPPGKG+QdUUUZL+44tXpVnacC2WBXwjgq5qZ+tHzRULxkfxBT2sJ3oCWYayJboFdwJeDoG1c+PX235UAQhc22VxB40UfPioq5ulEBRpfeAomldqhSHQWXBDt9ebjrC8U14fFwqjJx2WtlNaqyizoJlRub6VgD6oIntVVh4JFDAgukspzza9vV0ppuKp+IHb0YU4SgZ7nNX+OyWLMSgzI5WzTC4V')
        $params.Exponent = [byte[]](1,0,1)
        $rsa.ImportParameters($params)
        $data = [IO.File]::ReadAllBytes((Join-Path $tmp.FullName 'SHA256SUMS'))
        $sig = [IO.File]::ReadAllBytes((Join-Path $tmp.FullName 'SHA256SUMS.sig'))
        if (!$rsa.VerifyData($data,$sig,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)) { throw 'Invalid release signature' }
        $lines = [Text.Encoding]::ASCII.GetString($data).Split("`n")
        if ($lines[0] -cnotmatch '^# Adam-H011/Spying_Eye (v[0-9]+\.[0-9]+\.[0-9]+)$') { throw 'Invalid release' }
        $tag = $Matches[1]
        $entry = @($lines | Where-Object { $_ -cmatch ('^[a-f0-9]{64}  '+[regex]::Escape($asset)+'$') })
        if ($entry.Count -ne 1) { throw 'Missing checksum' }
        Fetch "download/$tag" $asset
        $path = Join-Path $tmp.FullName $asset
        if ((Get-FileHash $path -Algorithm SHA256).Hash -ne $entry[0].Substring(0,64)) { throw 'Checksum mismatch' }
        $arguments = @('install')
        if ($NonInteractive) { $arguments += '--non-interactive' }
        if ($asset -eq 'spying-eye.pyz') { & python $path @arguments } else { & $path @arguments }
        if ($LASTEXITCODE -ne 0) { throw 'Installer failed' }
    } finally {
        $rsa.Dispose()
        Remove-Item -LiteralPath $tmp.FullName -Recurse -Force
    }
}
