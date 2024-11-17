from django.urls import path, include

from .views import AuthView, VerifyView, CompleteUserView

urlpatterns = [
    path("auth/", include(
        [
            path("", AuthView.as_view()),
            path("verify/<str:otp_secret>/", VerifyView.as_view()),
            path("complete/<int:pk>/", CompleteUserView.as_view())
        ]
    ))
]
