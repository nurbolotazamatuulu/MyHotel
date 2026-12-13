from rest_framework.exceptions import PermissionDenied

from apps.accounts.models import Membership

from . import rls

PROPERTY_HEADER = "HTTP_X_PROPERTY_ID"


def resolve_membership(request) -> Membership:
    """Отель запроса: из заголовка X-Property-Id, иначе первый доступный пользователю."""
    qs = Membership.objects.select_related("property").filter(user=request.user, is_active=True)
    wanted = request.META.get(PROPERTY_HEADER)
    if wanted:
        if not wanted.isdigit():
            raise PermissionDenied("Некорректный X-Property-Id")
        qs = qs.filter(property_id=int(wanted))
    membership = qs.order_by("property_id").first()
    if membership is None:
        raise PermissionDenied("Нет доступа к отелю")
    return membership


class PropertyScopedMixin:
    """Для DRF-вьюх с данными отеля: проверяет членство и включает RLS на нужный property_id."""

    #: роли, которым разрешён доступ; None — любая активная роль
    allowed_roles: set[str] | None = None
    #: роли, которым разрешена запись (POST/PUT/PATCH/DELETE)
    write_roles: set[str] = {"owner"}

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        membership = resolve_membership(request)
        if self.allowed_roles is not None and membership.role not in self.allowed_roles:
            raise PermissionDenied("Недостаточно прав")
        if request.method not in ("GET", "HEAD", "OPTIONS") and membership.role not in self.write_roles:
            raise PermissionDenied("Недостаточно прав")
        request.membership = membership
        rls.set_property(membership.property_id)
