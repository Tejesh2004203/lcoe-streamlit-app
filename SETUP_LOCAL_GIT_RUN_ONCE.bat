@echo off
rem Creates a LOCAL git repository in this folder and makes the first commit.
rem It does NOT create anything on GitHub and uploads nothing: there is no remote.
cd /d "%~dp0"
git --version >nul 2>&1 || (echo Git is not installed or not on PATH. & pause & exit /b 1)
if exist ".git" (echo This folder is already a git repository. & pause & exit /b 0)
git init -b main
git add .
git commit -m "Initial structure: 1_Base_LCOE, 2_UK_Model, Streamlit app, READMEs"
echo.
echo Done. Local repository only. To publish later: create an empty repo on GitHub, then
echo   git remote add origin ^<url^>   and   git push -u origin main
pause
