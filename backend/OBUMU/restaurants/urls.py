from django.urls import path

from favorites.views import RestaurantFavoriteView
from products.views import RestaurantMenuView
from reviews.views import RestaurantRatingSummaryView, RestaurantReviewListCreateView

from .views import (
    RestaurantDetailView,
    RestaurantListView,
    RestaurantNearbyView,
)

urlpatterns = [
    path('', RestaurantListView.as_view(), name='restaurant-list'),
    path('nearby/', RestaurantNearbyView.as_view(), name='restaurant-nearby'),
    path('<int:pk>/', RestaurantDetailView.as_view(), name='restaurant-detail'),
    path('<int:pk>/menu/', RestaurantMenuView.as_view(), name='restaurant-menu'),
    path('<int:pk>/reviews/', RestaurantReviewListCreateView.as_view(), name='restaurant-reviews'),
    path('<int:pk>/ratings/', RestaurantRatingSummaryView.as_view(), name='restaurant-ratings'),
    path('<int:pk>/favorite/', RestaurantFavoriteView.as_view(), name='restaurant-favorite'),
]
