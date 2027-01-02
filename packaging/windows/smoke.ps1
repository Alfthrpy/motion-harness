# Installs the setup like a user would, opens the app, and makes a few seconds of video with only the bundled programs.
param([string]$Version = "0.1.0")
$ErrorActionPreference = "Stop"; $ProgressPreference = "SilentlyContinue"
$repo = (Resolve-Path "$PSScriptRoot\..\..").Path; $proof = "$repo\dist\proof"; New-Item -ItemType Directory -Force $proof | Out-Null
# a name with a space and an accent: real user folders look like this
$app = "$env:TEMP\Budi Pr$([char]0xE9)sta\Panggung"
$p = Start-Process "$repo\dist\Panggung-Setup-$Version.exe" -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/DIR=`"$app`"", "/LOG=`"$proof\install.log`"" -Wait -PassThru
if ($p.ExitCode) { throw "pemasang keluar dengan $($p.ExitCode)" }
# nothing from the build machine may help
$env:PATH = "$env:WINDIR\system32;$env:WINDIR"; $env:PLAYWRIGHT_BROWSERS_PATH = $null
foreach ($x in "node", "ffmpeg", "python", "uv") { if (Get-Command $x -ErrorAction SilentlyContinue) { throw "$x masih terlihat dari luar paket" } }

Write-Host "== buka aplikasi (mengunduh model suara dulu)"
$exe = Start-Process "$app\Panggung.exe" -PassThru; $address = "$app\out\address.txt"; $t = Get-Date
while (-not (Test-Path $address)) {
    if ($exe.HasExited) { Get-Content "$app\out\panggung.log" -Tail 30; throw "Panggung.exe berhenti dengan $($exe.ExitCode)" }
    if (((Get-Date) - $t).TotalMinutes -gt 15) { Get-Content "$app\out\panggung.log" -Tail 30; throw "aplikasi tidak terbuka dalam 15 menit" }
    Start-Sleep 2
}
Start-Sleep 1; $url = (Get-Content $address).Trim(); Write-Host "terbuka di $url setelah $([int]((Get-Date) - $t).TotalSeconds) detik"
if ((Invoke-WebRequest $url -UseBasicParsing).StatusCode -ne 200) { throw "halaman tidak terbuka" }
$need = Invoke-RestMethod "$url/api/requirements"; $need.programs | Format-Table name, has, info, required -AutoSize | Out-String -Width 160 | Write-Host
if ($need.programs | Where-Object { $_.required -and -not $_.has }) { throw "ada syarat wajib yang kurang" }

function Stage { & "$app\panggung.cmd" @args; if ($LASTEXITCODE) { throw "panggung $($args -join ' ') keluar dengan $LASTEXITCODE" } }
Set-Location $env:TEMP
Write-Host "== satu video pendek"
Stage start uji-rilis
Stage direction uji-rilis "$app\examples\kopi-utang.json"
Stage voice create uji-rilis
Stage render uji-rilis --from 0 --to 5
$mp4 = "$app\video\uji-rilis\draft.mp4"; if (-not (Test-Path $mp4)) { throw "draft.mp4 tidak ada" }
Copy-Item $mp4 $proof
& "$app\runtime\bin\ffmpeg.exe" -v error -y -ss 2.5 -i $mp4 -frames:v 1 "$proof\frame.png"; if ($LASTEXITCODE) { throw "video tidak terbaca" }

Write-Host "== gambar aplikasinya"
"import{chromium}from'playwright';const b=await chromium.launch(),p=await b.newPage({viewport:{width:1280,height:800}});await p.goto(process.argv[2]);await p.waitForTimeout(3000);await p.screenshot({path:process.argv[3]});await b.close()" | Set-Content "$app\tools\_shot.mjs"
$env:PLAYWRIGHT_BROWSERS_PATH = "$app\runtime\browsers"; & "$app\runtime\bin\node.exe" "$app\tools\_shot.mjs" $url "$proof\app.png"; if ($LASTEXITCODE) { throw "aplikasi tidak bisa digambar" }; Remove-Item "$app\tools\_shot.mjs"
Copy-Item "$app\out\panggung.log" $proof

Write-Host "== tutup, pasang ulang seperti pembaruan, lalu copot: yang dibuat pemilik harus tetap ada"
taskkill /T /F /PID $exe.Id | Out-Null; Start-Sleep 2
$mine = "$app\.env", "$app\assets\catalog.json", "$app\characters\uji@1.json"; Add-Content "$app\.env" "# milik pemilik"; Copy-Item "$app\characters\raka@1.json" $mine[2]; Add-Content $mine[1] " "
$before = $mine | ForEach-Object { (Get-FileHash $_).Hash }
$p = Start-Process "$repo\dist\Panggung-Setup-$Version.exe" -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/DIR=`"$app`"" -Wait -PassThru; if ($p.ExitCode) { throw "pembaruan keluar dengan $($p.ExitCode)" }
if (Compare-Object $before ($mine | ForEach-Object { (Get-FileHash $_).Hash })) { throw "pembaruan mengubah berkas pemilik" }
Stage doctor
$u = Start-Process "$app\unins000.exe" -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait -PassThru; Start-Sleep 5
if (Test-Path "$app\Panggung.exe") { throw "program masih ada setelah dicopot" }
foreach ($f in @($mp4) + $mine) { if (-not (Test-Path $f)) { throw "$f milik pemilik ikut terhapus" } }
Write-Host "Lolos."
