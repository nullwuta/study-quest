@echo off
cd /d "%~dp0"
set PYTHONUNBUFFERED=1
echo.
echo  Study Quest — Ctrl+C neste CMD fecha o servidor e libera a porta.
echo.

where py >nul 2>&1
if %ERRORLEVEL%==0 (
  py -3 -u serve.py
  goto :after
)

where python >nul 2>&1
if %ERRORLEVEL%==0 (
  python -u serve.py
  goto :after
)

echo  Python 3 nao encontrado. Instale Python e rode de novo.
pause
exit /b 1

:after
set EXITCODE=%ERRORLEVEL%
echo.
if %EXITCODE% neq 0 (
  echo  Falha ao iniciar. Veja a mensagem acima.
  pause
  exit /b %EXITCODE%
)
echo  Conexao encerrada.
pause
