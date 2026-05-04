from apps.dispatch_main.models import Machine
from utils.pagination import Paginator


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
