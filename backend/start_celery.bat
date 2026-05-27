@echo off
echo Starting Celery Worker and Beat for TEST_LAB System...
echo.

REM 切换到Django项目目录
cd /d "%~dp0"

REM 设置Docker Redis环境变量（无密码）
REM 注意：在Docker环境中，Redis主机名是 'redis'，不是 'localhost'
set REDIS_HOST=redis
set REDIS_PORT=6379
set REDIS_DB=1
set REDIS_PASSWORD=

echo Starting Celery Worker...
start "Celery Worker" cmd /k "set REDIS_HOST=redis& set REDIS_PORT=6379& set REDIS_DB=1& set REDIS_PASSWORD=& celery -A main_backend worker --loglevel=info --pool=solo"

echo Waiting for worker to start...
timeout /t 3 /nobreak > nul

echo Starting Celery Beat...
start "Celery Beat" cmd /k "set REDIS_HOST=redis& set REDIS_PORT=6379& set REDIS_DB=1& set REDIS_PASSWORD=& celery -A main_backend beat --loglevel=info"

echo.
echo Celery Worker and Beat started successfully!
echo Worker window: Celery Worker
echo Beat window: Celery Beat
echo.
echo Press any key to close this window...
pause > nul
