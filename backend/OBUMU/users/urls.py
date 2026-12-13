from django.urls import path

from .views import (
    RegisterView,
    VerifyEmailView,
    ResendVerificationView,
    EmailLoginView,
    UserProfileView,
    ChangePasswordView,
    LogoutView,
    PublicProfileView,
    PublicProfileReviewsView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),

    path('login/', EmailLoginView.as_view(), name='login'),

    path(
        'resend-verification/',
        ResendVerificationView.as_view(),
        name='resend-verification'
    ),

    path(
        'verify/<str:uidb64>/<str:token>/',
        VerifyEmailView.as_view(),
        name='verify-email'
    ),

    path('profile/', UserProfileView.as_view(), name='profile'),

    path(
        'change-password/',
        ChangePasswordView.as_view(),
        name='change-password'
    ),

    path('logout/', LogoutView.as_view(), name='logout'),

    # Kullanıcı adları "login", "profile" gibi olabileceği için ayrı önek.
    path(
        'profiles/<str:username>/',
        PublicProfileView.as_view(),
        name='public-profile'
    ),
    path(
        'profiles/<str:username>/reviews/',
        PublicProfileReviewsView.as_view(),
        name='public-profile-reviews'
    ),
]
