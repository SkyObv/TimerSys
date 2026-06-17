from utils.pagination import Paginator
from .models import TaskManager

async def get_all_tasks_view(page, request):
    """获取所有任务信息,支持分页"""
    queryset = TaskManager.all()
    paginator = Paginator(
        now_page=page,
        queryset=queryset,
        request=request,
    )
    json_data = await paginator.paginate()
    return json_data

async def create_timer_view(request):
    """创建定时器"""
    data = await request.json()