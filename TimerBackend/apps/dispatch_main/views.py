from apps.dispatch_main.models import Machine
from utils.pagination import Paginator
from fastapi import HTTPException


async def get_machine_all_view(page,request):
    """获取所有机器状态列表，支持分页"""
    queryset = Machine.all()
    paginator = Paginator(
        now_page=page,
        queryset=queryset,
        request=request,
    )
    json_data = await paginator.paginate()
    return json_data

async def heart_res_view(mach_req):
    """心跳接收"""
    machine = await Machine.get_or_none(ip=mach_req.ip,port=mach_req.port)
    if not machine:
        raise HTTPException(status_code=404, detail="未找到对应的机器信息")
    return {
                "msg": "心跳接收成功",
                "machine": machine.name,
                "code": 200
            }