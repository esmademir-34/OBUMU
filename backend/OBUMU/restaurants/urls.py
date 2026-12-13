from django.urls import path

from favorites.views import RestaurantFavoriteView
from products.views import RestaurantMenuView
from promotions.views import FeaturedRestaurantsView
from reviews.views import RestaurantRatingSummaryView, RestaurantReviewListCreateView
from stats.views import RestaurantClickView

from .views import (
    RestaurantDetailView,
    RestaurantListView,
    RestaurantNearbyView,
)

urlpatterns = [
    path('', RestaurantListView.as_view(), name='restaurant-list'),
    path('nearby/', RestaurantNearbyView.as_view(), name='restaurant-nearby'),
    path('featured/', FeaturedRestaurantsView.as_view(), name='restaurant-featured'),
    path('<int:pk>/', RestaurantDetailView.as_view(), name='restaurant-detail'),
    path('<int:pk>/menu/', RestaurantMenuView.as_view(), name='restaurant-menu'),
    path('<int:pk>/reviews/', RestaurantReviewListCreateView.as_view(), name='restaurant-reviews'),
    path('<int:pk>/ratings/', RestaurantRatingSummaryView.as_view(), name='restaurant-ratings'),
    path('<int:pk>/favorite/', RestaurantFavoriteView.as_view(), name='restaurant-favorite'),
    path('<int:pk>/click/', RestaurantClickView.as_view(), name='restaurant-click'),
]
