param([switch]$Worker)
$ErrorActionPreference='Stop'
$root=Join-Path $env:USERPROFILE 'NOX\Weights'
$ctl=Join-Path $root 'Bridge'
$task='NOX-Weight-Storage'
$scp=(Get-Command scp.exe -ErrorAction Stop).Source
$addr='root@ssh7.vast.ai'
$opts=@('-q','-P','24445','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=3')
$reports='/workspace/nox/control_reports'
function New-SafeDir($p) {
  $null=New-Item -ItemType Directory -Path $p -Force
  for($x=Get-Item -LiteralPath $p; $x; $x=$x.Parent) {
    if($x.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Storage path uses a junction or symlink'}
  }
}
function Pull($remote,$local) {
  & $scp @opts ($addr+':'+$remote) ($local+'.part')
  if($LASTEXITCODE -ne 0){return $false}
  Move-Item -LiteralPath ($local+'.part') -Destination $local -Force
  return $true
}
function Push($local,$remote) {
  & $scp @opts $local ($addr+':'+$remote)
  if($LASTEXITCODE -ne 0){throw 'Upload not confirmed'}
}
function Verified($p,$e) {
  if(!(Test-Path -LiteralPath $p -PathType Leaf)){return $false}
  $i=Get-Item -LiteralPath $p
  if(($i.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $i.Length -ne [int64]$e.bytes){return $false}
  return (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ieq $e.sha256
}
function WeightPath($e) {
  if($e.sha256 -cnotmatch '^[0-9a-f]{64}$' -or [int64]$e.bytes -le 0 -or
      $e.relative -notmatch '^[A-Za-z0-9._/-]+\.(gguf|safetensors|onnx|pt|pth|ckpt)$' -or
      $e.relative -match '(^/|//|(^|/)\.{1,2}(/|$))'){throw 'Invalid manifest'}
  $cold=@{'glm-47'='glm-4.7-flash';'opus-35b'='huihui-opus-35b'}
  if($e.tier -eq 'cold' -and $cold.ContainsKey([string]$e.model)){
    $source="/workspace/nox/models/big/council/$($cold[[string]$e.model])/$($e.relative)"
  }elseif($e.tier -eq 'warm' -and @('qwq-32b','qwen3-32b','gpt-oss-20b','gemma3-12b','mistral-small-24b') -contains $e.model){
    if($e.storage -eq 'ram'){$source="/dev/shm/nox/$($e.model)/$($e.relative)"}
    else{$source="/workspace/nox/models/warm/$($e.model)/$($e.relative)"}
  }else{throw 'Model not approved'}
  if($e.source -cne $source){throw 'Unexpected remote path'}
  return Join-Path $root ("{0}\{1}\{2}" -f $e.tier,$e.model,$e.relative)
}
New-SafeDir $ctl
if(-not $Worker){
  if((Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue).State -eq 'Running'){throw 'Wait for the current transfer before installing the parallel version'}
  $who=[Security.Principal.WindowsIdentity]::GetCurrent().Name
  $installed=Join-Path $ctl 'NOX-PC-Vault.ps1'
  if($PSCommandPath -ne $installed){Copy-Item -LiteralPath $PSCommandPath -Destination $installed -Force}
  $action=New-ScheduledTaskAction -Execute (Join-Path $PSHOME 'powershell.exe') -Argument ('-NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "{0}" -Worker' -f $installed)
  $trigger=New-ScheduledTaskTrigger -AtLogOn -User $who
  $principal=New-ScheduledTaskPrincipal -UserId $who -LogonType Interactive -RunLevel Limited
  $settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
  Register-ScheduledTask -TaskName $task -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
  Start-ScheduledTask -TaskName $task
  Write-Host "NOX vault: $root"
  return
}
$manifest=Join-Path $ctl 'manifest.json'
$receipt=Join-Path $ctl 'receipt.json'
$restore=Join-Path $ctl 'restore.json'
$status=Join-Path $ctl 'last-status.txt'
$last=''
$sent=@{}
while($true) {
  try {
    if(!(Pull "$reports/NOX-PC-WEIGHTS-440.json" $manifest)){throw 'Backup manifest not available'}
    $m=Get-Content -Raw -LiteralPath $manifest | ConvertFrom-Json
    if($m.slot -ne 440 -or -not $m.items -or @($m.items).Count -gt 100){throw 'No approved weight manifest'}
    $sig=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash
    $list=@{}
    foreach($e in $m.items){$list[$e.sha256]=@{Entry=$e;Path=(WeightPath $e)}}
    if($sig -ne $last){
      $queue=@()
      $needed=[int64]0
      foreach($e in ($m.items | Sort-Object tier)){
        $p=WeightPath $e
        New-SafeDir (Split-Path -Parent $p)
        if(Verified $p $e){continue}
        if(Test-Path -LiteralPath $p){throw 'Existing copy has different checksum'}
        $tmp=$p+'.transfer-part'
        if((Test-Path -LiteralPath $tmp) -and ((Get-Item -LiteralPath $tmp).Attributes -band [IO.FileAttributes]::ReparsePoint)){
          throw 'Unsafe temporary path'
        }
        $needed+=[int64]$e.bytes
        $queue+= [pscustomobject]@{Entry=$e;Final=$p;Temp=$tmp}
      }
      $free=(Get-Item -LiteralPath $root).PSDrive.Free
      if($null -eq $free -or $free -lt ($needed+1GB)){throw 'Not enough free space for parallel copies'}
      for($i=0;$i -lt $queue.Count;$i+=10){
        $run=@()
        try {
          foreach($x in ($queue | Select-Object -Skip $i -First 10)){
            $argv=@($opts)+@(($addr+':'+$x.Entry.source),('"{0}"' -f $x.Temp))
            $proc=Start-Process -FilePath $scp -ArgumentList $argv -WindowStyle Hidden -PassThru
            $run+=[pscustomobject]@{Process=$proc;Job=$x}
          }
          $failed=$false
          foreach($z in $run){
            $z.Process.WaitForExit()
            if($z.Process.ExitCode -ne 0 -or !(Verified $z.Job.Temp $z.Job.Entry)){
              $failed=$true;continue
            }
            Move-Item -LiteralPath $z.Job.Temp -Destination $z.Job.Final
          }
          if($failed){throw 'One or more parallel transfers failed integrity checks'}
        } finally {
          foreach($z in $run){if(-not $z.Process.HasExited){$z.Process.Kill()};$z.Process.Dispose()}
        }
      }
      @{kind='backup_verified';sha256=@($list.Keys);checked_at=[DateTime]::UtcNow.ToString('o')} |
        ConvertTo-Json -Compress | Set-Content -LiteralPath $receipt -Encoding ASCII
      Push $receipt "$reports/NOX-PC-VAULT-RECEIPT.json"
      $last=$sig
    }
    if(Pull "$reports/NOX-PC-VAULT-RESTORE.json" $restore){
      $req=Get-Content -Raw -LiteralPath $restore | ConvertFrom-Json
      if($req.kind -ne 'restore' -or @($req.items).Count -gt 100){throw 'Invalid restore request'}
      foreach($w in $req.items){
        if($w.sha256 -cnotmatch '^[0-9a-f]{64}$' -or -not $list.ContainsKey([string]$w.sha256)){throw 'Restore object not approved'}
        $obj=$list[$w.sha256]
        if($obj.Entry.model -cne $w.model -or [int64]$obj.Entry.bytes -ne [int64]$w.bytes -or $obj.Entry.relative -cne $w.relative){throw 'Restore metadata mismatch'}
        $key="$($req.created_at)/$($w.sha256)"
        if(-not $sent.ContainsKey($key)){
          if(!(Verified $obj.Path $obj.Entry)){throw 'Local restore copy did not pass SHA256'}
          Push $obj.Path "/workspace/nox/state/pc_weight_vault/inbox/$($w.sha256).part"
          $sent[$key]=$true
        }
      }
    }
    'Backup verified; waiting for approved restore requests' | Set-Content -LiteralPath $status
  } catch {
    $_.Exception.Message | Set-Content -LiteralPath $status
  }
  Start-Sleep -Seconds 30
}
