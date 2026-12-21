@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if "%~1"=="" (
    if not exist "rides\Review.html" (
        echo Drop MP4 or MKV recordings onto this file to generate previews.
        pause
        popd
        exit /b 0
    )
) else (
    ".vision\Scripts\python.exe" -u -X utf8 ride_batch.py %*
    if errorlevel 1 (
        echo Preview generation failed. See details above.
        pause
        popd
        exit /b 1
    )
)
start "" "rides\Review.html"
popd
