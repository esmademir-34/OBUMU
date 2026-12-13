from django.urls import path

from promotions.views import MyCampaignView, MyCampaignsView, MySponsorApplicationsView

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
    path('restaurants/<int:pk>/campaigns/', MyCampaignsView.as_view(),
         name='business-campaigns'),
    path('campaigns/<int:pk>/', MyCampaignView.as_view(), name='business-campaign'),
    path('restaurants/<int:pk>/sponsor-applications/', MySponsorApplicationsView.as_view(),
         name='business-sponsor-applications'),
]
