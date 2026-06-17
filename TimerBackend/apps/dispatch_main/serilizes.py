from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class MachineSerializes(BaseModel):
    """机器信息"""
    id : int
    name : str
    ip : str
    port : int
    status : str
    type : str
    create_time : datetime
    online_time : Optional[datetime]
    heart_time : Optional[datetime]

    model_config = ConfigDict(from_attributes=True)

class GetALLMachineSerializes(BaseModel):
    """获取所有机器信息"""
    now_page : int
    all_page : int
    all_data : int
    next_page : Optional[str]
    last_page : Optional[str]
    data : list[MachineSerializes]

class HeartMachineRequestSerializes(BaseModel):
    """心跳请求参数解析"""
    ip : str
    port : int