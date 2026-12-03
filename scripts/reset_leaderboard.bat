@echo off
REM Deletes the local leaderboard database so the exhibit starts fresh for a
REM new group/day. sqlite recreates the file (and its table) automatically
REM the next time the game runs - see leaderboard_db.py's _connect().
cd /d "%~dp0\.."

set "DB_PATH=src\leaderboard.db"

if /i "%~1"=="-y" goto :confirmed
if /i "%~1"=="--force" goto :confirmed

set /p "REPLY=This will permanently erase the leaderboard (%DB_PATH%). Continue? [y/N] "
if /i "%REPLY%"=="y" goto :confirmed
if /i "%REPLY%"=="yes" goto :confirmed
echo Cancelled.
exit /b 1

:confirmed
if exist "%DB_PATH%" (
    del "%DB_PATH%"
    echo Leaderboard reset: %DB_PATH% deleted.
) else (
    echo Nothing to reset: %DB_PATH% doesn't exist.
)
