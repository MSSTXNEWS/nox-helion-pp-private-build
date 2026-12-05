param([switch]$Worker)
$ErrorActionPreference='Stop'
$root=Join-Path $env:USERPROFILE 'NOX\Weights'
$ctl=Join-Path $root 'Bridge'
$task='NOX-Weight-Storage'
$scp=(Get-Command scp.exe -ErrorAction Stop).Source
$sftp=(Get-Command sftp.exe -ErrorAction Stop).Source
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
  $existing=Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue
  if($existing){
    if(@($existing.Actions).Count -ne 1 -or $existing.Actions.Arguments -notlike ('*'+(Join-Path $ctl 'NOX-PC-Vault.ps1')+'*')){throw 'Unexpected Windows task configuration'}
    if($existing.State -eq 'Running'){
      Stop-ScheduledTask -TaskName $task
      for($wait=0;$wait -lt 20 -and (Get-ScheduledTask -TaskName $task).State -eq 'Running';$wait++){Start-Sleep -Seconds 1}
      if((Get-ScheduledTask -TaskName $task).State -eq 'Running'){throw 'Previous bridge is still active; no replacement was made'}
    }
  }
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
    $active=Get-CimInstance Win32_Process -Filter "Name='scp.exe' OR Name='sftp.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($root,[StringComparison]::OrdinalIgnoreCase) -ge 0 }
    if($active){throw 'Waiting for an existing transfer to release the storage folder'}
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
        $tmp=$p+'.verify.part'
        if(!(Test-Path -LiteralPath $tmp) -and (Test-Path -LiteralPath ($p+'.verify') -PathType Leaf)){
          $prev=Get-Item -LiteralPath ($p+'.verify')
          if(-not ($prev.Attributes -band [IO.FileAttributes]::ReparsePoint) -and $prev.Length -le [int64]$e.bytes){Move-Item -LiteralPath $prev.FullName -Destination $tmp}
        }
        if((Test-Path -LiteralPath $tmp) -and ((Get-Item -LiteralPath $tmp).Attributes -band [IO.FileAttributes]::ReparsePoint)){
          throw 'Unsafe temporary path'
        }
        $partial=0L
        if(Test-Path -LiteralPath $tmp -PathType Leaf){$partial=(Get-Item -LiteralPath $tmp).Length}
        if($partial -gt [int64]$e.bytes){throw 'Partial file is larger than source; kept for inspection'}
        $needed+=([int64]$e.bytes-$partial)
        $queue+= [pscustomobject]@{Entry=$e;Final=$p;Temp=$tmp}
      }
      $free=(Get-Item -LiteralPath $root).PSDrive.Free
      if($null -eq $free -or $free -lt ($needed+1GB)){throw 'Not enough free space for parallel copies'}
      for($i=0;$i -lt $queue.Count;$i+=10){
        $run=@()
        try {
          foreach($x in ($queue | Select-Object -Skip $i -First 10)){
            $batch=Join-Path $ctl ('sftp-'+[guid]::NewGuid()+'.txt')
            $local=$x.Temp.Replace('\','/')
            if($local -match '[^\x20-\x7e]|["\r\n]'){throw 'Windows path not supported by this SFTP batch'}
            ('reget "{0}" "{1}"' -f $x.Entry.source,$local) | Set-Content -LiteralPath $batch -Encoding ASCII
            $argv=@($opts)+@('-B','131072','-R','64','-b',('"{0}"' -f $batch),$addr)
            $proc=Start-Process -FilePath $sftp -ArgumentList $argv -WindowStyle Hidden -PassThru
            $run+=[pscustomobject]@{Process=$proc;Job=$x;Batch=$batch}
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
          foreach($z in $run){if(-not $z.Process.HasExited){$z.Process.Kill()};$z.Process.Dispose();Remove-Item -LiteralPath $z.Batch -ErrorAction SilentlyContinue}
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
