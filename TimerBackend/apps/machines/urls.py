from fastapi import APIRouter

router = APIRouter(
    prefix="/machines",
    tags=["机器集群管理模块"],
)

@router.post('/add/one')
async def add_machine_one():
    """添加一台执行器"""
    pass

@router.post('/delete/one')
async def delete_machine_one():
    """删除一台执行器信息"""
    pass

@router.post('/modify/one')
async def modify_machine_one():
    """修改一台执行器信息"""

@router.get('/get/one')
async def get_machine_one():
    """获取单台夫执行器信息"""
    pass

@router.get('/get/all')
async def get_machine_all():
    """获取所有执行器信息"""
    pass

@router.get('/get/list')
async def heartbeat_send():
    """心跳发送"""
    pass