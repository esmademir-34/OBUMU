from django.urls import path

from .views import LiveCampaignsView

urlpatterns = [
    path('', LiveCampaignsView.as_view(), name='campaigns'),
]
