@echo off
rem Publishes this folder to GitHub: https://github.com/karthikvenkatesh2005/LCOE---FYR
rem Double-click it. A browser window may open once to sign in to GitHub.
cd /d "%~dp0"
git --version >nul 2>&1 || (echo Git is not installed. Install it from https://git-scm.com then run this again. & pause & exit /b 1)
echo.
echo This will REPLACE everything currently on GitHub in LCOE---FYR with this folder.
echo (The repo only holds the files you uploaded by hand, so nothing else is lost.)
set /p OK=Type YES to continue: 
if /i not "%OK%"=="YES" (echo Cancelled. & pause & exit /b 0)
if not exist ".git" git init -b main
git add .
git status --short
echo.
echo Check the list above: no .zip, no archive_ folder, no ~$ files.
set /p OK2=Type YES to commit and upload: 
if /i not "%OK2%"=="YES" (echo Cancelled. Nothing uploaded. & pause & exit /b 0)
git commit -m "Initial commit: LCOE model, UK curtailment model, Streamlit app"
git remote remove origin >nul 2>&1
git remote add origin https://github.com/karthikvenkatesh2005/LCOE---FYR.git
git push -u origin main --force
echo.
echo Done. Open https://github.com/karthikvenkatesh2005/LCOE---FYR
pause
