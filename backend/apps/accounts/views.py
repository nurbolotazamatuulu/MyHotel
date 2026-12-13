from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import MembershipSerializer


def me_payload(user):
    memberships = user.memberships.filter(is_active=True).select_related("property").order_by("property_id")
    return {
        "id": user.id,
        "name": user.name,
        "phone": user.phone,
        "memberships": MembershipSerializer(memberships, many=True).data,
    }


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        phone = (request.data.get("phone") or "").strip().replace(" ", "")
        password = request.data.get("password") or ""
        user = authenticate(request, phone=phone, password=password)
        if user is None:
            return Response({"detail": "Неверный телефон или пароль"}, status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        return Response(me_payload(user))


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(me_payload(request.user))
