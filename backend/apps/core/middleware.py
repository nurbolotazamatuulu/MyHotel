from . import rls


class RlsResetMiddleware:
    """Каждый запрос начинается с пустым контекстом RLS: без отеля строки не видны.

    Отель выставляет API-вьюха после проверки членства (см. apps.core.views).
    Платформенная админка /admin/ доступна только суперпользователю и работает без RLS.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        rls.reset()
        user = getattr(request, "user", None)
        if request.path.startswith("/admin/") and user is not None and user.is_authenticated and user.is_superuser:
            rls.set_bypass(True)
        try:
            return self.get_response(request)
        finally:
            rls.reset()
