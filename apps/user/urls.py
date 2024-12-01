from django.urls import path, include

from .views import AuthView, VerifyView, CompleteUserView, UserMeView, LogoutView, LoginView

urlpatterns = [
    path("auth/", include(
        [
            path("", AuthView.as_view()),
            path("verify/<str:otp_secret>/", VerifyView.as_view()),
            path("complete/", CompleteUserView.as_view()),
            path("login/", LoginView.as_view()),
            path("logout/", LogoutView.as_view())
        ]
    )),
    path("me/", UserMeView.as_view())
]
