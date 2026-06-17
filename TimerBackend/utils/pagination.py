from tortoise.queryset import QuerySet
from fastapi import HTTPException

class Paginator:
    """分页类"""
    max_data = 20                                                              # 一页数据
    all_page : int = 0
    all_data : int = 0
    next_page : str= None
    last_page : str = None
    now_page : int = None
    data : list = None                                                         # 返回数据集

    queryset : QuerySet                                                        # 数据集

    def __init__(self, queryset: QuerySet, request, now_page: int = 1, max_data: int = 20):
        """
        :param queryset: 查询集
        :param request: 请求对象
        :param now_page: 当前页数据
        :param max_data: 最大数据返回值
        """
        self.queryset = queryset
        self.now_page = now_page
        self.max_data = max_data
        self.request = request

    def _build_url(self, target_page: int) -> str:
        """内部方法：根据目标页码生成完整的 URL"""
        # Starlette 的 URL 对象自带方法：保留原有参数，并覆盖指定的参数
        new_url = self.request.url.include_query_params(page=target_page)
        # 转回字符串
        return str(new_url)

    def __to_dict(self) -> dict:
        """返回分页结果"""
        return {
            "now_page": self.now_page,
            "all_page": self.all_page,
            "all_data": self.all_data,
            "next_page": self.next_page,
            "last_page": self.last_page,
            "data": self.data,
        }

    async def paginate(self) -> dict:
        """执行分页"""
        self.all_data = await self.queryset.count()
        self.all_page = (self.all_data + self.max_data - 1) // self.max_data if self.all_data > 0 else 1

        if  self.now_page > self.all_page or self.now_page < 1:
            raise HTTPException(
                status_code=400,
                detail=f"请求的页码无效"
            )

        offset = (self.now_page - 1) * self.max_data
        self.data = await self.queryset.offset(offset).limit(self.max_data)

        # 生成上一页和下一页的 URL
        self.next_page = self._build_url(self.now_page + 1) if self.now_page < self.all_page else None
        self.last_page = self._build_url(self.now_page - 1) if self.now_page > 1 else None

        return self.__to_dict()