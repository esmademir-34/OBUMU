from django.urls import path

from .views import RestaurantClickStatsView, SiteVisitView, StatsSummaryView

urlpatterns = [
    path('', StatsSummaryView.as_view(), name='stats-summary'),
    path('visit/', SiteVisitView.as_view(), name='stats-visit'),
    path('restaurants/', RestaurantClickStatsView.as_view(), name='stats-restaurants'),
]
