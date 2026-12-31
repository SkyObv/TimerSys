from fastapi.templating import Jinja2Templates

import settings

templates = Jinja2Templates(directory=settings.TEMPLATE_DIR)