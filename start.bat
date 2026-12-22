@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
rem Windows: double-click to start the app. The first start downloads about 8 GB, all into this folder.
set HF_HOME=%~dp0models
set HF_HUB_DISABLE_SYMLINKS_WARNING=1
set PIP_NO_CACHE_DIR=1
set PYTHONUTF8=1

if not exist .venv\Scripts\python.exe (
  where py >nul 2>nul && (py -3 -m venv .venv) || (python -m venv .venv)
)
if not exist .venv\Scripts\python.exe (echo Python was not found. Install Python 3.12 or newer. & pause & exit /b 1)

echo [1/4] Starting the database...
docker info >nul 2>nul || (echo Docker is not running. Open Docker Desktop, wait until it is ready, then run this again. & pause & exit /b 1)
docker compose up -d --wait db || (echo The database did not start. & pause & exit /b 1)

echo [2/4] Checking Python packages...
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || goto failed
.venv\Scripts\python -c "import torch" >nul 2>nul && goto models
where nvidia-smi >nul 2>nul && (set TORCH=cu126) || (set TORCH=cpu)
echo       Installing PyTorch (%TORCH%). This is the slow part, but only once...
.venv\Scripts\python -m pip install -q --disable-pip-version-check torch --index-url https://download.pytorch.org/whl/%TORCH% || goto failed
:models
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements-models.txt || goto failed
.venv\Scripts\python -c "import torch; print('      Graphics card:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'not used')"
if not exist .env copy .env.example .env >nul

echo [3/4] Preparing the law for search...
.venv\Scripts\python -m zakonrag.index || goto failed

if "%1"=="evaluate" (
  .venv\Scripts\python -m zakonrag.evaluate %2
  pause
  exit /b
)
echo [4/4] Starting the app. Open http://localhost:8000 when it says "startup complete".
echo       Press Ctrl+C to stop.
.venv\Scripts\python -m uvicorn zakonrag.api:app --port 8000
pause
exit /b

:failed
echo.
echo Something went wrong. The message above says what.
pause
exit /b 1
