from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Account
from .serializers import AccountSerializer, RegisterSerializer


class RegisterView(generics.CreateAPIView):
    queryset = get_user_model().objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            AccountSerializer(user.account).data,
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @method_decorator(csrf_protect)
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        refresh_token = response.data.pop("refresh", None)
        if refresh_token:
            response.set_cookie(
                settings.JWT_REFRESH_COOKIE_NAME,
                refresh_token,
                max_age=settings.JWT_REFRESH_COOKIE_AGE,
                httponly=True,
                secure=settings.JWT_REFRESH_COOKIE_SECURE,
                samesite=settings.JWT_REFRESH_COOKIE_SAMESITE,
                path=settings.JWT_REFRESH_COOKIE_PATH,
            )
        return response


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfTokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class RefreshView(TokenRefreshView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        refresh_token = request.COOKIES.get(settings.JWT_REFRESH_COOKIE_NAME)
        if not refresh_token:
            return Response(status=status.HTTP_204_NO_CONTENT)

        serializer = self.get_serializer(data={"refresh": refresh_token})
        try:
            serializer.is_valid(raise_exception=True)
        except (InvalidToken, TokenError):
            response = Response(
                {"detail": "Sessão inválida ou expirada."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
            self.clear_refresh_cookie(response)
            return response

        response = Response(serializer.validated_data)
        rotated_token = response.data.pop("refresh", None)
        if rotated_token:
            response.set_cookie(
                settings.JWT_REFRESH_COOKIE_NAME,
                rotated_token,
                max_age=settings.JWT_REFRESH_COOKIE_AGE,
                httponly=True,
                secure=settings.JWT_REFRESH_COOKIE_SECURE,
                samesite=settings.JWT_REFRESH_COOKIE_SAMESITE,
                path=settings.JWT_REFRESH_COOKIE_PATH,
            )
        return response

    @staticmethod
    def clear_refresh_cookie(response):
        response.delete_cookie(
            settings.JWT_REFRESH_COOKIE_NAME,
            path=settings.JWT_REFRESH_COOKIE_PATH,
            samesite=settings.JWT_REFRESH_COOKIE_SAMESITE,
        )


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.COOKIES.get(settings.JWT_REFRESH_COOKIE_NAME)
        if token:
            try:
                RefreshToken(token).blacklist()
            except (InvalidToken, TokenError):
                pass
        response = Response(status=status.HTTP_204_NO_CONTENT)
        RefreshView.clear_refresh_cookie(response)
        return response


class CurrentAccountView(generics.RetrieveAPIView):
    serializer_class = AccountSerializer

    def get_object(self):
        return self.request.user.account


class ResetAccountView(APIView):
    @transaction.atomic
    def post(self, request):
        account = Account.objects.select_for_update().get(user=request.user)
        account.positions.all().delete()
        account.orders.all().delete()
        account.balance = settings.INITIAL_BALANCE
        account.save(update_fields=("balance", "updated_at"))
        return Response(AccountSerializer(account).data)
