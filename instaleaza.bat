@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.12 -m venv .venv || goto eroare
call .venv\Scripts\activate.bat || goto eroare
python -m pip install --upgrade pip || goto eroare
python -m pip install -r requirements.txt || goto eroare
python descarca_modele.py || goto eroare
echo.
echo Instalare terminata.
pause
exit /b 0
:eroare
echo.
echo Instalarea s-a oprit. Citeste eroarea de mai sus.
pause
exit /b 1
