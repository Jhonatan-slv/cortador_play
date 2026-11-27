@echo off
chcp 65001 >nul
title Instalar Cortador Play
cd /d "%~dp0"
echo Instalando o que o Cortador precisa (so na primeira vez)...
python -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo.
  echo Nao consegui instalar. Confira se o Python esta instalado e no PATH.
  pause
  exit /b
)
echo Criando o atalho na Area de Trabalho...
wscript "%~dp0CRIAR_ATALHO.vbs"
echo.
echo Tudo pronto! Abra o "Cortador Play" pela Area de Trabalho.
pause
