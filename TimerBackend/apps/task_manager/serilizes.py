from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class TaskManagerSerializes(BaseModel):
    """机器信息"""
    id : int
    name : str
    task : str
    description : str
    interval : Optional[int]
    crontab  : Optional[str]
    kwargs : dict
    enabled : bool
    total_run_count : int
    last_run_at: datetime
    date_changed : datetime

class GetALLTaskManagerSerializes(BaseModel):
    """获取所有机器信息"""
    now_page : int
    all_page : int
    all_data : int
    next_page : Optional[str]
    last_page : Optional[str]
    data : list[TaskManagerSerializes]

class CreateTimerSerializes(BaseModel):
    """创建定时器请求体"""
    class IntervalSerializes(BaseModel):
        every : int                                                            # 间隔数值
        period : str                                                           # 间隔类型
    class CrontabSerializes(BaseModel):
        day_of_week : Optional[str]
        month_of_year : Optional[int]
        day_of_month : Optional[int]
        hour : Optional[int]
        minute : Optional[int]
    type : str
    interval : Optional[IntervalSerializes]
    crontab : Optional[CreateTimerSerializes]
