from master.templating import templates


async def login_page_view(request):
    """渲染登录页面"""
    return templates.TemplateResponse(request, "pages/login.html")


async def server_page_view(request):
    """渲染服务器管理页面"""
    return templates.TemplateResponse(request, "pages/server.html")