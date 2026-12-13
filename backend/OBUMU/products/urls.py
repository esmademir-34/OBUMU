from django.urls import path

from .views import CategoryListView, ProductCompareView, ProductListView

urlpatterns = [
    path('', ProductListView.as_view(), name='product-list'),
    path('categories/', CategoryListView.as_view(), name='product-categories'),
    path('<int:pk>/compare/', ProductCompareView.as_view(), name='product-compare'),
]
