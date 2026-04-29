from fastapi import APIRouter

router = APIRouter(
    prefix="/machines",
    tags=["执行器心跳模块"],
)

@router.get('/get/list')
async def heartbeat_send():
    """心跳发送"""
    pass