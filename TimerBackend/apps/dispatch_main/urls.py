from fastapi import APIRouter

router = APIRouter(
    prefix="/dispatch",
    tags=["主服务调度模块"],
)

