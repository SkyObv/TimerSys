from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from .view import login_page_view, server_page_view

router = APIRouter(
    tags=["页面渲染"],
)


@router.get("/login/page", response_class=HTMLResponse, include_in_schema=False)
async def login_page(request: Request):
    """登录页面"""
    return await login_page_view(request=request)


@router.get("/server/page", response_class=HTMLResponse, include_in_schema=False)
async def server_page(request: Request):
    """服务器管理页面"""
    return await server_page_view(request=request)