@echo off
rem Tidies lcoe-thesis-repo (2026-12-06). Double-click once (close Excel first), then delete this file.
rem Leaves only the .py scripts and .png figures in the figure folders (2.6 - Fig 1/2/3, App 5.2).
rem Everything else there is MOVED to UK MODEL\archive\2026-12-06_figure_folder_extras (nothing is deleted),
rem except the Excel lock file ~$..., which is removed.
cd /d "%~dp0"
set "ARC=..\UK MODEL\archive\2026-12-06_figure_folder_extras"
for %%D in ("2.6 - Fig 1" "2.6 - Fig 2" "2.6 - Fig 3" "App 5.2") do (
  if exist "2_UK_Model\%%~D" (
    if not exist "%ARC%\%%~D" mkdir "%ARC%\%%~D"
    if exist "2_UK_Model\%%~D\~$*" del /a /q "2_UK_Model\%%~D\~$*"
    for %%F in ("2_UK_Model\%%~D\*") do (
      if /i not "%%~xF"==".py" if /i not "%%~xF"==".png" move "%%F" "%ARC%\%%~D\" >nul && echo moved %%~D\%%~nxF
    )
  )
)
rem stray folder created by mistake on 2026-12-06 (only holds copies of the App 5.2 scripts)
if exist "2_UK_Model\2.9 - Fig 4" rd /s /q "2_UK_Model\2.9 - Fig 4" && echo removed stray folder 2.9 - Fig 4
rem the superseded Fig 2 version (its .py and .png would otherwise stay)
for %%F in (fig2_curtailment_levers.py fig2_curtailment_levers.png) do (
  if exist "2_UK_Model\2.6 - Fig 2\%%F" move "2_UK_Model\2.6 - Fig 2\%%F" "%ARC%\2.6 - Fig 2\" >nul && echo moved 2.6 - Fig 2\%%F
)
for /d /r %%P in (__pycache__) do if exist "%%P" rd /s /q "%%P"
echo.
echo Done. Moved files are in "%ARC%".
pause
