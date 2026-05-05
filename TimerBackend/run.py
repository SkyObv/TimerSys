"""
运行此文件，生成启动文件
"""
from server.machines import create_app as create_machines_app
from server.dispatch import create_app as create_dispatch_app
from server.mycelery import create_app as create_mycelery_app
from server import settings
import sys

machines_app = create_machines_app()                                           # 执行器服务
dispatch_app = create_dispatch_app()                                           # 调度器服务
celery_app = create_mycelery_app()                                             # 后台任务worker

if __name__ == "__main__":
    python_exe = sys.executable
    bat_file_name = "run_dispatch.bat"
    bat_file_name_2 = "run_machines.bat"

    bat_content = f"""@echo off
chcp 65001 > nul
echo ==========================================
echo    正在启动调度与执行器服务
echo ==========================================
echo.

echo 正在启动 调度器服务 (端口: {settings.DISPATCH_CONFING['port']}) ...
start "Dispatch-Service" cmd /k "{python_exe}" -m uvicorn server.dispatch:create_app --reload --log-config log_config.json ^
--host {settings.DISPATCH_CONFING['ip']} ^
--port {settings.DISPATCH_CONFING['port']} ^
--workers {settings.DISPATCH_CONFING['worker']}
echo 调度器服务已启动
    """
    bat_content_2 = f"""@echo off
chcp 65001 > nul
echo ==========================================
echo    正在启动调度与执行器服务
echo ==========================================
echo.

echo 正在启动 调度器服务 (端口: {settings.MACHINE_CONFING['port']}) ...
start "Dispatch-Service" cmd /k "{python_exe}" -m uvicorn server.machines:create_app --reload --log-config log_config.json ^
--host {settings.MACHINE_CONFING['ip']} ^
--port {settings.MACHINE_CONFING['port']} ^
--workers {settings.MACHINE_CONFING['worker']}
echo 调度器服务已启动

echo ==========================================
echo    正在启动执行器Worker
echo ==========================================
echo.
start "Dispatch-Service" cmd /k "{python_exe}" -m celery -A ^
run.create_app ^
worker -P solo
echo 执行器Worker已启动
    """

    with open(bat_file_name, "w", encoding="utf-8") as f:
        f.write(bat_content)

    with open(bat_file_name_2, "w", encoding="utf-8") as f:
        f.write(bat_content_2)