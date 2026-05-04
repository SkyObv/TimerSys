from fastapi import APIRouter

router = APIRouter(
    prefix="/machines",
    tags=["执行器模块"],
)

@router.get("/ping")
async def ping():
    """在线测试"""
    pass