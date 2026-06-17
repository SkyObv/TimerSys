@echo off
chcp 65001 > nul
echo ==========================================
echo    正在启动调度与执行器服务
echo ==========================================
echo.

echo 正在启动 调度器服务 (端口: 9010) ...
start "Dispatch-Service" cmd /k "D:\pythonproject\timer-sys\TimerBackend\.venv\Scripts\python.exe" -m uvicorn server.dispatch:create_app --reload --log-config log_config.json ^
--host 127.0.0.1 ^
--port 9010 ^
--workers 1
echo 调度器服务已启动
    