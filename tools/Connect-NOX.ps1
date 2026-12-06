<#
.SYNOPSIS
Connect to an existing NOX installation using Windows OpenSSH.
.DESCRIPTION
Status prints a fixed, read-only remote check. Tunnel forwards only loopback
and stays in the foreground. WebStatus checks an existing local tunnel.
No key is copied. The known SSH host key is required.
.EXAMPLE
.\Connect-NOX.ps1 -Mode Status -Server nox.example.com -SshPort 2222 -SshUser operator
.EXAMPLE
.\Connect-NOX.ps1 -Mode Tunnel -Server nox.example.com -SshPort 2222 -SshUser operator
.EXAMPLE
.\Connect-NOX.ps1 -Mode WebStatus
#>
[CmdletBinding()]
param(
    [ValidateSet('Status','Tunnel','WebStatus')][string]$Mode = 'Status',
    [ValidatePattern('\A[A-Za-z0-9][A-Za-z0-9.-]{0,252}\z')][string]$Server,
    [ValidatePattern('\A[A-Za-z_][A-Za-z0-9_.-]{0,63}\z')][string]$SshUser,
    [ValidateRange(1,65535)][int]$SshPort = 22,
    [ValidateRange(1024,65535)][int]$LocalPort = 18492,
    [ValidateRange(1,65535)][int]$RemoteWebPort = 18092,
    [string]$IdentityFile
)
$ErrorActionPreference = 'Stop'
$url = 'http://127.0.0.1:{0}/web/index.html' -f $LocalPort

if ($Mode -eq 'WebStatus') {
    $curl = (Get-Command curl.exe -CommandType Application).Source
    $code = & $curl -q --noproxy '*' -sS --max-time 5 -o NUL -w '%{http_code}' $url
    if ($LASTEXITCODE -ne 0) { throw "Local web connection failed: $url" }
    switch -Regex ($code) {
        '^401$' { 'HTTP 401: gateway reachable; owner sign-in required.' }
        '^2[0-9][0-9]$' { 'HTTP {0}: page reachable; model response not tested.' -f $code }
        default { throw "HTTP $code from $url (web readiness not confirmed)." }
    }
    return
}

if (-not $Server -or -not $SshUser) { throw 'Provide -Server and -SshUser.' }
$ssh = (Get-Command ssh.exe -CommandType Application).Source
$target = '{0}@{1}' -f $SshUser,$Server
$opts = @('-F','none','-T','-p',"$SshPort",'-o','BatchMode=yes',
    '-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8',
    '-o','ServerAliveInterval=20','-o','ServerAliveCountMax=3',
    '-o','ForwardAgent=no','-o','ForwardX11=no')
if ($IdentityFile) {
    $key = Get-Item -LiteralPath $IdentityFile
    if ($key -isnot [System.IO.FileInfo]) { throw 'IdentityFile must be a local file.' }
    $opts += @('-i',$key.FullName,'-o','IdentitiesOnly=yes')
}
if ($Mode -eq 'Status') {
    $remote = 'set -e; date -u +%FT%TZ; hostname; supervisorctl status nox_cascade'
    & $ssh @opts -o ClearAllForwardings=yes $target $remote
    if ($LASTEXITCODE -ne 0) { throw "SSH or service status returned exit $LASTEXITCODE; inspect the output above." }
    return
}
$forward = '127.0.0.1:{0}:127.0.0.1:{1}' -f $LocalPort,$RemoteWebPort
Write-Host "Tunnel requested for $url. Check it with -Mode WebStatus in a second window. Ctrl+C stops it."
& $ssh @opts -o ExitOnForwardFailure=yes -N -L $forward $target
if ($LASTEXITCODE -ne 0) { throw "SSH tunnel exited with code $LASTEXITCODE." }
