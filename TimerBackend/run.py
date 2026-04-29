from server.machines import create_app as create_machines_app
from server.dispatch import create_app as create_dispatch_app

machines_app = create_machines_app()                                           # 执行器服务
dispatch_app = create_dispatch_app()                                           # 调度器服务