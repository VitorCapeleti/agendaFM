from __future__ import annotations

from typing import Any

from starlette.templating import Jinja2Templates as StarletteJinja2Templates


class AppJinja2Templates(StarletteJinja2Templates):
    """
    Subclasse de Jinja2Templates que aceita de forma transparente tanto
    o padrão tradicional:
        templates.TemplateResponse("template.html", {"request": request, ...})
    quanto o formato introduzido no Starlette moderno:
        templates.TemplateResponse(request=request, name="template.html", context={...})
    """

    def TemplateResponse(self, *args: Any, **kwargs: Any):
        if args and isinstance(args[0], str):
            name = args[0]
            context = args[1] if len(args) > 1 else kwargs.pop("context", {})
            request = context.get("request") if isinstance(context, dict) else kwargs.pop("request", None)
            return super().TemplateResponse(request=request, name=name, context=context, **kwargs)
        return super().TemplateResponse(*args, **kwargs)


templates = AppJinja2Templates(directory="app/templates")
