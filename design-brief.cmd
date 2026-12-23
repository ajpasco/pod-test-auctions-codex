@echo off
rem Runs the bash script of the same name from Command Prompt or PowerShell through Git for Windows.
setlocal
rem Never run a git.exe or bash.exe planted in the current folder.
set "NoDefaultCurrentDirectoryInExePath=1"
set "POD_BASH="
set "POD_GIT_CORE="
for /f "delims=" %%G in ('git --exec-path 2^>nul') do set "POD_GIT_CORE=%%~fG"
if defined POD_GIT_CORE if exist "%POD_GIT_CORE%\..\..\..\bin\bash.exe" set "POD_BASH=%POD_GIT_CORE%\..\..\..\bin\bash.exe"
if not defined POD_BASH if exist "%ProgramFiles%\Git\bin\bash.exe" set "POD_BASH=%ProgramFiles%\Git\bin\bash.exe"
if not defined POD_BASH if exist "%LocalAppData%\Programs\Git\bin\bash.exe" set "POD_BASH=%LocalAppData%\Programs\Git\bin\bash.exe"
if not defined POD_BASH (
    echo %~n0: Git for Windows is required. Install it from https://git-scm.com/download/win 1>&2
    exit /b 1
)
set "POD_SCRIPT=%~dpn0"
set "POD_SCRIPT=%POD_SCRIPT:\=/%"
rem exec runs the script with the interpreter its first line names (bash, or sh for cost).
"%POD_BASH%" -c "exec \"$0\" \"$@\"" "%POD_SCRIPT%" %*
exit /b %ERRORLEVEL%
