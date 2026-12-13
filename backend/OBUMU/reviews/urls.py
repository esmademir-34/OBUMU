from django.urls import path

from moderation.views import ReportReasonsView, ReviewReportView

from .views import ReviewDetailView

urlpatterns = [
    path('<int:pk>/', ReviewDetailView.as_view(), name='review-detail'),
    path('<int:pk>/report/', ReviewReportView.as_view(), name='review-report'),
    path('report-reasons/', ReportReasonsView.as_view(), name='review-report-reasons'),
]
