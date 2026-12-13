from django.urls import path

from .views import MyFavoritesView

urlpatterns = [
    path('', MyFavoritesView.as_view(), name='my-favorites'),
]
