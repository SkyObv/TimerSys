from fastapi import APIRouter, Request
from apps.dispatch_main.views import get_machine_all_view,heart_res_view
from apps.dispatch_main.serilizes import GetALLMachineSerializes,HeartMachineRequestSerializes

router = APIRouter(
    prefix="/dispatch",
    tags=["执行器管理模块"],
)

@router.post('/delete/one')
async def delete_machine_one():
    """删除一台执行器信息"""
    pass

@router.post('/modify/one')
async def modify_machine_one():
    """修改一台执行器信息"""
    pass

@router.get('/get/one')
async def get_machine_one():
    """获取单台夫执行器信息"""
    pass

@router.get('/get/all', response_model=GetALLMachineSerializes)
async def get_machine_all(
        request: Request,
        page: int = 1,
):
    """获取所有执行器信息"""
    return await get_machine_all_view(page=page,request=request)

@router.post('/heart')
async def heart_res(mach_req:HeartMachineRequestSerializes):
    """心跳接收"""
    return await heart_res_view(mach_req)