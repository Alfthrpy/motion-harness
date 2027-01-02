# Builds dist\Panggung (everything the app needs) and dist\Panggung-Setup-<version>.exe. Run on Windows from the repo root, with git, uv, and Node 22 installed.
param([string]$Version = "0.1.0")
$ErrorActionPreference = "Stop"; $ProgressPreference = "SilentlyContinue"; $PSNativeCommandUseErrorActionPreference = $true
$repo = (Resolve-Path "$PSScriptRoot\..\..").Path; Set-Location $repo
$dist = "$repo\dist\Panggung"; $run = "$dist\runtime"
if (Test-Path "$repo\dist") { Remove-Item -Recurse -Force "$repo\dist" }
New-Item -ItemType Directory -Force "$run\bin", "$run\licenses", "$dist\video", "$dist\modules" | Out-Null

Write-Host "== kode dan aset"
git archive --format=zip -o "$repo\dist\src.zip" HEAD app assets characters engine examples guides library set stage styles tools package.json package-lock.json pyproject.toml README.md .env.example docs/licenses.md
Expand-Archive "$repo\dist\src.zip" $dist -Force; Remove-Item "$repo\dist\src.zip"
Remove-Item -Recurse -Force "$dist\assets\brands\malas"  # the owner's own brand, not part of a public release

Write-Host "== Python"
uv python install 3.13 --install-dir "$repo\dist\py"
$py = Get-ChildItem "$repo\dist\py" -Directory | Where-Object { -not $_.LinkType -and $_.Name -like "cpython-3.13.*" } | Select-Object -First 1
Move-Item $py.FullName "$run\python"; Remove-Item -Recurse -Force "$repo\dist\py"
Get-ChildItem "$run\python" -Recurse -Filter EXTERNALLY-MANAGED | Remove-Item
uv export --frozen --no-dev --no-emit-project --no-hashes -o "$repo\dist\req.txt" | Out-Null
uv pip install --python "$run\python\python.exe" --link-mode copy -r "$repo\dist\req.txt"; Remove-Item "$repo\dist\req.txt"

Write-Host "== Node, Three.js, Chromium"
Copy-Item (Get-Command node.exe).Source "$run\bin\node.exe"
$nodeLicense = Join-Path (Split-Path (Get-Command node.exe).Source) "LICENSE"; if (Test-Path $nodeLicense) { Copy-Item $nodeLicense "$run\licenses\node.txt" }
Push-Location $dist
npm ci --omit=dev --no-audit --no-fund
$env:PLAYWRIGHT_BROWSERS_PATH = "$run\browsers"; npx playwright install chromium --only-shell
Pop-Location
Get-ChildItem "$run\browsers" -Directory -Filter "ffmpeg*" | Remove-Item -Recurse -Force  # only for recording the browser

Write-Host "== ffmpeg"
$ff = "8.0"; $url = "https://github.com/GyanD/codexffmpeg/releases/download/$ff/ffmpeg-$ff-essentials_build.zip"
Invoke-WebRequest $url -OutFile "$repo\dist\ff.zip"; Write-Host "sha256 $((Get-FileHash "$repo\dist\ff.zip").Hash)"
Expand-Archive "$repo\dist\ff.zip" "$repo\dist\ff"; $f = (Get-ChildItem "$repo\dist\ff" -Directory)[0].FullName
Copy-Item "$f\bin\ffmpeg.exe" "$run\bin\"; Copy-Item "$f\LICENSE" "$run\licenses\ffmpeg.txt"; Remove-Item -Recurse -Force "$repo\dist\ff", "$repo\dist\ff.zip"
@"
Programs in this folder are separate works with their own licenses.
ffmpeg $ff (GPL-3.0, build by gyan.dev): source at https://ffmpeg.org/releases/ffmpeg-$ff.tar.xz, build and library sources at https://github.com/GyanD/codexffmpeg/releases/tag/$ff
Node.js (MIT): https://github.com/nodejs/node
Chromium headless shell (BSD-3-Clause and others), fetched by Playwright (Apache-2.0): https://www.chromium.org
Python (PSF): runtime\python\LICENSE.txt. Packages keep their license files in runtime\python\Lib\site-packages\*.dist-info
Voice models are not included; they are downloaded at first start. Supertonic 3 uses OpenRAIL-M, which limits some uses.
See docs\licenses.md for everything else.
"@ | Set-Content -Encoding utf8 "$run\licenses\README.txt"

Write-Host "== Panggung.exe"
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /codepage:65001 "/win32icon:$PSScriptRoot\panggung.ico" /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Core.dll "/out:$dist\Panggung.exe" "$PSScriptRoot\launcher.cs"
Copy-Item "$PSScriptRoot\panggung.cmd" $dist
Set-Content -Encoding ascii "$dist\version.txt" $Version

Write-Host "== pemasang"
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { choco install innosetup --no-progress -y | Out-Null; $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
& $iscc /Qp "/DVersion=$Version" "$PSScriptRoot\installer.iss"
Get-ChildItem $run -Directory | ForEach-Object { "{0,-10} {1:N0} MB" -f $_.Name, ((Get-ChildItem $_.FullName -Recurse -File | Measure-Object Length -Sum).Sum / 1MB) }
$setup = Get-Item "$repo\dist\Panggung-Setup-$Version.exe"; "{0} {1:N0} MB" -f $setup.Name, ($setup.Length / 1MB)
"$((Get-FileHash $setup).Hash.ToLower())  $($setup.Name)" | Set-Content -Encoding ascii "$repo\dist\SHA256SUMS.txt"
