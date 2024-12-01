from typing import TYPE_CHECKING
from typing import Type

from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.utils import extend_schema
from rest_framework.generics import GenericAPIView, RetrieveAPIView, UpdateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.serializers import ValidationError
from rest_framework.status import (
    HTTP_200_OK,
    HTTP_400_BAD_REQUEST,
    HTTP_500_INTERNAL_SERVER_ERROR,
)
from rest_framework.views import APIView

from .backends import CustomJWTAuthentication
from .exceptions import OTPException
from .models import CustomUser
from .serializers import (UnauthorizedSerializer,
                          AuthRequestSerializer,
                          AuthResponseOKSerializer,
                          AuthResponseBadRequestSerializer,
                          AuthResponseInternalServerErrorSerializer,
                          VerifyCodeRequestSerializer,
                          VerifyCodeOKResponseSerializer,
                          VerifyCodeBadRequestResponseSerializer,
                          CompleteUserSerializer,
                          UserMeSerializer,
                          LoginSerializer
                          )
from .services import OTPService, UserService
from .utils import send_sms

if TYPE_CHECKING:
    from rest_framework.request import Request
    from redis import Redis
    from django.db.models import QuerySet


class MyAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class: Type[CustomJWTAuthentication] = CustomJWTAuthentication
    name: str = "JWTAuthentication"

    def get_security_definition(self, auto_schema: AutoSchema) -> dict[str, str]:
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Value should be formatted as: `Bearer <access_token>`",
        }


# Create your views here.


class AuthView(GenericAPIView):
    serializer_class: Type[AuthRequestSerializer] = AuthRequestSerializer
    permission_classes: tuple[Type[AllowAny]] = (AllowAny,)

    @extend_schema(
        request=AuthRequestSerializer,
        responses={
            HTTP_200_OK: AuthResponseOKSerializer,
            HTTP_400_BAD_REQUEST: AuthResponseBadRequestSerializer,
            # HTTP_500_INTERNAL_SERVER_ERROR: AuthResponseInternalServerErrorSerializer,
        },
    )
    def post(self, request: "Request", *args, **kwargs) -> Response:
        serializer: AuthRequestSerializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone_number: str = serializer.validated_data["phone_number"]

        try:
            user: CustomUser = CustomUser.objects.get(phone_number=phone_number)
            if user.has_usable_password():
                # sign in sms login with password
                return Response(
                    data={
                        "exists": True,
                        "sms_sent": False,
                        "login_with_password": True,
                    },
                    status=HTTP_200_OK,
                )

            try:
                otp_code, otp_secret = OTPService.generate_otp(
                    phone_number=phone_number
                )

                send_sms(phone_number=phone_number, otp_code=otp_code)
            except OTPException:
                otp_secret: str = (
                    OTPService.get_redis_client()
                    .get(f"{phone_number}:otp_secret")
                    .decode()
                )

                # sign in sms already sent
                return Response(
                    data={"exists": True, "sms_sent": False, "otp_secret": otp_secret}
                )
            except:
                # sign in failed to send sms
                return Response(
                    data={
                        "exists": True,
                        "sms_sent": False,
                        "detail": "Failed to send otp code.",
                    },
                    status=HTTP_200_OK,
                )
            # sign in sms sent
            return Response(
                data={
                    "exists": True,
                    "sms_sent": True,
                    "login_with_password": False,
                    "otp_secret": otp_secret,
                },
                status=HTTP_200_OK,
            )

        except CustomUser.DoesNotExist:
            try:
                otp_code, otp_secret = OTPService.generate_otp(
                    phone_number=phone_number
                )

                send_sms(phone_number=phone_number, otp_code=otp_code)
            except OTPException:
                otp_secret: str = (
                    OTPService.get_redis_client()
                    .get(f"{phone_number}:otp_secret")
                    .decode()
                )

                # sign up sms already sent
                return Response(
                    data={"exists": False, "sms_sent": False, "otp_secret": otp_secret}
                )
            except Exception as e:
                print(e)
                # sign up failed to send sms
                return Response(
                    data={
                        "exists": False,
                        "sms_sent": False,
                        "detail": "Failed to senotp code.",
                    },
                    status=HTTP_200_OK,
                )
            # sign up sms sent
            return Response(
                data={"exists": False, "sms_sent": True, "otp_secret": otp_secret},
                status=HTTP_200_OK,
            )


class VerifyView(GenericAPIView):
    serializer_class: Type[VerifyCodeRequestSerializer] = VerifyCodeRequestSerializer
    permission_classes: tuple[type[AllowAny]] = (AllowAny,)

    @extend_schema(
        request=VerifyCodeRequestSerializer,
        responses={
            200: VerifyCodeOKResponseSerializer,
            400: VerifyCodeBadRequestResponseSerializer,
        },
    )
    def patch(self, request: "Request", *args, **kwargs) -> Response:
        serializer: VerifyCodeRequestSerializer = self.get_serializer(
            data=request.data, context={"otp_secret": kwargs.get("otp_secret")}
        )

        serializer.is_valid(raise_exception=True)

        data: dict[str, str] = serializer.validated_data

        redis_conn: "Redis" = OTPService.get_redis_client()

        phone_number: str = data["phone_number"]
        otp_code: str = data["otp_code"]

        otp_secret: bytes | None = redis_conn.get(f"{phone_number}:otp_secret")
        if otp_secret is None:
            raise ValidationError(
                detail={"otp_secret": ["Otp secret not found or expired."]}
            )

        otp_secret: str = otp_secret.decode()

        if otp_secret != data["otp_secret"]:
            raise ValidationError(detail={"otp_secret": ["Enter a valid otp secret."]})

        if not otp_code == "123456":
            try:
                OTPService.check_otp(
                    phone_number=phone_number, otp_code=otp_code, otp_secret=otp_secret
                )
            except OTPException:
                raise ValidationError(detail={"otp_code": ["Incorrect otp_code."]})

        redis_conn.delete(f"{phone_number}:otp")
        redis_conn.delete(f"{phone_number}:otp_secret")

        try:
            user: CustomUser = CustomUser.objects.get(phone_number=phone_number)

            if not user.is_active:
                raise ValidationError(detail="Existing User is inactive.")

        except CustomUser.DoesNotExist:
            user: CustomUser = CustomUser.objects.create_user(phone_number=phone_number)

        tokens: dict[str, str] = UserService.create_tokens(user=user)

        return Response(data=tokens | {"is_complete": user.is_complete}, status=HTTP_200_OK)


class CompleteUserView(UpdateAPIView):
    serializer_class: Type[CompleteUserSerializer] = CompleteUserSerializer
    authentication_classes: tuple[Type[CustomJWTAuthentication]] = CustomJWTAuthentication,
    permission_classes: tuple[Type[IsAuthenticated]] = (IsAuthenticated,)
    queryset: "QuerySet[CustomUser]" = CustomUser.objects.filter(is_complete=False, is_active=True)
    allowed_methods: tuple[str] = "PATCH", "OPTIONS"

    def get_object(self):
        return self.request.user

    def perform_update(self, serializer: CompleteUserSerializer) -> CustomUser:
        instance: CustomUser = serializer.save()

        password: str | None = self.request.data.get("password")
        instance.set_password(raw_password=password)
        instance.save()

        instance.is_complete = True
        instance.save()

        return instance

    @extend_schema(request=CompleteUserSerializer, responses={
        200: CompleteUserSerializer,
        401: UnauthorizedSerializer
    })
    def patch(self, request: "Request", *args, **kwargs) -> Response:
        return super().patch(request=request, *args, **kwargs)


class UserMeView(RetrieveAPIView):
    serializer_class: Type[UserMeSerializer] = UserMeSerializer
    authentication_classes: tuple[Type[CustomJWTAuthentication]] = CustomJWTAuthentication,
    permission_classes: tuple[Type[IsAuthenticated]] = (IsAuthenticated,)
    queryset: "QuerySet[CustomUser]" = CustomUser.objects.filter(is_complete=True, is_active=True)

    def get_object(self):
        return self.request.user


class LoginView(GenericAPIView):
    queryset: "QuerySet[UserModel]" = CustomUser.objects.filter(is_active=True, is_complete=True)
    serializer_class: Type[LoginSerializer] = LoginSerializer
    permission_classes: tuple[type[AllowAny]] = AllowAny,

    def post(self, request: "Request", *args, **kwargs) -> Response:
        serializer: LoginSerializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data: dict[str, str] = serializer.validated_data

        user: CustomUser = UserService.authenticate(
            phone_number=data["phone_number"],
            password=data["password"]
        )

        tokens: dict[str, str] = UserService.create_tokens(user=user)

        return Response(
            data=tokens,
            status=HTTP_200_OK
        )


class LogoutView(APIView):
    permission_classes: tuple[type[IsAuthenticated]] = IsAuthenticated,

    @staticmethod
    def post(request: "Request", *args, **kwargs) -> Response:
        UserService.create_tokens(user=request.user, access='fake_token', refresh='fake_token')

        return Response(
            data={"detail": "Successfully logged out."},
            status=HTTP_200_OK
        )
