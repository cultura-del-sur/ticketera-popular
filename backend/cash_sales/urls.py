from django.urls import path

from .rest import ConnectedCashSalesView


urlpatterns = [
    path("performances/<uuid:performance_pk>/cash-sales/", ConnectedCashSalesView.as_view()),
]
