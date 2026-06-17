@echo off
chcp 65001 > nul
echo ==========================================
echo    正在启动调度与执行器服务
echo ==========================================
echo.

echo 正在启动 调度器服务 (端口: 9000) ...
start "Dispatch-Service" cmd /k "D:\pythonproject\timer-sys\TimerBackend\.venv\Scripts\python.exe" -m uvicorn server.machines:create_app --reload --log-config log_config.json ^
--host 127.0.0.1 ^
--port 9000 ^
--workers 1
echo 调度器服务已启动

echo ==========================================
echo    正在启动执行器Worker
echo ==========================================
echo.
start "Dispatch-Service" cmd /k "D:\pythonproject\timer-sys\TimerBackend\.venv\Scripts\python.exe" -m celery -A ^
run.celery_app ^
worker -P solo
echo 执行器Worker已启动
    