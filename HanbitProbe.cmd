@echo off
setlocal
cd /d "%~dp0" || exit /b 1
echo Hanbit Broadcast - local diagnostic, no uploads
echo 1. Replay   2. Custom game observer
choice /c 12 /m "Select mode"
if errorlevel 3 exit /b 1
set "HBMODE=replay"
if errorlevel 2 set "HBMODE=observer"
powershell.exe -NoProfile -Command "& ([scriptblock]::Create((Get-Content -LiteralPath './HanbitProbe.cmd' -Raw).Split([string[]]@(('###START' + 'PS###')),[StringSplitOptions]::None)[1]))"
if errorlevel 1 echo Failed. Please share the error text only.
pause
exit /b
###STARTPS###
$ErrorActionPreference='Stop'
function Read-Local($path) {
    $raw = & curl.exe -q --silent --noproxy '*' --insecure --max-time 2 --max-filesize 4194304 --write-out '\n%{http_code}' ("https://127.0.0.1:2999/"+$path)
    if ($LASTEXITCODE -ne 0) {return @{status="curl_$LASTEXITCODE"}}
    $status = $raw[-1]
    if ($status -ne '200') {return @{status="http_$status"}}
    try {
        $body = ($raw[0..($raw.Length-2)] -join '') | ConvertFrom-Json
        return @{status='ok';body=$body}
    } catch {return @{status='invalid_json'}}
}
function Number($n) {
    if (($n -is [int] -or $n -is [long] -or $n -is [double]) -and $n -ge 0 -and $n -le 1000000) {return $n}
}
function Sample {
    $r=Read-Local 'replay/playback'
    $a=Read-Local 'liveclientdata/allgamedata'
    $g=Read-Local 'liveclientdata/gamestats'
    $p=Read-Local 'liveclientdata/playerlist'
    $e=Read-Local 'liveclientdata/eventdata'
    $players=$a.body.allPlayers
    if (!$players) {$players=$p.body}
    $events=$a.body.events.Events
    if (!$events) {$events=$e.body.Events}
    $counts=@{}
    foreach ($ev in $events) {
        foreach ($kind in 'ChampionKill','Multikill','Ace','DragonKill','BaronKill','TurretKilled','InhibKilled','HeraldKill','FirstBlood','GameStart','GameEnd') {
            if ($kind -eq $ev.EventName) {$counts[$kind]++}
        }
    }
    $teams=@{}
    foreach ($side in 'ORDER','CHAOS') {
        $list=@($players | Where-Object {$_.team -eq $side})
        $stats=@{players=$list.Count;kda=0;cs=0;items=0;totalGold=0;damage=0}
        $kills=0
        foreach ($player in $list) {
            $s=$player.scores
            if ($null -ne (Number $s.kills) -and $null -ne (Number $s.deaths) -and $null -ne (Number $s.assists)) {
                $stats.kda++
                $kills+=$s.kills
            }
            if ($null -ne (Number $s.creepScore)) {$stats.cs++}
            if ($player.items -is [array]) {$stats.items++}
            if ($null -ne (Number $player.totalGold)) {$stats.totalGold++}
            if ($null -ne (Number $player.totalDamageDealtToChampions)) {$stats.damage++}
        }
        if ($stats.kda -eq 5 -and $list.Count -eq 5) {$stats.kills=$kills}
        $teams[$side]=$stats
    }
    return @{playback=$r.status;all=$a.status;game=$g.status;players=$p.status;events=$e.status;
        replayTime=(Number $r.body.time);gameTime=(Number $g.body.gameTime);allTime=(Number $a.body.gameData.gameTime);
        teams=$teams;eventCounts=$counts}
}
$results=@()
foreach ($i in 1..3) {
    Write-Host "Sampling $i/3"
    $results+=Sample
    if ($i -lt 3) {Start-Sleep -Seconds 2}
}
$file="Hanbit-$env:HBMODE-$(Get-Date -Format yyyyMMdd-HHmmss).json"
@{version=1;mode=$env:HBMODE;samples=$results} | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 -LiteralPath $file
Write-Host "Saved: $file"
