from django.urls import path

from .views import (
    ApplicationListCreateView,
    MyMenuItemView,
    MyMenuView,
    MyRestaurantDetailView,
    MyRestaurantHoursView,
    MyRestaurantsView,
)

urlpatterns = [
    path('applications/', ApplicationListCreateView.as_view(), name='business-applications'),
    path('restaurants/', MyRestaurantsView.as_view(), name='business-restaurants'),
    path('restaurants/<int:pk>/', MyRestaurantDetailView.as_view(),
         name='business-restaurant'),
    path('restaurants/<int:pk>/hours/', MyRestaurantHoursView.as_view(),
         name='business-hours'),
    path('restaurants/<int:pk>/menu/', MyMenuView.as_view(), name='business-menu'),
    path('menu-items/<int:pk>/', MyMenuItemView.as_view(), name='business-menu-item'),
]
