from master.templating import templates


def _render_page(request, template_name: str):
    """渲染页面：禁用浏览器缓存，保证模板改动后刷新即可生效"""
    response = templates.TemplateResponse(request, template_name)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response


async def login_page_view(request):
    """渲染登录页面"""
    return _render_page(request, "pages/login.html")


async def server_page_view(request):
    """渲染服务器管理页面"""
    return _render_page(request, "pages/server.html")