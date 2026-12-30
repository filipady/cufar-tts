@echo off
chcp 65001 >nul
cd /d "%~dp0"

rem conexiuni lente: 180 s de asteptare si 15 reincercari la fiecare descarcare
set PIP_DEFAULT_TIMEOUT=180
set PIP_RETRIES=15
set HF_HUB_DOWNLOAD_TIMEOUT=60

py -3.12 -m venv .venv || py -3.13 -m venv .venv || goto eroare
call .venv\Scripts\activate.bat || goto eroare
python -m pip install --upgrade pip

set N=0
:biblioteci
set /a N+=1
python -m pip install -r requirements.txt && goto gata_biblioteci
echo Incercarea %N% din 5 a esuat.
if %N% LSS 5 goto biblioteci
goto eroare
:gata_biblioteci

set N=0
:modele
set /a N+=1
python descarca_modele.py && goto gata_modele
echo Incercarea %N% din 5 a esuat.
if %N% LSS 5 goto modele
goto eroare
:gata_modele

echo.
echo Instalare terminata.
pause
exit /b 0

:eroare
echo.
echo Instalarea s-a oprit. Citeste eroarea de mai sus.
pause
exit /b 1
