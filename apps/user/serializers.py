from secrets import token_urlsafe
from typing import Type

from django.contrib.auth.password_validation import validate_password
from drf_spectacular.openapi import OpenApiExample
from drf_spectacular.utils import extend_schema_serializer
from phonenumber_field.serializerfields import PhoneNumberField
from rest_framework.serializers import Serializer, ModelSerializer, BooleanField, CharField, ListField, JSONField, \
    ChoiceField, \
    ValidationError

from .models import CustomUser


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            name="Example",
            value={
                "phone_number": "+998999999999"
            }, request_only=True
        )
    ]
)
class AuthRequestSerializer(Serializer):
    phone_number = PhoneNumberField(region="UZ", max_length=13, required=True)


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            name="Sign Up code sent",
            summary="User does not exist, sms sent successfully",
            description="User with such phone number does not exist in the database, 6-digit registration\
             code is sent successfully though sms message",
            value={
                "exists": False,
                "sms_sent": True,
                "otp_secret": token_urlsafe()
            }, response_only=True
        ),
        OpenApiExample(
            name="Login with password",
            summary="User exists, sms is not sent",
            description="User with such phone number exists in the database,\
             user's password is set and can be used for signing in",
            value={
                "exists": True,
                "sms_sent": False,
                "login_with_password": True
            }, response_only=True
        ),
        OpenApiExample(
            name="Login code sent",
            summary="User exists, sms sent successfully",
            description="User with such phone number exists in the database,\
                     user's password is not set, 6-digit otp code for signing in is sent through sms successfully",
            value={
                "exists": True,
                "sms_sent": True,
                "login_with_password": False,
                "otp_secret": token_urlsafe()
            }, response_only=True
        ),
        OpenApiExample(
            name="Sign Up code already sent",
            summary="User does not exist, sms already sent",
            description="User with such phone number does not exist in the database, 6-digit otp\
             code has been already sent",
            value={
                "exists": False,
                "sms_sent": False,
                "otp_secret": token_urlsafe()
            }, response_only=True
        ),
        OpenApiExample(
            name="Login code already sent",
            summary="User exists, sms already sent",
            description="User with such phone number exists in the database,\
                     user's password is not set, 6-digit otp code for signing in has been already sent",
            value={
                "exists": True,
                "sms_sent": False,
                "login_with_password": False,
                "otp_secret": token_urlsafe()
            }, response_only=True
        )
    ]
)
class AuthResponseOKSerializer(Serializer):
    exists = BooleanField(read_only=True)
    sms_sent = BooleanField(read_only=True)
    otp_secret = CharField(max_length=64, read_only=True)
    login_with_password = BooleanField(read_only=True)


# @extend_schema_serializer(
#     examples=[
#         OpenApiExample(
#             name="Invalid Phone Number",
#             summary="Invalid Phone Number",
#             description="The Phone Number is Invalid",
#             value={
#                 "phone_number": [
#                     "Enter a valid phone number."
#                 ]
#             }, response_only=True
#         ),
#         OpenApiExample(
#             name="Phone Number is required",
#             summary="Blank Phone is not provided",
#             description="The Phone Number is not included in the request body",
#             value={
#                 "phone_number": [
#                     "This field is required."
#                 ]
#             }, response_only=True
#         ),
#         OpenApiExample(
#             name="Blank Phone Number",
#             summary="Blank Phone Number",
#             description="The Phone Number is Blank",
#             value={
#                 "phone_number": [
#                     "This field may not be blank."
#                 ]
#             }, response_only=True
#         )
#     ]
# )
class AuthResponseBadRequestSerializer(Serializer):
    RESPONSE_CHOICES: list[tuple[str]] = [
        ("Enter a valid phone number.", "Phone Number is invalid."),
        ("This field is required.", "Phone Number is not included in request body."),
        ("This field may not be blank.", "Phone Number is blank.")
    ]

    phone_number = ListField(child=ChoiceField(choices=RESPONSE_CHOICES, read_only=True),
                             read_only=True, max_length=1, allow_empty=False)


class AuthResponseInternalServerErrorSerializer(Serializer):
    exists = BooleanField(read_only=True)
    sms_sent = BooleanField(default=False, read_only=True)
    detail = CharField(max_length=24, default="Failed to send otp code.", read_only=True)


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            name="Example",
            value={
                "phone_number": "+998991234567",
                "otp_code": "123456"
            }, request_only=True
        )
    ]
)
class VerifyCodeRequestSerializer(Serializer):
    phone_number = PhoneNumberField(region="UZ", max_length=13, required=True)
    otp_code = CharField(max_length=6, required=True)

    def validate(self, data: dict[str, str]) -> dict[str, str] | None:
        otp_secret: str | None = self.context.get("otp_secret")  # get the otp_secret

        if otp_secret is None:
            raise ValidationError(
                detail={
                    "otp_secret":
                        ["This field is required."]
                },
                code="otp_secret_not_provided")

        if otp_secret == "" or otp_secret.isspace():
            raise ValidationError(
                detail={
                    "otp_secret":
                        ["This field may not be blank."]
                },
                code="empty_otp_secret")

        otp_code: str | None = data.get("otp_code")  # get the otp_code

        # if the otp_code is not provided
        if otp_code is None:
            raise ValidationError(
                detail={
                    "otp_code":
                        ["This field is required."]
                },
                code="otp_code_not_provided")

        # if the otp_code field is empty
        if otp_code == "" or otp_code.isspace():
            raise ValidationError(
                detail={
                    "otp_code":
                        ["This field may not be blank."]
                },
                code="empty_otp_code")

        # if the length of the otp_code is not equal to 6 or if it does not fully consist of digits
        if len(otp_code) != 6 or not otp_code.isdigit():
            raise ValidationError(
                detail={
                    "otp_code":
                        ["Enter a valid otp code."]
                },
                code="invalid_otp_code_format"
            )

        return data | {"otp_secret": otp_secret}


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            name="Example",
            value={
                "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e\
                          yJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjo\
                          xNzMxNzgyMDc4LCJpYXQiOjE3MzE3Nzg0NzgsI\
                          mp0aSI6IjQzMDZkMDdhNGY5NzQ3Y2M5YmYzMDc\
                          0YThiZTE1MzVjIiwidXNlcl9pZCI6MzQyMjMyM\
                          jc3MDc4Mjc1ODczM30.V9zEYkYPXwxFLQogK1B\
                          G1udaA8iZ9QUKVMkXZtQDKE0",
                "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9. \
                           eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4c \
                           CI6MTczMjY0MjQ3OCwiaWF0IjoxNzMxNzc4ND \
                           c4LCJqdGkiOiJlODk2NDcwMy0yNjU4LTRlMjM \
                           tOTMxMy0zMzlmY2I4OWUzMjYiLCJ1c2VyX2lk \
                           IjozNDIyMzIyNzcwNzgyNzU4NzMzfQ.JAUItA \
                           ONOswUqlSJpKIueC04yZGSJLi449lGJyWFTiQ"
            }, response_only=True
        )
    ]
)
class VerifyCodeOKResponseSerializer(Serializer):
    access = CharField(max_length=256, read_only=True)
    refresh = CharField(max_length=256, read_only=True)


class VerifyCodeBadRequestResponseSerializer(Serializer):
    PHONE_NUMBER_CHOICES: list[tuple[str]] = [
        ("Enter a valid phone number.", "Phone Number is invalid."),
        ("This field is required.", "Phone Number is not included in request body."),
        ("This field may not be blank.", "Phone Number is blank.")
    ]

    OTP_SECRET_CHOICES: list[tuple[str]] = [
        ("Otp secret not found or expired.", "OTP Secret is not found in the server."),
        ("Enter a valid otp secret.", "OTP Secret is invalid."),
        ("This field is required.", "OTP Secret is not included in request body."),
        ("This field may not be blank.", "OTP Secret is blank.")
    ]

    OTP_CODE_CHOICES: list[tuple[str]] = [
        ("Incorrect otp_code.", "OTP Code is incorrect."),
        ("Enter a valid otp code.", "OTP Code is invalid."),
        ("This field is required.", "OTP Code is not included in request body."),
        ("This field may not be blank.", "OTP Code is blank.")
    ]

    phone_number = ListField(child=ChoiceField(choices=PHONE_NUMBER_CHOICES, read_only=True),
                             read_only=True, max_length=1, allow_empty=False)
    otp_secret = ListField(child=ChoiceField(choices=OTP_SECRET_CHOICES, read_only=True),
                           read_only=True, max_length=1, allow_empty=False)
    otp_code = ListField(child=ChoiceField(choices=OTP_CODE_CHOICES, read_only=True),
                         read_only=True, max_length=1, allow_empty=False)


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            name="Registration without password",
            summary="User provided first and last names without password.",
            description="User entered first and last names, but did not provide password. \
            User is set as completed and their password as unusable",
            value={
                "first_name": "John",
                "last_name": "Doe"
            }, request_only=True
        ),

        OpenApiExample(
            name="Registration with password",
            summary="User provided full data.",
            description="User entered first name, last name and password. \
            User is set as completed and their password is encrypted and saved",
            value={
                "first_name": "John",
                "last_name": "Doe",
                "password": "T!9r*V2bQ@8e1$Ks"
            }, request_only=True
        ),

        OpenApiExample(
            name="Registration without password",
            summary="User provided first and last names without password.",
            description="User entered first and last names, but did not provide password. \
            User is set as completed and their password as unusable",
            value={
                "first_name": "John",
                "last_name": "Doe",
                "password": "!jh9oFPlD8wA7PVxtDUchHo0bXubnHDnFcA4d7yry"
            }, response_only=True
        ),

        OpenApiExample(
            name="Registration with password",
            summary="User provided full data.",
            description="User entered first name, last name and password. \
            User is set as completed and their password is encrypted and saved",
            value={
                "first_name": "John",
                "last_name": "Doe",
                "password": "pbkdf2_sha256$870000$HrcYi6Hn5nLMFlwvYaL9PN$g0UWYEL09eN/q4DWnrAg6mIdeXYeMhAqbwuGuyl366k="
            }, response_only=True
        )
    ]
)
class CompleteUserSerializer(ModelSerializer):
    class Meta:
        model: Type[CustomUser] = CustomUser
        fields: tuple[str] = "first_name", "last_name", "password"

    first_name = CharField(required=True)
    last_name = CharField(required=True)
    password = CharField(max_length=128,
                         required=False, allow_null=True, allow_blank=False, default=None,
                         validators=[validate_password])


class CompleteUserUnauthorizedSerializer(Serializer):
    detail = CharField(read_only=True)
    code = CharField(read_only=True)
    messages = ListField(read_only=True, max_length=1, child=JSONField(read_only=True, default={
        "detail": "Given token not valid for any token type",
        "code": "token_not_valid",
        "messages": [
            {
                "token_class": "AccessToken",
                "token_type": "access",
                "message": "Token is invalid or expired"
            }
        ]
    }))


class UserMeSerializer(ModelSerializer):
    class Meta:
        model: Type[CustomUser] = CustomUser
        fields: tuple[
            str] = "id", "first_name", "last_name", "phone_number", \
            "tg_username", "address", "avatar", "created_at", "updated_at"
