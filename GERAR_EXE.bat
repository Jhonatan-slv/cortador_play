@echo off
chcp 65001 >nul
title Gerar o aplicativo Cortador Play
cd /d "%~dp0"
echo [1/3] Instalando ferramentas (so na primeira vez)...
python -m pip install -q -r requirements.txt pyinstaller
if errorlevel 1 ( echo Erro instalando. Confira o Python. & pause & exit /b )

echo [2/3] Montando o aplicativo (.exe) - pode levar alguns minutos...
python -m PyInstaller --noconfirm --clean --windowed --name CortadorPlay --icon icone.ico ^
  --add-data "icone.ico;." --add-data "personagem;personagem" ^
  --collect-all customtkinter --collect-all imageio_ffmpeg --collect-all faster_whisper ^
  --collect-all ctranslate2 --collect-all av --collect-all onnxruntime --collect-all tokenizers --collect-all yt_dlp --collect-data cv2 ^
  app_cortador.py
if errorlevel 1 ( echo Erro ao montar o .exe. Me mande um print. & pause & exit /b )
xcopy /E /I /Y personagem "dist\CortadorPlay\personagem" >nul

echo [3/3] Criando o instalador...
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist %ISCC% (
  %ISCC% /Q instalador.iss
  echo.
  echo PRONTO! O instalador esta em: %~dp0Instalador\Instalar_CortadorPlay.exe
) else (
  echo.
  echo O .exe ficou pronto em: %~dp0dist\CortadorPlay\CortadorPlay.exe
  echo Para gerar o INSTALADOR, instale o Inno Setup 6 ^(gratis: jrsoftware.org^) e rode este arquivo de novo.
)
pause
