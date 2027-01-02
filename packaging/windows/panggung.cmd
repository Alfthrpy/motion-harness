@echo off
rem The same commands as `uv run stage ...`, with the bundled programs. Also the entry for an MCP client: panggung.cmd mcp
setlocal
cd /d "%~dp0"
set "PATH=%~dp0runtime\bin;%PATH%"
set "PLAYWRIGHT_BROWSERS_PATH=%~dp0runtime\browsers"
set PYTHONUTF8=1
set PYTHONNOUSERSITE=1
set PYTHONHOME=
set PYTHONPATH=
"%~dp0runtime\python\python.exe" -m stage %*
