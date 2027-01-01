"""分页工具：统一列表接口的分页计算与元信息结构"""
from dataclasses import dataclass

DEFAULT_PAGE_SIZE = 10                                                         # 默认每页条数
MAX_PAGE_SIZE = 100                                                            # 每页最大条数


@dataclass
class PageMeta:
    """分页元信息"""
    now_page: int                                                              # 当前页码
    page_size: int                                                             # 每页条数
    all_page: int                                                              # 总页数
    all_data: int                                                              # 总条数
    next_page: str | None                                                      # 下一页链接
    last_page: str | None                                                      # 上一页链接

    @property
    def offset(self) -> int:
        """数据库查询偏移量"""
        return (self.now_page - 1) * self.page_size

    def to_dict(self) -> dict:
        """转为接口返回的字典，不含内部使用的 offset"""
        return {
            "now_page": self.now_page,
            "all_page": self.all_page,
            "all_data": self.all_data,
            "next_page": self.next_page,
            "last_page": self.last_page,
        }


def build_page_meta(page: int, page_size: int, total: int, base_url: str,
                    max_page_size: int = MAX_PAGE_SIZE) -> PageMeta:
    """计算分页元信息，页码与每页条数会被钳制到合法范围"""
    page = max(page, 1)
    page_size = min(max(page_size, 1), max_page_size)
    all_page = max((total + page_size - 1) // page_size, 1)
    base = base_url.rstrip("/")
    return PageMeta(
        now_page=page,
        page_size=page_size,
        all_page=all_page,
        all_data=total,
        next_page=f"{base}?page={page + 1}&page_size={page_size}" if page < all_page else None,
        last_page=f"{base}?page={page - 1}&page_size={page_size}" if page > 1 else None,
    )