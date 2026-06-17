from fastapi import APIRouter, Request
from .views import get_all_tasks_view, create_timer_view
from .serilizes import GetALLTaskManagerSerializes

router = APIRouter(
    prefix="/task",
    tags=["任务管理模块"],
)

@router.get("/get/all", response_model=GetALLTaskManagerSerializes)
async def get_all_tasks(
        request: Request,
        page: int = 1,
):
    """获取所有任务列表"""
    return await get_all_tasks_view(page=page, request=request)

@router.post("/create/timer")
async def create_timer(
        request: Request,
):
    """创建定时器"""
    return await create_timer_view(request=request)

@router.post("/create/task")
async def create_task():
    """创建一个任务"""