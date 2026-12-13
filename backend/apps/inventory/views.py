from django.db.models import Prefetch
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.views import PropertyScopedMixin

from .models import Bed, RatePlan, Room, RoomType, Zone
from .serializers import RatePlanSerializer, RoomSerializer, RoomTypeSerializer, ZoneSerializer

MONEY_ROLES = {"owner", "admin", "accountant"}


class InventoryView(PropertyScopedMixin, APIView):
    """Номерной фонд отеля одним запросом: категории, номера с кроватями и местами, тарифы, зоны.

    Горничная получает фонд без тарифов: суммы ей не показываются (ТЗ, «Роли и права»).
    Фильтра по property_id в коде нет намеренно: изоляцию делает RLS в PostgreSQL.
    """

    def get(self, request):
        rooms = Room.objects.select_related("room_type").prefetch_related(
            Prefetch("beds", queryset=Bed.objects.prefetch_related("places"))
        )
        data = {
            "property": {
                "id": request.membership.property_id,
                "name": request.membership.property.name,
                "currency": request.membership.property.currency,
            },
            "role": request.membership.role,
            "room_types": RoomTypeSerializer(RoomType.objects.all(), many=True).data,
            "rooms": RoomSerializer(rooms, many=True).data,
            "zones": ZoneSerializer(Zone.objects.all(), many=True).data,
        }
        if request.membership.role in MONEY_ROLES:
            data["rate_plans"] = RatePlanSerializer(RatePlan.objects.filter(is_active=True).order_by("room_type", "-price_mode"), many=True).data
        data["totals"] = {
            "rooms": len(data["rooms"]),
            "places": sum(r["capacity"] for r in data["rooms"]),
        }
        return Response(data)


class RatePlanDetailView(PropertyScopedMixin, generics.RetrieveUpdateAPIView):
    """Цены меняет только владелец."""

    allowed_roles = MONEY_ROLES
    write_roles = {"owner"}
    serializer_class = RatePlanSerializer
    queryset = RatePlan.objects.all()
    http_method_names = ["get", "patch"]
