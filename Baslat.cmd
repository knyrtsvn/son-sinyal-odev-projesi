@echo off
setlocal
title son-sinyal-odev-projesi
pushd "%~dp0"
if exist "%SystemRoot%\py.exe" (
    "%SystemRoot%\py.exe" -3 "son_sinyal.py"
    goto sonuc
)
if exist "%LocalAppData%\Programs\Python\Launcher\py.exe" (
    "%LocalAppData%\Programs\Python\Launcher\py.exe" -3 "son_sinyal.py"
    goto sonuc
)
for %%V in (315 314 313 312 311 310 39) do (
    if exist "%LocalAppData%\Programs\Python\Python%%V\python.exe" (
        "%LocalAppData%\Programs\Python\Python%%V\python.exe" "son_sinyal.py"
        goto sonuc
    )
    if exist "%ProgramFiles%\Python%%V\python.exe" (
        "%ProgramFiles%\Python%%V\python.exe" "son_sinyal.py"
        goto sonuc
    )
)
where py.exe >nul 2>&1
if not errorlevel 1 (
    py.exe -3 "son_sinyal.py"
    goto sonuc
)
where python.exe >nul 2>&1
if not errorlevel 1 (
    python.exe "son_sinyal.py"
    goto sonuc
)
echo Python 3 bulunamadi. Python kurulumunda Tcl/Tk ve PATH seceneklerini etkinlestirin.
pause
popd
exit /b 1
:sonuc
set "sonuc=%errorlevel%"
if not "%sonuc%"=="0" pause
popd
exit /b %sonuc%
